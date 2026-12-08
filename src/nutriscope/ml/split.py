"""Jeu ML figé (TP 13) : découpage entraînement / test du dernier export features.

Le fichier écrit dans data/exports/ contient toutes les lignes de l'export features,
plus une colonne `split` ("train" ou "test"). Les TP 14 et 15 lisent ce fichier et
ne recalculent jamais le découpage : les modèles sont comparés sur les mêmes lignes.

Données : © Open Food Facts contributors, licence ODbL.
"""

import hashlib
import json
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from nutriscope.ml.features import TARGET

TEST_SIZE = 0.2  # 20 % des produits en test, 80 % en entraînement
RANDOM_SEED = 42  # graine fixée : mêmes données en entrée, même découpage


def latest_features_file(features_dir: Path) -> Path:
    """Trouve l'export features le plus récent dans features_dir.

    Paramètre : features_dir, le dossier data/features.
    Retour : le chemin du fichier features_<date>.parquet le plus récent.
    Erreurs : FileNotFoundError si le dossier ou tout export features est absent.
    """
    if not features_dir.exists():
        raise FileNotFoundError(
            f"Dossier introuvable : {features_dir}. Lance d'abord `python -m nutriscope features`."
        )
    files = sorted(features_dir.glob("features_*.parquet"))
    if len(files) == 0:
        raise FileNotFoundError(
            f"Aucun export features dans {features_dir}. Lance d'abord `python -m nutriscope features`."
        )
    # La date est au format AAAA-MM-JJ : l'ordre alphabétique est l'ordre chronologique
    return files[-1]


def add_split_column(features: pd.DataFrame) -> pd.DataFrame:
    """Ajoute la colonne `split` ("train" ou "test"), stratifiée sur la note A à E.

    Stratifier garde dans le test la même proportion de chaque note que dans le
    jeu complet : une note rare ne peut pas disparaître du test par hasard.

    Paramètre : features, l'export features (une ligne par produit, colonne cible incluse).
    Retour : une copie de features avec la colonne `split`.
    Erreurs : ValueError (scikit-learn) si une note a moins de 2 produits.
    """
    # Seuls les index de test servent : toutes les autres lignes restent "train"
    _train_index, test_index = train_test_split(
        features.index,
        test_size=TEST_SIZE,
        stratify=features[TARGET],
        random_state=RANDOM_SEED,
    )
    result = features.copy()
    result["split"] = "train"
    result.loc[test_index, "split"] = "test"
    return result


def count_by_split(dataset: pd.DataFrame) -> dict[str, dict[str, int]]:
    """Compte les produits de chaque note, séparément pour train et test.

    Paramètre : dataset, le jeu avec la colonne `split`.
    Retour : par exemple {"train": {"a": 80, ...}, "test": {"a": 20, ...}}.
    """
    counts = {}
    for split_name in ["train", "test"]:
        rows = dataset[dataset["split"] == split_name]
        grade_counts = rows[TARGET].value_counts().sort_index()
        counts[split_name] = {}
        for grade, number in grade_counts.items():
            # int() : json ne sait pas écrire les entiers numpy
            counts[split_name][grade] = int(number)
    return counts


def file_sha256(path: Path) -> str:
    """Calcule l'empreinte SHA-256 d'un fichier.

    Paramètre : path, le fichier à empreinter.
    Retour : l'empreinte en hexadécimal (64 caractères).
    """
    content = path.read_bytes()
    return hashlib.sha256(content).hexdigest()


def write_split(features_path: Path, output_dir: Path, run_date: str) -> Path:
    """Écrit nutriscore_<date>.parquet (avec la colonne `split`) et sa fiche JSON.

    Paramètres : features_path, l'export features à découper ; output_dir, le dossier
    de sortie (data/exports) ; run_date, la date au format AAAA-MM-JJ.
    Retour : le chemin du fichier Parquet écrit.
    Erreurs : FileNotFoundError si features_path est absent ; ValueError de add_split_column.
    """
    if not features_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {features_path}")
    output_dir.mkdir(parents=True, exist_ok=True)
    dataset_path = output_dir / f"nutriscore_{run_date}.parquet"
    info_path = output_dir / f"nutriscore_{run_date}.json"

    features = pd.read_parquet(features_path)
    dataset = add_split_column(features)
    dataset.to_parquet(dataset_path, index=False)

    info = {
        "fichier": dataset_path.name,
        "sha256": file_sha256(dataset_path),
        "date": run_date,
        "source": features_path.name,
        "nb_lignes": len(dataset),
        "part_test": TEST_SIZE,
        "graine": RANDOM_SEED,
        "stratification": TARGET,
        "effectifs": count_by_split(dataset),
    }
    info_path.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    return dataset_path
