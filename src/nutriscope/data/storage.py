"""Stockage analytique (TP 12) : du Parquet nettoyé au Parquet partitionné par rayon.

La conversion est faite par DuckDB, en une requête SQL `COPY ... TO`.
Le résultat (data/parquet/rayon=.../*.parquet) sert l'analyse et le ML ;
la base PostgreSQL, elle, continue de servir l'application (voir docs/architecture.md).

Données : © Open Food Facts contributors, licence ODbL.
"""

import shutil
from pathlib import Path

import duckdb

# Rayon donné aux produits sans groupe PNNS 1 : ils gardent ainsi leur propre dossier
UNKNOWN_RAYON = "inconnu"


def check_file_exists(path: Path) -> None:
    """Vérifie que le fichier nettoyé existe avant de lancer DuckDB.

    Paramètre : path, le Parquet nettoyé (data/processed/food_france_clean.parquet).
    Erreurs : FileNotFoundError, avec la commande à lancer d'abord.
    """
    if not path.exists():
        raise FileNotFoundError(
            f"Fichier introuvable : {path}. Lance d'abord `python -m nutriscope clean`."
        )


def products_source(parquet_dir: Path) -> str:
    """Écrit l'expression DuckDB qui lit tous les fichiers du Parquet partitionné.

    hive_partitioning = true : DuckDB lit le nom des dossiers (rayon=Beverages)
    et le remet dans une colonne rayon.
    as_posix() : DuckDB attend des / dans les chemins, même sous Windows.

    Paramètre : parquet_dir, le dossier racine des partitions (data/parquet).
    Retour : un morceau de SQL à placer après FROM.
    """
    pattern = (parquet_dir / "**" / "*.parquet").as_posix()
    return f"read_parquet('{pattern}', hive_partitioning = true)"


def write_partitioned_parquet(clean_path: Path, output_dir: Path) -> dict[str, int]:
    """Convertit le Parquet nettoyé en Parquet partitionné par rayon (PNNS 1), compressé en ZSTD.

    Choix des types (posés par les CAST de la requête) :
    - code, textes et tags restent en VARCHAR : le code-barres garde ses zéros de tête ;
    - nutriscore_score passe de BIGINT à SMALLINT : il va de -15 à 40 ;
    - les nutriments restent en DOUBLE : passer en FLOAT (32 bits) changerait
      l'affichage des valeurs (0.1 devient 0.10000000149) pour un gain faible après ZSTD.
    Les produits sont triés par code : chaque fichier garde le min et le max du code
    par bloc de lignes, et DuckDB saute les blocs inutiles quand on cherche un code-barres.

    Le dossier de sortie est supprimé puis réécrit : relancer la commande donne le même
    résultat, sans fichiers en double (un Parquet ne se modifie pas en place).

    Paramètres : clean_path, le Parquet nettoyé ; output_dir, le dossier des partitions.
    Retour : le nombre de produits par rayon, relu dans les fichiers écrits.
    Erreurs : FileNotFoundError si le fichier nettoyé n'existe pas ; erreurs DuckDB.
    """
    check_file_exists(clean_path)

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.parent.mkdir(parents=True, exist_ok=True)

    # Les chemins viennent de config.py (pas d'une saisie utilisateur) : on peut les
    # écrire dans le SQL. Les guillemets doubles protègent les noms contenant un tiret.
    query = f"""
        COPY (
            SELECT
                code,
                product_name,
                brands,
                categories_tags,
                labels_tags,
                CAST(nutriscore_score AS SMALLINT) AS nutriscore_score,
                nutriscore_grade,
                pnns_groups_2,
                image_url,
                "energy-kj_100g",
                "energy-kcal_100g",
                fat_100g,
                "saturated-fat_100g",
                carbohydrates_100g,
                sugars_100g,
                fiber_100g,
                proteins_100g,
                salt_100g,
                sodium_100g,
                "fruits-vegetables-legumes_100g",
                COALESCE(pnns_groups_1, '{UNKNOWN_RAYON}') AS rayon
            FROM read_parquet('{clean_path.as_posix()}')
            ORDER BY code
        )
        TO '{output_dir.as_posix()}'
        (FORMAT parquet, PARTITION_BY (rayon), COMPRESSION zstd)
    """
    connection = duckdb.connect()
    try:
        connection.execute(query)
        rows = connection.execute(
            f"SELECT rayon, COUNT(*) FROM {products_source(output_dir)} "
            "GROUP BY rayon ORDER BY rayon"
        ).fetchall()
    finally:
        connection.close()

    counts = {}
    for rayon, row_count in rows:
        counts[rayon] = row_count
    return counts


def export_clean_csv(clean_path: Path, csv_path: Path) -> Path:
    """Écrit le Parquet nettoyé en CSV non compressé, pour comparer les formats à contenu égal.

    Paramètres : clean_path, le Parquet nettoyé ; csv_path, le CSV à écrire.
    Retour : le chemin du CSV écrit.
    Erreurs : FileNotFoundError si le fichier nettoyé n'existe pas ; erreurs DuckDB.
    """
    check_file_exists(clean_path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    query = f"""
        COPY (SELECT * FROM read_parquet('{clean_path.as_posix()}'))
        TO '{csv_path.as_posix()}'
        (FORMAT csv, HEADER true)
    """
    connection = duckdb.connect()
    try:
        connection.execute(query)
    finally:
        connection.close()

    return csv_path
