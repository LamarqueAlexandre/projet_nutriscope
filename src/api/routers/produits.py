from typing import Annotated

from fastapi import APIRouter, HTTPException, Path

from api.donnees import chercher_produit, chercher_substituts
from api.schemas import Produit, Score, Substitut

router = APIRouter(prefix="/produits", tags=["Produits"])

CodeBarres = Annotated[
    str,
    Path(
        pattern=r"^([0-9]{8}|[0-9]{13})$",
        description="Code-barres de 8 ou 13 chiffres",
        examples=["0000112302660"],
    ),
]

ERREUR_404 = {
    404: {
        "description": "Produit inconnu",
        "content": {"application/json": {"example": {"detail": "Produit inconnu"}}},
    }
}


def produit_ou_404(code: str):
    produit = chercher_produit(code)
    if produit is None:
        raise HTTPException(status_code=404, detail="Produit inconnu")
    return produit


@router.get("/{code}", responses=ERREUR_404, summary="Lire un produit")
def lire_produit(code: CodeBarres) -> Produit:
    """Renvoie le nom, la marque et les valeurs pour 100 g. Une valeur inconnue vaut `null`."""
    produit = produit_ou_404(code)
    return Produit(
        code=produit["code"],
        nom=produit["product_name"],
        marque=produit["brands"],
        kcal=produit["energy-kcal_100g"],
        sucres=produit["sugars_100g"],
        sel=produit["salt_100g"],
        fibres=produit["fiber_100g"],
    )


@router.get("/{code}/score", responses=ERREUR_404, summary="Lire le Nutri-Score")
def lire_score(code: CodeBarres) -> Score:
    """Renvoie le Nutri-Score enregistré dans les données (il n'est pas prédit par un modèle)."""
    produit = produit_ou_404(code)
    return Score(
        code=produit["code"],
        score=produit["nutriscore_score"],
        lettre=produit["nutriscore_grade"].upper(),
    )


@router.get("/{code}/substituts", responses=ERREUR_404, summary="Proposer de meilleurs produits")
def lire_substituts(code: CodeBarres) -> list[Substitut]:
    """Renvoie au plus 5 produits de la même catégorie, mieux notés, du meilleur au moins bon.

    Si aucun produit n'est mieux noté, la liste est vide (code 200).
    """
    produit = produit_ou_404(code)
    resultats = []
    for substitut in chercher_substituts(produit):
        resultats.append(
            Substitut(
                code=substitut["code"],
                nom=substitut["product_name"],
                score=substitut["nutriscore_score"],
                lettre=substitut["nutriscore_grade"].upper(),
            )
        )
    return resultats
