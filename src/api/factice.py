"""API provisoire : permet de démarrer le conteneur sans les données."""

from fastapi import FastAPI

app = FastAPI(title="API NutriScope (provisoire)")


@app.get("/health")
def health() -> dict[str, str]:
    """Indique que l'API répond.

    Retour : un dictionnaire avec le statut "ok".
    """
    return {"status": "ok"}
