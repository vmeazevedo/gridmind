# Dados e API

O [Swagger UI](http://127.0.0.1:8000/docs) permite executar as consultas. A API também publica [ReDoc](http://127.0.0.1:8000/redoc) e o [contrato OpenAPI](http://127.0.0.1:8000/openapi.json). As rotas abaixo usam GET.

## Fontes, periodicidade e unidades

| ID de carga | Publicação | Recorte |
|---|---|---|
| MMGD | [ANEEL · Geração distribuída](https://dadosabertos.aneel.gov.br/dataset/relacao-de-empreendimentos-de-geracao-distribuida) | Empreendimentos, potência instalada, distribuidora, modalidade, fonte e classe de consumo |
| `ccee` | [CCEE · PLD](https://dadosabertos.ccee.org.br/dataset/pld_media_mensal) | Preço médio mensal por submercado em R$/MWh |
| `ons` | [ONS · Carga mensal](https://dados.ons.org.br/dataset/carga-mensal) | Carga em MW médios por subsistema. O importador ignora linhas com carga zero |
| `epe` | [EPE · Consumo](https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/consumo-de-energia-eletrica) | Total nacional mensal em MWh e quatro classes. O total inclui as classes |
| `epe_market` | [EPE · Consumo por ambiente](https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/consumo-de-energia-eletrica) | Consumo e estoque de consumidores por UF e Brasil, no ambiente livre e cativo |
| `aneel_siga` | [ANEEL · SIGA](https://dadosabertos.aneel.gov.br/dataset/siga-sistema-de-informacoes-de-geracao-da-aneel) | Potência fiscalizada em kW de usinas em operação por UF principal na data da publicação |

**Fontes públicas** exibe `ccee`, `ons`, `epe` e `aneel_siga`. **Mercado livre** tem uma série própria. As datas de referência mensais usam o primeiro dia do mês. As datas de importação informam quando o arquivo foi produzido. Um asterisco no ano da planilha da EPE identifica uma referência preliminar.

## Importar dados setoriais

```powershell
docker compose run --rm jobs scripts.ingest_sector ons
docker compose run --rm jobs scripts.ingest_sector aneel_siga
docker compose run --rm jobs scripts.ingest_sector epe
docker compose run --rm jobs scripts.ingest_sector epe_market
docker compose run --rm jobs scripts.ingest_sector ccee
```

Para usar arquivos locais, coloque-os em `data/raw/` e informe os nomes conforme aparecem dentro do contêiner.

```powershell
docker compose run --rm jobs scripts.ingest_sector epe_market --files data/raw/consumo_epe.xlsx
docker compose run --rm jobs scripts.ingest_sector ccee --files data/raw/pld_media_mensal_2025.csv data/raw/pld_media_mensal_2026.csv
```

O argumento `--files` aceita uma fonte por execução. Cada carga bem-sucedida substitui a série daquela fonte. Inclua todos os anos desejados da CCEE. O catálogo automático busca os CSVs históricos. Em caso de HTTP 403, utilize os arquivos oficiais obtidos por acesso autorizado. ONS e SIGA também aceitam CSV local.

O lote `all` tenta todas as fontes, mantém o arquivo anterior de cada importação que falhar e retorna código 1 se houver falhas. Para saber o que está disponível, use `/api/v1/sources` e consulte a referência da série. A futura integração Open Energy depende de consentimento e disponibilidade das APIs.

## Mercado livre

```text
GET /api/v1/analytics/free-market?uf=SP&period=2025-01&months=24
GET /api/v1/quality/free-market
```

O território padrão é `BR`. A referência padrão é o último mês disponível nas cinco abas por UF. A janela aceita de 1 a 120 observações e começa em 24. A resposta inclui a série do território e o comparativo das 27 UFs na referência escolhida. O painel permite limitar a tabela à região.

- **Participação no consumo** = consumo livre dividido pelo consumo total publicado, em porcentagem.
- **Participação nos consumidores** = consumidores livres divididos pela soma de livres e cativos, em porcentagem.
- **Consumo médio** = MWh do segmento no mês divididos pelo número de consumidores do segmento.
- **Saldo mensal e anual** = diferença entre o estoque de consumidores livres e o do mês anterior ou do mesmo mês do ano anterior. O saldo inclui entradas e saídas e não identifica migrações individuais.
- **Variação anual** compara meses equivalentes. A participação varia em pontos percentuais e o consumo varia em porcentagem sobre o valor do ano anterior.

Campos ausentes ou denominadores zerados resultam em indicadores nulos. A página **Qualidade** apresenta contagens e exemplos de campos ausentes, divergência no balanço, contagens fracionárias, consumo positivo com zero consumidores, divergência entre somas estaduais e totais nacionais e lacunas no calendário.

## Referência de consultas

| Rota | Uso |
|---|---|
| `/health` | Estado da API. O painel tem um endpoint homônimo na porta 8501 |
| `/api/v1/sources` | Catálogo com unidade, origem e disponibilidade local |
| `/api/v1/sources/{source}?periods=12` | Últimas 1 a 120 referências, com todas as categorias e horário de importação em UTC. ID inválido ou ausente retorna 404 |
| `/api/v1/quality` | Avaliação integral da MMGD |
| `/api/v1/quality/free-market` | Verificação da série histórica da EPE |

Para as rotas abaixo, use o prefixo `/api/v1/analytics/`.

| Caminho | Consulta |
|---|---|
| `filters`, `national`, `states` | Opções de filtro e totais nacional e estaduais |
| `modalities`, `states/modalities` | Modalidades por território |
| `distributors`, `distributors/modalities` | Distribuidoras e modalidades |
| `energy-sources` | Fontes de geração |
| `consumption-classes`, `consumption-classes/modalities`, `states/consumption-classes` | Classes de consumo e cruzamentos |
| `market-concentration`, `market-intelligence` | CR4, CR10, HHI, participações e perfis estaduais |
| `geography`, `temporal` | Recortes geográficos e evolução entre capturas |
| `power-outliers` | Extremos de potência por grupo, com método log-IQR |
| `free-market` | Consumo, consumidores e participação do mercado livre |

Nas rotas de MMGD com filtros, repita o parâmetro para selecionar mais de uma opção. Os valores da mesma dimensão são combinados por OU. Dimensões diferentes são combinadas por E. As opções são `ufs`, `modalidades`, `classes_consumo` e `distribuidoras`.

```powershell
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/analytics/national?ufs=SP&ufs=RJ'
Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/analytics/free-market?uf=SP&months=12'
```

A evolução temporal compara capturas integrais. Os relatórios de qualidade avaliam a série ou base completa de cada fonte. O dashboard exibe medidas no padrão brasileiro com duas casas e mantém a precisão da API para os cálculos.
