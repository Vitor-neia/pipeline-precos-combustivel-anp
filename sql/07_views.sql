CREATE OR REPLACE VIEW gold.vw_evolucao_preco AS
SELECT
    t.data_inicial,
    t.ano,
    t.mes,
    t.semana_atipica,
    l.uf_sigla,
    l.uf_nome,
    l.regiao,
    p.produto,
    p.categoria,
    p.unidade_medida,
    f.numero_postos,
    f.preco_medio_revenda,
    f.preco_medio_revenda
        / LAG(f.preco_medio_revenda) OVER janela - 1 AS variacao_semanal,
    f.preco_medio_revenda / a.preco_medio_revenda - 1 AS variacao_12_meses
FROM gold.fato_preco_semanal AS f
JOIN gold.dim_tempo AS t ON t.sk_tempo = f.sk_tempo
JOIN gold.dim_localidade AS l ON l.sk_localidade = f.sk_localidade
JOIN gold.dim_produto AS p ON p.sk_produto = f.sk_produto
LEFT JOIN gold.dim_tempo AS t_ano ON t_ano.data_inicial = t.data_inicial - 364
LEFT JOIN gold.fato_preco_semanal AS a
    ON a.sk_tempo = t_ano.sk_tempo
   AND a.sk_localidade = f.sk_localidade
   AND a.sk_produto = f.sk_produto
WINDOW janela AS (PARTITION BY f.sk_localidade, f.sk_produto ORDER BY t.data_inicial);


CREATE OR REPLACE VIEW gold.vw_etanol_vs_gasolina AS
SELECT
    t.data_inicial,
    t.ano,
    l.uf_sigla,
    l.uf_nome,
    l.regiao,
    e.preco_medio_revenda AS preco_etanol,
    g.preco_medio_revenda AS preco_gasolina,
    e.preco_medio_revenda / g.preco_medio_revenda AS razao_etanol_gasolina,
    e.preco_medio_revenda / g.preco_medio_revenda < 0.7 AS compensa_etanol
FROM gold.fato_preco_semanal AS e
JOIN gold.dim_produto AS pe ON pe.sk_produto = e.sk_produto AND pe.produto = 'ETANOL HIDRATADO'
JOIN gold.fato_preco_semanal AS g
    ON g.sk_tempo = e.sk_tempo AND g.sk_localidade = e.sk_localidade
JOIN gold.dim_produto AS pg ON pg.sk_produto = g.sk_produto AND pg.produto = 'GASOLINA COMUM'
JOIN gold.dim_tempo AS t ON t.sk_tempo = e.sk_tempo
JOIN gold.dim_localidade AS l ON l.sk_localidade = e.sk_localidade;

CREATE OR REPLACE VIEW gold.vw_dispersao_uf AS
SELECT
    l.uf_sigla,
    l.uf_nome,
    p.produto,
    ROUND(AVG(f.coef_variacao_revenda), 4) AS coef_variacao_medio,
    RANK() OVER (PARTITION BY p.produto ORDER BY AVG(f.coef_variacao_revenda) DESC) AS ranking_dispersao
FROM gold.fato_preco_semanal AS f
JOIN gold.dim_localidade AS l ON l.sk_localidade = f.sk_localidade
JOIN gold.dim_produto AS p ON p.sk_produto = f.sk_produto
GROUP BY l.uf_sigla, l.uf_nome, p.produto;

CREATE OR REPLACE VIEW gold.vw_margem_revenda AS
SELECT
    t.ano,
    l.uf_sigla,
    l.regiao,
    p.produto,
    ROUND(AVG(f.margem_media_revenda), 4) AS margem_media,
    ROUND(AVG(f.margem_media_revenda / f.preco_medio_revenda), 4) AS margem_percentual
FROM gold.fato_preco_semanal AS f
JOIN gold.dim_tempo AS t ON t.sk_tempo = f.sk_tempo
JOIN gold.dim_localidade AS l ON l.sk_localidade = f.sk_localidade
JOIN gold.dim_produto AS p ON p.sk_produto = f.sk_produto
WHERE f.margem_media_revenda IS NOT NULL
GROUP BY t.ano, l.uf_sigla, l.regiao, p.produto;

CREATE OR REPLACE VIEW gold.vw_media_mensal AS
SELECT
    DATE_TRUNC('month', t.data_inicial)::date AS mes_referencia,
    l.uf_sigla,
    p.produto,
    ROUND(AVG(f.preco_medio_revenda), 3) AS preco_medio,
    COUNT(*) AS semanas_no_mes
FROM gold.fato_preco_semanal AS f
JOIN gold.dim_tempo AS t ON t.sk_tempo = f.sk_tempo
JOIN gold.dim_localidade AS l ON l.sk_localidade = f.sk_localidade
JOIN gold.dim_produto AS p ON p.sk_produto = f.sk_produto
GROUP BY DATE_TRUNC('month', t.data_inicial), l.uf_sigla, p.produto;

