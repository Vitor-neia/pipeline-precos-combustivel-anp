INSERT INTO gold.dim_tempo (
    data_inicial, data_final, ano, mes, nome_mes, trimestre, semana_ano,
    semana_atipica, motivo_atipico
)
SELECT DISTINCT
    s.data_inicial::date,
    s.data_final::date,
    EXTRACT(YEAR FROM s.data_inicial)::smallint,
    EXTRACT(MONTH FROM s.data_inicial)::smallint,
    (ARRAY['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho',
           'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro'])
        [EXTRACT(MONTH FROM s.data_inicial)::int],
    EXTRACT(QUARTER FROM s.data_inicial)::smallint,
    EXTRACT(WEEK FROM s.data_inicial + INTERVAL '1 day')::smallint,
    s.semana_atipica,
    s.motivo_atipico
FROM staging.precos_semanais AS s
ON CONFLICT (data_inicial) DO UPDATE SET
    semana_atipica = EXCLUDED.semana_atipica,
    motivo_atipico = EXCLUDED.motivo_atipico;

INSERT INTO gold.dim_localidade (uf_sigla, uf_nome, estado_anp, regiao, codigo_ibge)
SELECT DISTINCT
    s.uf_sigla,
    s.uf_nome,
    s.estado,
    s.regiao,
    s.codigo_ibge
FROM staging.precos_semanais AS s
ON CONFLICT (uf_sigla) DO UPDATE SET
    uf_nome = EXCLUDED.uf_nome,
    estado_anp = EXCLUDED.estado_anp,
    regiao = EXCLUDED.regiao,
    codigo_ibge = EXCLUDED.codigo_ibge;

INSERT INTO gold.dim_produto (produto, categoria, unidade_medida, primeira_coleta)
SELECT
    s.produto,
    CASE
        WHEN STARTS_WITH(s.produto, 'GASOLINA') THEN 'Gasolina'
        WHEN STARTS_WITH(s.produto, 'OLEO DIESEL') THEN 'Diesel'
        WHEN STARTS_WITH(s.produto, 'ETANOL') THEN 'Etanol'
        ELSE s.produto
    END,
    MAX(s.unidade_de_medida),
    MIN(s.data_inicial)::date
FROM staging.precos_semanais AS s
GROUP BY s.produto
ON CONFLICT (produto) DO UPDATE SET
    categoria = EXCLUDED.categoria,
    unidade_medida = EXCLUDED.unidade_medida,
    primeira_coleta = EXCLUDED.primeira_coleta;

INSERT INTO gold.fato_preco_semanal (
    sk_tempo, sk_localidade, sk_produto, numero_postos,
    preco_medio_revenda, preco_minimo_revenda, preco_maximo_revenda,
    desvio_padrao_revenda, coef_variacao_revenda, margem_media_revenda,
    preco_medio_distribuicao, preco_minimo_distribuicao, preco_maximo_distribuicao,
    desvio_padrao_distribuicao, coef_variacao_distribuicao, tem_distribuicao
)
SELECT
    t.sk_tempo,
    l.sk_localidade,
    p.sk_produto,
    s.numero_de_postos_pesquisados,
    s.preco_medio_revenda,
    s.preco_minimo_revenda,
    s.preco_maximo_revenda,
    s.desvio_padrao_revenda,
    s.coef_de_variacao_revenda,
    s.margem_media_revenda,
    s.preco_medio_distribuicao,
    s.preco_minimo_distribuicao,
    s.preco_maximo_distribuicao,
    s.desvio_padrao_distribuicao,
    s.coef_de_variacao_distribuicao,
    s.tem_distribuicao
FROM staging.precos_semanais AS s
JOIN gold.dim_tempo AS t ON t.data_inicial = s.data_inicial::date
JOIN gold.dim_localidade AS l ON l.uf_sigla = s.uf_sigla
JOIN gold.dim_produto AS p ON p.produto = s.produto
ON CONFLICT (sk_tempo, sk_localidade, sk_produto) DO UPDATE SET
    numero_postos = EXCLUDED.numero_postos,
    preco_medio_revenda = EXCLUDED.preco_medio_revenda,
    preco_minimo_revenda = EXCLUDED.preco_minimo_revenda,
    preco_maximo_revenda = EXCLUDED.preco_maximo_revenda,
    desvio_padrao_revenda = EXCLUDED.desvio_padrao_revenda,
    coef_variacao_revenda = EXCLUDED.coef_variacao_revenda,
    margem_media_revenda = EXCLUDED.margem_media_revenda,
    preco_medio_distribuicao = EXCLUDED.preco_medio_distribuicao,
    preco_minimo_distribuicao = EXCLUDED.preco_minimo_distribuicao,
    preco_maximo_distribuicao = EXCLUDED.preco_maximo_distribuicao,
    desvio_padrao_distribuicao = EXCLUDED.desvio_padrao_distribuicao,
    coef_variacao_distribuicao = EXCLUDED.coef_variacao_distribuicao,
    tem_distribuicao = EXCLUDED.tem_distribuicao
WHERE
    gold.fato_preco_semanal.preco_medio_revenda IS DISTINCT FROM EXCLUDED.preco_medio_revenda
    OR gold.fato_preco_semanal.numero_postos IS DISTINCT FROM EXCLUDED.numero_postos
    OR gold.fato_preco_semanal.preco_medio_distribuicao IS DISTINCT FROM EXCLUDED.preco_medio_distribuicao
    OR gold.fato_preco_semanal.margem_media_revenda IS DISTINCT FROM EXCLUDED.margem_media_revenda;