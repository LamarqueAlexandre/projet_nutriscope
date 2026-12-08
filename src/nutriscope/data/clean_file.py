"""Étape de nettoyage (TP 9) : du CSV France au fichier propre, avec son rapport.

Enchaîne la lecture (tables.read_source), les règles (cleaning.clean) et l'écriture.
Le fichier propre est la seule entrée du chargement de la base (load.py).

Données : © Open Food Facts contributors, licence ODbL.
"""

from pathlib import Path

from nutriscope.data.cleaning import clean, report_to_markdown
from nutriscope.data.tables import read_source


def clean_file(csv_path: Path, parquet_path: Path, report_path: Path) -> dict[str, int]:
    """Nettoie le CSV France, écrit le fichier propre en Parquet et le rapport en Markdown.

    Le Parquet garde les types : les codes-barres restent du texte (zéros de tête),
    les nutriments restent des nombres.

    Paramètres : csv_path, le CSV des produits français ; parquet_path, le fichier
    propre à écrire ; report_path, le rapport de nettoyage à écrire.
    Retour : le rapport de clean (étape -> nombre de lignes).
    Erreurs : celles de read_source (fichier absent, colonne manquante) et du disque.
    """
    products = read_source(csv_path)
    cleaned, report = clean(products)

    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    # index=False : l'index pandas n'est pas une donnée, on ne l'écrit pas
    cleaned.to_parquet(parquet_path, index=False)

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_to_markdown(report), encoding="utf-8")

    return report
