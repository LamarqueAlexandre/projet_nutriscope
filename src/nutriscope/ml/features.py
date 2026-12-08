"""Export « features » pour le ML (TP 12, lu au TP 14) : features_<date>.parquet + schema.json.

Le fichier est construit par DuckDB à partir du Parquet partitionné.
Il ne contient aucun encodage : le one-hot du rayon et l'imputation des nutriments
manquants se feront au TP 14, dans le pipeline scikit-learn, appris sur le seul jeu
d'entraînement (sinon le test influencerait l'apprentissage : fuite de données).
Le découpage entraînement / test est figé au TP 13, dans le pipeline.

Données : © Open Food Facts contributors, licence ODbL.
"""

import json
from pathlib import Path

import duckdb

from nutriscope.data.storage import products_source

IDENTIFIER = "code"
TARGET = "nutriscore_grade"
CATEGORY_FEATURES = ["rayon"]
# Les dix nutriments de la base (tables.NUTRIENT_COLUMNS)
NUMERIC_FEATURES = [
    "energy-kj_100g",
    "energy-kcal_100g",
    "fat_100g",
    "saturated-fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "fiber_100g",
    "proteins_100g",
    "salt_100g",
    "fruits-vegetables-legumes_100g",
]

# Colonnes écartées volontairement, avec la raison : elles sont recopiées dans schema.json
EXCLUDED_COLUMNS = {
    "nutriscore_score": "fuite : la note se déduit directement du score",
    "sodium_100g": "redondant : sel = sodium x 2,5",
    "pnns_groups_2": "trop fin (42 valeurs, certaines presque vides) ; rayon suffit",
    "product_name, brands, categories_tags, labels_tags, image_url": "texte libre, hors du modèle tabulaire",
}

def column_role(column: str) -> str:
    """Donne le rôle d'une colonne dans le jeu ML, pour schema.json.

    Paramètre : column, un nom de colonne du fichier features.
    Retour : "identifiant", "cible", "variable catégorielle" ou "variable numérique".
    Erreurs : ValueError si la colonne ne fait pas partie du jeu ML.
    """
    if column == IDENTIFIER:
        return "identifiant"
    if column == TARGET:
        return "cible"
    if column in CATEGORY_FEATURES:
        return "variable catégorielle"
    if column in NUMERIC_FEATURES:
        return "variable numérique"
    raise ValueError(f"Colonne inattendue dans le jeu ML : {column}")


def quote(column: str) -> str:
    """Entoure un nom de colonne de guillemets doubles, pour les noms qui contiennent un tiret.

    Paramètre : column, par exemple "energy-kj_100g".
    Retour : le nom prêt pour le SQL, par exemple '"energy-kj_100g"'.
    """
    return '"' + column + '"'


def features_query(parquet_dir: Path) -> str:
    """Écrit la requête qui sélectionne les colonnes du jeu ML.

    Seuls les produits notés de a à e sont gardés : sans note, pas de cible à apprendre.
    Le tri par code rend le fichier identique d'une exécution à l'autre.

    Paramètre : parquet_dir, le dossier du Parquet partitionné.
    Retour : la requête SELECT.
    """
    columns = [IDENTIFIER] + NUMERIC_FEATURES + CATEGORY_FEATURES + [TARGET]
    quoted_columns = []
    for column in columns:
        quoted_columns.append(quote(column))

    return (
        f"SELECT {', '.join(quoted_columns)} "
        f"FROM {products_source(parquet_dir)} "
        f"WHERE {TARGET} IN ('a', 'b', 'c', 'd', 'e') "
        f"ORDER BY {IDENTIFIER}"
    )


def write_features(parquet_dir: Path, output_dir: Path, run_date: str) -> Path:
    """Écrit features_<date>.parquet et son schema.json dans output_dir.

    La date dans le nom rend chaque export identifiable : un modèle entraîné au TP 14
    peut dire sur quel fichier il a appris.

    Paramètres : parquet_dir, le Parquet partitionné ; output_dir, le dossier de sortie
    (data/features) ; run_date, la date au format AAAA-MM-JJ.
    Retour : le chemin du fichier Parquet écrit.
    Erreurs : FileNotFoundError si le dossier Parquet n'existe pas ; erreurs DuckDB.
    """
    if not parquet_dir.exists():
        raise FileNotFoundError(
            f"Dossier introuvable : {parquet_dir}. Lance d'abord `python -m nutriscope partition`."
        )
    output_dir.mkdir(parents=True, exist_ok=True)
    features_path = output_dir / f"features_{run_date}.parquet"
    schema_path = output_dir / f"features_{run_date}.schema.json"

    query = features_query(parquet_dir)
    connection = duckdb.connect()
    try:
        connection.execute(
            f"COPY ({query}) TO '{features_path.as_posix()}' (FORMAT parquet, COMPRESSION zstd)"
        )
        # DESCRIBE renvoie une ligne par colonne : (nom, type, ...)
        described = connection.execute(
            f"DESCRIBE SELECT * FROM read_parquet('{features_path.as_posix()}')"
        ).fetchall()
        row_count = connection.execute(
            f"SELECT COUNT(*) FROM read_parquet('{features_path.as_posix()}')"
        ).fetchone()[0]
    finally:
        connection.close()

    columns = []
    for description in described:
        name = description[0]
        columns.append({"nom": name, "type": description[1], "role": column_role(name)})

    schema = {
        "fichier": features_path.name,
        "date": run_date,
        "source": "data/parquet (produits nettoyés du TP 9, partitionnés au TP 12)",
        "filtre": f"{TARGET} parmi a, b, c, d, e",
        "nb_lignes": row_count,
        "colonnes": columns,
        "colonnes_exclues": EXCLUDED_COLUMNS,
        "encodage": "aucun dans le fichier : one-hot de rayon et imputation au TP 14, "
        "dans le pipeline scikit-learn, appris sur l'entraînement seulement",
        "valeurs_manquantes": "gardées (NULL) : un nutriment absent n'est pas un zéro",
        "licence": "© Open Food Facts contributors, ODbL",
    }
    schema_path.write_text(json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8")

    return features_path
