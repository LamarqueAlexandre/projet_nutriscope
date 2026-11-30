import httpx
from fastapi import APIRouter, HTTPException
from ollama import ResponseError

from api.schemas import QuestionEntree, ReponseSortie
from nutriscope.llm.agent import demander

router = APIRouter(prefix="/assistant", tags=["Assistant"])


@router.post(
    "",
    responses={
        503: {
            "description": "Assistant indisponible",
            "content": {"application/json": {"example": {"detail": "Assistant indisponible"}}},
        }
    },
    summary="Poser une question à l'assistant",
)
def interroger_assistant(entree: QuestionEntree) -> ReponseSortie:
    """Pose une question sur un produit, le Nutri-Score ou l'alimentation.

    Chaque question est indépendante : l'assistant ne garde pas la conversation en mémoire.
    La réponse peut prendre plusieurs secondes et contenir des erreurs : ce n'est pas un avis médical.

    Version actuelle : l'assistant utilise 10 produits de test, et non le catalogue de l'API.
    """
    try:
        reponse = demander(entree.question)
    except (httpx.HTTPError, ResponseError):
        raise HTTPException(status_code=503, detail="Assistant indisponible")
    return ReponseSortie(reponse=reponse)
