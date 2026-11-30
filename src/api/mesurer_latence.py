"""Mesure la latence de chaque route de l'API.

1. Lancer l'API, sans --reload :  python -m uvicorn api.main:app --app-dir src
2. Dans un autre terminal :       python src/api/mesurer_latence.py
"""

import statistics
import time

import httpx

URL = "http://127.0.0.1:8000"
CODE = "0000112302660"
QUESTION = {"question": "Le coca, est-ce un bon produit ?"}

# Un seul client pour tous les appels : en créer un à chaque fois fausserait la mesure
client = httpx.Client(base_url=URL, timeout=120)


def mesurer(methode, chemin, nombre, corps=None):
    """Appelle la route plusieurs fois et renvoie les durées en millisecondes."""
    durees = []
    for _ in range(nombre):
        debut = time.perf_counter()
        reponse = client.request(methode, chemin, json=corps)
        durees.append((time.perf_counter() - debut) * 1000)
        reponse.raise_for_status()  # une erreur ne doit pas être comptée comme une mesure
    return durees


def afficher(nom, durees):
    # Le premier appel est isolé : il peut être plus lent (chargement du modèle)
    suivants = durees[1:]
    print(
        f"{nom:<28} premier {durees[0]:8.1f} ms | "
        f"médiane {statistics.median(suivants):8.1f} ms | max {max(suivants):8.1f} ms"
    )


if __name__ == "__main__":
    for suffixe in ["", "/score", "/substituts"]:
        afficher("GET /produits/{code}" + suffixe, mesurer("GET", f"/produits/{CODE}{suffixe}", 21))
    afficher("POST /assistant", mesurer("POST", "/assistant", 6, QUESTION))
