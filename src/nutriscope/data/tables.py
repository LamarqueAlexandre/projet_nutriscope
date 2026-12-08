"""Préparation des tables de la base NutriScope (TP 4) à partir du CSV des produits français.

Tout se fait en pandas, sans base de données : les produits deviennent un DataFrame par table.
read_source lit le CSV pour le nettoyage (TP 9) ; prepare_tables reçoit les produits
déjà nettoyés (data/processed/food_france_clean.parquet).

Données : © Open Food Facts contributors, licence ODbL.
"""

from pathlib import Path

import pandas as pd

PRODUCT_COLUMNS = [
    "code",
    "product_name",
    "nutriscore_score",
    "nutriscore_grade",
    "labels_tags",
    "image_url",
    "pnns_groups_1",
    "pnns_groups_2",
    "brands",
    "categories_tags",
]

NUTRIENT_COLUMNS = {
    "energy-kj_100g": "energie_kj",
    "energy-kcal_100g": "energie_kcal",
    "fat_100g": "graisses",
    "saturated-fat_100g": "graisses_saturees",
    "carbohydrates_100g": "glucides",
    "sugars_100g": "sucres",
    "fiber_100g": "fibres",
    "proteins_100g": "proteines",
    "salt_100g": "sel",
    "fruits-vegetables-legumes_100g": "fruits_legumes_legumineuses",
}

# Lues pour le nettoyage (sel <-> sodium), mais pas stockées dans la base
CLEANING_COLUMNS = ["sodium_100g"]

SOURCE_COLUMNS = PRODUCT_COLUMNS + list(NUTRIENT_COLUMNS) + CLEANING_COLUMNS

ORGANIC_TAG = "en:organic"


def read_source(path: Path) -> pd.DataFrame:
    """Lit les colonnes utiles du CSV, retire les lignes que PostgreSQL refuserait.

    Sont écartés : les produits sans code ou sans nom, et les lignes dont une colonne
    contient un caractère NUL. Les codes en double sont gardés : c'est le nettoyage
    (cleaning.deduplicate_barcodes) qui choisit la ligne la plus complète.

    Paramètre : path, le CSV des produits français (data/interim/food_france.csv.gz).
    Retour : un DataFrame, nutriments et score en nombres.
    Erreurs : FileNotFoundError si le fichier n'existe pas ;
    ValueError si une colonne de SOURCE_COLUMNS manque dans le CSV.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}. Lance d'abord `python -m nutriscope filter`."
        )

    products = pd.read_csv(path, sep="\t", usecols=SOURCE_COLUMNS, dtype=str)

    products = products.dropna(subset=["code", "product_name"])

    # PostgreSQL refuse le caractère NUL ("\x00") dans un texte.
    # À ce stade, toutes les colonnes sont encore du texte : on les vérifie toutes.
    has_nul = pd.Series(False, index=products.index)
    for column in SOURCE_COLUMNS:
        column_has_nul = products[column].str.contains("\x00", regex=False, na=False)
        has_nul = has_nul | column_has_nul
    products = products[~has_nul]

    numeric_columns = list(NUTRIENT_COLUMNS) + CLEANING_COLUMNS
    for column in numeric_columns:
        products[column] = pd.to_numeric(products[column], errors="coerce")
    score = pd.to_numeric(products["nutriscore_score"], errors="coerce")
    products["nutriscore_score"] = score.astype("Int64")

    return products.reset_index(drop=True)


def split_list(products: pd.DataFrame, column: str) -> pd.DataFrame:
    """Découpe une colonne multi-valuée ("a, b") en une ligne par couple (code, valeur).

    Paramètres : products, le DataFrame lu par read_source ; column, par exemple "brands".
    Retour : un DataFrame à deux colonnes, code et libelle, sans doublon ni valeur vide.
    """
    pairs = products[["code", column]].dropna(subset=[column])
    pairs = pairs.rename(columns={column: "libelle"})

    pairs["libelle"] = pairs["libelle"].str.split(",")
    pairs = pairs.explode("libelle")
    pairs["libelle"] = pairs["libelle"].str.strip()

    pairs = pairs[pairs["libelle"] != ""]
    pairs = pairs.drop_duplicates()
    return pairs.reset_index(drop=True)


def build_reference(labels: pd.Series) -> pd.DataFrame:
    """Construit une table de référence : chaque libellé unique reçoit un id (1, 2, 3…).

    Paramètre : labels, une Series de libellés, avec des répétitions possibles.
    Retour : un DataFrame à deux colonnes, id et libelle, trié par libellé.
    """
    unique_labels = labels.drop_duplicates().sort_values().reset_index(drop=True)
    ids = range(1, len(unique_labels) + 1)
    return pd.DataFrame({"id": ids, "libelle": unique_labels})


def id_by_label(reference: pd.DataFrame) -> dict:
    """Transforme une table de référence en dictionnaire {libellé: id}.

    Paramètre : reference, un DataFrame produit par build_reference.
    Retour : le dictionnaire, utilisable avec Series.map.
    """
    return dict(zip(reference["libelle"], reference["id"]))


def build_link(pairs: pd.DataFrame, reference: pd.DataFrame, id_name: str) -> pd.DataFrame:
    """Construit une table de liaison : chaque libellé est remplacé par son id.

    Paramètres : pairs, les couples (code, libelle) de split_list ;
    reference, la table de build_reference ; id_name, par exemple "marque_id".
    Retour : un DataFrame à deux colonnes, code_produit et id_name.
    """
    lookup = id_by_label(reference)
    link = pd.DataFrame({
        "code_produit": pairs["code"],
        id_name: pairs["libelle"].map(lookup),
    })
    return link.drop_duplicates().reset_index(drop=True)


def build_pnns(products: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Construit les tables pnns_groupes_1 et pnns_groupes_2 (chaque PNNS 2 pointe vers son PNNS 1).

    Paramètre : products, le DataFrame lu par read_source.
    Retour : le couple (pnns_1, pnns_2). pnns_2 a les colonnes id, libelle et pnns_1_id.
    """
    groups = products[["pnns_groups_1", "pnns_groups_2"]].dropna()
    groups = groups.drop_duplicates(subset="pnns_groups_2")

    pnns_1 = build_reference(groups["pnns_groups_1"])
    pnns_2 = build_reference(groups["pnns_groups_2"])

    pnns_1_label_by_pnns_2 = dict(zip(groups["pnns_groups_2"], groups["pnns_groups_1"]))
    pnns_1_labels = pnns_2["libelle"].map(pnns_1_label_by_pnns_2)
    pnns_2["pnns_1_id"] = pnns_1_labels.map(id_by_label(pnns_1))

    return pnns_1, pnns_2


def build_produits(products: pd.DataFrame, pnns_2: pd.DataFrame) -> pd.DataFrame:
    """Construit la table produits.

    Paramètres : products, le DataFrame lu par read_source ; pnns_2, la table de build_pnns.
    Retour : un DataFrame aux colonnes de la table produits.
    """
    wrapped_labels = "," + products["labels_tags"].fillna("") + ","
    is_organic = wrapped_labels.str.contains("," + ORGANIC_TAG + ",", regex=False)

    pnns_2_ids = products["pnns_groups_2"].map(id_by_label(pnns_2))

    return pd.DataFrame({
        "code": products["code"],
        "nom": products["product_name"],
        "nutriscore_score": products["nutriscore_score"],
        "nutriscore_grade": products["nutriscore_grade"],
        "est_bio": is_organic.astype(bool),
        "image_url": products["image_url"],
        "pnns_2_id": pnns_2_ids.astype("Int64"),
    })


def build_nutriments(products: pd.DataFrame) -> pd.DataFrame:
    """Construit la table nutriments (une ligne par produit, noms de colonnes en français).

    Paramètre : products, le DataFrame lu par read_source.
    Retour : un DataFrame avec code_produit et les dix colonnes de nutriments.
    """
    columns = ["code"] + list(NUTRIENT_COLUMNS)
    nutriments = products[columns].rename(columns=NUTRIENT_COLUMNS)
    return nutriments.rename(columns={"code": "code_produit"})


def prepare_tables(products: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Prépare toutes les tables de la base, sans toucher à la base.

    Paramètre : products, le DataFrame lu par read_source.
    Retour : un dictionnaire {nom de table: DataFrame}, dans l'ordre d'insertion
    (une table est insérée après les tables vers lesquelles pointent ses clés étrangères).
    """
    pnns_1, pnns_2 = build_pnns(products)

    brand_pairs = split_list(products, "brands")
    marques = build_reference(brand_pairs["libelle"])

    category_pairs = split_list(products, "categories_tags")
    categories = build_reference(category_pairs["libelle"])

    return {
        "pnns_groupes_1": pnns_1,
        "pnns_groupes_2": pnns_2,
        "marques": marques,
        "categories": categories,
        "produits": build_produits(products, pnns_2),
        "nutriments": build_nutriments(products),
        "produits_marques": build_link(brand_pairs, marques, "marque_id"),
        "produits_categories": build_link(category_pairs, categories, "categorie_id"),
    }
