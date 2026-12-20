#%%
import pandas as pd
# %%
CHAVE = ['data_inicial', 'estado', 'produto']

PRODUTOS_VALIDOS = {
    'ETANOL HIDRATADO',
    'GASOLINA ADITIVADA',
    'GASOLINA COMUM',
    'GLP',
    'GNV',
    'OLEO DIESEL',
    'OLEO DIESEL S10'
}

UNIDADE_VALIDAS = {'R$/l', 'R$/13kg', 'R$/m3'}

LIMITE_VARIACAO_SEMANAL = 0.15
# %%
def preco_medio_positivo(df):
    invalidos = df['preco_medio_revenda'].isna() | (df['preco_medio_revenda'] <= 0)
    return int (invalidos.sum())


def minimo_medio_maximo_coerentes(df):
    invalidos = (
        (df['preco_minimo_revenda'] > df['preco_medio_revenda'])
        | (df['preco_medio_revenda'] > df['preco_maximo_revenda'])

    )
    return int(invalidos.sum())

def postos_positivos(df):
    postos = df['numero_de_postos_pesquisados']
    return int((postos.isna() | (postos <=0)).sum())

def uf_preenchida(df):
    return(df['uf_sigla'].isna().sum())

def produto_conhecido(df):
    return int((~df['produto'].isin(PRODUTOS_VALIDOS)).sum())

def unidade_conhecida(df):
    return int((~df['unidade_de_medida'].isin(UNIDADE_VALIDAS)).sum())

def chave_unica(df):
    return int(df.duplicated(subset=CHAVE).sum())

def semana_de_sete_dias(df):
    duracao = df['data_final'] - df['data_inicial']
    return int((duracao != pd.Timedelta(days=6)).sum())

# %%d
def variacao_semanal_alta(df):
    semanas = sorted(df['data_inicial'].unique())
    if len(semanas) <2:
        return 0

    indice = ['estado', 'produto']
    atual = df[df['data_inicial'] == semanas[-1]].set_index(indice)['preco_medio_revenda']
    anterior = df[df['data_inicial'] == semanas[-2]].set_index(indice)['preco_medio_revenda']

    variacao = (atual / anterior - 1).abs().dropna()
    return int ((variacao > LIMITE_VARIACAO_SEMANAL).sum())

def ultima_semana_com_menos_linhas(df):
    contagem =  df.groupby('data_inicial').size().sort_index()
    if len(contagem) < 2:
        return 0
    return int(contagem.iloc[-1] < contagem.iloc[-2]
               )
# %%
REGRAS = [
    ("preco_medio_positivo", "BLOQUEANTE", preco_medio_positivo),
    ("minimo_medio_maximo_coerentes", "BLOQUEANTE", minimo_medio_maximo_coerentes),
    ("postos_positivos", "BLOQUEANTE", postos_positivos),
    ("uf_preenchida", "BLOQUEANTE", uf_preenchida),
    ("produto_conhecido", "BLOQUEANTE", produto_conhecido),
    ("unidade_conhecida", "BLOQUEANTE",unidade_conhecida),
    ("chave_unica", "BLOQUEANTE", chave_unica),
    ("semana_de_sete_dias", "BLOQUEANTE", semana_de_sete_dias),
    ("variacao_semanal_alta", "ALERTA", variacao_semanal_alta),
    ("ultima_semana_com_menos_linhas", "ALERTA", ultima_semana_com_menos_linhas),
]

def avaliar_regras(df):
    resultados = []
    for nome, tipo, funcao in REGRAS:
        linhas_com_falha = funcao(df)
        resultados.append({
            'regra': nome,
            'tipo': tipo,
            'linhas_com_falha': linhas_com_falha,
            'aprovada': linhas_com_falha == 0,
        })
    return pd.DataFrame(resultados)
# %%
