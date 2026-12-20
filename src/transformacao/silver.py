#%%
from src import config
from src.log import criar_logger
from src.qualidade.validacao import validar_dados
from src.transformacao.limpeza import (
    adicionar_colunas_derivadas,
    adicionar_uf,
    converter_tipos,
    identificar_semanas_faltantes,
    ler_planilha_anp,
    limpar_textos,
    padronizar_colunas,
    remover_duplicatas
)

logger =  criar_logger('silver')

ARQUIVO_UFS = config.PASTA_REFERENCIA / 'ufs.csv'
ARQUIVO_PRECOS = config.PASTA_SILVER / 'precos_semanais.parquet'
ARQUIVOS_FALTANTES = config.PASTA_SILVER / 'semanas_faltantes.parquet'

def buscar_arquivo_bronze_mais_recente():
    arquivos = sorted(config.PASTA_BRONZE.glob('semanal_estados_????-??-??*.xlsx'))
    if not arquivos:
        raise FileNotFoundError('Nenhum arquivo encontrado na camada Bronze')
    return arquivos[-1]


def executar_silver():
    try:
        arquivo = buscar_arquivo_bronze_mais_recente()
        logger.info('Iniciando Silver a partir de %s', arquivo.name)

        df = ler_planilha_anp(arquivo)
        linhas_lidas = len(df)
        logger.info('Linhas lidas: %d', linhas_lidas)

        df = padronizar_colunas(df)
        df = converter_tipos(df)
        df = limpar_textos(df)
        df = adicionar_uf(df, ARQUIVO_UFS)
        df = adicionar_colunas_derivadas(df)

        df, qtd_duplicatas = remover_duplicatas(df)
        logger.info('Duplicatas removidas: %d', qtd_duplicatas)
        validar_dados(df, camada='silver')

        faltantes = identificar_semanas_faltantes(df)
        sem_justificativa = (faltantes['justificativa'] == 'Não informada pela ANP').sum()
        logger.info('Semanas faltantes: %d', len(faltantes))
        if sem_justificativa > 0:
            logger.warning(
                '%d semana(s) faltante(s) sem justificativa da ANP', sem_justificativa
            )

        config.PASTA_SILVER.mkdir(parents=True, exist_ok=True)
        df.to_parquet(ARQUIVO_PRECOS, index=False)
        faltantes.to_parquet(ARQUIVOS_FALTANTES, index=False)

        logger.info(
            'Silver gravada: %d linhas, %d colunas em %s',
            len(df), df.shape[1], ARQUIVO_PRECOS.name,
        )
        return ARQUIVO_PRECOS

    except Exception:
        logger.exception('Falha na camada Silver')
        raise

if  __name__ == '__main__':
     executar_silver()
# %%
