def registrar_log(db, usuario_id, acao, detalhe=""):
    """Grava uma linha de auditoria (quem fez o quê e quando)."""
    db.execute(
        "INSERT INTO logs (usuario_id, acao, detalhe) VALUES (?, ?, ?)",
        (usuario_id, acao, str(detalhe)[:500]),
    )
    db.commit()
