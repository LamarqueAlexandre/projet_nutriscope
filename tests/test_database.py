"""Tests unitaires de l'accès à la base (``nutriscope.data.database``), sans PostgreSQL.

reset_schema et insert_tables parlent à une vraie base : elles se vérifient
en lançant `python -m nutriscope load`.

Lancer depuis la racine du projet, .venv activé :
    pytest tests/test_database.py -v
"""

import pytest

from nutriscope.data import database


def test_get_engine_without_env_variables_raises(monkeypatch) -> None:
    """Sans POSTGRES_USER, get_engine lève ValueError au lieu de tenter une connexion."""
    # load_dotenv est neutralisé : sinon il relirait le vrai fichier .env.
    monkeypatch.setattr(database, "load_dotenv", lambda: None)
    monkeypatch.delenv("POSTGRES_USER", raising=False)

    with pytest.raises(ValueError):
        database.get_engine()
