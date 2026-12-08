"""Ligne de commande de NutriScope : `python -m nutriscope <download|filter|clean|load>`."""

import argparse

from nutriscope import config
from nutriscope.data.clean_file import clean_file
from nutriscope.data.download import download_file
from nutriscope.data.filtering import extract_country
from nutriscope.data.load import load_database

BYTES_PER_GB = 1_000_000_000
BYTES_PER_MB = 1_000_000


def build_parser() -> argparse.ArgumentParser:
    """Décrit les commandes acceptées par la ligne de commande.

    Retour : le parser argparse, avec les commandes `download`, `filter`, `clean` et `load`.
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
    return parser


def run_download() -> None:
    """Télécharge l'export CSV brut, puis affiche son chemin et sa taille.

    Erreurs : celles de download_file (réseau, réponse HTTP, disque) remontent telles quelles.
    """
    path = download_file(config.RAW_CSV_URL, config.RAW_CSV_PATH)

    size_gb = path.stat().st_size / BYTES_PER_GB
    print(f"Fichier brut : {path} ({size_gb:.2f} Go)")


def run_filter() -> None:
    """Extrait les produits du pays choisi dans config, puis affiche le chemin et la taille.

    Erreurs : celles de extract_country (fichier brut absent, aucun produit) remontent telles quelles.
    """
    path = extract_country(config.RAW_CSV_PATH, config.FRANCE_CSV_PATH, config.COUNTRY_TAG)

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
