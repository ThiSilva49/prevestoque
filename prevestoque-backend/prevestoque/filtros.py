from datetime import date

from flask import g

from .auth import NOMES_PERFIS, pode
from .servicos.estoque import TIPOS


def moeda(v):
    if v is None:
        return "—"
    s = f"{v:,.2f}"
    return "R$ " + s.replace(",", "X").replace(".", ",").replace("X", ".")


def numero(v, casas=0):
    if v is None:
        return "—"
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def data_br(v):
    if not v:
        return "—"
    try:
        return date.fromisoformat(str(v)[:10]).strftime("%d/%m/%Y") + (str(v)[10:16] if len(str(v)) > 10 else "")
    except ValueError:
        return v


def registrar_filtros(app):
    app.jinja_env.filters.update(moeda=moeda, numero=numero, data_br=data_br)

    @app.context_processor
    def contexto():
        return {"pode": pode, "NOMES_PERFIS": NOMES_PERFIS, "TIPOS_MOV": TIPOS, "usuario": g.get("usuario")}
