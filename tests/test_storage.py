"""Tests du stockage analytique (``nutriscope.data.storage``, TP 12).

Un Parquet de quatre produits (tests/small_products.py) est converti dans un dossier temporaire.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_storage.py -v
"""

from pathlib import Path

import duckdb
import pandas as pd
import pytest

from nutriscope.data.storage import (
    export_clean_csv,
    products_source,
    write_partitioned_parquet,
)
from tests.small_products import write_small_clean_parquet


def test_products_source_uses_forward_slashes_and_hive(tmp_path: Path) -> None:
    """Le chemin passé à DuckDB n'a pas de barre oblique inverse et lit les dossiers rayon=."""
    source = products_source(tmp_path / "parquet")

    assert "\\" not in source
    assert "**/*.parquet" in source
    assert "hive_partitioning = true" in source


def test_partition_counts_products_by_rayon(tmp_path: Path) -> None:
    """Un dossier par rayon ; le produit sans rayon est rangé dans « inconnu »."""
    clean_path = write_small_clean_parquet(tmp_path / "clean.parquet")
    output_dir = tmp_path / "parquet"

    counts = write_partitioned_parquet(clean_path, output_dir)

    assert counts == {"Beverages": 2, "Sugary snacks": 1, "inconnu": 1}
    folders = [path for path in output_dir.iterdir() if path.is_dir()]
    assert len(folders) == 3


def test_partition_sets_chosen_types(tmp_path: Path) -> None:
    """Le code reste du texte (zéros de tête gardés) et le score passe en SMALLINT."""
    clean_path = write_small_clean_parquet(tmp_path / "clean.parquet")
    output_dir = tmp_path / "parquet"
    write_partitioned_parquet(clean_path, output_dir)

    described = duckdb.sql(f"DESCRIBE SELECT * FROM {products_source(output_dir)}").fetchall()
    types = {}
    for row in described:
        types[row[0]] = row[1]
    codes = duckdb.sql(f"SELECT code FROM {products_source(output_dir)} ORDER BY code").fetchall()

    assert types["code"] == "VARCHAR"
    assert types["nutriscore_score"] == "SMALLINT"
    assert types["sugars_100g"] == "DOUBLE"
    assert codes[0][0] == "0012"


def test_partition_twice_gives_same_result(tmp_path: Path) -> None:
    """Relancer la conversion ne double pas les produits : le dossier est réécrit."""
    clean_path = write_small_clean_parquet(tmp_path / "clean.parquet")
    output_dir = tmp_path / "parquet"

    write_partitioned_parquet(clean_path, output_dir)
    counts = write_partitioned_parquet(clean_path, output_dir)

    assert sum(counts.values()) == 4


def test_partition_refuses_missing_clean_file(tmp_path: Path) -> None:
    """Sans fichier nettoyé, la conversion s'arrête avec un message clair."""
    with pytest.raises(FileNotFoundError):
        write_partitioned_parquet(tmp_path / "absent.parquet", tmp_path / "parquet")


def test_export_clean_csv_keeps_rows_and_leading_zeros(tmp_path: Path) -> None:
    """Le CSV contient les quatre produits ; relu en texte, le code garde ses zéros."""
    clean_path = write_small_clean_parquet(tmp_path / "clean.parquet")

    csv_path = export_clean_csv(clean_path, tmp_path / "clean.csv")

    products = pd.read_csv(csv_path, dtype={"code": str})
    assert len(products) == 4
    assert products["code"][0] == "0012"
