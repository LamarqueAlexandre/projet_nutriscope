"""Tests unitaires de la ligne de commande (``nutriscope.cli``), sans réseau.

``download_file`` et ``extract_country`` sont remplacées par de fausses fonctions
grâce à ``monkeypatch``.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_cli.py -v
"""

from pathlib import Path

import pytest

from nutriscope import cli, config


def test_download_command_calls_download_file(monkeypatch, tmp_path: Path) -> None:
    """`download` appelle download_file avec l'URL du CSV et un chemin dans data/raw/."""
    calls = []

    def fake_download_file(url: str, destination: Path) -> Path:
        calls.append((url, destination))
        fake_file = tmp_path / "food.csv.gz"
        fake_file.write_bytes(b"contenu")
        return fake_file

    monkeypatch.setattr(cli, "download_file", fake_download_file)

    cli.main(["download"])

    assert len(calls) == 1
    url, destination = calls[0]
    assert url == config.RAW_CSV_URL
    assert destination == config.RAW_CSV_PATH
    assert destination.parent == config.RAW_DIR


def test_no_command_exits() -> None:
    """Sans commande, argparse affiche une erreur et arrête le programme."""
    with pytest.raises(SystemExit):
        cli.main([])


def test_unknown_command_exits() -> None:
    """Une commande qui n'existe plus (`prepare`) est refusée."""
    with pytest.raises(SystemExit):
        cli.main(["prepare"])


def test_filter_command_calls_extract_country(monkeypatch, tmp_path: Path) -> None:
    """`filter` appelle extract_country avec le CSV brut, le chemin France et le pays de config."""
    calls = []

    def fake_extract_country(source: Path, destination: Path, country_tag: str) -> Path:
        calls.append((source, destination, country_tag))
        fake_file = tmp_path / "food_france.csv.gz"
        fake_file.write_bytes(b"contenu")
        return fake_file

    monkeypatch.setattr(cli, "extract_country", fake_extract_country)

    cli.main(["filter"])

    assert len(calls) == 1
    source, destination, country_tag = calls[0]
    assert source == config.RAW_CSV_PATH
    assert destination == config.FRANCE_CSV_PATH
    assert destination.parent == config.INTERIM_DIR
    assert country_tag == "en:france"


def test_clean_command_calls_clean_file(monkeypatch, capsys) -> None:
    """`clean` appelle clean_file avec le CSV France, le Parquet propre et le rapport, puis affiche les volumes."""
    calls = []

    def fake_clean_file(csv_path: Path, parquet_path: Path, report_path: Path) -> dict[str, int]:
        calls.append((csv_path, parquet_path, report_path))
        return {"Lignes avant nettoyage": 10, "Lignes après nettoyage": 8}

    monkeypatch.setattr(cli, "clean_file", fake_clean_file)

    cli.main(["clean"])

    assert calls == [
        (config.FRANCE_CSV_PATH, config.CLEAN_PARQUET_PATH, config.CLEANING_REPORT_PATH)
    ]
    output = capsys.readouterr().out
    assert "Lignes avant nettoyage : 10" in output
    assert "Lignes après nettoyage : 8" in output


def test_load_command_calls_load_database(monkeypatch, capsys) -> None:
    """`load` appelle load_database avec le fichier nettoyé et le schéma SQL, puis affiche les comptes."""
    calls = []

    def fake_load_database(parquet_path: Path, sql_path: Path) -> dict[str, int]:
        calls.append((parquet_path, sql_path))
        return {"produits": 3, "marques": 2}

    monkeypatch.setattr(cli, "load_database", fake_load_database)

    cli.main(["load"])

    assert calls == [(config.CLEAN_PARQUET_PATH, config.SCHEMA_SQL_PATH)]
    output = capsys.readouterr().out
    assert "produits : 3 lignes" in output
    assert "marques : 2 lignes" in output


def test_partition_command_calls_write_partitioned_parquet(monkeypatch, capsys) -> None:
    """`partition` convertit le fichier nettoyé vers data/parquet/ et affiche les comptes par rayon."""
    calls = []

    def fake_write_partitioned_parquet(clean_path: Path, output_dir: Path) -> dict[str, int]:
        calls.append((clean_path, output_dir))
        return {"Beverages": 2, "inconnu": 1}

    monkeypatch.setattr(cli, "write_partitioned_parquet", fake_write_partitioned_parquet)

    cli.main(["partition"])

    assert calls == [(config.CLEAN_PARQUET_PATH, config.PARQUET_DIR)]
    assert "Beverages : 2 produits" in capsys.readouterr().out


def test_features_command_uses_today_date(monkeypatch) -> None:
    """`features` écrit dans data/features/ un fichier daté du jour (AAAA-MM-JJ)."""
    calls = []

    def fake_write_features(parquet_dir: Path, output_dir: Path, run_date: str) -> Path:
        calls.append((parquet_dir, output_dir, run_date))
        return output_dir / f"features_{run_date}.parquet"

    monkeypatch.setattr(cli, "write_features", fake_write_features)

    cli.main(["features"])

    assert calls == [(config.PARQUET_DIR, config.FEATURES_DIR, cli.date.today().isoformat())]


def test_connect_postgres_or_none_without_env(monkeypatch) -> None:
    """Sans .env complet, le benchmark continue sans PostgreSQL au lieu de s'arrêter."""

    def fake_get_engine():
        raise ValueError("Variable POSTGRES_USER absente")

    monkeypatch.setattr(cli, "get_engine", fake_get_engine)

    assert cli.connect_postgres_or_none() is None
