"""Tests unitaires du filtrage par pays (``nutriscope.filtering``).

Chaque test fabrique un petit CSV compressé dans un dossier temporaire (tmp_path).

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_filtering.py -v
"""

import gzip
from pathlib import Path

import pandas as pd
import pytest

from nutriscope.data.filtering import extract_country, has_country

RAW_CONTENT = (
    "code\tproduct_name\tcountries_tags\n"
    "0012345\tPain\ten:france\n"
    "222\tPasta\ten:italy\n"
    "333\tChocolat\ten:belgium,en:france\n"
    "444\tSans pays\t\n"
)


def write_raw_csv(path: Path, content: str) -> None:
    """Écrit `content` dans un fichier texte compressé en gzip."""
    with gzip.open(path, "wt", encoding="utf-8") as file:
        file.write(content)


def test_has_country_matches_exact_tag_only() -> None:
    """Le tag doit correspondre exactement : "en:niger" ne trouve pas "en:nigeria"."""
    tags = pd.Series(["en:niger", "en:nigeria", "en:france,en:niger", "", None])

    result = has_country(tags, "en:niger")

    assert result.tolist() == [True, False, True, False, False]


def test_extract_country_keeps_only_country_rows(tmp_path: Path) -> None:
    """Seuls les produits français sont gardés, avec toutes leurs colonnes et leurs zéros initiaux."""
    source = tmp_path / "food.csv.gz"
    destination = tmp_path / "interim" / "food_france.csv.gz"
    write_raw_csv(source, RAW_CONTENT)

    result = extract_country(source, destination, "en:france")

    assert result == destination
    assert not (tmp_path / "interim" / "food_france.csv.gz.part").exists()
    france = pd.read_csv(destination, sep="\t", dtype=str)
    assert france["code"].tolist() == ["0012345", "333"]
    assert france.columns.tolist() == ["code", "product_name", "countries_tags"]


def test_extract_country_missing_source_raises(tmp_path: Path) -> None:
    """Sans fichier brut, l'erreur invite à lancer la commande download."""
    source = tmp_path / "absent.csv.gz"
    destination = tmp_path / "food_france.csv.gz"

    with pytest.raises(FileNotFoundError, match="download"):
        extract_country(source, destination, "en:france")


def test_extract_country_skips_existing_file(tmp_path: Path) -> None:
    """Si le fichier France existe déjà, il n'est pas réécrit."""
    source = tmp_path / "food.csv.gz"
    destination = tmp_path / "food_france.csv.gz"
    write_raw_csv(source, RAW_CONTENT)
    destination.write_bytes(b"ancien contenu")

    extract_country(source, destination, "en:france")

    assert destination.read_bytes() == b"ancien contenu"


def test_extract_country_no_match_raises_and_leaves_no_file(tmp_path: Path) -> None:
    """Un pays sans produit lève ValueError et ne laisse ni fichier final ni .part."""
    source = tmp_path / "food.csv.gz"
    destination = tmp_path / "food_spain.csv.gz"
    write_raw_csv(source, RAW_CONTENT)

    with pytest.raises(ValueError):
        extract_country(source, destination, "en:spain")

    assert not destination.exists()
    assert not (tmp_path / "food_spain.csv.gz.part").exists()


def test_extract_country_missing_column_raises(tmp_path: Path) -> None:
    """Un CSV sans colonne countries_tags lève KeyError et ne crée pas de fichier final."""
    source = tmp_path / "food.csv.gz"
    destination = tmp_path / "food_france.csv.gz"
    write_raw_csv(source, "code\tproduct_name\n0012345\tPain\n")

    with pytest.raises(KeyError, match="countries_tags"):
        extract_country(source, destination, "en:france")

    assert not destination.exists()


def test_extract_country_overwrite_replaces_existing_file(tmp_path: Path) -> None:
    """Avec overwrite=True, le fichier France existant est réécrit à partir du brut."""
    source = tmp_path / "food.csv.gz"
    destination = tmp_path / "food_france.csv.gz"
    write_raw_csv(source, RAW_CONTENT)
    destination.write_bytes(b"ancien contenu")

    extract_country(source, destination, "en:france", overwrite=True)

    france = pd.read_csv(destination, sep="\t", dtype=str)
    assert france["code"].tolist() == ["0012345", "333"]
