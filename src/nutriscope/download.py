"""Téléchargement de fichiers en streaming."""

from pathlib import Path

import requests
from tqdm import tqdm

CHUNK_SIZE = 1024 * 1024 
TIMEOUT_SECONDS = 30
HEADERS = {"User-Agent": "NutriScope-TP/0.1 (formation)"}


def download_file(url: str, destination: Path) -> Path:
    """Télécharge `url` vers `destination` en streaming, sans écraser un fichier existant.

    Le fichier est d'abord écrit sous le nom `<destination>.part`, puis renommé
    une fois complet. Si `destination` existe déjà, rien n'est téléchargé.

    Paramètres : url, l'adresse du fichier à télécharger ; destination, le chemin
    local du fichier final (les dossiers manquants sont créés).
    Retour : le chemin `destination`, qu'il vienne d'être téléchargé ou qu'il existait déjà.
    Erreurs : requests.HTTPError si le serveur répond par une erreur (404, 500…) ;
    requests.Timeout ou requests.ConnectionError si le serveur ne répond pas ;
    OSError si l'écriture sur le disque échoue (disque plein, droits).
    """
    if destination.exists():
        print(f"{destination.name} existe déjà, téléchargement ignoré.")
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")

    with requests.get(url, stream=True, timeout=TIMEOUT_SECONDS, headers=HEADERS) as response:
        response.raise_for_status()
        total_bytes = int(response.headers.get("Content-Length", 0))
        print(f"Dernière modification serveur : {response.headers.get('Last-Modified')}")

        with (
            partial.open("wb") as file,
            tqdm(
                total=total_bytes or None, 
                unit="B",
                unit_scale=True,
                unit_divisor=1024,
                desc=destination.name,
            ) as progress,
        ):
            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                file.write(chunk)
                progress.update(len(chunk))

    partial.replace(destination)  
    return destination
