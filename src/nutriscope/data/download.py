"""Téléchargement de fichiers en streaming."""

from pathlib import Path

import requests
from tqdm import tqdm

# Le fichier fait plusieurs Go : on le lit par morceaux de 1 Mio
# pour ne jamais le charger en entier en mémoire.
CHUNK_SIZE = 1024 * 1024
# Délai maximal d'attente du serveur, pour la connexion puis pour chaque morceau
# reçu. Ce n'est pas la durée totale du téléchargement, qui peut dépasser 30 s.
TIMEOUT_SECONDS = 30
HEADERS = {"User-Agent": "NutriScope-TP/0.1 (formation)"}


def download_file(url: str, destination: Path, overwrite: bool = False) -> Path:
    """Télécharge `url` vers `destination` en streaming.

    Le fichier est d'abord écrit sous le nom `<destination>.part`, puis renommé
    une fois complet. Si `destination` existe déjà et que overwrite vaut False,
    rien n'est téléchargé.

    Paramètres : url, l'adresse du fichier à télécharger ; destination, le chemin
    local du fichier final (les dossiers manquants sont créés) ; overwrite, True
    pour retélécharger et remplacer un fichier existant (utilisé par le pipeline).
    Retour : le chemin `destination`, qu'il vienne d'être téléchargé ou qu'il existait déjà.
    Erreurs : requests.HTTPError si le serveur répond par une erreur (404, 500…) ;
    requests.Timeout ou requests.ConnectionError si le serveur ne répond pas ;
    OSError si l'écriture sur le disque échoue (disque plein, droits).
    """
    if destination.exists() and not overwrite:
        print(f"{destination.name} existe déjà, téléchargement ignoré.")
        return destination

    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".part")

    with requests.get(url, stream=True, timeout=TIMEOUT_SECONDS, headers=HEADERS) as response:
        response.raise_for_status()

        # Date de la version du fichier côté serveur : à citer pour dater les données.
        last_modified = response.headers.get("Last-Modified", "date inconnue")
        print(f"Dernière modification serveur : {last_modified}")

        # Sans taille annoncée par le serveur, la barre affiche seulement
        # les octets reçus, sans pourcentage.
        total_bytes = int(response.headers.get("Content-Length", 0))
        if total_bytes == 0:
            progress_total = None
        else:
            progress_total = total_bytes

        with partial.open("wb") as file:
            with tqdm(
                total=progress_total,
                unit="B",
                unit_scale=True,
                unit_divisor=1024,
                desc=destination.name,
            ) as progress:
                for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                    file.write(chunk)
                    progress.update(len(chunk))

    # Le fichier final n'apparaît que s'il est complet : une archive tronquée
    # ne sera jamais prise pour valide par le test « existe déjà ».
    partial.replace(destination)
    return destination
