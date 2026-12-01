"""Interface provisoire : vérifie que le front joint l'API."""

import os

import requests
import streamlit as st

api_url = os.environ.get("API_URL", "http://localhost:8000")

st.title("NutriScope")

try:
    response = requests.get(f"{api_url}/health", timeout=5)
    response.raise_for_status()
    st.success("L'API répond.")
except requests.RequestException:
    st.error("L'API ne répond pas.")

st.caption("Données : © Open Food Facts contributors (ODbL)")
