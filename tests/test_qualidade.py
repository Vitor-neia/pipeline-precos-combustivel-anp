#%%
import pandas as pd

from src.qualidade.regras import (
    avaliar_regras,
    minimo_medio_maximo_coerentes,
    preco_medio_positivo,
)


def criar_df_valido():
    return pd.DataFrame({
        "data_inicial": pd.to_datetime(["2026-11-01", "2026-11-08"]),
        "data_final": pd.to_datetime(["2026-11-07", "2026-11-14"]),
        "estado": ["PARANA", "PARANA"],
        "produto": ["GASOLINA COMUM", "GASOLINA COMUM"],
        "uf_sigla": ["PR", "PR"],
        "unidade_de_medida": ["R$/l", "R$/l"],
        "numero_de_postos_pesquisados": [100, 100],
        "preco_minimo_revenda": [5.8, 5.9],
        "preco_medio_revenda": [6.0, 6.1],
        "preco_maximo_revenda": [6.3, 6.4],
    })


def test_dados_validos_passam_em_todas_as_regras():
    resultados = avaliar_regras(criar_df_valido())
    assert resultados["aprovada"].all()


def test_detecta_preco_negativo():
    df = criar_df_valido()
    df.loc[0, "preco_medio_revenda"] = -1
    assert preco_medio_positivo(df) == 1


def test_detecta_minimo_maior_que_medio():
    df = criar_df_valido()
    df.loc[0, "preco_minimo_revenda"] = 7.0
    assert minimo_medio_maximo_coerentes(df) == 1
# %%
