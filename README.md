# Pipeline de Preços de Combustíveis – ANP

Pipeline de dados que coleta, trata, valida e modela a série histórica semanal de preços de combustíveis por estado, publicada pela ANP (Agência Nacional do Petróleo, Gás Natural e Biocombustíveis), e entrega os dados prontos para análise em um modelo estrela no PostgreSQL e em um painel no Power BI.

O projeto cobre o ciclo completo de engenharia de dados: ingestão automatizada, arquitetura em camadas (Bronze, Silver e Gold), regras de qualidade, carga idempotente, testes automatizados e monitoramento das execuções.

![Arquitetura do pipeline](docs/arquitetura.png)

---

## Destaques

- **117.396 registros** de preços semanais, de 30/12/2012 a 13/12/2026, para 27 UFs e 7 combustíveis.
- **Ingestão idempotente:** o arquivo da ANP é sempre publicado no mesmo endereço; um hash SHA-256 detecta se há dado novo, sem abrir a planilha.
- **10 regras de qualidade** avaliadas a cada execução (8 bloqueantes e 2 de alerta), com resultados gravados no banco.
- **Modelo estrela** no PostgreSQL com carga por UPSERT e **reconciliação** de linhas entre staging e fato.
- **Pipeline completo em cerca de 43 segundos**, do download ao modelo atualizado.
- **Painel em 3 páginas**, incluindo uma página de monitoramento da saúde do próprio pipeline.

---

## Tecnologias

| Camada | Ferramentas |
|---|---|
| Linguagem | Python 3.14 |
| Ingestão e transformação | requests, pandas, openpyxl, pyarrow (Parquet) |
| Banco de dados | PostgreSQL 18 em Docker (Docker Compose) |
| Conexão com o banco | SQLAlchemy, psycopg2 |
| Qualidade e testes | Regras próprias em Python, pytest |
| Visualização | Power BI Desktop (DAX) |
| Exploração | Jupyter Notebook, matplotlib |

---

## Arquitetura

| Camada | Onde fica | O que acontece |
|---|---|---|
| **Fonte** | Site da ANP | Planilha `.xlsx` com a série semanal por estado, substituída a cada atualização no mesmo endereço |
| **Bronze** | `data/bronze/` | Arquivo bruto, exatamente como foi baixado, com data e hora do download no nome |
| **Silver** | `data/silver/` | Dados limpos e tipados em Parquet: nulos tratados, unidades padronizadas, UFs, flags e semanas faltantes |
| **Gold** | PostgreSQL, schema `gold` | Modelo estrela (1 fato e 3 dimensões) e 5 views analíticas |
| **Controle** | PostgreSQL, schema `controle` | Registro de cada execução da ingestão e dos resultados das regras de qualidade |

### Fluxo de uma execução

1. Verifica se o banco está disponível (falha cedo, antes de baixar qualquer coisa).
2. Baixa o arquivo da ANP e calcula o hash SHA-256.
3. Se o hash for igual ao da última carga bem-sucedida, registra `SEM_ALTERACAO` e encerra.
4. Se for diferente, salva o arquivo na Bronze e registra `SUCESSO`.
5. Reconstrói a Silver a partir do arquivo mais recente.
6. Avalia as regras de qualidade. Se uma regra bloqueante falhar, o pipeline para e a Silver anterior é preservada.
7. Carrega a staging, atualiza dimensões e fato com UPSERT e recria as views.
8. Confere se a fato tem o mesmo número de linhas da staging (reconciliação).

Qualquer falha é registrada no log e na tabela de controle, e o processo termina com código de saída 1.

---

## Modelo de dados (camada Gold)

![Modelo estrela](docs/modelo_estrela.png)

**Grão da fato:** 1 linha = 1 semana × 1 UF × 1 produto.

| Tabela | Conteúdo |
|---|---|
| `fato_preco_semanal` | Preços de revenda e distribuição, número de postos, margem e coeficiente de variação |
| `dim_tempo` | Semana, ano, mês, trimestre e flags de semana atípica |
| `dim_localidade` | UF, sigla, região e código IBGE |
| `dim_produto` | Produto, categoria, unidade de medida e data da primeira coleta |

As dimensões usam chaves substitutas (`sk_`), e a fato tem chaves estrangeiras e restrições `CHECK` para preço e número de postos.

### Views analíticas

| View | Para que serve |
|---|---|
| `vw_evolucao_preco` | Preço semanal com variação semanal e em 12 meses (funções de janela) |
| `vw_etanol_vs_gasolina` | Razão etanol/gasolina por UF e se o etanol compensa (razão < 0,70) |
| `vw_dispersao_uf` | Ranking das UFs pela dispersão de preço entre postos |
| `vw_margem_revenda` | Margem média da revenda por ano, UF e produto (até ago/2020) |
| `vw_media_mensal` | Preço médio mensal por UF e produto |

As views atendem consultas SQL diretas. O Power BI consome o modelo estrela.

---

## Qualidade de dados

| Tipo | Regras |
|---|---|
| **Bloqueantes** (param o pipeline) | Preço médio positivo · mínimo ≤ médio ≤ máximo · postos > 0 · UF encontrada · produto conhecido · unidade conhecida · chave única · semana de 7 dias |
| **Alerta** (geram aviso) | Variação semanal acima de 15% · última semana com menos registros que a anterior |

Os resultados de cada execução ficam em `controle.qualidade_resultados`.

**Testes automatizados:** o pytest cobre as funções de limpeza (padronização de nomes, conversão de nulos, unidades, duplicatas, UFs, flags e semanas faltantes) e as regras de qualidade, com DataFrames pequenos montados à mão.

```bash
python -m pytest
```

---

## Problemas encontrados nos dados

A exploração (`notebooks/01_exploracao.ipynb`) revelou problemas que viraram regras do pipeline:

| Problema | Como o pipeline trata |
|---|---|
| Cabeçalho na linha 18, abaixo de título e observações | Detecta automaticamente a linha "DATA INICIAL", sem número fixo |
| 354.566 células com "-" no lugar de nulo, em 6 colunas | Converte "-" em nulo antes de converter para número |
| Mesma unidade escrita de dois jeitos (R$/13Kg e R$/13kg; R$/m³ e R$/m3) | Padroniza com um mapa de/para |
| 10 semanas sem dados, sendo uma (18/09/2022) sem explicação da ANP | Não interpola; registra as semanas faltantes com justificativa |
| Preços de distribuição e margem só até agosto de 2020 | Mantém nulos e cria a flag `tem_distribuicao` |
| Períodos com coleta diferente (amostra alternada em 2017, greve em 2018) | Mantém os dados e marca com `semana_atipica` e `motivo_atipico` |
| URL fixa, com o arquivo substituído a cada semana | Hash SHA-256 para detectar se há conteúdo novo |

O detalhamento de cada problema e das decisões de arquitetura está em [`docs/problemas_e_decisoes.md`](docs/problemas_e_decisoes.md). A descrição de cada coluna está em [`docs/dicionario_dados.md`](docs/dicionario_dados.md).

### Por que Parquet na Silver

| Arquivo | Linhas | Colunas | Tamanho |
|---|---|---|---|
| Planilha original da ANP (Bronze, `.xlsx`) | 117.220 | 18 | 12,8 MB |
| `precos_semanais.parquet` (Silver) | 117.220 | 26 | 2,1 MB |

O Parquet ocupa cerca de 6 vezes menos espaço, mesmo com 8 colunas a mais, e preserva os tipos das colunas. Medição feita com o arquivo baixado em 18/12/2026.

---

## Painel no Power BI

O painel importa o modelo estrela e calcula os indicadores com medidas DAX. O preço médio é **ponderado pelo número de postos pesquisados**, para que UFs com poucos postos não distorçam a média nacional.

**Visão geral:** preço atual, variação semanal e em 12 meses, evolução desde 2013 e ranking por UF.

![Visão geral](docs/painel_visao_geral.PNG)

**Etanol × gasolina:** em quais UFs o etanol compensa (custa menos de 70% da gasolina) e a evolução da razão ao longo do tempo.

![Etanol x gasolina](docs/painel_etanol_gasolina.PNG)

**Saúde do pipeline:** status da última execução, histórico de execuções, regras de qualidade e semanas sem pesquisa.

![Saúde do pipeline](docs/painel_saude_pipeline.PNG)

O arquivo do painel está em `powerbi/combustiveis.pbix`.

---

## Como executar

### Pré-requisitos

- Python 3.12 ou superior
- Docker Desktop
- Power BI Desktop (opcional, para o painel)

### Passo a passo

**1. Clonar o repositório e criar o ambiente virtual**

```bash
git clone https://github.com/Vitor-neia/pipeline-precos-combustivel-anp.git
cd pipeline-precos-combustivel-anp
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

**2. Configurar as variáveis de ambiente**

Copie o `.env.example` para `.env` e preencha usuário, senha, nome do banco e porta. Se já houver um PostgreSQL usando a porta 5432 no computador, use outra porta (por exemplo, 5433).

**3. Subir o PostgreSQL**

```bash
docker compose up -d
```

**4. Criar os schemas e as tabelas de controle**

Execute, nesta ordem, os arquivos `sql/01_schemas.sql`, `sql/02_tabelas_controle.sql` e `sql/03_tabela_qualidade.sql` no banco (pelo DBeaver ou pelo `psql`). As tabelas da camada Gold são criadas pelo próprio pipeline.

**5. Rodar o pipeline**

```bash
python -m src.main            # execução normal
python -m src.main --forcar   # reprocessa Silver e Gold mesmo sem dado novo
```

Os comandos devem ser executados a partir da raiz do projeto.

**6. Agendar a execução semanal (Windows)**

Dê dois cliques em `agendar_pipeline.bat`. Ele cria no Agendador de Tarefas a tarefa "Pipeline Combustiveis ANP", que roda todo sábado às 10h (ou assim que o computador for ligado, se o horário for perdido). A tarefa chama o `executar_pipeline.bat`, que ativa o ambiente virtual, roda o pipeline e grava a saída em `logs/agendador.log`. O Docker Desktop precisa estar configurado para iniciar com o Windows.

---

## Estrutura do projeto

```
pipeline-precos-combustivel-anp/
├── data/
│   ├── bronze/              # arquivos brutos da ANP (não versionados)
│   ├── silver/              # Parquet tratado (não versionado)
│   └── referencia/ufs.csv   # tabela fixa de UFs
├── docs/                    # dicionário, decisões, diagramas e prints
├── notebooks/               # exploração e testes de limpeza
├── powerbi/                 # painel .pbix
├── sql/                     # schemas, tabelas, carga da Gold e views
├── src/
│   ├── ingestao/            # download, hash e controle de execuções
│   ├── transformacao/       # limpeza e camada Silver
│   ├── qualidade/           # regras e validação
│   ├── carga/               # camada Gold
│   ├── config.py            # configuração central
│   ├── banco.py             # conexão com o PostgreSQL
│   ├── log.py               # configuração de logs
│   └── main.py              # ponto de entrada do pipeline
├── tests/                   # testes com pytest
├── agendar_pipeline.bat     # cria a tarefa semanal no Windows
├── executar_pipeline.bat    # chamado pelo Agendador de Tarefas
├── docker-compose.yml
└── requirements.txt
```

---

## Limitações conhecidas

- **Dados agregados por estado:** a série usada traz médias por UF, sem detalhe por município ou posto.
- **Atualização manual do painel:** o Power BI precisa do botão Atualizar; a atualização agendada exigiria Power BI Service e gateway.
- **Execução local:** o agendamento depende do computador e do Docker estarem ligados no horário programado.

## Próximos passos

- Migrar a orquestração para o Prefect, com retentativas automáticas e painel de execuções.
- Incluir a série de preços por posto e reconciliar as médias calculadas com as publicadas pela ANP.
- Incluir os dados de vendas de combustíveis por UF.
- Levar as transformações SQL para o dbt.

---

## Autor

**Vitor Augusto Neias** · Tecnólogo em Ciência de Dados (Fatec Ourinhos, em andamento)

[GitHub](https://github.com/Vitor-neia) · [Portfólio](https://vitorneiadata.com.br)

Fonte dos dados: ANP – Levantamento de Preços de Combustíveis.
