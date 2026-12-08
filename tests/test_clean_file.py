"""Tests de l'étape de nettoyage (``nutriscope.data.clean_file``) et de l'entrée du chargement.

Un petit CSV est écrit à la main dans un dossier temporaire ; aucune base n'est utilisée.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_clean_file.py -v
"""

from pathlib import Path

import pandas as pd
import pytest

from nutriscope.data import tables
from nutriscope.data.clean_file import clean_file
from nutriscope.data.load import load_database


def write_small_csv(path: Path) -> None:
    """Écrit trois lignes au format de food_france.csv.gz : un doublon et un produit sans nutriment."""
    rows = []
    for code, name, fat in [("0012", "incomplet", ""), ("0012", "complet", "3.5"), ("0034", "vide", "")]:
        row = {}
        for column in tables.SOURCE_COLUMNS:
            row[column] = ""
        row["code"] = code
        row["product_name"] = name
        row["fat_100g"] = fat
        rows.append(row)
    pd.DataFrame(rows).to_csv(path, sep="\t", index=False)


def test_clean_file_writes_clean_parquet_and_report(tmp_path: Path) -> None:
    """Le Parquet contient un produit par code, sans produit vide ; le rapport est écrit."""
    csv_path = tmp_path / "food_france.csv.gz"
    parquet_path = tmp_path / "processed" / "clean.parquet"
    report_path = tmp_path / "docs" / "rapport_nettoyage.md"
    write_small_csv(csv_path)

    report = clean_file(csv_path, parquet_path, report_path)

    cleaned = pd.read_parquet(parquet_path)
    # 0012 : la ligne complète est gardée ; 0034 : aucun nutriment, retiré
    assert list(cleaned["product_name"]) == ["complet"]
    assert report["Lignes avant nettoyage"] == 3
    assert report["Lignes après nettoyage"] == 1
    assert "Doublons de code-barres retirés" in report_path.read_text(encoding="utf-8")


def test_clean_parquet_keeps_leading_zeros(tmp_path: Path) -> None:
    """Après écriture et relecture du Parquet, le code-barres garde ses zéros de tête."""
    csv_path = tmp_path / "food_france.csv.gz"
    parquet_path = tmp_path / "clean.parquet"
    write_small_csv(csv_path)

    clean_file(csv_path, parquet_path, tmp_path / "rapport.md")

    cleaned = pd.read_parquet(parquet_path)
    assert cleaned["code"][0] == "0012"


def test_clean_parquet_can_feed_prepare_tables(tmp_path: Path) -> None:
    """Le fichier propre se découpe en tables, sans doublon dans la table produits."""
    csv_path = tmp_path / "food_france.csv.gz"
    parquet_path = tmp_path / "clean.parquet"
    write_small_csv(csv_path)
    clean_file(csv_path, parquet_path, tmp_path / "rapport.md")

    prepared = tables.prepare_tables(pd.read_parquet(parquet_path))

    assert list(prepared["produits"]["code"]) == ["0012"]


def test_load_database_refuses_missing_clean_file(tmp_path: Path) -> None:
    """Sans fichier nettoyé, le chargement s'arrête avant de toucher à la base."""
    with pytest.raises(FileNotFoundError):
        load_database(tmp_path / "absent.parquet", tmp_path / "schema.sql")
