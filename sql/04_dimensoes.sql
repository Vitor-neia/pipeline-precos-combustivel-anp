CREATE TABLE IF NOT EXISTS gold.dim_tempo (
    sk_tempo         INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    data_inicial     DATE NOT NULL UNIQUE,
    data_final       DATE NOT NULL,
    ano              SMALLINT NOT NULL,
    mes              SMALLINT NOT NULL,
    nome_mes         VARCHAR(20) NOT NULL,
    trimestre        SMALLINT NOT NULL,
    semana_ano       SMALLINT NOT NULL,
    semana_atipica   BOOLEAN NOT NULL,
    motivo_atipico   VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS gold.dim_localidade (
    sk_localidade    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    uf_sigla         CHAR(2) NOT NULL UNIQUE,
    uf_nome          VARCHAR(50) NOT NULL,
    estado_anp       VARCHAR(50) NOT NULL,
    regiao           VARCHAR(20) NOT NULL,
    codigo_ibge      SMALLINT NOT NULL
);

CREATE TABLE IF NOT EXISTS gold.dim_produto (
    sk_produto       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    produto          VARCHAR(50) NOT NULL UNIQUE,
    categoria        VARCHAR(20) NOT NULL,
    unidade_medida   VARCHAR(10) NOT NULL,
    primeira_coleta  DATE NOT NULL
);