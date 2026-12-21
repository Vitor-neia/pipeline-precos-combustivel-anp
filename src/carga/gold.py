import pandas as pd
from sqlalchemy import text

from src import config
from src.banco import engine
from src.log import criar_logger

logger = criar_logger("gold")

PASTA_SQL = config.RAIZ_PROJETO / "sql"
ARQUIVO_PRECOS = config.PASTA_SILVER / "precos_semanais.parquet"
ARQUIVO_FALTANTES = config.PASTA_SILVER / "semanas_faltantes.parquet"


def executar_arquivo_sql(nome_arquivo):
    comandos = (PASTA_SQL / nome_arquivo).read_text(encoding="utf-8")
    with engine.begin() as conexao:
        conexao.exec_driver_sql(comandos)
    logger.info("Executado: %s", nome_arquivo)


def contar_linhas(tabela):
    with engine.connect() as conexao:
        return conexao.execute(text(f"SELECT COUNT(*) FROM {tabela}")).scalar()


def carregar_staging():
    precos = pd.read_parquet(ARQUIVO_PRECOS)
    precos.to_sql(
        "precos_semanais",
        engine,
        schema=config.SCHEMA_STAGING,
        if_exists="replace",
        index=False,
        chunksize=10_000,
    )
    logger.info("Staging carregada: %d linhas", len(precos))

    faltantes = pd.read_parquet(ARQUIVO_FALTANTES)
    faltantes.to_sql(
        "semanas_faltantes",
        engine,
        schema=config.SCHEMA_GOLD,
        if_exists="replace",
        index=False,
    )
    logger.info("Semanas faltantes carregadas: %d linhas", len(faltantes))
    return len(precos)


def executar_gold():
    try:
        logger.info("Iniciando camada Gold")
        executar_arquivo_sql("04_dimensoes.sql")
        executar_arquivo_sql("05_fato.sql")

        linhas_staging = carregar_staging()
        linhas_antes = contar_linhas("gold.fato_preco_semanal")

        executar_arquivo_sql("06_carga_gold.sql")
        executar_arquivo_sql("07_views.sql")

        linhas_depois = contar_linhas("gold.fato_preco_semanal")
        logger.info(
            "Fato: %d linhas antes, %d depois (%d novas)",
            linhas_antes, linhas_depois, linhas_depois - linhas_antes,
        )

        if linhas_depois != linhas_staging:
            raise ValueError(
                f"Reconciliação falhou: staging tem {linhas_staging} linhas "
                f"e a fato tem {linhas_depois}"
            )
        logger.info("Reconciliação OK: staging e fato com %d linhas", linhas_depois)

    except Exception:
        logger.exception("Falha na camada Gold")
        raise


if __name__ == "__main__":
    executar_gold()