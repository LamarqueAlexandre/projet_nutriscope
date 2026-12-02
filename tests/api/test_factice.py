"""Tests de l'API factice. Lancer depuis la racine : python -m pytest tests/api/test_factice.py -v"""

import pytest
from fastapi.testclient import TestClient

from api import factice
from api.factice import app

client = TestClient(app)

KNOWN_CODE = "2000000000002"
CHOCOLATE_BISCUITS_CODE = "2000000000001"
UNKNOWN_CODE = "9999999999999"
INVALID_CODE = "abc"

SUFFIXES = ["", "/score", "/substituts"]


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


def test_substitutes_better_and_sorted():
    """Biscuits au chocolat (E) : alternatives de la même catégorie, mieux notées, de la meilleure à la moins bonne."""
    response = client.get(f"/produits/{CHOCOLATE_BISCUITS_CODE}/substituts")
    assert response.status_code == 200
    substitutes = response.json()
    codes = [substitute["code"] for substitute in substitutes]
    assert codes == ["2000000000005", "2000000000004"]
    for substitute in substitutes:
        assert substitute["score"] < 22


def test_substitutes_empty_when_none_better():
    """Yaourt nature (A), seul de sa catégorie : liste vide et code 200."""
    response = client.get(f"/produits/{KNOWN_CODE}/substituts")
    assert response.status_code == 200
    assert response.json() == []


def test_substitutes_at_most_five(monkeypatch):
    """Avec 6 biscuits mieux notés, l'API n'en renvoie que 5."""
    for number in range(6):
        code = f"299999999999{number}"
        fake_biscuit = {"nom": f"Biscuit test {number}", "categorie": "biscuits", "score": number, "lettre": "C"}
        monkeypatch.setitem(factice.FAKE_PRODUCTS, code, fake_biscuit)

    response = client.get(f"/produits/{CHOCOLATE_BISCUITS_CODE}/substituts")
    assert response.status_code == 200
    assert len(response.json()) == 5


def test_assistant_answers(monkeypatch):
    """Une question valide reçoit une réponse fictive (délai simulé mis à 0 pour le test)."""
    monkeypatch.setattr(factice, "ASSISTANT_DELAY_SECONDS", 0)
    response = client.post("/assistant", json={"question": "Le yaourt nature est-il sucré ?"})
    assert response.status_code == 200
    assert "Réponse fictive" in response.json()["reponse"]


@pytest.mark.parametrize("question", ["", "a" * 501])
def test_assistant_rejects_invalid_question(question):
    """Question vide ou de plus de 500 caractères : erreur 422."""
    response = client.post("/assistant", json={"question": question})
    assert response.status_code == 422
