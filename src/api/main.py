from fastapi import FastAPI

from api.routers import assistant, produits

app = FastAPI(
    title="API NutriScope",
    version="0.1.0",
    description=(
        "Consulter un produit alimentaire, son Nutri-Score, de meilleures alternatives, "
        "et interroger l'assistant. "
        "Les produits viennent d'un échantillon d'Open Food Facts (licence ODbL) : "
        "un produit réel peut donc être inconnu de l'API."
    ),
)

app.include_router(produits.router)
app.include_router(assistant.router)


@app.get("/health", summary="Vérifier que l'API répond")
def health():
    return {"status": "ok"}
