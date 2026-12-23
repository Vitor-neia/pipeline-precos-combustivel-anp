# Problemas Encontrados e Decisões Tomadas

Registro das inconsistências encontradas na exploração (notebooks/01_exploracao.ipynb)
e de como o pipeline trata cada uma.

| ID | Problema | Camada | Status |
|---|---|---|---|
| P01 | Cabeçalho não está na primeira linha | Bronze → Silver | Decidido |
| P02 | Valores ausentes representados por '-' | Silver | Decidido |
| P03 | Unidades de medida duplicadas | Silver | Decidido |
| P04 | Semanas faltantes na série | Silver | Decidido |
| P05 | Nem toda semana tem todos os estados e produtos | Silver | Decidido |
| P06 | Valores extremos (2020, 2022) | Silver | Decidido |
| P07 | Amostragem alternada em 2017 (Grupos A/B) | Silver | Decidido |
| P08 | Nomes de colunas com acento e espaços | Silver | Decidido |
| P09 | URL fixa, com o arquivo substituído a cada atualização | Bronze | Implementado |

---

## P01 – Cabeçalho não está na primeira linha
**Evidência:** As linhas 0–16 têm título do relatório e observações da ANP. O cabeçalho real está na linha 17.
**Impacto:** Com `read_excel` padrão, as colunas e os tipos saem errados.
**Decisão:** Detectar automaticamente a linha que contém "DATA INICIAL" em vez de fixar `header=17`.
**Alternativa descartada:** `header=17` fixo. Quebra se a ANP mudar o layout do arquivo.

## P02 – Ausentes representados por '-'
**Evidência:** 0 nulos, mas 354.566 células com '-' em 6 colunas (margem e distribuição).
**Impacto:** Essas colunas são lidas como texto e não dá para calcular nada com elas.
**Decisão:** Na Silver, trocar '-' por NULL e depois converter para numérico.
**Alternativa descartada:** Preencher com 0. Distorce médias e margens.

## P03 – Unidades de medida duplicadas
**Evidência:** 5 valores distintos, mas só 3 unidades reais: R$/13Kg e R$/13kg são a mesma, assim como R$/m3 e R$/m³. A grafia mudou na semana de 02/08/2020.
**Impacto:** Sem padronizar, GLP e GNV ficam divididos em duas unidades.
**Decisão:** Padronizar na Silver com um mapa de/para: R$/13Kg → R$/13kg e R$/m³ → R$/m3.

## P04 – Semanas faltantes na série
**Evidência:** 10 semanas ausentes: 16/08/2015 (fim de contrato), 8 semanas de 23/08 a 11/10/2020 (pesquisa suspensa) e 18/09/2022 (sem explicação no arquivo da ANP).
**Decisão:** Não preencher nem interpolar. As lacunas de 2015 e 2020 são documentadas pela ANP; a de 2022 fica registrada como lacuna conhecida, de causa não identificada.
**Alternativa descartada:** Interpolação. Criaria preços que nunca foram medidos.

## P05 – Nem toda semana tem todos os estados e produtos
**Evidência:** 141 a 181 linhas por semana (o máximo teórico é 189). GASOLINA ADITIVADA só existe desde 18/10/2020. O Acre não tem GNV.
**Decisão:** Tratar como "produto não pesquisado", não como erro. Não gerar linhas vazias.

## P06 – Valores extremos (2020, 2022)
**Evidência:** Queda em 2020 (pandemia) e pico em meados de 2022 (cerca de R$ 7,40 no PR).
**Decisão:** Manter. São eventos reais, não outliers.

## P07 – Amostragem alternada em 2017 (Grupos A/B)
**Evidência:** Observação da ANP: entre 30/7/17 e 30/12/17, municípios alternados a cada semana.
**Decisão:** Manter os dados e documentar que, nesse período, comparar semanas seguidas exige cuidado.

## P08 – Nomes de colunas com acento e espaços
**Decisão:** Renomear para snake_case sem acento na Silver (ver dicionário de dados).

## P09 – URL fixa, com o arquivo substituído a cada atualização
**Evidência:** A ANP publica a série semanal sempre no mesmo endereço, substituindo o arquivo inteiro a cada atualização. O nome e a URL não mudam, então não indicam se há dados novos.
**Decisão:** A cada execução, o pipeline baixa o arquivo, calcula o hash SHA-256 do conteúdo e compara com o hash da última ingestão bem-sucedida, registrada em `controle.ingestao_execucoes`.

- Hash igual → status `SEM_ALTERACAO`, nada é salvo.
- Hash diferente → o arquivo é salvo em `data/bronze/` com a data e a hora do download no nome e o status é `SUCESSO`.

**Por quê:** evita processar e armazenar arquivos repetidos sem precisar abrir a planilha, e torna o pipeline idempotente (rodar várias vezes na mesma semana não gera duplicidade).


### Formato Parquet na camada Silver

**Contexto:** a ANP disponibiliza os dados em .xlsx, um formato pesado, lento para ler e que não guarda os tipos das colunas de forma confiável (os preços chegaram como texto por causa do "-").

**Decisão:** a camada Silver é gravada em Parquet.

**Por quê:**
- A planilha original tem 12,8 MB; o mesmo conteúdo em Parquet, já tratado e com 26 colunas (contra 18 do original), ocupa 2,1 MB, cerca de 6 vezes menor.
- O Parquet preserva os tipos (datas, decimais, inteiros, booleanos), então quem lê a Silver não precisa converter nada de novo.
- A leitura é muito mais rápida que a do .xlsx, o que acelera as etapas seguintes do pipeline.

### Marcar períodos atípicos em vez de removê-los

**Contexto:** a ANP informa períodos em que a coleta foi feita em condições diferentes: amostra alternada entre Grupos A e B (30/07 a 30/12/2017) e greve dos caminhoneiros (27/05 a 02/06/2018).

**Decisão:** essas linhas permanecem na base, com as colunas `semana_atipica` (verdadeiro/falso) e `motivo_atipico`.

**Por quê:** os dados são reais, apenas coletados de forma diferente. Remover é uma decisão irreversível; marcar permite que cada análise escolha incluir ou excluir esses períodos. O mesmo vale para `tem_distribuicao`, que indica as linhas com preço de distribuição (disponível só até agosto de 2020).

### Reconstrução completa da Silver a cada execução

**Contexto:** a ANP republica o arquivo com o histórico completo a cada atualização, e não apenas a semana nova.

**Decisão:** a cada execução, a Silver é recriada inteira a partir do arquivo mais recente da Bronze, sobrescrevendo o Parquet anterior.

**Por quê:** é a abordagem mais simples e segura para essa fonte: qualquer correção que a ANP faça em semanas antigas é incorporada automaticamente, e não há risco de duplicar linhas. A carga incremental fica para a camada Gold (Fase 6), onde o banco precisa receber só as semanas novas.

### Regras de qualidade bloqueantes e de alerta

**Contexto:** o pipeline roda sem supervisão, e a ANP pode publicar dados incompletos, com nomes alterados ou valores incoerentes.

**Decisão:** a cada execução, 10 regras são avaliadas antes de gravar a Silver. As 8 bloqueantes (preço positivo, mínimo ≤ médio ≤ máximo, postos > 0, UF encontrada, produto e unidade conhecidos, chave única e semana de 7 dias) interrompem o pipeline se falharem. As 2 de alerta (variação semanal acima de 15% e última semana com menos registros) apenas geram aviso. Todos os resultados ficam registrados em `controle.qualidade_resultados`.

**Por quê:** dados errados que chegam ao painel são piores que dados atrasados. Com a validação antes da gravação, a Silver anterior é preservada quando os dados novos são reprovados.

### Consumo no Power BI pelo modelo estrela

**Contexto:** o painel precisa de filtros que funcionem entre páginas e de indicadores calculados (variação semanal, variação em 12 meses).

**Decisão:** o Power BI importa as tabelas do modelo estrela (fato e dimensões) com relacionamentos muitos-para-um e filtro em direção única. Os indicadores são medidas DAX. O preço médio é ponderado pelo número de postos pesquisados em cada UF. A view `vw_etanol_vs_gasolina` é importada e ligada às dimensões por `uf_sigla` e `data_inicial`.

**Por quê:** filtros nas dimensões propagam para todos os visuais; a média ponderada evita que UFs com poucos postos pesquisados distorçam a média nacional. Como a `dim_tempo` é semanal (não contínua), as medidas calculam as datas de comparação diretamente, sem funções de inteligência de tempo.

**Limitação:** a atualização do painel é manual (botão Atualizar), pois a atualização agendada exigiria Power BI Service e gateway.
