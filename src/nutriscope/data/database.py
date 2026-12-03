"""Accès à la base PostgreSQL NutriScope : connexion, remise à zéro du schéma, insertion.

Ce module ne sait rien d'Open Food Facts : il reçoit des DataFrames déjà prêts
(voir tables.py) et les envoie dans la base.
"""

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import Connection, Engine, create_engine
from sqlalchemy.engine import URL

INSERT_CHUNK_ROWS = 10_000


def get_engine() -> Engine:
    """Crée la connexion SQLAlchemy à PostgreSQL à partir des variables du fichier .env.

    Retour : un Engine SQLAlchemy (la connexion réelle s'ouvre au premier usage).
    Erreurs : ValueError si une variable POSTGRES_* obligatoire est absente.
    """
    load_dotenv()

    settings = {}
    for name in ["POSTGRES_USER", "POSTGRES_PASSWORD", "POSTGRES_DB"]:
        value = os.getenv(name)
        if not value:
            raise ValueError(f"Variable {name} absente : copie .env.example en .env.")
        settings[name] = value

    url = URL.create(
        "postgresql+psycopg2",
        username=settings["POSTGRES_USER"],
        password=settings["POSTGRES_PASSWORD"],
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=settings["POSTGRES_DB"],
    )
    return create_engine(url)


def reset_schema(connection: Connection, sql_path: Path) -> None:
    """Exécute le fichier SQL du schéma : supprime puis recrée toutes les tables.

    Paramètres : connection, une connexion ouverte ; sql_path, le fichier schema_nutriscope.sql.
    Erreurs : FileNotFoundError si le fichier SQL n'existe pas ; erreurs SQL de PostgreSQL.
    """
    sql = sql_path.read_text(encoding="utf-8")

    connection.exec_driver_sql(sql)


def insert_tables(connection: Connection, tables: dict[str, pd.DataFrame]) -> None:
    """Insère chaque DataFrame dans la table du même nom, dans l'ordre du dictionnaire.

    Paramètres : connection, une connexion ouverte ; tables, {nom de table: DataFrame}.
    Erreurs : erreurs SQL de PostgreSQL (clé en double, clé étrangère inconnue…).
    """
    for table_name, table in tables.items():
        print(f"Insertion de {table_name} ({len(table)} lignes)…")
        
        table.to_sql(
            table_name,
            connection,
            if_exists="append",
            index=False,
            chunksize=INSERT_CHUNK_ROWS,
            method="multi",
        )
