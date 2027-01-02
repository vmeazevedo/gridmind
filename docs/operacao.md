# Operação do GridMind

Execute os comandos na raiz do repositório. Os exemplos usam PowerShell. A instalação com Docker requer Docker Desktop em modo Linux ou Docker Engine com Compose v2.20+ e BuildKit. O primeiro build baixa o Python, o uv e os pacotes. Depois, a imagem pode consultar as bases locais sem acessar os portais.

## Subir e conferir

1. Execute `docker version` e confira se aparecem o cliente e o servidor. Em seguida, execute `docker compose version`.
2. Mantenha os padrões ou copie `.env.example` para `.env` se precisar trocar portas, diretório ou permissões. Confira a sintaxe com `docker compose --profile jobs config --quiet`.
3. Se `data/processed/aneel_mmgd.parquet` já existe, execute `docker compose up --build -d --wait`. Em uma cópia nova, rode o bloco abaixo.

```powershell
docker compose build api
docker compose run --rm jobs
docker compose up -d --wait --wait-timeout 120
docker compose ps
```

O job valida o Parquet processado existente. Se ele estiver ausente, transforma `data/raw/aneel_mmgd.parquet`. Se os dois arquivos estiverem ausentes, baixa a publicação da ANEEL e a processa. Para uma primeira carga sem rede, coloque o Parquet bruto oficial no caminho indicado. A opção `--refresh` força uma nova consulta ao portal.

Valide o funcionamento em três etapas. A primeira verifica a API, a segunda testa o acesso do dashboard à API e a última consulta a base de MMGD.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8501/health
Invoke-RestMethod http://127.0.0.1:8000/api/v1/analytics/national
Start-Process http://127.0.0.1:8501
```

Compare o campo `total_empreendimentos` da consulta nacional com a quantidade de registros impressa pelo job. Uma implantação vazia pode iniciar em **Fontes públicas**. A API informa HTTP 503 nas consultas que dependem de uma base indisponível.

## Configuração

O Compose lê `.env` na raiz. Para começar, use `Copy-Item .env.example .env` se o arquivo ainda não existir. Variáveis já definidas no terminal têm prioridade. Reaplique mudanças com `docker compose up -d --wait`.

| Variável | Padrão | Finalidade |
|---|---|---|
| `GRIDMIND_BIND_ADDRESS` | `127.0.0.1` | Interface do host que publica as duas portas |
| `GRIDMIND_API_PORT` | `8000` | Porta da API no host |
| `GRIDMIND_DASHBOARD_PORT` | `8501` | Porta do painel no host |
| `GRIDMIND_DATA_DIR` | `./data` | Diretório no host com `raw`, `processed` e `snapshots` |
| `GRIDMIND_UID`, `GRIDMIND_GID` | `1000`, `1000` | Usuário e grupo numéricos dos contêineres |
| `GRIDMIND_STORAGE_SECRET` | gerado no início | Chave de assinatura de sessão do NiceGUI |
| `GRIDMIND_TAG` | `local` | Tag da imagem compartilhada pelos três serviços |

No Windows, use caminhos relativos com barras normais, por exemplo `./data`. No Linux, crie os diretórios de dados e `logs/` com permissão de escrita para os jobs. Use `id -u` e `id -g` para obter os valores do proprietário. Ao trocar a pasta de dados, copie os snapshots desejados para a nova pasta.

As portas internas são fixas. O servidor NiceGUI acessa `http://api:8000` pela rede do Compose. Para abrir outra instância, use outro nome de projeto com `-p`, portas distintas e diretório de dados próprio.

### Uso em servidor

O aplicativo oferece acesso local por padrão. Para acesso remoto, mantenha as portas em loopback e coloque um proxy reverso autenticado com TLS na frente do painel. Encaminhe conexões WebSocket para o NiceGUI. Publique a API apenas se houver clientes externos autorizados. A chave de sessão não controla o acesso à API.

Para manter a mesma chave após a recriação do painel, gere uma com `python -c "import secrets; print(secrets.token_hex(32))"` e guarde o resultado em `GRIDMIND_STORAGE_SECRET` no ambiente do servidor. O arquivo `.env` é local e pode conter segredos. Use `config --quiet` para validar sem imprimi-los.

## Publicar e atualizar dados

O serviço `jobs` é executado sob demanda. Use um escritor por vez para cada base. Confira o espaço para a entrada, o arquivo em uso e a cópia temporária antes de atualizar.

| Objetivo | Comando |
|---|---|
| Revalidar a MMGD ou fazer a primeira carga | `docker compose run --rm jobs` |
| Atualizar a MMGD com dados da ANEEL | `docker compose run --rm jobs scripts.prepare_data --refresh` |
| Capturar o mês atual | `docker compose run --rm jobs scripts.snapshot_aneel` |
| Fixar uma referência diária | `docker compose run --rm jobs scripts.snapshot_aneel --month 2026-12-01` |
| Baixar a MMGD e registrar o dia uma vez | `docker compose run --rm jobs scripts.update_snapshot_aneel` |
| Atualizar o mercado livre | `docker compose run --rm jobs scripts.ingest_sector epe_market` |
| Atualizar as séries setoriais em lote | `docker compose run --rm jobs scripts.ingest_sector all` |

Os arquivos de entrada locais devem ficar sob a pasta de dados montada. Consulte os [exemplos por fonte](dados-e-api.md). O dashboard mantém parte das consultas em cache por até cinco minutos. Clique em **Atualizar dados** após uma carga. Se a primeira carga ocorreu com uma página aberta, recarregue o navegador para obter os novos filtros de MMGD.

O [procedimento de release](release-dados.md) reúne a atualização com validação por fonte, a auditoria offline e o agendamento. Uma carga avulsa pode trocar o arquivo e invalidar o hash registrado na última atualização consolidada.

## Preservar o histórico local

O Git ignora dados reais, manifestos, relatórios e logs. Antes de trocar de computador ou recriar o diretório de trabalho, faça uma cópia da pasta de dados. Para reproduzir uma referência, coloque o Parquet e o JSON de mesmo nome em `data/snapshots/aneel_mmgd/` e execute `docker compose run --rm jobs scripts.prepare_data --snapshot AAAA-MM`. O job confere o SHA-256 e substitui a base ativa após validar a captura.

## Atualização, backup e recuperação

1. Registre a revisão atual com `git rev-parse HEAD` e a imagem com `docker compose images`. Se quiser reusar a imagem anterior, dê a ela uma tag exclusiva antes do próximo build.
2. Pause as cargas. Copie para o backup os diretórios `processed/`, `snapshots/` e os manifestos JSON. Proteja o acesso ao bruto e ao arquivo de configuração. Guarde a revisão do código e os hashes dos dados junto ao backup.
3. Na revisão escolhida, defina uma tag por release, por exemplo `$env:GRIDMIND_TAG = git rev-parse --short HEAD`. Execute `docker compose up -d --build --wait` e repita a verificação inicial.
4. Para reverter a aplicação, escolha a tag local anterior com `GRIDMIND_TAG` e rode `docker compose up -d --no-build --wait`. Para reverter a MMGD, use a captura local verificada. Para as demais bases, restaure o Parquet correspondente do backup com os escritores parados.

`docker compose stop` pausa os serviços. `docker compose down` remove os contêineres e a rede do projeto. A pasta montada continua no host. Os jobs encerram após executar a tarefa. O status `unhealthy` orienta o diagnóstico e a política de reinício atua quando o processo termina.

## Diagnóstico

| Sintoma | Como conferir e agir |
|---|---|
| Erro de conexão com o Engine | Abra o Docker Desktop, selecione contêineres Linux e aguarde `docker version` mostrar o servidor. |
| Porta ocupada | Encerre a instância anterior ou altere as portas no `.env`. Ajuste as URLs de teste. |
| API ou dashboard indisponível | Use `docker compose ps` e `docker compose logs --tail 100 api dashboard`. Verifique primeiro o health check da API. |
| Consulta MMGD retorna 503 | Confira `GRIDMIND_DATA_DIR` e execute a preparação da base. Para Mercado livre, importe `epe_market`. |
| Fonte retorna 404 | Consulte `/api/v1/sources`, confirme o ID e faça a carga correspondente. |
| Falha no SHA-256 | Confira o par JSON/Parquet da mesma captura. Reponha ambos a partir de uma cópia íntegra. |
| Acesso negado ao gravar | Verifique o compartilhamento de diretórios no Docker Desktop ou UID/GID e permissões no Linux. |
| Timeout ou erro de rede no portal | Use o arquivo oficial local quando disponível. Verifique o código de saída e a última referência publicada. |

## Execução sem Docker

Se o Compose já estiver ativo, `python -m scripts.run_local` reconhece os dois serviços saudáveis e imprime os links. Para testar o código Python em paralelo, use outra dupla de portas na sessão do PowerShell com a venv ativa.

```powershell
$env:GRIDMIND_API_PORT = "8001"
$env:GRIDMIND_DASHBOARD_PORT = "8502"
python -m scripts.run_local
```

Abra [o painel local](http://127.0.0.1:8502) e encerre os processos desse terminal com `Ctrl+C`. As variáveis de porta também afetam o Compose nesse terminal. Para voltar aos padrões, execute `Remove-Item Env:GRIDMIND_API_PORT, Env:GRIDMIND_DASHBOARD_PORT`.

Na raiz do repositório, use os comandos de [desenvolvimento local](../README.md#desenvolvimento-local). Com o ambiente ativo, substitua `docker compose run --rm jobs` por `python -m` seguido do módulo, por exemplo `python -m scripts.ingest_sector ons`. Para executar separadamente:

```powershell
python -m uvicorn gridmind.api.app:app --reload
```

Em outro terminal, ative o mesmo ambiente e execute:

```powershell
$env:GRIDMIND_API_URL = "http://127.0.0.1:8000"
python -m gridmind.dashboard.app
```

O inicializador `python -m scripts.run_local` usa loopback e lê as duas portas do ambiente do terminal. O Compose carrega o arquivo `.env` automaticamente. Na execução Python direta, defina as variáveis no terminal. Os caminhos de dados relativos partem da raiz do repositório.
