"""Écran de recherche de NutriScope : une loupe, un champ de saisie, la liste des résultats.

Pensé d'abord pour un écran de téléphone : une seule colonne, des cartes empilées.
Aucune requête HTTP ici : tout passe par api_client.py.
"""

import streamlit as st

from api_client import MIN_SEARCH_LENGTH, ApiError, search_products
from components import add_clickable_card_style, show_clickable_card


def show_product_card(product: dict) -> None:
    """Affiche un produit trouvé dans une carte encadrée.

    Paramètre : product, le dictionnaire renvoyé par l'API (code, nom, marque…).
    """
    name = product["nom"]
    if name is None:
        name = "Nom inconnu"
    brand = product["marque"]
    if brand is None:
        brand = "Marque inconnue"

    show_clickable_card(product["code"], name, f"{brand} · {product['code']}")


def show_results(text: str) -> None:
    """Lance la recherche et affiche les résultats, ou un message si rien n'est trouvé ou si l'API échoue.

    Paramètre : text, le texte saisi (au moins MIN_SEARCH_LENGTH caractères).
    """
    try:
        with st.spinner("Recherche en cours…"):
            products = search_products(text)
    except ApiError as error:
        st.error(str(error))
        return

    if len(products) == 0:
        st.warning("Aucun produit trouvé. Vérifiez l'orthographe ou essayez le code-barres.")
        return

    st.caption(f"{len(products)} produit(s) trouvé(s)")
    for product in products:
        show_product_card(product)


@st.fragment
def search_section() -> None:
    """Affiche le champ de recherche et met à jour les résultats pendant la frappe."""
    typed_text = st.text_input(
        "🔍 Rechercher un produit",
        placeholder="Nom ou code-barres (8 ou 13 chiffres)",
        type="search",
        live="400ms",
    )
    cleaned_text = typed_text.strip()

    if cleaned_text == "":
        st.info("Tapez le nom d'un produit ou son code-barres.")
    elif len(cleaned_text) < MIN_SEARCH_LENGTH:
        st.warning(f"Tapez au moins {MIN_SEARCH_LENGTH} caractères.")
    else:
        show_results(cleaned_text)


st.set_page_config(page_title="NutriScope", page_icon="🔍", layout="centered")
add_clickable_card_style()
st.title("NutriScope")
search_section()
st.page_link("pages/assistant.py", label="Poser une question à l'assistant", icon="💬")
st.caption("Données : © Open Food Facts contributors (ODbL)")
