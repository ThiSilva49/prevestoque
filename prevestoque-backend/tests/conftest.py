import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from prevestoque import create_app  # noqa: E402
from prevestoque.db import conectar, criar_tabelas  # noqa: E402
from prevestoque.seed import popular  # noqa: E402


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "teste.db"), "CSRF_ATIVO": False,
                      "SECRET_KEY": "teste"})
    with app.app_context():
        db = conectar(app.config["DATABASE"])
        criar_tabelas(db)
        popular(db, dias=220, limite_produtos=6)
        db.close()
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    con = conectar(app.config["DATABASE"])
    yield con
    con.close()


def entrar(client, perfil):
    return client.post("/login", data={"email": f"{perfil}@prevestoque.com", "senha": f"{perfil}123"})


@pytest.fixture
def como():
    return entrar
