"""Tests unitaires du téléchargement (``nutriscope.download``), sans réseau.

``requests.get`` est remplacé par une fausse fonction grâce à ``monkeypatch``.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_download.py -v
"""

from pathlib import Path

import pytest
import requests

from nutriscope.data.download import download_file

FAKE_URL = "https://exemple.invalid/food.csv.gz"


class FakeResponse:
    """Imite les seules parties d'une réponse requests utilisées par download_file."""

    def __init__(self, chunks: list[bytes], status_code: int = 200) -> None:
        """Prépare les morceaux à renvoyer et le code HTTP simulé."""
        self.chunks = chunks
        self.status_code = status_code
        total_bytes = 0
        for chunk in chunks:
            total_bytes += len(chunk)
        self.headers = {
            "Content-Length": str(total_bytes),
            "Last-Modified": "Wed, 02 Dec 2026 10:00:00 GMT",
        }

    def raise_for_status(self) -> None:
        """Lève une HTTPError si le code simulé est une erreur, comme requests."""
        if self.status_code >= 400:
            raise requests.HTTPError(f"Erreur HTTP {self.status_code}")

    def iter_content(self, chunk_size: int) -> list[bytes]:
        """Renvoie les morceaux prévus (chunk_size est ignoré)."""
        return self.chunks

    def __enter__(self) -> "FakeResponse":
        """Permet d'écrire `with requests.get(...) as response`."""
        return self

    def __exit__(self, *args: object) -> None:
        """Rien à fermer : il n'y a pas de vraie connexion."""
        return None


def test_download_writes_file_and_removes_part(monkeypatch, tmp_path: Path) -> None:
    """Le fichier final contient les octets reçus et aucun .part ne reste."""

    def fake_get(url, **kwargs):
        return FakeResponse([b"code\tproduct_name\n", b"123\tPain\n"])

    monkeypatch.setattr(requests, "get", fake_get)
    destination = tmp_path / "food.csv.gz"

    result = download_file(FAKE_URL, destination)

    assert result == destination
    assert destination.read_bytes() == b"code\tproduct_name\n123\tPain\n"
    assert not (tmp_path / "food.csv.gz.part").exists()


def test_download_skips_existing_file(monkeypatch, tmp_path: Path) -> None:
    """Si le fichier existe déjà, aucune requête n'est faite et il n'est pas modifié."""

    def fake_get(url, **kwargs):
        raise AssertionError("requests.get ne devrait pas être appelé")

    monkeypatch.setattr(requests, "get", fake_get)
    destination = tmp_path / "food.csv.gz"
    destination.write_bytes(b"ancien contenu")

    result = download_file(FAKE_URL, destination)

    assert result == destination
    assert destination.read_bytes() == b"ancien contenu"


def test_download_http_error_creates_no_file(monkeypatch, tmp_path: Path) -> None:
    """Une erreur du serveur remonte et ne laisse aucun fichier final."""

    def fake_get(url, **kwargs):
        return FakeResponse([], status_code=404)

    monkeypatch.setattr(requests, "get", fake_get)
    destination = tmp_path / "food.csv.gz"

    with pytest.raises(requests.HTTPError):
        download_file(FAKE_URL, destination)

    assert not destination.exists()


def test_download_overwrite_replaces_existing_file(monkeypatch, tmp_path: Path) -> None:
    """Avec overwrite=True, le fichier existant est retéléchargé et remplacé."""

    def fake_get(url, **kwargs):
        return FakeResponse([b"nouveau contenu"])

    monkeypatch.setattr(requests, "get", fake_get)
    destination = tmp_path / "food.csv.gz"
    destination.write_bytes(b"ancien contenu")

    download_file(FAKE_URL, destination, overwrite=True)

    assert destination.read_bytes() == b"nouveau contenu"
