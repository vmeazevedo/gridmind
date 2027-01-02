# GridMind

<img width="1493" height="640" alt="logo" src="https://github.com/user-attachments/assets/3cc21a3d-3700-4664-8f5d-902177d74bc0" />

O GridMind reúne dados públicos do setor elétrico brasileiro em um painel e uma API. Consulte geração distribuída, concentração de mercado, consumo livre e cativo, preços e carga. Os cálculos usam DuckDB e arquivos Parquet locais.

## Início rápido com Docker Desktop

Use contêineres Linux e Docker Compose v2.20 ou superior. Abra o PowerShell na pasta que contém `compose.yaml`. A configuração padrão atende em `127.0.0.1`.

**Se já tem a base processada**, suba os dois serviços com um comando.

```powershell
docker compose up --build -d --wait
```

**Em uma cópia nova**, o job de preparação usa o Parquet bruto de `data/raw/` ou baixa a base da ANEEL quando necessário. Os dados e relatórios ficam no computador de cada instalação.

```powershell
docker compose build api
docker compose run --rm jobs
docker compose up -d --wait
```

Abra o [dashboard](http://127.0.0.1:8501) ou a [documentação da API](http://127.0.0.1:8000/docs). Confira os serviços com `docker compose ps`. Para encerrar, execute `docker compose down`. Os Parquets ficam em `data/` no computador.

## O que consultar

| Página | Pergunta que ela responde | Dados |
|---|---|---|
| Visão geral, Geração e Consumo | Onde estão os empreendimentos e qual a potência instalada? | ANEEL MMGD |
| Mercado e Geografia | Como as distribuidoras se posicionam em cada estado? | Participação, CR4, CR10 e HHI |
| Evolução temporal | Como o estoque mudou entre capturas? | Snapshots mensais e diários |
| Anomalias e Qualidade | Quais registros e séries precisam de conferência? | Extremos de potência, validações da MMGD e da EPE |
| Fontes públicas | Como evoluíram o PLD, a carga, o consumo e a potência fiscalizada? | CCEE, ONS, EPE e ANEEL SIGA |
| Mercado livre | Qual é a participação do mercado livre no consumo de cada UF? | EPE por mês, UF e ambiente de contratação |

As séries setoriais têm cargas independentes. Por exemplo, para habilitar **Mercado livre**, execute o comando abaixo e atualize o painel.

```powershell
docker compose run --rm jobs scripts.ingest_sector epe_market
```

## Atualização e qualidade dos dados

Para atualizar as cinco fontes e conferir os totais antes de publicar, execute `docker compose run --rm jobs scripts.refresh_data`. O [checklist de dados](docs/release-dados.md) traz o resultado por fonte, o agendamento diário, a importação de CSVs oficiais da CCEE e os critérios de bloqueio.

## Desenvolvimento local

Use Python 3.11 e uv. Na raiz do projeto, o primeiro comando instala as dependências registradas em [uv.lock](uv.lock). O último inicia a API, aguarda o health check e inicia o dashboard. Encerre os dois com `Ctrl+C`.

```powershell
uv sync --locked --extra dashboard --extra dev
uv run --no-sync python -m scripts.prepare_data
uv run --no-sync python -m scripts.run_local
```

Se o ambiente virtual já estiver ativo e atualizado, use `python -m scripts.run_local`. Para executar a suíte, use `uv run --no-sync python -m pytest -q`.

Quando o GridMind já está ativo nas duas portas, o comando mostra os links e encerra. Para trocar do Docker para o código local, execute `docker compose stop` e depois `python -m scripts.run_local`. Para usar os dois ao mesmo tempo, [escolha outras portas no PowerShell](docs/operacao.md#execução-sem-docker).

## Estrutura do repositório

| Caminho | Conteúdo |
|---|---|
| [src/gridmind/](src/gridmind/) | Código da API, dashboard, cargas e modelos analíticos |
| [scripts/](scripts/) | Comandos de execução, preparação, importação e snapshots |
| [scripts/analysis/](scripts/analysis/) | Relatórios de MMGD pelo terminal |
| [tests/](tests/) | Testes por área e dados sintéticos para a integração |
| [docs/](docs/) | Guias de operação, arquitetura e dados |
| [data/](data/) | Entrada, bases processadas e histórico local. O Git mantém apenas o diretório de montagem |
| [.github/workflows/](.github/workflows/) | Validação automática do Python e do Docker Compose |

Para consultar o resumo nacional pelo terminal, execute `docker compose run --rm jobs scripts.analysis.analyze_aneel`. Logs em `logs/` e relatórios em `reports/` são gerados localmente.

## Guias

- [Operação e deploy](docs/operacao.md) · instalação, configuração, atualização, backup, restauração e diagnóstico.
- [Arquitetura](docs/arquitetura.md) · serviços, rede, armazenamento, processamento e critérios de publicação.
- [Dados e API](docs/dados-e-api.md) · fontes, unidades, recortes, fórmulas, filtros e rotas.
- [Configuração de exemplo](.env.example) · portas, diretório de dados e parâmetros de execução.

## Licença

O código é disponibilizado sob a **MIT + No Claude License (MITNC-1.0)**, com restrições adicionais. Consulte a [licença](LICENSE) para conhecer os termos de uso.
