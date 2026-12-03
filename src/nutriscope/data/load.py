"""Chargement de la base PostgreSQL NutriScope (TP 4) : enchaîne préparation et insertion.

Le chargement est rejouable : il recrée toutes les tables avec sql/schema_nutriscope.sql,
puis les remplit. La préparation est dans tables.py, l'accès à la base dans database.py.
"""

from pathlib import Path

from nutriscope.data.database import get_engine, insert_tables, reset_schema
from nutriscope.data.tables import prepare_tables, read_source


def load_database(csv_path: Path, sql_path: Path) -> dict[str, int]:
    """Détruit, recrée et remplit la base NutriScope à partir du CSV.

    Paramètres : csv_path, le CSV des produits français ; sql_path, le schéma SQL.
    Retour : le nombre de lignes insérées, par table.
    Erreurs : celles de read_source, get_engine, reset_schema et insert_tables.
    """
    products = read_source(csv_path)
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
