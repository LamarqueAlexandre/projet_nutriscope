from fastapi import FastAPI

from api.routers import assistant, produits

app = FastAPI(title="API NutriScope")

app.include_router(produits.router)
app.include_router(assistant.router)


@app.get("/health", summary="Vérifier que l'API répond")
def health():
    return {"status": "ok"}
