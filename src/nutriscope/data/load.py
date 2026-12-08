"""Chargement de la base PostgreSQL NutriScope (TP 4) : enchaîne préparation et insertion.

Le chargement est rejouable : il recrée toutes les tables avec sql/schema_nutriscope.sql,
puis les remplit. La préparation est dans tables.py, l'accès à la base dans database.py.
"""

from pathlib import Path

import pandas as pd

from nutriscope.data.database import get_engine, insert_tables, reset_schema
from nutriscope.data.tables import prepare_tables


def load_database(parquet_path: Path, sql_path: Path) -> dict[str, int]:
    """Détruit, recrée et remplit la base NutriScope à partir du fichier nettoyé.

    La base ne reçoit que la sortie du nettoyage (TP 9), jamais le CSV brut.

    Paramètres : parquet_path, le fichier produit par `python -m nutriscope clean` ;
    sql_path, le schéma SQL.
    Retour : le nombre de lignes insérées, par table.
    Erreurs : FileNotFoundError si le fichier nettoyé n'existe pas ;
    celles de get_engine, reset_schema et insert_tables.
    """
    if not parquet_path.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {parquet_path}. Lance d'abord `python -m nutriscope clean`."
        )

    products = pd.read_parquet(parquet_path)
    tables = prepare_tables(products)

    engine = get_engine()

    with engine.begin() as connection:
        reset_schema(connection, sql_path)
        insert_tables(connection, tables)
    engine.dispose()

    counts = {}
    for table_name, table in tables.items():
        counts[table_name] = len(table)
    return counts
