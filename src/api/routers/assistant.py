import httpx
from fastapi import APIRouter, HTTPException
from ollama import ResponseError

from api.schemas import QuestionEntree, ReponseSortie
from nutriscope.llm.agent import demander

router = APIRouter(prefix="/assistant", tags=["Assistant"])


@router.post(
    "",
    responses={503: {"description": "Assistant indisponible"}},
    summary="Poser une question à l'assistant",
)
def interroger_assistant(entree: QuestionEntree) -> ReponseSortie:
    try:
        reponse = demander(entree.question)
    except (httpx.HTTPError, ResponseError):
        raise HTTPException(status_code=503, detail="Assistant indisponible")
    return ReponseSortie(reponse=reponse)
