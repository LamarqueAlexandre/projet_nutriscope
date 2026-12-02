"""Page de l'assistant NutriScope : une discussion sous forme de bulles.

L'historique n'est gardé que dans st.session_state, c'est-à-dire dans la session de cet onglet :
rien n'est enregistré côté front (pas de données de santé conservées).
Aucune requête HTTP ici : tout passe par api_client.py.
"""

import streamlit as st

from api_client import MAX_QUESTION_LENGTH, ApiError, ask_assistant


def show_history(messages: list[dict]) -> None:
    """Réaffiche les messages déjà échangés, dans l'ordre.

    Paramètre : messages, liste de dictionnaires {"role": "user" ou "assistant", "content": texte}.
    """
    for message in messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])


def answer_question(question: str, messages: list[dict]) -> None:
    """Affiche la question, attend la réponse de l'assistant, puis l'affiche et l'ajoute à l'historique.

    En cas d'échec, un message d'erreur remplace la réponse et rien n'est ajouté pour l'assistant.
    Paramètres : question, le texte saisi ; messages, l'historique à compléter.
    """
    messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            with st.spinner("L'assistant réfléchit…"):
                reply = ask_assistant(question)
        except ApiError as error:
            st.error(str(error))
            return
        st.markdown(reply)
    messages.append({"role": "assistant", "content": reply})


st.set_page_config(page_title="NutriScope · Assistant", page_icon="💬", layout="centered")
st.page_link("app.py", label="Nouvelle recherche", icon="⬅️")
st.title("💬 Assistant NutriScope")
st.info(
    "Information nutritionnelle, pas un avis médical. "
    "Chaque question est traitée séparément : l'assistant ne se souvient pas des précédentes."
)

if "messages" not in st.session_state:
    st.session_state["messages"] = []
show_history(st.session_state["messages"])

question = st.chat_input("Posez votre question…", max_chars=MAX_QUESTION_LENGTH)
if question is not None and question.strip() != "":
    answer_question(question.strip(), st.session_state["messages"])

st.caption("Données : © Open Food Facts contributors (ODbL)")
