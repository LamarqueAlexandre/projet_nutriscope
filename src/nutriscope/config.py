"""Chemins et constantes partagés par tout le projet."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / 'data'
RAW_DIR = DATA_DIR / "raw"

RAW_CSV_URL = "https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz"
RAW_CSV_PATH = RAW_DIR / "food.csv.gz"

# Données calculées à partir du brut (régénérables par le pipeline)
INTERIM_DIR = DATA_DIR / "interim"
COUNTRY_TAG = "en:france"  # format des tags Open Food Facts : "en:<pays>"
FRANCE_CSV_PATH = INTERIM_DIR / "food_france.csv.gz"

# Sortie du nettoyage (TP 9) : c'est elle, et elle seule, que reçoit la base
PROCESSED_DIR = DATA_DIR / "processed"
CLEAN_PARQUET_PATH = PROCESSED_DIR / "food_france_clean.parquet"
CLEANING_REPORT_PATH = PROJECT_ROOT / "docs" / "data" / "rapport_nettoyage.md"

# Stockage analytique (TP 12) : Parquet partitionné par rayon, lu par DuckDB
PARQUET_DIR = DATA_DIR / "parquet"
# Même contenu que le Parquet nettoyé, en CSV : sert seulement au benchmark
CLEAN_CSV_PATH = PROCESSED_DIR / "food_france_clean.csv"
CONTROL_DUCKDB_SQL_PATH = PROJECT_ROOT / "sql" / "requetes_controle_duckdb.sql"
BENCHMARK_REPORT_PATH = PROJECT_ROOT / "docs" / "data" / "benchmark.md"
# Exports figés pour le ML (TP 12, lus au TP 14) : features_<date>.parquet + schema.json
FEATURES_DIR = DATA_DIR / "features"
# Jeu ML figé avec son découpage train / test (TP 13), lu par les TP 14 et 15
EXPORTS_DIR = DATA_DIR / "exports"

# Schéma de la base PostgreSQL (TP 4), rejoué à chaque chargement
SCHEMA_SQL_PATH = PROJECT_ROOT / "sql" / "schema_nutriscope.sql"
CLEAN_DIR = DATA_DIR / 'clean'
ML_SAMPLE = CLEAN_DIR / "nutriscope_ml_sample.parquet"

COMPLETENESS_NUTRIENTS: list[str] = [
    "energy-kcal_100g", "fat_100g", "saturated-fat_100g", "sugars_100g",
    "fiber_100g", "proteins_100g", "salt_100g",
]
CONTROL_NUTRIENTS: list[str] = [
    "energy-kj_100g", "energy_100g", "carbohydrates_100g",
    "sodium_100g", "fruits-vegetables-legumes_100g",
]
NUTRIENTS: list[str] = COMPLETENESS_NUTRIENTS + CONTROL_NUTRIENTS

INFORMATIONS: list[str] = [
    'code',
    'product_name',
    'brands',
    'categories',
    'categories_tags',
    'labels',
    'countries',
    'countries_tags',
    'allergens',
    'nutriscore_score',
    'nutriscore_grade',
    'pnns_groups_1',
    'pnns_groups_2',
    'food_groups',
    'food_groups_tags',
    'completeness',
]

COLUMNS = NUTRIENTS + INFORMATIONS

MAX_PER_100G = 100  # un nutriment ne peut pas dépasser 100 g pour 100 g de produit
KJ_KCAL_RATIO_RANGE = (3.8, 4.6)  # ratio théorique 4,184, élargi pour les arrondis
KJ_MAX = 3700
KCAL_MAX = 900  # ≈ graisse pure
MACRO_SUM_MAX = 105  # graisses + glucides + protéines + sel, marge d'arrondi
LABEL_ROUNDING_TOL = 0.5  # g/100g, arrondis d'étiquette
SALT_PER_SODIUM = 2.5
SALT_SODIUM_ABS_TOL = 0.05  # g/100g
SALT_SODIUM_REL_TOL = 0.10

NUTRISCORE_GRADES = "abcde"  # les notes valides, hors "unknown" et "not-applicable"
MIN_NUTRIENTS = 6
