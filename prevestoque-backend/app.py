"""Ponto de entrada do PrevEstoque.

Uso:
    python app.py            # cria o banco com dados de demonstração (se não existir) e inicia o servidor
    python app.py --reset    # apaga e recria o banco de demonstração
    python app.py --porta 8080
"""

import argparse
import os
import webbrowser

from prevestoque import create_app
from prevestoque.db import conectar, criar_tabelas
from prevestoque.seed import popular
from prevestoque.servicos.previsao import gerar_previsoes


def preparar_banco(app, resetar=False):
    caminho = app.config["DATABASE"]
    if resetar and os.path.exists(caminho):
        os.remove(caminho)
    if os.path.exists(caminho):
        return
    print("Criando banco de dados de demonstração…")
    with app.app_context():
        db = conectar(caminho)
        criar_tabelas(db)
        n_prod, n_mov = popular(db)
        print(f"  {n_prod} produtos e {n_mov} movimentações (2 anos de vendas simuladas).")
        admin = db.execute("SELECT * FROM usuarios WHERE perfil = 'admin'").fetchone()
        n, seg = gerar_previsoes(db, admin, "numpy_lote")
        print(f"  Previsões iniciais geradas para {n} produtos em {seg:.2f} s.")
        db.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="PrevEstoque")
    ap.add_argument("--reset", action="store_true", help="recria o banco de demonstração")
    ap.add_argument("--porta", type=int, default=5000)
    ap.add_argument("--sem-navegador", action="store_true")
    args = ap.parse_args()

    app = create_app()
    preparar_banco(app, args.reset)
    url = f"http://127.0.0.1:{args.porta}"
    print(f"\nPrevEstoque rodando em {url}  (Ctrl+C para parar)\n")
    if not args.sem_navegador:
        webbrowser.open(url)
    app.run(host="127.0.0.1", port=args.porta, debug=False)
