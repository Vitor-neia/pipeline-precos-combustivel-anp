CREATE TABLE IF NOT EXISTS controle.qualidade_resultados (
    id                INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    executado_em      TIMESTAMP NOT NULL,
    camada            VARCHAR(20) NOT NULL,
    regra             VARCHAR(100) NOT NULL,
    tipo              VARCHAR(20) NOT NULL
                      CHECK (tipo IN ('BLOQUEANTE', 'ALERTA')),
    linhas_com_falha  INTEGER NOT NULL,
    aprovada          BOOLEAN NOT NULL
);