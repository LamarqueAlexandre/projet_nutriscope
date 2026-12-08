"""Tests de l'export « features » pour le ML (``nutriscope.ml.features``, TP 12).

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_features.py -v
"""

import json
from pathlib import Path

import pandas as pd
import pytest

from nutriscope.data.storage import write_partitioned_parquet
from nutriscope.ml.features import column_role, quote, write_features
from tests.small_products import write_small_clean_parquet


@pytest.fixture
def features_path(tmp_path: Path) -> Path:
    """Export features écrit à partir des quatre produits, daté du 2026-12-08."""
    clean_path = write_small_clean_parquet(tmp_path / "clean.parquet")
    parquet_dir = tmp_path / "parquet"
    write_partitioned_parquet(clean_path, parquet_dir)
    return write_features(parquet_dir, tmp_path / "features", "2026-12-08")


def test_quote_wraps_column_name() -> None:
    """Un nom avec tiret est entouré de guillemets doubles."""
    assert quote("energy-kj_100g") == '"energy-kj_100g"'


def test_column_role_refuses_unknown_column() -> None:
    """Une colonne hors du jeu ML lève ValueError au lieu d'un rôle inventé."""
    assert column_role("nutriscore_grade") == "cible"
    with pytest.raises(ValueError):
        column_role("nutriscore_score")


def test_features_keeps_only_graded_products_sorted(features_path: Path) -> None:
    """0056 (sans note) est écarté ; les trois autres restent, triés par code."""
    features = pd.read_parquet(features_path)

    assert features_path.name == "features_2026-12-08.parquet"
    assert list(features["code"]) == ["0012", "0034", "0078"]


def test_features_excludes_leaking_columns(features_path: Path) -> None:
    """Le score (fuite) et le sodium (redondant) ne sont pas dans le fichier."""
    features = pd.read_parquet(features_path)

    assert "nutriscore_score" not in features.columns
    assert "sodium_100g" not in features.columns
    assert "rayon" in features.columns
    assert len(features.columns) == 13


def test_features_schema_describes_file(features_path: Path) -> None:
    """schema.json donne le nombre de lignes, et un type et un rôle pour chaque colonne."""
    schema_path = features_path.parent / "features_2026-12-08.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    roles = {}
    for column in schema["colonnes"]:
        roles[column["nom"]] = column["role"]
    assert schema["nb_lignes"] == 3
    assert roles["nutriscore_grade"] == "cible"
    assert roles["rayon"] == "variable catégorielle"
    assert "nutriscore_score" in schema["colonnes_exclues"]


def test_features_refuses_missing_parquet(tmp_path: Path) -> None:
    """Sans Parquet partitionné, rien n'est écrit."""
    with pytest.raises(FileNotFoundError):
        write_features(tmp_path / "absent", tmp_path / "features", "2026-12-08")
