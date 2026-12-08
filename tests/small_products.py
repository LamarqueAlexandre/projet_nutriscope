"""Petit jeu de produits nettoyés, au format de data/processed/food_france_clean.parquet.

Partagé par les tests du TP 12 (stockage, contrôle, benchmark, features).
Quatre produits, choisis pour que chaque résultat se calcule à la main :
- 0012 : Beverages, note a, 1 g de sucres, marques "Marque A, Marque B" ;
- 0034 : Beverages, note e, 30 g de sucres, marque "Marque A", même nom que 0012 ;
- 0056 : sans rayon, sans note, 5 g de sucres, sans catégorie ;
- 0078 : Sugary snacks, note d, 40 g de sucres, catégories ",  " (vides une fois découpées).
"""

from pathlib import Path

import pandas as pd

NUTRIENTS = [
    "energy-kj_100g",
    "energy-kcal_100g",
    "fat_100g",
    "saturated-fat_100g",
    "carbohydrates_100g",
    "sugars_100g",
    "fiber_100g",
    "proteins_100g",
    "salt_100g",
    "sodium_100g",
    "fruits-vegetables-legumes_100g",
]


def small_products() -> pd.DataFrame:
    """Construit les quatre produits décrits en tête du module.

    dtype="string" sur les colonnes vides : sans lui, une colonne de None serait
    écrite dans le Parquet avec le type « null » au lieu de texte.
    """
    products = pd.DataFrame({
        "code": ["0012", "0034", "0056", "0078"],
        "product_name": ["Jus d'orange", "jus d'orange ", "Yaourt", "Biscuit"],
        "brands": ["Marque A, Marque B", "Marque A", None, "Marque C"],
        "categories_tags": ["en:juices", "en:juices,en:drinks", None, ",  "],
        "labels_tags": pd.array([None, None, None, None], dtype="string"),
        "nutriscore_score": pd.array([-2, 25, None, 18], dtype="Int64"),
        "nutriscore_grade": ["a", "e", None, "d"],
        "pnns_groups_1": ["Beverages", "Beverages", None, "Sugary snacks"],
        "pnns_groups_2": ["Fruit juices", "Fruit juices", None, "Biscuits and cakes"],
        "image_url": pd.array([None, None, None, None], dtype="string"),
    })
    for nutrient in NUTRIENTS:
        products[nutrient] = [1.0, 2.0, 3.0, 4.0]
    products["sugars_100g"] = [1.0, 30.0, 5.0, 40.0]
    return products


def write_small_clean_parquet(path: Path) -> Path:
    """Écrit les quatre produits dans un Parquet et renvoie son chemin."""
    path.parent.mkdir(parents=True, exist_ok=True)
    small_products().to_parquet(path, index=False)
    return path
