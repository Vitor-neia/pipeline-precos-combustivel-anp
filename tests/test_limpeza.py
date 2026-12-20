#%%
import pandas as pd
import pytest

from src.transformacao.limpeza import (
    adicionar_colunas_derivadas,
    adicionar_uf,
    converter_tipos,
    identificar_semanas_faltantes,
    limpar_textos,
    padronizar_nome,
    remover_duplicatas,
)


def criar_df_bruto():
    return pd.DataFrame({
        "data_inicial": ["2018-05-27", "2018-06-03"],
        "data_final": ["2018-06-02", "2018-06-09"],
        "regiao": ["SUL", " SUL "],
        "estado": ["PARANA", "PARANA"],
        "produto": ["GLP", "GLP"],
        "numero_de_postos_pesquisados": [10, 12],
        "unidade_de_medida": ["R$/13Kg", "R$/13kg"],
        "preco_medio_revenda": [60.5, 61.0],
        "desvio_padrao_revenda": [1.0, 1.1],
        "preco_minimo_revenda": [58.0, 59.0],
        "preco_maximo_revenda": [63.0, 64.0],
        "margem_media_revenda": ["-", 10.0],
        "coef_de_variacao_revenda": [0.02, 0.02],
        "preco_medio_distribuicao": ["-", 50.0],
        "desvio_padrao_distribuicao": ["-", 1.0],
        "preco_minimo_distribuicao": ["-", 49.0],
        "preco_maximo_distribuicao": ["-", 51.0],
        "coef_de_variacao_distribuicao": ["-", 0.02],
    })


def test_padronizar_nome_remove_acentos_e_espacos():
    assert padronizar_nome("PREÇO MÉDIO REVENDA") == "preco_medio_revenda"


def test_converter_tipos_troca_traco_por_nulo():
    df = converter_tipos(criar_df_bruto())
    assert df["preco_medio_distribuicao"].isna().sum() == 1
    assert df["preco_medio_distribuicao"].dtype == "float64"


def test_limpar_textos_padroniza_unidade_e_espacos():
    df = limpar_textos(converter_tipos(criar_df_bruto()))
    assert set(df["unidade_de_medida"]) == {"R$/13kg"}
    assert set(df["regiao"]) == {"SUL"}


def test_remover_duplicatas_conta_removidas():
    df = converter_tipos(criar_df_bruto())
    duplicado = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    resultado, removidas = remover_duplicatas(duplicado)
    assert removidas == 1
    assert len(resultado) == 2


def test_adicionar_uf_falha_com_estado_desconhecido(tmp_path):
    caminho = tmp_path / "ufs.csv"
    caminho.write_text(
        "estado_anp,uf_nome,uf_sigla,codigo_ibge\nSAO PAULO,São Paulo,SP,35\n",
        encoding="utf-8",
    )
    df = limpar_textos(converter_tipos(criar_df_bruto()))
    with pytest.raises(ValueError, match="PARANA"):
        adicionar_uf(df, caminho)


def test_semana_da_greve_marcada_como_atipica():
    df = adicionar_colunas_derivadas(converter_tipos(criar_df_bruto()))
    assert df["semana_atipica"].tolist() == [True, False]


def test_identifica_semana_faltante_sem_justificativa():
    df = converter_tipos(criar_df_bruto())
    df.loc[1, "data_inicial"] = pd.Timestamp("2018-06-10")
    faltantes = identificar_semanas_faltantes(df)
    assert faltantes["data_inicial"].tolist() == [pd.Timestamp("2018-06-03")]
    assert faltantes["justificativa"].iloc[0] == "Não informada pela ANP"
# %%
