from fastapi import FastAPI

from api.routers import produits

app = FastAPI(title="API NutriScope")

app.include_router(produits.router)


@app.get("/health", summary="Vérifier que l'API répond")
def health():
    return {"status": "ok"}
