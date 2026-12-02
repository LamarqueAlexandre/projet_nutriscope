"""Client de l'API NutriScope : le SEUL fichier du front qui envoie des requêtes HTTP.

Règle d'architecture du TP 24 : l'application ne parle qu'à l'API.
Vérification : `grep -rn requests src/front` ne doit trouver que ce fichier.
"""

import os

import requests

# Dans Docker, le compose fournit API_URL=http://api:8000 ; en local, l'API tourne sur localhost.
API_URL = os.environ.get("API_URL", "http://localhost:8000")
TIMEOUT_SECONDS = 5
MIN_SEARCH_LENGTH = 2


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


def search_products(text: str) -> list[dict]:
    """Cherche des produits par code-barres ou par nom.

    Paramètre : text, le texte saisi (au moins MIN_SEARCH_LENGTH caractères, vérifié par l'écran).
    Retour : la liste des produits trouvés (chaque produit est un dictionnaire), vide si rien ne correspond.
    Erreur : ApiError si l'API est indisponible ou renvoie un code inattendu.
    """
    cleaned_text = text.strip()

    if is_barcode(cleaned_text):
        response = call_api(f"/produits/{cleaned_text}")
        # Un code inconnu n'est pas une panne : pour l'utilisateur, c'est « aucun résultat ».
        if response.status_code == 404:
            return []
        if response.status_code != 200:
            raise ApiError("La recherche a échoué. Réessayez dans un instant.")
        product = response.json()
        return [product]

    response = call_api("/produits", params={"nom": cleaned_text})
    if response.status_code != 200:
        raise ApiError("La recherche a échoué. Réessayez dans un instant.")
    return response.json()
