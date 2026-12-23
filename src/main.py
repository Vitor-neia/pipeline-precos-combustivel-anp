#%%
import argparse
import sys
import time

from sqlalchemy import text

from src.banco import engine
from src.carga.gold import executar_gold
from src.ingestao.download_anp import executar_ingestao
from src.log import criar_logger
from src.transformacao.silver import executar_silver

logger = criar_logger("pipeline")

#%%
def verificar_banco():
    with engine.connect() as conexao:
        conexao.execute(text("SELECT 1"))
    logger.info("Conexão com o banco OK")


def executar_pipeline(forcar=False):
    inicio = time.perf_counter()
    logger.info("========== Pipeline iniciado ==========")

    verificar_banco()

    arquivo_novo = executar_ingestao()
    if arquivo_novo is None and not forcar:
        logger.info("Nenhum dado novo da ANP. Silver e Gold não serão executadas.")
        logger.info("========== Pipeline encerrado sem alterações ==========")
        return

    executar_silver()
    executar_gold()

    duracao = time.perf_counter() - inicio
    logger.info("========== Pipeline concluído em %.1f segundos ==========", duracao)


def main():
    parser = argparse.ArgumentParser(
        description="Pipeline de preços de combustíveis da ANP"
    )
    parser.add_argument(
        "--forcar",
        action="store_true",
        help="Executa Silver e Gold mesmo sem arquivo novo da ANP",
    )
    # Ignora argumentos internos injetados pelo kernel do Jupyter/VS Code
    argumentos, _ = parser.parse_known_args()

    try:
        executar_pipeline(forcar=argumentos.forcar)
    except Exception:
        logger.error("========== Pipeline falhou ==========")
        sys.exit(1)


if __name__ == "__main__":
    main()
# %%
