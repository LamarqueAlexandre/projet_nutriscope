"""Tests de l'API factice. Lancer depuis la racine : python -m pytest tests/api/test_factice.py -v"""

import pytest
from fastapi.testclient import TestClient

from api.factice import app

client = TestClient(app)

KNOWN_CODE = "2000000000002"
UNKNOWN_CODE = "9999999999999"
INVALID_CODE = "abc"

SUFFIXES = ["", "/score"]


def test_health():
    """La route /health répond 200 avec le statut ok."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_search_finds_product():
    """Une partie du nom suffit à trouver le produit."""
    response = client.get("/produits", params={"nom": "yaourt"})
    assert response.status_code == 200
    results = response.json()
    assert len(results) == 1
    assert results[0]["code"] == KNOWN_CODE


def test_search_ignores_case():
    """La recherche ne tient pas compte des majuscules."""
    response = client.get("/produits", params={"nom": "YAOURT"})
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_search_without_result():
    """Aucun produit trouvé : liste vide et code 200, pas une erreur."""
    response = client.get("/produits", params={"nom": "zzz"})
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("params", [{"nom": "a"}, {}])
def test_search_invalid_text(params):
    """Texte trop court ou absent : erreur 422."""
    response = client.get("/produits", params=params)
    assert response.status_code == 422


def test_read_known_product():
    """Un code connu renvoie la fiche du produit."""
    response = client.get(f"/produits/{KNOWN_CODE}")
    assert response.status_code == 200
    assert response.json()["nom"] == "Yaourt nature (fictif)"
    assert response.json()["fibres"] is None


def test_read_score_with_explanation():
    """Le score d'un produit connu contient la lettre et au moins une phrase d'explication."""
    response = client.get(f"/produits/{KNOWN_CODE}/score")
    assert response.status_code == 200
    score = response.json()
    assert score["lettre"] == "A"
    assert len(score["explication"]) >= 1


@pytest.mark.parametrize("suffix", SUFFIXES)
def test_unknown_code(suffix):
    """Code bien formé mais inconnu : erreur 404 avec le même message que la vraie API."""
    response = client.get(f"/produits/{UNKNOWN_CODE}{suffix}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Produit inconnu"}


@pytest.mark.parametrize("suffix", SUFFIXES)
def test_invalid_code(suffix):
    """Code mal formé : erreur 422."""
    response = client.get(f"/produits/{INVALID_CODE}{suffix}")
    assert response.status_code == 422
