"""Fiche produit de NutriScope : nom, Nutri-Score expliqué, valeurs pour 100 g.

Le code-barres arrive dans l'URL (?code=...), posé par le lien « Voir la fiche » de l'écran de recherche.
Aucune requête HTTP ici : tout passe par api_client.py.
"""

import streamlit as st

from api_client import ApiError, get_product, get_score, get_substitutes, is_barcode
from components import SCORE_COLORS, add_clickable_card_style, show_clickable_card

MAX_DISPLAYED_SUBSTITUTES = 3


def format_value(value: float | None, unit: str) -> str:
    """Met en forme une valeur nutritionnelle pour l'affichage.

    Paramètres : value, la valeur pour 100 g (None si inconnue) ; unit, l'unité ("g", "kcal").
    Retour : par exemple "4,5 g", ou "inconnu" si la valeur manque.
    """
    if value is None:
        return "inconnu"
    text = f"{value:g}".replace(".", ",")
    return f"{text} {unit}"


def show_score(score: dict | None) -> None:
    """Affiche la lettre, le score et les phrases d'explication.

    Paramètre : score, le dictionnaire renvoyé par l'API, ou None s'il est indisponible.
    """
    if score is None:
        st.warning("Nutri-Score indisponible pour ce produit.")
        return

    letter = score["lettre"]
    color = SCORE_COLORS.get(letter, "⚪")
    st.subheader(f"{color} Nutri-Score {letter}")
    st.caption(f"Score : {score['score']} (plus il est bas, meilleur est le produit)")

    if len(score["explication"]) == 0:
        st.caption("Pas d'explication disponible pour ce produit.")
        return
    st.markdown("**Pourquoi cette note ?**")
    for sentence in score["explication"]:
        st.markdown(f"- {sentence}")


def show_nutrients(product: dict) -> None:
    """Affiche les valeurs nutritionnelles pour 100 g, une par ligne (lisible sur téléphone).

    Paramètre : product, la fiche renvoyée par l'API.
    """
    st.markdown("**Pour 100 g**")
    st.markdown(f"- Énergie : {format_value(product['kcal'], 'kcal')}")
    st.markdown(f"- Sucres : {format_value(product['sucres'], 'g')}")
    st.markdown(f"- Sel : {format_value(product['sel'], 'g')}")
    st.markdown(f"- Fibres : {format_value(product['fibres'], 'g')}")


def show_substitutes(code: str) -> None:
    """Affiche jusqu'à 3 alternatives mieux notées, chacune cliquable vers sa fiche.

    Une panne sur les alternatives n'affiche qu'un avertissement : le reste de la fiche reste visible.
    Paramètre : code, le code-barres du produit affiché.
    """
    st.subheader("Meilleures alternatives")
    try:
        with st.spinner("Recherche d'alternatives…"):
            substitutes = get_substitutes(code)
    except ApiError as error:
        st.warning(f"Alternatives indisponibles. {error}")
        return

    if len(substitutes) == 0:
        st.info("Aucune alternative mieux notée dans notre catalogue.")
        return

    for substitute in substitutes[:MAX_DISPLAYED_SUBSTITUTES]:
        name = substitute["nom"]
        if name is None:
            name = "Nom inconnu"
        letter = substitute["lettre"]
        color = SCORE_COLORS.get(letter, "⚪")
        show_clickable_card(substitute["code"], name, f"{color} Nutri-Score {letter}")


def show_product_page(code: str | None) -> None:
    """Affiche la fiche complète, ou un message clair à chaque cas d'échec (jamais d'écran blanc).

    Paramètre : code, le code-barres lu dans l'URL (None si absent).
    """
    if code is None:
        st.info("Aucun produit choisi. Lancez une recherche pour ouvrir une fiche.")
        return
    if not is_barcode(code):
        st.error("Ce code-barres n'est pas valide (8 ou 13 chiffres attendus).")
        return

    try:
        with st.spinner("Chargement de la fiche…"):
            product = get_product(code)
            score = None
            if product is not None:
                score = get_score(code)
    except ApiError as error:
        st.error(str(error))
        return

    if product is None:
        st.warning("Produit introuvable. Il n'est peut-être pas encore dans notre catalogue.")
        return

    name = product["nom"]
    if name is None:
        name = "Nom inconnu"
    st.title(name)
    if product["marque"] is not None:
        st.caption(product["marque"])

    with st.container(border=True):
        show_score(score)
    with st.container(border=True):
        show_nutrients(product)
    show_substitutes(code)


st.set_page_config(page_title="NutriScope · Fiche", page_icon="🔍", layout="centered")
add_clickable_card_style()
st.page_link("app.py", label="Nouvelle recherche", icon="⬅️")
show_product_page(st.query_params.get("code"))
st.page_link("pages/assistant.py", label="Poser une question à l'assistant", icon="💬")
st.caption("Données : © Open Food Facts contributors (ODbL)")
