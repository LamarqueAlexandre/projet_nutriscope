"""Tests des trois routes GET. Lancer depuis la racine : python -m pytest tests/api -v"""

import pytest
from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)

CODE_CONNU = "0000112302660"
CODE_INCONNU = "9999999999999"
CODE_INVALIDE = "abc"
CODE_SANS_SUBSTITUT = "0036192122169" 

SUFFIXES = ["", "/score", "/substituts"]


def test_produit_connu():
    reponse = client.get(f"/produits/{CODE_CONNU}")
    assert reponse.status_code == 200
    assert reponse.json()["code"] == CODE_CONNU
    assert reponse.json()["nom"] == "Soupe potiron et kiri"


def test_score_connu():
    reponse = client.get(f"/produits/{CODE_CONNU}/score")
    assert reponse.status_code == 200
    assert reponse.json() == {"code": CODE_CONNU, "score": 3, "lettre": "C"}


def test_substituts_mieux_notes():
    reponse = client.get(f"/produits/{CODE_CONNU}/substituts")
    assert reponse.status_code == 200
    substituts = reponse.json()
    assert 1 <= len(substituts) <= 5
    for substitut in substituts:
        assert substitut["score"] < 3


def test_aucun_substitut():
    reponse = client.get(f"/produits/{CODE_SANS_SUBSTITUT}/substituts")
    assert reponse.status_code == 200
    assert reponse.json() == []


@pytest.mark.parametrize("suffixe", SUFFIXES)
def test_code_inconnu(suffixe):
    reponse = client.get(f"/produits/{CODE_INCONNU}{suffixe}")
    assert reponse.status_code == 404
    assert reponse.json() == {"detail": "Produit inconnu"}


@pytest.mark.parametrize("suffixe", SUFFIXES)
def test_code_invalide(suffixe):
    reponse = client.get(f"/produits/{CODE_INVALIDE}{suffixe}")
    assert reponse.status_code == 422
