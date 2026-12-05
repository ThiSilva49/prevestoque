DROP TABLE IF EXISTS logs;
DROP TABLE IF EXISTS benchmarks;
DROP TABLE IF EXISTS previsoes;
DROP TABLE IF EXISTS movimentacoes;
DROP TABLE IF EXISTS produtos;
DROP TABLE IF EXISTS fornecedores;
DROP TABLE IF EXISTS categorias;
DROP TABLE IF EXISTS usuarios;

CREATE TABLE usuarios (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nome        TEXT    NOT NULL,
    email       TEXT    NOT NULL UNIQUE,
    senha_hash  TEXT    NOT NULL,
    perfil      TEXT    NOT NULL CHECK (perfil IN ('admin', 'gerente', 'operador')),
    ativo       INTEGER NOT NULL DEFAULT 1,
    criado_em   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE categorias (
    id    INTEGER PRIMARY KEY AUTOINCREMENT,
    nome  TEXT NOT NULL UNIQUE
);

CREATE TABLE fornecedores (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    nome                TEXT    NOT NULL,
    cnpj                TEXT,
    telefone            TEXT,
    email               TEXT,
    prazo_entrega_dias  INTEGER NOT NULL DEFAULT 7 CHECK (prazo_entrega_dias BETWEEN 1 AND 30)
);

CREATE TABLE produtos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    sku             TEXT    NOT NULL UNIQUE,
    nome            TEXT    NOT NULL,
    categoria_id    INTEGER REFERENCES categorias (id),
    fornecedor_id   INTEGER REFERENCES fornecedores (id),
    preco_custo     REAL    NOT NULL CHECK (preco_custo >= 0),
    preco_venda     REAL    NOT NULL CHECK (preco_venda >= 0),
    estoque_atual   INTEGER NOT NULL DEFAULT 0 CHECK (estoque_atual >= 0),
    estoque_minimo  INTEGER NOT NULL DEFAULT 0 CHECK (estoque_minimo >= 0),
    ativo           INTEGER NOT NULL DEFAULT 1,
    criado_em       TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE movimentacoes (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    produto_id  INTEGER NOT NULL REFERENCES produtos (id),
    tipo        TEXT    NOT NULL CHECK (tipo IN ('entrada', 'saida', 'ajuste')),
    quantidade  INTEGER NOT NULL,
    data        TEXT    NOT NULL,
    usuario_id  INTEGER REFERENCES usuarios (id),
    observacao  TEXT,
    criado_em   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);
CREATE INDEX idx_mov_produto_data ON movimentacoes (produto_id, data);
CREATE INDEX idx_mov_tipo_data ON movimentacoes (tipo, data);

CREATE TABLE previsoes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    produto_id       INTEGER NOT NULL REFERENCES produtos (id),
    gerado_em        TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    data_base        TEXT    NOT NULL,
    horizonte_dias   INTEGER NOT NULL,
    previsao_json    TEXT    NOT NULL,
    demanda_total    REAL    NOT NULL,
    mae_modelo       REAL    NOT NULL,
    mae_baseline     REAL    NOT NULL,
    sigma            REAL    NOT NULL,
    lambda_ridge     REAL    NOT NULL,
    modo             TEXT    NOT NULL
);
CREATE INDEX idx_prev_produto ON previsoes (produto_id, gerado_em);

CREATE TABLE benchmarks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    executado_em TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    lote         TEXT    NOT NULL,
    modo         TEXT    NOT NULL,
    n_produtos   INTEGER NOT NULL,
    n_dias       INTEGER NOT NULL,
    segundos     REAL    NOT NULL,
    speedup      REAL    NOT NULL,
    usuario_id   INTEGER REFERENCES usuarios (id)
);

CREATE TABLE logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id  INTEGER REFERENCES usuarios (id),
    acao        TEXT NOT NULL,
    detalhe     TEXT,
    data        TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);
