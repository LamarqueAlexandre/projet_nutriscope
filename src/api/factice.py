"""API provisoire : sert des produits fictifs pour développer le front sans les données réelles.

Elle respecte le même contrat que la vraie API (mêmes schémas, mêmes codes d'erreur),
pour que le front n'ait rien à changer le jour où on branche la vraie API.
"""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

from api.schemas import CodeBarres, Produit, Score

app = FastAPI(title="API NutriScope (provisoire, données fictives)")

# Produits inventés. Les codes commencent par 2 : ce préfixe est réservé à l'usage interne
# des magasins, il ne correspond donc à aucun vrai produit.
FAKE_PRODUCTS = {
    "2000000000001": {
        "nom": "Biscuits au chocolat (fictif)",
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
