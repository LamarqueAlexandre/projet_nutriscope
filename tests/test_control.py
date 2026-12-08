"""Tests des requêtes de contrôle en DuckDB (``nutriscope.analysis.control``, TP 12).

Les requêtes de sql/requetes_controle_duckdb.sql tournent sur quatre produits
(tests/small_products.py) dont chaque résultat se calcule à la main.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_control.py -v
"""

from pathlib import Path

import pytest

from nutriscope import config
from nutriscope.analysis.control import run_control_queries, split_sql_statements
from nutriscope.data.storage import write_partitioned_parquet
from tests.small_products import write_small_clean_parquet


@pytest.fixture
def results(tmp_path: Path) -> list:
    """Résultats des requêtes de contrôle sur les quatre produits."""
    clean_path = write_small_clean_parquet(tmp_path / "clean.parquet")
    parquet_dir = tmp_path / "parquet"
    write_partitioned_parquet(clean_path, parquet_dir)
    return run_control_queries(parquet_dir, config.CONTROL_DUCKDB_SQL_PATH)


def test_split_sql_statements_removes_comments_and_empty_parts() -> None:
    """Les commentaires disparaissent, chaque « ; » sépare une requête, les vides sont ignorées."""
    sql_text = "-- titre\nSELECT 1;\n\n-- autre\nSELECT 2;\n"

    statements = split_sql_statements(sql_text)

    assert statements == ["SELECT 1", "SELECT 2"]


def test_control_returns_one_table_per_select(results: list) -> None:
    """Sept SELECT dans le fichier : volumétrie, 2 x sans catégorie, marques, complétude, 2 x doublons."""
    assert len(results) == 7


def test_control_volumetry(results: list) -> None:
    """Les comptes équivalent aux tables de la base : 3 marques, 4 couples produit-marque…"""
    volumetry = results[0]
    counts = dict(zip(volumetry["nom_table"], volumetry["nb_lignes"]))

    assert counts["pnns_groupes_1"] == 2
    assert counts["produits"] == 4
    assert counts["marques"] == 3
    assert counts["produits_marques"] == 4
    assert counts["categories"] == 2
    assert counts["produits_categories"] == 3


def test_control_products_without_category(results: list) -> None:
    """0056 n'a pas de catégorie ; 0078 n'a que des virgules et des espaces : les deux comptent."""
    assert results[1]["nb_produits_sans_categorie"][0] == 2
    assert list(results[2]["code"]) == ["0056", "0078"]


def test_control_top_brands(results: list) -> None:
    """Marque A arrive en tête avec deux produits."""
    top_brands = results[3]

    assert top_brands["marque"][0] == "Marque A"
    assert top_brands["nb_produits"][0] == 2


def test_control_nutriscore_completeness(results: list) -> None:
    """Le rayon sans PNNS (aucune note) vient en premier, à 0 % ; les jus sont à 100 %."""
    completeness = results[4]
    pct_by_rayon = dict(zip(completeness["rayon"], completeness["pct_complet"]))

    assert completeness["rayon"][0] == "(sans PNNS)"
    assert pct_by_rayon["(sans PNNS)"] == 0.0
    assert pct_by_rayon["Fruit juices"] == 100.0


def test_control_duplicates(results: list) -> None:
    """« Jus d'orange » et « jus d'orange  » chez Marque A forment un groupe de deux codes."""
    assert results[5]["nb_groupes_doublons"][0] == 1
    assert results[5]["nb_produits_concernes"][0] == 2
    assert results[6]["codes"][0] == "0012, 0034"


def test_control_refuses_missing_parquet(tmp_path: Path) -> None:
    """Sans Parquet partitionné, les requêtes ne sont pas lancées."""
    with pytest.raises(FileNotFoundError):
        run_control_queries(tmp_path / "absent", config.CONTROL_DUCKDB_SQL_PATH)
