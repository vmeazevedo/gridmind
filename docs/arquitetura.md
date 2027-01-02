# Arquitetura do GridMind

O GridMind separa a aquisição das bases públicas da consulta interativa. Cada carga publica arquivos locais. Quando alguém abre o painel, o servidor do NiceGUI solicita os indicadores à API, que lê os Parquets com DuckDB.

```mermaid
flowchart LR
    browser[Navegador] -->|HTTP e WebSocket · 8501| dashboard[NiceGUI]
    dashboard -->|HTTP · api:8000| api[FastAPI]
    client[Cliente REST] -->|HTTP · 8000| api
    api --> analytics[Serviços, indicadores e qualidade]
    analytics --> duck[DuckDB]
    duck -->|Leitura| processed[(Parquet processado)]
    duck -->|Leitura| snapshots[(Snapshots)]
    official[ANEEL, EPE, ONS, CCEE] -->|HTTPS| jobs[Jobs Python]
    files[Arquivos oficiais locais] --> jobs
    jobs -->|Validação e publicação| processed
    jobs -->|Captura e SHA-256| snapshots
```

## Fronteiras de execução

| Componente | Responsabilidade | Onde alterar |
|---|---|---|
| Dashboard | Navegação, filtros, cache em memória, formatação pt-BR e gráficos | [app.py](../src/gridmind/dashboard/app.py) e [client.py](../src/gridmind/dashboard/client.py) |
| API | Contratos HTTP, validação dos parâmetros e códigos de erro | [app.py](../src/gridmind/api/app.py) e [rotas](../src/gridmind/api/routes/) |
| Serviços e consultas | Aplicação de filtros, SQL parametrizado e conexões DuckDB | [services](../src/gridmind/services/), [query](../src/gridmind/query/) e [analytics](../src/gridmind/analytics/) |
| Qualidade | Integridade da base de MMGD e consistência das séries de mercado | [quality](../src/gridmind/quality/) e [free_market.py](../src/gridmind/analytics/free_market.py) |
| Cargas | Download, leitura de CSV/XLSX, transformação, validação e snapshots | [scripts](../scripts/), [ingestion](../src/gridmind/ingestion/) e [transformation](../src/gridmind/transformation/) |

O dashboard faz as chamadas HTTP no servidor. O navegador chega ao NiceGUI pelo endereço publicado no host. Apenas o contêiner do dashboard precisa resolver o nome interno `api`. O dashboard depende do primeiro health check bem-sucedido da API. A API consegue iniciar com a pasta de dados vazia. A disponibilidade de cada série é verificada na consulta correspondente.

## Organização dos arquivos

| Diretório no host | Conteúdo | Ciclo de vida |
|---|---|---|
| `data/raw/` | Parquet bruto de MMGD e publicações locais autorizadas | Entrada da transformação ou de uma reimportação |
| `data/processed/` | `aneel_mmgd.parquet`, `epe_market.parquet` e um Parquet por fonte | Versão atual publicada para consulta |
| `data/snapshots/aneel_mmgd/` | Cópias integrais e manifestos JSON mensais ou diários | Série histórica e restauração |
| `logs/` | Log do job diário da ANEEL | Operação e diagnóstico |

O DuckDB abre conexões locais por operação. A persistência fica nos Parquets. O dashboard mantém o cache por processo e o descarrega ao atualizar os dados. A API lê a pasta montada em modo somente leitura. O dashboard acessa os dados por HTTP. O perfil `jobs` monta os diretórios para escrita.

## Como uma atualização chega ao painel

1. **MMGD**. A preparação pode reutilizar um arquivo processado, transformar o bruto da ANEEL ou publicar uma captura escolhida. No download, a entrada é gravada em blocos e verificada pelo DuckDB. A transformação seleciona as colunas analíticas e grava um Parquet comprimido.
2. **Validação**. A preparação confere a quantidade de linhas, a unicidade dos códigos e as colunas sensíveis. Na restauração, compara o SHA-256 com o manifesto. O arquivo candidato é produzido em um diretório temporário no mesmo sistema de arquivos do destino. A troca do processado ocorre após a validação.
3. **Séries setoriais**. O importador lê cada publicação e confere chaves, valores e estrutura antes de trocar o arquivo daquela série. A EPE usa a mesma planilha para consumo nacional e mercado livre no lote `all`. Cada base tem publicação independente. Um erro em outra fonte pode deixar datas de atualização diferentes.
4. **Consulta**. O cliente pede um recorte à API. A camada analítica abre o Parquet, aplica os filtros da família correspondente e devolve os indicadores. O navegador recebe os componentes e gráficos do NiceGUI. O arredondamento de apresentação preserva a precisão usada nos cálculos.

O [guia de dados](dados-e-api.md) detalha os denominadores. O histórico usa capturas observadas. Ao comparar arquivos de meses diferentes, uma mudança no cadastro pode alterar o estoque sem uma nova conexão física.

## Unidade de deploy

O [Dockerfile](../Dockerfile) fixa as imagens de Python e uv por digest. A etapa de dependências instala o conjunto de execução do [uv.lock](../uv.lock). A imagem final contém o ambiente, o código, os scripts e a licença. O [contexto de build](../.dockerignore) exclui as bases locais, ambientes virtuais e arquivos de configuração privados.

O [Compose](../compose.yaml) executa a mesma imagem com três comandos diferentes. Apenas a API declara o build. Os processos usam UID/GID configuráveis, sistema de arquivos raiz somente leitura e área temporária em memória. A rede padrão publica duas portas em loopback. A operação normal usa uma réplica do painel, uma da API e jobs pontuais.

Para reproduzir um resultado, registre a revisão Git, a imagem e a referência de cada conjunto de dados. Uma consulta ao portal em outra data pode trazer revisões. O snapshot com manifesto permite repetir uma referência de MMGD específica. Para reproduzir as outras fontes, preserve as entradas oficiais e os Parquets utilizados.

## Verificação automatizada

O [workflow de validação](../.github/workflows/validate.yml) executa os testes em Python 3.11 e verifica a inicialização pelo Compose em Linux. O teste de integração gera dois registros sintéticos no formato bruto da ANEEL com [uma fixture](../tests/fixtures/aneel.py), executa a transformação no serviço de jobs e confere a quantidade de empreendimentos e a potência nacional pela API. Esse fluxo funciona sem acesso ao portal e sem arquivos de produção no Git. Os serviços de teste são encerrados ao final do job.
