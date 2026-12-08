"""Ligne de commande de NutriScope : `python -m nutriscope <commande>`.

Commandes : download, filter, clean, load (TP 1 à 9) ; partition, control, bench,
features (TP 12) ; split et pipeline (TP 13).
"""

import argparse
import time
from datetime import date

from sqlalchemy import Engine
from sqlalchemy.exc import OperationalError

from nutriscope import config
from nutriscope.analysis.benchmark import (
    benchmark_to_markdown,
    folder_size_mb,
    pick_barcode,
    run_benchmark,
)
from nutriscope.analysis.control import run_control_queries
from nutriscope.data.clean_file import clean_file
from nutriscope.data.database import get_engine
from nutriscope.data.download import download_file
from nutriscope.data.filtering import extract_country
from nutriscope.data.load import load_database
from nutriscope.data.storage import export_clean_csv, write_partitioned_parquet
from nutriscope.ml.features import write_features
from nutriscope.ml.split import latest_features_file, write_split

BYTES_PER_GB = 1_000_000_000
BYTES_PER_MB = 1_000_000


def build_parser() -> argparse.ArgumentParser:
    """Décrit les commandes acceptées par la ligne de commande.

    Retour : le parser argparse, avec une sous-commande par étape.
    """
    parser = argparse.ArgumentParser(prog="nutriscope")
    # required=True : lancer `python -m nutriscope` sans commande affiche une erreur
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "download",
        help="Télécharge l'export CSV brut d'Open Food Facts dans data/raw/",
    )
    subparsers.add_parser(
        "filter",
        help="Extrait les produits français du CSV brut dans data/interim/",
    )
    subparsers.add_parser(
        "clean",
        help="Nettoie les produits français dans data/processed/ et écrit le rapport",
    )
    subparsers.add_parser(
        "load",
        help="Recrée la base PostgreSQL et la remplit avec les produits nettoyés",
    )
    subparsers.add_parser(
        "partition",
        help="Convertit les produits nettoyés en Parquet partitionné par rayon dans data/parquet/",
    )
    subparsers.add_parser(
        "control",
        help="Rejoue les requêtes de contrôle du TP 4 en DuckDB sur data/parquet/",
    )
    subparsers.add_parser(
        "bench",
        help="Compare CSV, PostgreSQL et Parquet + DuckDB, et écrit docs/data/benchmark.md",
    )
    subparsers.add_parser(
        "features",
        help="Écrit le jeu ML features_<date>.parquet et son schéma dans data/features/",
    )
    subparsers.add_parser(
        "split",
        help="Fige le découpage train / test du dernier export features dans data/exports/",
    )
    subparsers.add_parser(
        "pipeline",
        help="Enchaîne toutes les étapes, du téléchargement au découpage train / test",
    )
    return parser


def run_download(overwrite: bool = False) -> None:
    """Télécharge l'export CSV brut, puis affiche son chemin et sa taille.

    Paramètre : overwrite, True pour remplacer un fichier brut déjà présent.
    Erreurs : celles de download_file (réseau, réponse HTTP, disque) remontent telles quelles.
    """
    path = download_file(config.RAW_CSV_URL, config.RAW_CSV_PATH, overwrite=overwrite)

    size_gb = path.stat().st_size / BYTES_PER_GB
    print(f"Fichier brut : {path} ({size_gb:.2f} Go)")


def run_filter(overwrite: bool = False) -> None:
    """Extrait les produits du pays choisi dans config, puis affiche le chemin et la taille.

    Paramètre : overwrite, True pour remplacer un fichier France déjà présent.
    Erreurs : celles de extract_country (fichier brut absent, aucun produit) remontent telles quelles.
    """
    path = extract_country(
        config.RAW_CSV_PATH, config.FRANCE_CSV_PATH, config.COUNTRY_TAG, overwrite=overwrite
    )

    size_mb = path.stat().st_size / BYTES_PER_MB
    print(f"Fichier France : {path} ({size_mb:.0f} Mo)")


def run_clean() -> None:
    """Nettoie le CSV France, puis affiche les volumes et les chemins écrits.

    Erreurs : celles de clean_file (CSV absent, colonne manquante, disque) remontent telles quelles.
    """
    report = clean_file(
        config.FRANCE_CSV_PATH,
        config.CLEAN_PARQUET_PATH,
        config.CLEANING_REPORT_PATH,
    )

    print(f"Lignes avant nettoyage : {report['Lignes avant nettoyage']}")
    print(f"Lignes après nettoyage : {report['Lignes après nettoyage']}")
    print(f"Fichier propre : {config.CLEAN_PARQUET_PATH}")
    print(f"Rapport : {config.CLEANING_REPORT_PATH}")


def run_load() -> None:
    """Recrée et remplit la base, puis affiche le nombre de lignes par table.

    Erreurs : celles de load_database (fichier nettoyé absent, .env incomplet,
    base injoignable) remontent telles quelles.
    """
    counts = load_database(config.CLEAN_PARQUET_PATH, config.SCHEMA_SQL_PATH)

    print("Base chargée :")
    for table_name, row_count in counts.items():
        print(f"  {table_name} : {row_count} lignes")


def run_partition() -> None:
    """Écrit le Parquet partitionné, puis affiche le nombre de produits par rayon.

    Erreurs : celles de write_partitioned_parquet (fichier nettoyé absent, DuckDB).
    """
    counts = write_partitioned_parquet(config.CLEAN_PARQUET_PATH, config.PARQUET_DIR)

    print(f"Parquet partitionné : {config.PARQUET_DIR}")
    for rayon, row_count in counts.items():
        print(f"  {rayon} : {row_count} produits")


def run_control() -> None:
    """Rejoue les requêtes de contrôle en DuckDB et affiche chaque résultat.

    Erreurs : celles de run_control_queries (Parquet absent, requête fausse).
    """
    results = run_control_queries(config.PARQUET_DIR, config.CONTROL_DUCKDB_SQL_PATH)

    for number, result in enumerate(results, start=1):
        print(f"--- Résultat {number} ---")
        # max_colwidth : la liste des codes en double peut faire des milliers de caractères
        print(result.to_string(index=False, max_colwidth=60))
        print()


def connect_postgres_or_none() -> Engine | None:
    """Ouvre la connexion PostgreSQL si la base est joignable, sinon renvoie None.

    Le benchmark continue sans PostgreSQL (par exemple si Docker est arrêté),
    et le dit à l'écran au lieu de s'arrêter.

    Retour : un Engine qui fonctionne, ou None.
    """
    try:
        engine = get_engine()
        with engine.connect():
            pass
    except (ValueError, OperationalError) as error:
        print(f"PostgreSQL ne sera pas mesuré : {error}")
        return None
    return engine


def run_bench() -> None:
    """Lance le benchmark, puis écrit le rapport Markdown.

    Le CSV de comparaison est créé s'il n'existe pas encore.
    Erreurs : celles de export_clean_csv et run_benchmark (fichiers absents, DuckDB, SQL).
    """
    if not config.PARQUET_DIR.exists():
        raise FileNotFoundError(
            f"Dossier introuvable : {config.PARQUET_DIR}. Lance d'abord `python -m nutriscope partition`."
        )
    if not config.CLEAN_CSV_PATH.exists():
        export_clean_csv(config.CLEAN_PARQUET_PATH, config.CLEAN_CSV_PATH)

    engine = connect_postgres_or_none()
    code = pick_barcode(config.PARQUET_DIR)
    results = run_benchmark(config.CLEAN_CSV_PATH, config.PARQUET_DIR, engine, code)

    sizes_mb = {
        "CSV": folder_size_mb(config.CLEAN_CSV_PATH),
        "Parquet partitionné (ZSTD)": folder_size_mb(config.PARQUET_DIR),
    }
    report = benchmark_to_markdown(results, sizes_mb)
    config.BENCHMARK_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.BENCHMARK_REPORT_PATH.write_text(report, encoding="utf-8")
    print(f"Rapport : {config.BENCHMARK_REPORT_PATH}")


def run_features() -> None:
    """Écrit le jeu ML daté du jour et son schéma, puis affiche le chemin.

    Erreurs : celles de write_features (Parquet absent, DuckDB).
    """
    path = write_features(config.PARQUET_DIR, config.FEATURES_DIR, date.today().isoformat())

    print(f"Jeu ML : {path}")


def run_split() -> None:
    """Fige le découpage train / test du dernier export features, puis affiche le chemin.

    Erreurs : celles de latest_features_file et write_split (export absent, note trop rare).
    """
    features_path = latest_features_file(config.FEATURES_DIR)
    path = write_split(features_path, config.EXPORTS_DIR, date.today().isoformat())

    print(f"Jeu ML figé : {path}")


def check_postgres() -> None:
    """Vérifie que PostgreSQL répond, avant de lancer le pipeline.

    Le contrôle se fait au début : sinon l'erreur n'arriverait qu'à l'étape load,
    après le téléchargement et le nettoyage, qui sont longs.
    Erreurs : ValueError si le .env est incomplet ; RuntimeError si la base est injoignable.
    """
    engine = get_engine()
    try:
        with engine.connect():
            pass
    except OperationalError as error:
        raise RuntimeError(
            "PostgreSQL injoignable : lance `docker compose up -d db`, puis relance le pipeline."
        ) from error


def run_download_again() -> None:
    """Retélécharge le brut même s'il existe : le pipeline repart toujours de données fraîches."""
    run_download(overwrite=True)


def run_filter_again() -> None:
    """Réextrait les produits français même si le fichier existe, pour suivre le nouveau brut."""
    run_filter(overwrite=True)


def run_pipeline() -> None:
    """Enchaîne toutes les étapes dans l'ordre, et affiche la durée de chacune.

    Le benchmark n'en fait pas partie : c'est une mesure ponctuelle, pas une donnée.
    Erreurs : celles de check_postgres ; la première étape qui échoue arrête le pipeline.
    """
    check_postgres()

    # Chaque élément : (nom affiché, fonction de l'étape). La liste est construite ici,
    # et non en haut du fichier, pour que les tests puissent remplacer les fonctions.
    steps = [
        ("download", run_download_again),
        ("filter", run_filter_again),
        ("clean", run_clean),
        ("load", run_load),
        ("partition", run_partition),
        ("control", run_control),
        ("features", run_features),
        ("split", run_split),
    ]

    durations = []
    for name, step in steps:
        print(f"=== Étape {name} ===")
        start = time.perf_counter()
        step()
        seconds = time.perf_counter() - start
        durations.append((name, seconds))
        print(f"=== {name} terminée en {seconds:.1f} s ===")

    print("Récapitulatif des durées :")
    total = 0.0
    for name, seconds in durations:
        print(f"  {name} : {seconds:.1f} s")
        total = total + seconds
    print(f"  total : {total:.1f} s")


def main(argv: list[str] | None = None) -> None:
    """Lit la commande tapée et lance l'action correspondante.

    Paramètre : argv, la liste des arguments. Avec None, argparse lit ceux
    du terminal ; les tests passent une liste comme ["download"].
    Erreurs : SystemExit si la commande est absente ou inconnue (géré par argparse).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "download":
        run_download()
    elif args.command == "filter":
        run_filter()
    elif args.command == "clean":
        run_clean()
    elif args.command == "load":
        run_load()
    elif args.command == "partition":
        run_partition()
    elif args.command == "control":
        run_control()
    elif args.command == "bench":
        run_bench()
    elif args.command == "features":
        run_features()
    elif args.command == "split":
        run_split()
    elif args.command == "pipeline":
        run_pipeline()
