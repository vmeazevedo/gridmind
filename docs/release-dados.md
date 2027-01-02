# GridMind · Engenharia e qualidade dos dados

**Release bloqueada.** A CCEE recusou acesso ao catálogo e ao CSV com HTTP 403. A planilha e a resenha da EPE apresentam valores distintos para setembro de 2026. A conferência abrange os arquivos obtidos em 02/01/2027.

## Checklist

- [ ] **P0** Ingestão real das cinco fontes. MMGD, SIGA, ONS e EPE passaram. Falta processar o PLD real da CCEE.
- [ ] **P0** Conferência contra publicações oficiais. ONS conciliado. Falta esclarecer a diferença da EPE, concluir a conferência independente da ANEEL e obter a CCEE.
- [ ] **P0** Duplicidades e granularidade. SIGA corrigido. Falta conferir a chave mês e submercado na base real da CCEE.
- [x] **P0** Nulos e divisões da EPE. Indicadores exigem base positiva e finita. Zero no numerador com base válida continua valendo zero.
- [x] **P0** Consistência entre Brasil, UFs e segmentos, com indicação das somas incompletas.
- [x] **P1** Atualização automatizada com agendamento opcional.
- [x] **P1** Referência, horário UTC da ingestão e origem.
- [x] **P1** Até três tentativas de GET em falhas transitórias, com esperas de um e dois segundos. Downloads interrompidos recomeçam do primeiro byte.
- [x] **P1** Detecção de campos obrigatórios ausentes, cabeçalhos repetidos, alterações de abas, unidades e chaves.
- [x] **P1** Validação em diretório temporário, bloqueio de perda de histórico e recuperação em falhas de publicação.
- [x] **P1** Unidades e dimensões no catálogo. O processamento preserva a precisão da fonte e o painel exibe medidas com duas casas decimais.
- [x] **P1** Relatório consolidado por execução, incluindo fontes indisponíveis.
- [x] **P2** Catálogo e linhagem por arquivo. Os manifestos vinculam entradas e saídas por SHA-256.

## Operação

Na raiz do projeto, com o Docker Desktop em execução, construa a imagem e rode uma atualização.

```powershell
docker compose build api
docker compose run --rm jobs scripts.refresh_data
```

Para conferir as bases locais e os hashes registrados, execute a auditoria offline.

```powershell
docker compose run --rm jobs scripts.refresh_data --audit-only
Get-Content -Raw -Encoding UTF8 data/quality/audit.json | ConvertFrom-Json | Select-Object -ExpandProperty sources
```

Para ativar o agendamento, use o perfil opcional. O primeiro ciclo começa ao iniciar o contêiner e o seguinte ocorre 24 horas após o término. Use um processo de atualização por diretório de dados. Para interromper, execute `docker compose --profile scheduler stop scheduler`.

```powershell
docker compose --profile scheduler up -d scheduler
docker compose logs -f scheduler
```

Se o catálogo estiver indisponível, coloque todos os CSVs anuais oficiais da CCEE em `data/raw/ccee/`. O comando abaixo usa os CSVs para a CCEE e consulta os demais portais. Inclua todo o histórico desejado, preservando os meses já publicados.

```powershell
$arquivos = @(Get-ChildItem data/raw/ccee -Filter *.csv -File | ForEach-Object { "data/raw/ccee/$($_.Name)" })
docker compose run --rm jobs scripts.refresh_data --ccee-files @arquivos
```

Cada execução avulsa retorna código 1 quando alguma fonte falha. O job continua com as demais. Em `data/quality/`, o arquivo `refresh.json` registra a tentativa mais recente e `audit.json` registra a auditoria da base ativa. Os manifestos `<fonte>.json` identificam a última publicação bem-sucedida de cada fonte. O campo `reference` identifica a data da captura ou o mês mais recente. Na EPE, `market.reference` identifica a última competência das abas de mercado. O campo `ingested_at` usa UTC. Os hashes em `inputs` e `outputs` identificam a versão de cada arquivo.

A troca é atômica por arquivo. Se uma substituição falhar, o job restaura os arquivos já substituídos daquela fonte. Após interrupção abrupta em uma publicação com vários arquivos, confira os hashes com a auditoria antes de retomar o consumo. Preserve os manifestos junto aos Parquets no backup.

## Catálogo e evidências

| Origem | Granularidade e cálculo | Resultado |
|---|---|---|
| [ANEEL MMGD](https://dadosabertos.aneel.gov.br/dataset/relacao-de-empreendimentos-de-geracao-distribuida) | Um empreendimento por captura. Somar a potência em kW e dividir por 1.000 para MW. | 01/01/2027, 4.946.257 códigos únicos, 57.459,77 MW. Os nove agrupamentos da API fecharam em contagem e potência. |
| [ANEEL SIGA](https://dadosabertos.aneel.gov.br/dataset/siga-sistema-de-informacoes-de-geracao-da-aneel) | Usinas em operação por data e CEG. Somar a potência fiscalizada em kW uma vez por CEG na UF principal. Rejeitar conflito de potência ou UF. | 01/01/2027, 22.857 linhas em operação e 22.853 códigos. Quatro repetições acrescentavam 49,40 MW. Total corrigido de 221.328,23 MW. |
| [ONS](https://dados.ons.org.br/dataset/carga-mensal) | Mês e subsistema. Somar os quatro subsistemas para obter o SIN em MW médios. | 321 meses e 1.284 observações. Setembro de 2026 fechou em 84.020,76 MW médios. O [boletim mensal](https://www.ons.org.br/AcervoDigitalDocumentosEPublicacoes/BoletimMensalCarga_Setembro26.pdf) publicou 84.021 na precisão inteira. |
| [EPE por classe](https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/consumo-de-energia-eletrica) | Mês e classe em MWh. Comparar a soma das quatro classes com o total publicado. | 275 meses até novembro de 2026. As classes fecharam com o total em todos os meses. |
| EPE por ambiente | Mês e UF. Comparar livre + cativo com o total e somar somente as 27 UFs para conferir BR. | 274 meses até outubro de 2026, 7.672 linhas. As duas abas nacionais coincidiram nos 274 meses comuns. |
| [CCEE](https://dadosabertos.ccee.org.br/dataset/pld_media_mensal) | Mês e submercado em R$/MWh. Quatro preços por mês. | CSV sintético testado. Validação real pendente. |

A conferência da MMGD inclui UF, modalidade, classe, fonte, distribuidora e quatro cruzamentos, com tolerância absoluta de 0,00001 MW. Em SP, o arquivo bruto e o processado apresentaram 803.683 empreendimentos e 7.549,12 MW. A auditoria registrou sete regras com alerta e nenhuma com erro.

Na EPE, 984 linhas têm campos ausentes, 26 apresentam contagens fracionárias e 28 mostram consumo positivo com zero consumidores no segmento. Em 542 combinações de mês e indicador faltaram valores estaduais para conferir a soma. As somas estaduais completas e o balanço entre ambientes fecharam dentro da tolerância de 0,01 na unidade de origem.

A [resenha da EPE de outubro, base setembro de 2026](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-153/topico-803/Resenha%20Mensal%20-%20Outubro%202026%20%28base%20Setembro%29.pdf) informa 48.184 GWh de consumo e participação livre de 45,5%. A planilha consultada registra 48.271,31 GWh e 45,63%. A diferença de 87,31 GWh excede o arredondamento da publicação. Confirmar a versão de referência com a EPE antes de liberar a comparação.
