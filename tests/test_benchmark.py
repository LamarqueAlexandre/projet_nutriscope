"""Tests du benchmark (``nutriscope.analysis.benchmark``, TP 12), sans PostgreSQL.

Les requêtes CSV et DuckDB tournent sur les quatre produits de tests/small_products.py :
on vérifie surtout qu'elles donnent la même réponse, sinon comparer leurs temps n'a pas de sens.
La partie PostgreSQL se vérifie en lançant `python -m nutriscope bench`, base démarrée.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_benchmark.py -v
"""

import threading
import time
from pathlib import Path

import pytest

from nutriscope.analysis import benchmark
from nutriscope.data.storage import export_clean_csv, write_partitioned_parquet
from tests.small_products import write_small_clean_parquet


@pytest.fixture
def storages(tmp_path: Path) -> tuple[Path, Path]:
    """Les mêmes quatre produits, en CSV et en Parquet partitionné."""
    clean_path = write_small_clean_parquet(tmp_path / "clean.parquet")
    csv_path = export_clean_csv(clean_path, tmp_path / "clean.csv")
    parquet_dir = tmp_path / "parquet"
    write_partitioned_parquet(clean_path, parquet_dir)
    return csv_path, parquet_dir


def test_count_by_rayon_same_answer(storages: tuple[Path, Path]) -> None:
    """CSV et DuckDB comptent 2 Beverages, 1 Sugary snacks et 1 inconnu."""
    csv_path, parquet_dir = storages

    csv_result = benchmark.run_csv_query(csv_path, "Comptage par rayon", "")
    duckdb_result = benchmark.run_duckdb_query(parquet_dir, "Comptage par rayon", "")

    csv_counts = dict(zip(csv_result["pnns_groups_1"], csv_result["count"]))
    duckdb_counts = dict(zip(duckdb_result["rayon"], duckdb_result["nb_produits"]))
    assert csv_counts == {"Beverages": 2, "Sugary snacks": 1, "inconnu": 1}
    assert duckdb_counts == csv_counts


def test_mean_sugars_by_grade_same_answer(storages: tuple[Path, Path]) -> None:
    """Note e : 30 g de sucres dans les deux stockages ; la ligne « sans note » est gardée."""
    csv_path, parquet_dir = storages

    csv_result = benchmark.run_csv_query(csv_path, "Sucres moyens par note", "")
    duckdb_result = benchmark.run_duckdb_query(parquet_dir, "Sucres moyens par note", "")

    csv_e = csv_result[csv_result["nutriscore_grade"] == "e"]["sugars_100g"].iloc[0]
    duckdb_e = duckdb_result[duckdb_result["nutriscore_grade"] == "e"]["sucres_moyens"].iloc[0]
    assert csv_e == 30.0
    assert duckdb_e == 30.0
    assert len(csv_result) == 4
    assert len(duckdb_result) == 4


def test_find_barcode_same_answer(storages: tuple[Path, Path]) -> None:
    """Le code 0034 est trouvé, zéro de tête compris, une seule fois."""
    csv_path, parquet_dir = storages

    csv_result = benchmark.run_csv_query(csv_path, "Recherche d'un code-barres", "0034")
    duckdb_result = benchmark.run_duckdb_query(parquet_dir, "Recherche d'un code-barres", "0034")

    assert list(csv_result["code"]) == ["0034"]
    assert list(duckdb_result["code"]) == ["0034"]


def test_csv_query_refuses_unknown_name(storages: tuple[Path, Path]) -> None:
    """Un nom de requête inconnu lève ValueError."""
    csv_path, _ = storages

    with pytest.raises(ValueError):
        benchmark.run_csv_query(csv_path, "Requête inventée", "")


def test_measure_calls_function_runs_plus_one_times(monkeypatch) -> None:
    """N_RUNS appels pour le temps, un de plus pour la mémoire ; les deux mesures sont positives."""
    monkeypatch.setattr(benchmark, "N_RUNS", 3)
    calls = []

    def fake_query(value: int) -> None:
        calls.append(value)

    result = benchmark.measure(fake_query, 7)

    assert calls == [7, 7, 7, 7]
    assert result["secondes"] >= 0
    assert result["memoire_mo"] >= 0


def test_measure_peak_memory_sees_a_large_allocation() -> None:
    """Une fonction qui garde 200 Mo en mémoire pendant 0,2 s fait monter la RSS d'au moins 100 Mo."""

    def allocate_200_mb() -> None:
        # bytearray remplit vraiment la mémoire (des zéros écrits), contrairement à une réservation
        block = bytearray(200_000_000)
        time.sleep(0.2)
        del block

    peak_mb = benchmark.measure_peak_memory_mb(allocate_200_mb)

    assert peak_mb >= 100


def test_measure_peak_memory_stops_watcher_on_error() -> None:
    """Si la fonction plante, l'erreur remonte et le thread de surveillance est bien arrêté."""
    threads_before = threading.active_count()

    def failing_query() -> None:
        raise RuntimeError("requête en échec")

    with pytest.raises(RuntimeError):
        benchmark.measure_peak_memory_mb(failing_query)
    assert threading.active_count() == threads_before


def test_pick_barcode_takes_the_middle_code(storages: tuple[Path, Path]) -> None:
    """Codes triés 0012, 0034, 0056, 0078 : le code du milieu (position 2) est 0056."""
    _, parquet_dir = storages

    assert benchmark.pick_barcode(parquet_dir) == "0056"


def test_run_benchmark_without_postgres(monkeypatch, storages: tuple[Path, Path]) -> None:
    """Sans base, deux stockages par requête : 3 requêtes x 2 = 6 lignes, aucune PostgreSQL."""
    monkeypatch.setattr(benchmark, "N_RUNS", 1)
    csv_path, parquet_dir = storages

    results = benchmark.run_benchmark(csv_path, parquet_dir, None, "0034")

    storages_used = []
    for row in results:
        storages_used.append(row["stockage"])
    assert len(results) == 6
    assert "PostgreSQL" not in storages_used


def test_folder_size_mb_adds_all_files(tmp_path: Path) -> None:
    """Deux fichiers de 500 000 octets dans des sous-dossiers font 1 Mo."""
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "a" / "x.parquet").write_bytes(b"0" * 500_000)
    (tmp_path / "b" / "y.parquet").write_bytes(b"0" * 500_000)

    assert benchmark.folder_size_mb(tmp_path) == 1.0


def test_benchmark_to_markdown_has_tables_and_limits() -> None:
    """Le rapport contient la taille, une ligne par mesure et la section des limites."""
    results = [
        {"requete": "Comptage par rayon", "stockage": "CSV + pandas", "secondes": 0.5, "memoire_mo": 20.0},
    ]

    report = benchmark.benchmark_to_markdown(results, {"CSV": 282.4})

    assert "| CSV | 282 |" in report
    assert "| Comptage par rayon | CSV + pandas | 0.500 | 20.0 |" in report
    assert "## Limites de la mesure" in report
