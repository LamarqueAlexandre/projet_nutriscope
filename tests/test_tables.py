"""Tests unitaires de la préparation des tables (``nutriscope.data.tables``), sans PostgreSQL.

Les fonctions sont testées sur de petits DataFrames ou de petits CSV écrits à la main.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_tables.py -v
"""

from pathlib import Path

import pandas as pd
import pytest

from nutriscope.data import tables


def make_source_row(code: str, **values: str) -> dict[str, str]:
    """Crée une ligne de CSV avec toutes les colonnes de SOURCE_COLUMNS (vides, sauf le nom)."""
    row = {}
    for column in tables.SOURCE_COLUMNS:
        row[column] = ""
    row["code"] = code
    # Un nom par défaut : sans nom, read_source écarte la ligne.
    row["product_name"] = "produit test"
    row.update(values)
    return row


def write_source(path: Path, rows: list[dict[str, str]]) -> None:
    """Écrit un petit CSV compressé, au même format que food_france.csv.gz."""
    pd.DataFrame(rows).to_csv(path, sep="\t", index=False)


def test_read_source_drops_missing_codes_and_keeps_duplicates(tmp_path: Path) -> None:
    """Les lignes sans code sont retirées ; les doublons restent, le nettoyage s'en charge."""
    path = tmp_path / "food_france.csv.gz"
    write_source(path, [
        make_source_row("001", product_name="premier"),
        make_source_row("001", product_name="doublon"),
        make_source_row("", product_name="sans code"),
        make_source_row("002", product_name="autre"),
    ])

    products = tables.read_source(path)

    assert list(products["code"]) == ["001", "001", "002"]


def test_read_source_reads_sodium_as_number(tmp_path: Path) -> None:
    """Le sodium est lu et converti en nombre : le nettoyage en a besoin pour compléter le sel."""
    path = tmp_path / "food_france.csv.gz"
    write_source(path, [make_source_row("001", sodium_100g="0.4")])

    products = tables.read_source(path)

    assert products["sodium_100g"][0] == 0.4


def test_read_source_keeps_leading_zeros_and_converts_numbers(tmp_path: Path) -> None:
    """Le code reste du texte (zéros de tête gardés) ; nutriments et score deviennent des nombres."""
    path = tmp_path / "food_france.csv.gz"
    write_source(path, [
        make_source_row("0012", fat_100g="3.5", nutriscore_score="4"),
        make_source_row("0034", fat_100g="illisible", nutriscore_score=""),
    ])

    products = tables.read_source(path)

    assert list(products["code"]) == ["0012", "0034"]
    assert products["fat_100g"][0] == 3.5
    assert pd.isna(products["fat_100g"][1])
    assert products["nutriscore_score"][0] == 4
    assert pd.isna(products["nutriscore_score"][1])


def test_read_source_drops_rows_without_name(tmp_path: Path) -> None:
    """Un produit sans nom est écarté (la colonne nom est NOT NULL dans le schéma)."""
    path = tmp_path / "food_france.csv.gz"
    write_source(path, [
        make_source_row("001", product_name="avec nom"),
        make_source_row("002", product_name=""),
    ])

    products = tables.read_source(path)

    assert list(products["code"]) == ["001"]


def test_read_source_drops_rows_with_nul_character(tmp_path: Path) -> None:
    """Une ligne avec un caractère NUL (refusé par PostgreSQL), dans n'importe quelle colonne texte, est écartée."""
    path = tmp_path / "food_france.csv.gz"
    write_source(path, [
        make_source_row("001", product_name="Beurre de cacahu\x00tes"),
        make_source_row("002", brands="Li\x00dl"),
        make_source_row("003", product_name="propre"),
    ])

    products = tables.read_source(path)

    assert list(products["code"]) == ["003"]


def test_read_source_missing_file_raises(tmp_path: Path) -> None:
    """Un CSV absent lève FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        tables.read_source(tmp_path / "absent.csv.gz")


def test_split_list_one_row_per_value() -> None:
    """Une ligne par couple (code, valeur), espaces retirés, vides et doublons supprimés."""
    products = pd.DataFrame({
        "code": ["001", "002", "003"],
        "brands": ["Lidl, Deluxe", "Lidl,,Lidl", None],
    })

    pairs = tables.split_list(products, "brands")

    assert list(pairs.columns) == ["code", "libelle"]
    assert pairs.values.tolist() == [["001", "Lidl"], ["001", "Deluxe"], ["002", "Lidl"]]


def test_build_reference_gives_one_id_per_unique_label() -> None:
    """Chaque libellé n'apparaît qu'une fois, avec des id de 1 à n."""
    labels = pd.Series(["Lidl", "Deluxe", "Lidl"])

    reference = tables.build_reference(labels)

    assert list(reference.columns) == ["id", "libelle"]
    assert reference.values.tolist() == [[1, "Deluxe"], [2, "Lidl"]]


def test_build_link_replaces_label_by_id() -> None:
    """Chaque libellé de la liaison est remplacé par son id dans la table de référence."""
    pairs = pd.DataFrame({"code": ["001", "001", "002"], "libelle": ["Lidl", "Deluxe", "Lidl"]})
    reference = pd.DataFrame({"id": [1, 2], "libelle": ["Deluxe", "Lidl"]})

    link = tables.build_link(pairs, reference, "marque_id")

    assert list(link.columns) == ["code_produit", "marque_id"]
    assert link.values.tolist() == [["001", 2], ["001", 1], ["002", 2]]


def test_build_pnns_links_each_level_2_to_its_level_1() -> None:
    """Chaque PNNS 2 pointe vers l'id de son PNNS 1 ; les produits sans PNNS sont ignorés."""
    products = pd.DataFrame({
        "pnns_groups_1": ["Beverages", "Sugary snacks", "Beverages", None],
        "pnns_groups_2": ["Sweetened beverages", "Sweets", "Sweetened beverages", None],
    })

    pnns_1, pnns_2 = tables.build_pnns(products)

    assert pnns_1.values.tolist() == [[1, "Beverages"], [2, "Sugary snacks"]]
    assert list(pnns_2.columns) == ["id", "libelle", "pnns_1_id"]
    assert pnns_2.values.tolist() == [[1, "Sweetened beverages", 1], [2, "Sweets", 2]]


def test_build_produits_sets_organic_flag_and_pnns_id() -> None:
    """est_bio vaut True seulement pour le tag exact en:organic ; pnns_2_id vide sans PNNS 2."""
    products = pd.DataFrame({
        "code": ["001", "002", "003"],
        "product_name": ["a", "b", "c"],
        "nutriscore_score": pd.array([1, None, 3], dtype="Int64"),
        "nutriscore_grade": ["a", None, "c"],
        "labels_tags": ["en:organic,en:vegan", "en:organic-farming", None],
        "image_url": [None, None, None],
        "pnns_groups_2": ["Sweets", None, "Sweets"],
    })
    pnns_2 = pd.DataFrame({"id": [7], "libelle": ["Sweets"], "pnns_1_id": [1]})

    produits = tables.build_produits(products, pnns_2)

    assert list(produits.columns) == [
        "code", "nom", "nutriscore_score", "nutriscore_grade", "est_bio", "image_url", "pnns_2_id",
    ]
    assert list(produits["est_bio"]) == [True, False, False]
    assert produits["pnns_2_id"][0] == 7
    assert pd.isna(produits["pnns_2_id"][1])


def test_build_nutriments_renames_columns_in_french() -> None:
    """La table nutriments a code_produit et les noms de colonnes du schéma SQL."""
    row = {"code": "001"}
    for column in tables.NUTRIENT_COLUMNS:
        row[column] = 1.0
    products = pd.DataFrame([row])

    nutriments = tables.build_nutriments(products)

    expected = ["code_produit"] + list(tables.NUTRIENT_COLUMNS.values())
    assert list(nutriments.columns) == expected


def test_prepare_tables_respects_insertion_order(tmp_path: Path) -> None:
    """Les tables sont rendues dans un ordre compatible avec les clés étrangères."""
    path = tmp_path / "food_france.csv.gz"
    write_source(path, [
        make_source_row(
            "001",
            brands="Lidl",
            categories_tags="en:snacks",
            pnns_groups_1="Sugary snacks",
            pnns_groups_2="Sweets",
        ),
    ])
    products = tables.read_source(path)

    prepared = tables.prepare_tables(products)

    assert list(prepared) == [
        "pnns_groupes_1",
        "pnns_groupes_2",
        "marques",
        "categories",
        "produits",
        "nutriments",
        "produits_marques",
        "produits_categories",
    ]
    assert prepared["produits_marques"].values.tolist() == [["001", 1]]

