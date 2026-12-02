"""Client de l'API NutriScope : le SEUL fichier du front qui envoie des requêtes HTTP.

Règle d'architecture du TP 24 : l'application ne parle qu'à l'API.
Vérification : `grep -rn requests src/front` ne doit trouver que ce fichier.
"""

import os

import requests

API_URL = os.environ.get("API_URL", "http://localhost:8000")
TIMEOUT_SECONDS = 5
MIN_SEARCH_LENGTH = 2
# Un LLM peut mettre plusieurs secondes (8,9 s mesurées au premier appel, voir docs/api.md).
ASSISTANT_TIMEOUT_SECONDS = 60
MAX_QUESTION_LENGTH = 500


class ApiError(Exception):
    """Erreur levée quand l'API est injoignable, trop lente ou répond de façon inattendue.

    Son message est prévu pour être affiché tel quel à l'utilisateur.
    """


def is_barcode(text: str) -> bool:
    """Indique si le texte saisi est un code-barres.

    Paramètre : text, le texte saisi (sans espaces autour).
    Retour : True si le texte contient uniquement 8 ou 13 chiffres.
    """
    if not text.isdigit():
        return False
    return len(text) == 8 or len(text) == 13


def call_api(path: str, params: dict | None = None) -> requests.Response:
    """Envoie une requête GET à l'API.

    Paramètres : path, le chemin de la route (ex. "/produits") ; params, les paramètres d'URL.
    Retour : la réponse HTTP, quel que soit son code (200, 404…).
    Erreur : ApiError si l'API ne répond pas ou dépasse le délai.
    """
    url = API_URL + path
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
    except requests.Timeout:
        raise ApiError("Le service met trop de temps à répondre. Réessayez dans un instant.")
    except requests.RequestException:
        raise ApiError("Le service est indisponible pour le moment. Réessayez plus tard.")
    return response


def get_or_none(path: str) -> dict | None:
    """Lit une ressource désignée par son chemin (un produit, un score).

    Paramètre : path, le chemin de la route (ex. "/produits/2000000000002").
    Retour : le contenu JSON, ou None si l'API répond 404 (ressource inconnue).
    Erreur : ApiError si l'API est indisponible ou renvoie un autre code que 200 ou 404.
    """
    response = call_api(path)
    
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise ApiError("Le service a renvoyé une erreur. Réessayez dans un instant.")
    return response.json()


def get_product(code: str) -> dict | None:
    """Lit la fiche d'un produit.

    Paramètre : code, le code-barres (8 ou 13 chiffres).
    Retour : la fiche (nom, marque, valeurs pour 100 g), ou None si le produit est inconnu.
    Erreur : ApiError si l'API est indisponible.
    """
    return get_or_none(f"/produits/{code}")


def get_score(code: str) -> dict | None:
    """Lit le Nutri-Score expliqué d'un produit.

    Paramètre : code, le code-barres (8 ou 13 chiffres).
    Retour : le score (score, lettre, explication), ou None si le produit est inconnu.
    Erreur : ApiError si l'API est indisponible.
    """
    return get_or_none(f"/produits/{code}/score")


def get_substitutes(code: str) -> list[dict]:
    """Lit les alternatives mieux notées d'un produit.

    Paramètre : code, le code-barres (8 ou 13 chiffres).
    Retour : la liste des alternatives (code, nom, score, lettre), du meilleur au moins bon ;
    vide si aucune n'est mieux notée ou si le produit est inconnu.
    Erreur : ApiError si l'API est indisponible.
    """
    substitutes = get_or_none(f"/produits/{code}/substituts")
    if substitutes is None:
        return []
    return substitutes


def search_products(text: str) -> list[dict]:
    """Cherche des produits par code-barres ou par nom.

    Paramètre : text, le texte saisi (au moins MIN_SEARCH_LENGTH caractères, vérifié par l'écran).
    Retour : la liste des produits trouvés (chaque produit est un dictionnaire), vide si rien ne correspond.
    Erreur : ApiError si l'API est indisponible ou renvoie un code inattendu.
    """
    cleaned_text = text.strip()

    if is_barcode(cleaned_text):
        product = get_product(cleaned_text)
        if product is None:
            return []
        return [product]

    response = call_api("/produits", params={"nom": cleaned_text})
    if response.status_code != 200:
        raise ApiError("La recherche a échoué. Réessayez dans un instant.")
    return response.json()


def ask_assistant(question: str) -> str:
    """Pose une question à l'assistant (requête POST, délai d'attente plus long que les autres routes).

    Paramètre : question, le texte saisi (1 à MAX_QUESTION_LENGTH caractères).
    Retour : la réponse de l'assistant, en texte.
    Erreur : ApiError avec un message différent si l'API est éteinte, si l'assistant est trop lent,
    s'il est indisponible (503) ou si la question est refusée (422).
    """
    url = API_URL + "/assistant"
    try:
        response = requests.post(url, json={"question": question}, timeout=ASSISTANT_TIMEOUT_SECONDS)
    except requests.Timeout:
        raise ApiError("L'assistant met trop de temps à répondre. Réessayez dans un instant.")
    except requests.RequestException:
        raise ApiError("Le service est indisponible pour le moment. Réessayez plus tard.")

    if response.status_code == 503:
        raise ApiError("L'assistant est indisponible pour le moment. Réessayez plus tard.")
    if response.status_code == 422:
        raise ApiError(f"La question doit faire entre 1 et {MAX_QUESTION_LENGTH} caractères.")
    if response.status_code != 200:
        raise ApiError("L'assistant a renvoyé une erreur. Réessayez dans un instant.")
    return response.json()["reponse"]
