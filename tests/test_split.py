"""Tests du jeu ML figé (``nutriscope.ml.split``, TP 13).

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_split.py -v
"""

import json
from pathlib import Path

import pandas as pd
import pytest

from nutriscope.ml.split import (
    add_split_column,
    count_by_split,
    file_sha256,
    latest_features_file,
    write_split,
)


def make_features() -> pd.DataFrame:
    """50 produits fictifs : 10 par note de a à e, triés par code comme l'export features."""
    codes = []
    grades = []
    for number in range(50):
        codes.append(f"{number:04d}")
        grades.append("abcde"[number % 5])
    return pd.DataFrame({"code": codes, "nutriscore_grade": grades, "sugars_100g": range(50)})


def test_latest_features_file_picks_most_recent(tmp_path: Path) -> None:
    """Parmi deux exports, le plus récent (date la plus grande) est choisi."""
    (tmp_path / "features_2026-12-01.parquet").write_bytes(b"ancien")
    (tmp_path / "features_2026-12-08.parquet").write_bytes(b"recent")

    assert latest_features_file(tmp_path).name == "features_2026-12-08.parquet"


def test_latest_features_file_without_export(tmp_path: Path) -> None:
    """Un dossier sans export features lève FileNotFoundError avec la commande à lancer."""
    with pytest.raises(FileNotFoundError):
        latest_features_file(tmp_path)


def test_add_split_column_keeps_proportions() -> None:
    """20 % en test (10 produits sur 50), et chaque note y garde sa part : 2 produits par note."""
    dataset = add_split_column(make_features())

    test_rows = dataset[dataset["split"] == "test"]
    assert len(test_rows) == 10
    assert test_rows["nutriscore_grade"].value_counts().to_dict() == {
        "a": 2, "b": 2, "c": 2, "d": 2, "e": 2,
    }


def test_add_split_column_is_reproducible() -> None:
    """Deux appels sur les mêmes données donnent exactement le même découpage (graine fixée)."""
    first = add_split_column(make_features())
    second = add_split_column(make_features())

    assert list(first["split"]) == list(second["split"])


def test_add_split_column_does_not_modify_input() -> None:
    """Le DataFrame reçu n'est pas modifié : la colonne split est ajoutée sur une copie."""
    features = make_features()
    add_split_column(features)

    assert "split" not in features.columns


def test_count_by_split_counts_each_grade() -> None:
    """Les effectifs par note donnent 8 en train et 2 en test pour chaque note."""
    counts = count_by_split(add_split_column(make_features()))

    assert counts["train"]["a"] == 8
    assert counts["test"]["e"] == 2


def test_file_sha256_changes_with_content(tmp_path: Path) -> None:
    """Deux contenus différents donnent deux empreintes différentes, de 64 caractères."""
    first_file = tmp_path / "un.txt"
    second_file = tmp_path / "deux.txt"
    first_file.write_bytes(b"contenu 1")
    second_file.write_bytes(b"contenu 2")

    assert len(file_sha256(first_file)) == 64
    assert file_sha256(first_file) != file_sha256(second_file)


def test_write_split_writes_dataset_and_info(tmp_path: Path) -> None:
    """Le Parquet daté a la colonne split ; le JSON donne son empreinte exacte et ses effectifs."""
    features_path = tmp_path / "features_2026-12-08.parquet"
    make_features().to_parquet(features_path, index=False)

    dataset_path = write_split(features_path, tmp_path / "exports", "2026-12-08")

    assert dataset_path.name == "nutriscore_2026-12-08.parquet"
    dataset = pd.read_parquet(dataset_path)
    assert set(dataset["split"]) == {"train", "test"}
    info = json.loads((tmp_path / "exports" / "nutriscore_2026-12-08.json").read_text(encoding="utf-8"))
    assert info["sha256"] == file_sha256(dataset_path)
    assert info["nb_lignes"] == 50
    assert info["source"] == "features_2026-12-08.parquet"


def test_write_split_without_features(tmp_path: Path) -> None:
    """Un export features absent lève FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        write_split(tmp_path / "absent.parquet", tmp_path / "exports", "2026-12-08")
