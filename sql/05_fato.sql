CREATE TABLE IF NOT EXISTS gold.fato_preco_semanal (
    sk_tempo                       INTEGER NOT NULL REFERENCES gold.dim_tempo (sk_tempo),
    sk_localidade                  INTEGER NOT NULL REFERENCES gold.dim_localidade (sk_localidade),
    sk_produto                     INTEGER NOT NULL REFERENCES gold.dim_produto (sk_produto),
    numero_postos                  INTEGER NOT NULL CHECK (numero_postos > 0),
    preco_medio_revenda            NUMERIC(10, 3) NOT NULL CHECK (preco_medio_revenda > 0),
    preco_minimo_revenda           NUMERIC(10, 3),
    preco_maximo_revenda           NUMERIC(10, 3),
    desvio_padrao_revenda          NUMERIC(10, 3),
    coef_variacao_revenda          NUMERIC(10, 3),
    margem_media_revenda           NUMERIC(10, 3),
    preco_medio_distribuicao       NUMERIC(10, 4),
    preco_minimo_distribuicao      NUMERIC(10, 4),
    preco_maximo_distribuicao      NUMERIC(10, 4),
    desvio_padrao_distribuicao     NUMERIC(10, 4),
    coef_variacao_distribuicao     NUMERIC(10, 3),
    tem_distribuicao               BOOLEAN NOT NULL,
    PRIMARY KEY (sk_tempo, sk_localidade, sk_produto)
);

CREATE INDEX IF NOT EXISTS idx_fato_localidade ON gold.fato_preco_semanal (sk_localidade);
CREATE INDEX IF NOT EXISTS idx_fato_produto ON gold.fato_preco_semanal (sk_produto);