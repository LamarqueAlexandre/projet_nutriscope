"""API provisoire : sert des produits fictifs pour développer le front sans les données réelles.

Elle respecte le même contrat que la vraie API (mêmes schémas, mêmes codes d'erreur),
pour que le front n'ait rien à changer le jour où on branche la vraie API.
"""

import time
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

from api.schemas import CodeBarres, Produit, QuestionEntree, ReponseSortie, Score, Substitut

app = FastAPI(title="API NutriScope (provisoire, données fictives)")

MAX_SUBSTITUTES = 5
# Lenteur simulée pour voir l'état « l'assistant réfléchit » ; les tests la mettent à 0.
ASSISTANT_DELAY_SECONDS = 2

# Produits inventés. Les codes commencent par 2 : ce préfixe est réservé à l'usage interne
# des magasins, il ne correspond donc à aucun vrai produit.
FAKE_PRODUCTS = {
    "2000000000001": {
        "nom": "Biscuits au chocolat (fictif)",
        "categorie": "biscuits",
        "marque": "Marque Démo",
        "kcal": 510.0,
        "sucres": 35.0,
        "sel": 0.6,
        "fibres": 2.0,
        "score": 22,
        "lettre": "E",
        "explication": [
            "Sucres élevés : 35 g pour 100 g",
            "Énergie élevée : 510 kcal pour 100 g",
            "Peu de fibres : 2 g pour 100 g",
        ],
    },
    "2000000000002": {
        "nom": "Yaourt nature (fictif)",
        "categorie": "produits laitiers",
        "marque": "Marque Démo",
        "kcal": 60.0,
        "sucres": 4.5,
        "sel": 0.1,
        "fibres": None,
        "score": 0,
        "lettre": "A",
        "explication": [
            "Peu de sucres : 4,5 g pour 100 g",
            "Peu de sel : 0,1 g pour 100 g",
        ],
    },
    "2000000000003": {
        "nom": "Soupe de légumes (fictif)",
        "categorie": "soupes",
        "marque": "Autre Marque Démo",
        "kcal": 40.0,
        "sucres": 2.0,
        "sel": 0.7,
        "fibres": 1.5,
        "score": 2,
        "lettre": "B",
        "explication": [
            "Peu de sucres : 2 g pour 100 g",
            "Sel modéré : 0,7 g pour 100 g",
        ],
    },
    "2000000000004": {
        "nom": "Biscuits secs (fictif)",
        "categorie": "biscuits",
        "marque": "Marque Démo",
        "kcal": 430.0,
        "sucres": 20.0,
        "sel": 0.5,
        "fibres": 3.0,
        "score": 8,
        "lettre": "C",
        "explication": [
            "Sucres modérés : 20 g pour 100 g",
            "Énergie élevée : 430 kcal pour 100 g",
        ],
    },
    "2000000000005": {
        "nom": "Galettes de riz (fictif)",
        "categorie": "biscuits",
        "marque": "Autre Marque Démo",
        "kcal": 380.0,
        "sucres": 0.5,
        "sel": 0.2,
        "fibres": 4.0,
        "score": -1,
        "lettre": "A",
        "explication": [
            "Très peu de sucres : 0,5 g pour 100 g",
            "Riche en fibres : 4 g pour 100 g",
        ],
    },
    "2000000000006": {
        "nom": "Velouté de légumes (fictif)",
        "categorie": "soupes",
        "marque": "Autre Marque Démo",
        "kcal": 35.0,
        "sucres": 1.5,
        "sel": 0.4,
        "fibres": 2.0,
        "score": 0,
        "lettre": "A",
        "explication": [
            "Peu de sucres : 1,5 g pour 100 g",
            "Peu de sel : 0,4 g pour 100 g",
        ],
    },
}


def find_or_404(code: str) -> dict:
    """Cherche un produit fictif par son code-barres.

    Paramètre : code, le code-barres (déjà validé par la route).
    Retour : le dictionnaire du produit.
    Erreur : HTTPException 404 si le code est inconnu.
    """
    if code not in FAKE_PRODUCTS:
        raise HTTPException(status_code=404, detail="Produit inconnu")
    return FAKE_PRODUCTS[code]


def build_product(code: str, fiche: dict) -> Produit:
    """Construit la réponse Produit à partir d'un produit fictif.

    Paramètres : code, le code-barres ; fiche, le dictionnaire du produit.
    Retour : un objet Produit (sans le score ni l'explication).
    """
    return Produit(
        code=code,
        nom=fiche["nom"],
        marque=fiche["marque"],
        kcal=fiche["kcal"],
        sucres=fiche["sucres"],
        sel=fiche["sel"],
        fibres=fiche["fibres"],
    )


@app.get("/health")
def health() -> dict[str, str]:
    """Indique que l'API répond.

    Retour : un dictionnaire avec le statut "ok".
    """
    return {"status": "ok"}


@app.get("/produits", summary="Chercher des produits par nom")
def search_products(
    nom: Annotated[str, Query(min_length=2, max_length=100, description="Texte à chercher")],
) -> list[Produit]:
    """Renvoie les produits dont le nom contient le texte, sans tenir compte des majuscules.

    Paramètre : nom, le texte saisi (2 à 100 caractères, sinon erreur 422).
    Retour : la liste des produits trouvés, vide si aucun ne correspond (code 200).
    """
    searched_text = nom.lower()
    results = []
    for code, fiche in FAKE_PRODUCTS.items():
        if searched_text in fiche["nom"].lower():
            results.append(build_product(code, fiche))
    return results


@app.get("/produits/{code}", summary="Lire un produit")
def read_product(code: CodeBarres) -> Produit:
    """Renvoie la fiche d'un produit fictif.

    Paramètre : code, code-barres de 8 ou 13 chiffres (sinon erreur 422).
    Retour : la fiche du produit.
    Erreur : 404 si le code est inconnu.
    """
    fiche = find_or_404(code)
    return build_product(code, fiche)


@app.get("/produits/{code}/score", summary="Lire le Nutri-Score expliqué")
def read_score(code: CodeBarres) -> Score:
    """Renvoie le score, la lettre et l'explication d'un produit fictif.

    Paramètre : code, code-barres de 8 ou 13 chiffres (sinon erreur 422).
    Retour : le score expliqué.
    Erreur : 404 si le code est inconnu.
    """
    fiche = find_or_404(code)
    return Score(
        code=code,
        score=fiche["score"],
        lettre=fiche["lettre"],
        explication=fiche["explication"],
    )


def substitute_sort_key(substitute: Substitut) -> tuple[int, str]:
    """Clé de tri des alternatives : le meilleur score d'abord, puis le code pour départager.

    Paramètre : substitute, une alternative.
    Retour : le couple (score, code).
    """
    return (substitute.score, substitute.code)


@app.get("/produits/{code}/substituts", summary="Proposer de meilleurs produits")
def read_substitutes(code: CodeBarres) -> list[Substitut]:
    """Renvoie au plus 5 produits fictifs de la même catégorie, mieux notés, du meilleur au moins bon.

    Paramètre : code, code-barres de 8 ou 13 chiffres (sinon erreur 422).
    Retour : la liste des alternatives, vide si aucun produit n'est mieux noté (code 200).
    Erreur : 404 si le code est inconnu.
    """
    fiche = find_or_404(code)
    substitutes = []
    for other_code, other in FAKE_PRODUCTS.items():
        same_category = other["categorie"] == fiche["categorie"]
        better_score = other["score"] < fiche["score"]
        if same_category and better_score:
            substitutes.append(
                Substitut(
                    code=other_code,
                    nom=other["nom"],
                    score=other["score"],
                    lettre=other["lettre"],
                )
            )
    substitutes.sort(key=substitute_sort_key)
    return substitutes[:MAX_SUBSTITUTES]


@app.post("/assistant", summary="Poser une question à l'assistant (réponse fictive)")
def ask_assistant(question_input: QuestionEntree) -> ReponseSortie:
    """Renvoie une réponse fictive, après un délai qui imite la lenteur d'un vrai LLM.

    Paramètre : question_input, la question (1 à 500 caractères, sinon erreur 422).
    Retour : la réponse fictive, qui reprend la question.
    """
    time.sleep(ASSISTANT_DELAY_SECONDS)
    answer = (
        f"(Réponse fictive) Vous avez demandé : « {question_input.question} ». "
        "L'assistant réel sera branché plus tard. "
        "Ceci est une information nutritionnelle, pas un avis médical."
    )
    return ReponseSortie(reponse=answer)
