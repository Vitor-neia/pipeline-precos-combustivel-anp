#%%
from datetime import datetime

from src import config
from src.banco import engine
from src.log import criar_logger
from src.qualidade.regras import avaliar_regras
# %%
logger = criar_logger('qualidade')

class ErroQualidade(Exception):
    pass

def validar_dados(df, camada):
    resultados = avaliar_regras(df)
    resultados.insert(0, 'executado_em', datetime.now())
    resultados.insert(1, 'camada', camada)

    for linha in resultados.itertuples():
        if linha.aprovada:
            logger.info('Regra %s: OK', linha.regra)
        elif linha.tipo == 'ALERTA':
            logger.warning('Regra %s: %d ocorrência(s)', linha.regra, linha.linhas_com_falha)
        else:
            logger.error('Regra %s: %d linhas(s) com falha', linha.regra, linha.linhas_com_falha)
    resultados.to_sql(
        'qualidade_resultados',
        engine,
        schema=config.SCHEMA_CONTROLE,
        if_exists='append',
        index=False
    )

    reprovadas = resultados[(resultados['tipo'] == 'BLOQUEANTE') & ~resultados['aprovada']]
    if not reprovadas.empty:
        raise ErroQualidade(
            f'Regras bloqueantes reprovadas: {reprovadas['regra'].tolist()}'
        )
    return resultados

                            
# %%
