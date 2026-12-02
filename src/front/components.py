"""Éléments d'affichage partagés par l'écran de recherche et la fiche produit.

Ils sont rangés ici car une page Streamlit ne peut pas importer une autre page :
l'import exécuterait tout son code, donc afficherait la page entière.
"""

import streamlit as st

SCORE_COLORS = {"A": "🟢", "B": "🟢", "C": "🟡", "D": "🟠", "E": "🔴"}

CLICKABLE_CARD_CSS = """
<style>
div[class*="st-key-card-"] { position: relative; }
div[class*="st-key-card-"] [data-testid="stElementContainer"]:has(a),
div[class*="st-key-card-"] [data-testid="stPageLink"] { position: static; }
div[class*="st-key-card-"] a::after { content: ""; position: absolute; inset: 0; }
div[class*="st-key-card-"]:hover { background-color: rgba(128, 128, 128, 0.08); }
</style>
"""


def add_clickable_card_style() -> None:
    """Injecte la feuille de style qui rend les cartes entièrement cliquables (à appeler une fois par page)."""
    st.html(CLICKABLE_CARD_CSS)


def show_clickable_card(code: str, title: str, subtitle: str) -> None:
    """Affiche une carte encadrée, entièrement cliquable, qui ouvre la fiche du produit.

    Paramètres : code, le code-barres du produit ; title, le texte en gras ; subtitle, la ligne en petit.
    """
    with st.container(border=True, key=f"card-{code}"):
        st.markdown(f"**{title}**")
        st.caption(subtitle)
        st.page_link(
            "pages/product.py",
            label="Voir la fiche",
            icon="➡️",
            query_params={"code": code},
            width="stretch",
        )
