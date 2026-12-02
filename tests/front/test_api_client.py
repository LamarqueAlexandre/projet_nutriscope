"""Tests du client de l'API (sans API réelle). Lancer depuis la racine : python -m pytest tests/front -v"""

import pytest
import requests

import api_client
from api_client import ApiError, is_barcode, search_products


class FakeResponse:
    """Fausse réponse HTTP : un code et un contenu JSON fixés par le test."""

    def __init__(self, status_code: int, content=None):
        self.status_code = status_code
        self.content = content

    def json(self):
        """Renvoie le contenu fixé par le test."""
        return self.content


def replace_requests_get(monkeypatch, response=None, error=None):
    """Remplace requests.get : renvoie `response` ou lève `error`, et note l'URL et les paramètres reçus."""
    calls = []

    def fake_get(url, params=None, timeout=None):
        calls.append({"url": url, "params": params})
        if error is not None:
            raise error
        return response

    monkeypatch.setattr(api_client.requests, "get", fake_get)
    return calls


@pytest.mark.parametrize("text", ["12345678", "2000000000002"])
def test_is_barcode_accepts_8_and_13_digits(text):
    """8 ou 13 chiffres : c'est un code-barres."""
    assert is_barcode(text) is True


@pytest.mark.parametrize("text", ["yaourt", "1234567", "12345678901234", "1234567a"])
def test_is_barcode_rejects_other_texts(text):
    """Lettres, ou mauvais nombre de chiffres : ce n'est pas un code-barres."""
    assert is_barcode(text) is False


def test_search_by_name_uses_search_route(monkeypatch):
    """Un nom appelle GET /produits?nom=... et renvoie la liste reçue."""
    products = [{"code": "2000000000002", "nom": "Yaourt nature (fictif)"}]
    calls = replace_requests_get(monkeypatch, response=FakeResponse(200, products))

    assert search_products("yaourt") == products
    assert calls[0]["url"].endswith("/produits")
    assert calls[0]["params"] == {"nom": "yaourt"}


def test_search_by_barcode_uses_product_route(monkeypatch):
    """Un code-barres (même entouré d'espaces) appelle GET /produits/{code} et renvoie une liste d'un produit."""
    product = {"code": "2000000000002", "nom": "Yaourt nature (fictif)"}
    calls = replace_requests_get(monkeypatch, response=FakeResponse(200, product))

    assert search_products(" 2000000000002 ") == [product]
    assert calls[0]["url"].endswith("/produits/2000000000002")


def test_search_unknown_barcode_returns_empty_list(monkeypatch):
    """Code-barres inconnu (404) : liste vide, pas d'erreur."""
    replace_requests_get(monkeypatch, response=FakeResponse(404, {"detail": "Produit inconnu"}))
    assert search_products("9999999999999") == []


def test_search_unexpected_status_raises_api_error(monkeypatch):
    """Code inattendu (500) : ApiError."""
    replace_requests_get(monkeypatch, response=FakeResponse(500))
    with pytest.raises(ApiError):
        search_products("yaourt")


def test_api_unreachable_raises_api_error(monkeypatch):
    """API éteinte : ApiError avec un message lisible."""
    replace_requests_get(monkeypatch, error=requests.ConnectionError())
    with pytest.raises(ApiError, match="indisponible"):
        search_products("yaourt")


def test_api_too_slow_raises_api_error(monkeypatch):
    """API trop lente : ApiError qui parle du délai."""
    replace_requests_get(monkeypatch, error=requests.Timeout())
    with pytest.raises(ApiError, match="trop de temps"):
        search_products("yaourt")
