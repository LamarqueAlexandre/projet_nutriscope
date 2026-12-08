"""Extraction des produits d'un pays depuis l'export CSV brut d'Open Food Facts."""

import gzip
from pathlib import Path

import pandas as pd
from tqdm import tqdm

COUNTRY_COLUMN = "countries_tags"
# Le fichier brut ne tient pas en mémoire : on le lit par paquets de lignes.
CSV_CHUNK_ROWS = 100_000
# 6 : bon compromis entre taille et vitesse (9, la valeur par défaut, est bien plus lente).
GZIP_LEVEL = 6


def has_country(countries_tags: pd.Series, country_tag: str) -> pd.Series:
    """Indique, pour chaque produit, si sa liste de pays contient exactement `country_tag`.

    Paramètres : countries_tags, la colonne de texte "en:france,en:belgium" ;
    country_tag, le tag cherché, par exemple "en:france".
    Retour : une Series de booléens, alignée sur countries_tags.
    """
    # On encadre par des virgules pour un tag exact : sans elles,
    # chercher "en:niger" trouverait aussi "en:nigeria".
    wrapped_tags = "," + countries_tags.fillna("") + ","
    wrapped_needle = "," + country_tag + ","
    return wrapped_tags.str.contains(wrapped_needle, regex=False)


def copy_country_rows(source: Path, destination: Path, country_tag: str) -> int:
    """Lit `source` par paquets et écrit dans `destination` les lignes du pays.

    Paramètres : source, le CSV brut compressé ; destination, le fichier compressé
    à écrire ; country_tag, le pays à garder.
    Retour : le nombre de lignes écrites.
    Erreurs : KeyError si la colonne countries_tags est absente.
    """
    rows_kept = 0
    reader = pd.read_csv(
        source,
        sep="\t",
        dtype=str,
        keep_default_na=False,
        chunksize=CSV_CHUNK_ROWS,
        on_bad_lines="warn",
    )

    with reader:
        with gzip.open(
            destination,
            "wt",
            encoding="utf-8",
            newline="",
            compresslevel=GZIP_LEVEL,
        ) as output:
            with tqdm(unit="ligne", unit_scale=True, desc="Lecture CSV") as progress:
                for chunk in reader:
                    if COUNTRY_COLUMN not in chunk.columns:
                        raise KeyError(f"Colonne '{COUNTRY_COLUMN}' absente du CSV.")

                    selected = chunk[has_country(chunk[COUNTRY_COLUMN], country_tag)]
                    if len(selected) > 0:
                        write_header = rows_kept == 0
                        selected.to_csv(
                            output, sep="\t", index=False, header=write_header, lineterminator="\n"
                        )
                        rows_kept += len(selected)

                    progress.update(len(chunk))

    return rows_kept


def extract_country(
    source: Path, destination: Path, country_tag: str, overwrite: bool = False
) -> Path:
    """Extrait du CSV brut les produits de `country_tag`.

    Le fichier est d'abord écrit sous le nom `<destination>.part`, puis renommé
    une fois complet. Si `destination` existe déjà et que overwrite vaut False,
    rien n'est réécrit.

    Paramètres : source, le CSV brut compressé ; destination, le fichier à produire
    (les dossiers manquants sont créés) ; country_tag, par exemple "en:france" ;
    overwrite, True pour réécrire un fichier existant (utilisé par le pipeline).
    Retour : le chemin `destination`, qu'il vienne d'être écrit ou qu'il existait déjà.
    Erreurs : FileNotFoundError si le fichier brut n'existe pas ;
    ValueError si aucun produit ne correspond au pays ;
    KeyError si la colonne countries_tags est absente.
    """
    if not source.exists():
        raise FileNotFoundError(
            f"Fichier brut introuvable : {source}. "
            "Lance d'abord `python -m nutriscope download`."
        )

    if destination.exists() and not overwrite:
        print(f"{destination.name} existe déjà, extraction ignorée.")
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")

    rows_kept = copy_country_rows(source, partial, country_tag)

    if rows_kept == 0:
        partial.unlink()
        raise ValueError(
            f"Aucun produit pour '{country_tag}'. "
            "Le tag doit être de la forme 'en:france'."
        )

    partial.replace(destination)
    print(f"{rows_kept} produits gardés pour {country_tag}.")
    return destination
