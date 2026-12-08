"""Requêtes de contrôle du TP 4 rejouées en DuckDB sur le Parquet partitionné (TP 12).

Le SQL est dans sql/requetes_controle_duckdb.sql ; ce module le découpe en requêtes,
crée la vue produits sur les fichiers Parquet, puis exécute les requêtes une par une.

Données : © Open Food Facts contributors, licence ODbL.
"""

from pathlib import Path

import duckdb
import pandas as pd

from nutriscope.data.storage import products_source


def split_sql_statements(sql_text: str) -> list[str]:
    """Découpe un fichier SQL en requêtes séparées, sans les lignes de commentaire.

    Limite assumée : un « ; » dans un texte entre apostrophes couperait la requête en deux.
    Nos requêtes n'en contiennent pas.

    Paramètre : sql_text, le contenu du fichier SQL.
    Retour : la liste des requêtes, sans le « ; » final ni les requêtes vides.
    """
    kept_lines = []
    for line in sql_text.splitlines():
        if not line.strip().startswith("--"):
            kept_lines.append(line)
    text_without_comments = "\n".join(kept_lines)

    statements = []
    for part in text_without_comments.split(";"):
        statement = part.strip()
        if statement != "":
            statements.append(statement)
    return statements


def run_control_queries(parquet_dir: Path, sql_path: Path) -> list[pd.DataFrame]:
    """Exécute les requêtes de contrôle sur le Parquet partitionné.

    Les requêtes qui commencent par SELECT renvoient un tableau ; les autres
    (CREATE VIEW) préparent seulement les vues et ne renvoient rien.

    Paramètres : parquet_dir, le dossier des partitions (data/parquet) ;
    sql_path, le fichier requetes_controle_duckdb.sql.
    Retour : un DataFrame par requête SELECT, dans l'ordre du fichier.
    Erreurs : FileNotFoundError si le dossier Parquet ou le fichier SQL n'existe pas ;
    erreurs DuckDB si une requête est fausse.
    """
    if not parquet_dir.exists():
        raise FileNotFoundError(
            f"Dossier introuvable : {parquet_dir}. Lance d'abord `python -m nutriscope partition`."
        )
    statements = split_sql_statements(sql_path.read_text(encoding="utf-8"))

    results = []
    # Base en mémoire : les vues disparaissent à la fermeture, les fichiers ne sont pas touchés
    connection = duckdb.connect()
    try:
        connection.execute(f"CREATE VIEW produits AS SELECT * FROM {products_source(parquet_dir)}")
        for statement in statements:
            if statement.upper().startswith("SELECT"):
                result = connection.execute(statement).df()
                results.append(result)
            else:
                connection.execute(statement)
    finally:
        connection.close()

    return results
