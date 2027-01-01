# Changelog

Todas as alterações notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/),
e este projeto adere ao [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [0.7.1] - 2027-01-01

### Alterado

- `antt_fetcher.lake` foi dividido por assunto nos módulos `lake_*`; os nomes continuam importáveis de `antt_fetcher.lake`, o logger é o mesmo e o que chega ao lake não muda.

## [0.7.0] - 2027-01-01

### Alterado

- **`sync --dry-run` e `pipeline --dry-run` passam a sair com erro quando a listagem da fonte falha, no todo ou em parte.** O resumo (e o `--summary-json`) conta e lista as falhas, com `status` `failed`. Antes, a falha parcial terminava com código 0. O `sync`, o `check` e o `list` mantêm os códigos de saída, os itens baixados e os pedidos à fonte.
- A linha de log de falha de descoberta passa a ser escrita pela `quantilica-cli` e começa por `antt:` (antes, `ANTT:`); o `list` deixa de escrevê-la.
- A coleta de falhas de descoberta passa a usar o gancho do host; o plugin exige `quantilica-cli>=0.39.0` (com uma versão anterior à 0.38.1, que não tem o gancho, o host avisa da falha ao carregar o plugin e o comando deste coletor não aparece).

## [0.6.2] - 2027-01-01

### Alterado

- A leitura dos CSVs de dentro do ZIP e a sua transcodificação para UTF-8 passa a vir do `quantilica-analytics`; o que chega ao lake não muda. O extra `analysis` passa a exigir `quantilica-analytics>=0.32.0`.

## [0.6.1] - 2027-01-01

### Alterado

- **O que era cópia local passa a vir do `quantilica-core` e do `quantilica-analytics` (kit do fetcher).** `cli.py` usa `load_host_app`/`standalone_main`; o `convert` do plugin vem de `lazy_lake_convert`; `contrato()` e a mensagem de erro em uma linha usam `load_packaged_contract` e `one_line` do `quantilica-analytics`; a `DatasetEntry` e o `GroupInfo` (e o `expand_group`) partem de `quantilica.core.catalog`. Os testes de molde (identidade, CLI autônoma, `convert` sem o extra e documentação) viram uma classe de `quantilica.core.testing`; o que é próprio da fonte continua nos testes daqui. Nada muda na saída dos comandos; a CLI autônoma deixa de alterar `sys.argv`. Os pisos sobem para `quantilica-core>=0.45.0` e `quantilica-analytics>=0.25.0`.

### Removido

- Auxiliares de catálogo sem chamador no módulo interno `_catalog_base` (`static_dataset` e `annual_datasets`). O catálogo não muda.

## [0.6.0] - 2026-12-22

### Adicionado

- **Contrato de colunas por dataset** (`src/antt_fetcher/contratos/<dataset_id>.columns.toml`, empacotado com o fetcher e lido por `antt_fetcher.lake.contrato()`): nomes descritivos, nome na fonte (com os cabeçalhos de todas as eras), tipo, formato de data, separador decimal, descrição e unidade de cada coluna dos 12 datasets. A tabela Variáveis das páginas em `docs/datasets/` passa a derivar dele.

### Alterado

- `storage`: o token de partição trimestral deixa de usar zero à esquerda (`AAAA-T1` em vez de `AAAA-T01`), alinhando `DataRepository.path_for_entry` à convenção de nomes do projeto (nenhum arquivo coletado usava partição trimestral).

- **BREAKING (para quem lê o lake): o Parquet passa a ser tipado e os nomes das colunas mudam** (`contract_version` 2, `quantilica.schema_version` 2). Datas viram `date`, quantidades `int32`, valores `decimal(18,2)`, coordenadas e medidas `float64`, `Sim`/`Não` viram lógicos e o instante com fuso de `praca-de-pedagio` vira `timestamp` em UTC. Exemplos de nomes: `concessionaria` → `nome_concessionaria`, `volume_total` → `quantidade_veiculos`, `km_m` → `quilometro`, `uf` → `sigla_uf`, `municipio` → `nome_municipio`, `data_da_passagem` → `data_passagem`, `mes_ano` → `data_trafego`, `ncm_carga` → `codigo_ncm_carga`, `no_de_vpos` → `quantidade_vpos`, `ano_de_emissao` → `ano` (partição), `categoria` e `categoria_eixo` → `categoria_veiculo`, `cpfcnpjtransportador` → `cpf_cnpj_transportador`. Cada página de `docs/datasets/` lista os nomes antigos e novos do seu dataset. Um lake gerado por versões anteriores precisa ser reconstruído a partir do bruto (`convert --force` não basta: misturaria colunas antigas e novas).
- O instante do Monitriip é `data_hora_parada` (`timestamp`, de `data_parada`, `dd-mm-aaaa hh:mm:ss`) e as horas do dia (`hora_ocorrencia` de acidentes e do RAAF, `hora_viagem_programada`) são `time`. Latitude, longitude e PDOP do Monitriip usam `separador_decimal = "ambos"`. Fica texto só o quilômetro de `acidentes-rodovias` (`quilometro`, que mistura km com vírgula, estaca `km+metros` e prefixos de letra).
- Uma coluna do CSV ou do JSON que o contrato não declara faz a conversão do arquivo falhar, com o nome da coluna na mensagem; antes ela era gravada como texto.
- O extra `analysis` passa a depender de um `quantilica-analytics` (e de um `quantilica-core`) com contrato de colunas tipado (`DataContract.from_toml`, `SCHEMA_VERSION`); os pisos de versão são fixados na release.
- A mensagem de erro de conversão de um arquivo passa a ter todas as linhas do erro do motor (antes, só a primeira), para que a coluna que falhou apareça.
- O arquivo bruto já convertido só é pulado sem ser lido quando o Parquet registra a mesma versão do contrato de colunas.

## [0.5.6] - 2026-12-20

### Corrigido

- Conversão para o lake (`volume-sat`): a cobertura do JSON pelos CSV diários vigentes passa a ser medida por `(concessionária, dia)` em vez de `(concessionária, mês)`. Quando o JSON traz dias mais recentes do mesmo mês que o CSV diário da mesma concessionária ainda não tem, esses dias passam a entrar no Parquet; nos dias em comum o CSV continua prevalecendo, sem dupla contagem. A versão do cache `cobertura-pares.json` sobe de 1 para 2, invalidando automaticamente caches antigos por mês. (#10)

## [0.5.5] - 2026-12-16

### Corrigido

- Inventário do lake: o CSV que só tem o cabeçalho (sem nenhuma linha de dados, como o `rntrc_ago23` publicado com 85 bytes) passa a sair do `inventory()` com o motivo `vazio`, em vez de entrar como lacuna de cobertura: não há o que converter e nenhum Parquet é esperado. Só o começo do arquivo é lido (um bloco, com dados; o arquivo inteiro só se não houver linha alguma depois do cabeçalho). BOM, `CRLF`, `CR`, quebra de linha entre aspas no cabeçalho e linhas em branco depois dele são tratados; arquivo com ao menos uma linha de dados, ZIP, JSON, arquivo de zero bytes e conjuntos publicados sem cabeçalho (`volume-radar`) seguem como antes. A conversão não muda.

## [0.5.4] - 2026-12-12

### Corrigido

- `sync`: um download cortado deixa de virar arquivo bruto. O servidor do portal responde em partes (`Transfer-Encoding: chunked`), sem `Content-Length`, e uma conexão cortada no meio do arquivo (dois CSVs de `volume-sat` chegaram com ~1% e ~37% do tamanho) não se distinguia de um fim normal. Agora o tamanho que o CKAN lista para o recurso (`remote_size`) é repassado ao cliente: um download que termina com menos bytes recomeça e, esgotadas as tentativas, falha com `IncompleteDownloadError` (bytes recebidos e esperados na mensagem), sem gravar o arquivo nem o manifesto. O tamanho do CKAN só vale quando a resposta não traz tamanho próprio (o `ETag` `"<mtime>-<tamanho>"` do portal, quando presente, tem precedência). Recurso sem `size` no CKAN (ou com `size` 0) e URL de reserva seguem como antes, sem conferência.
- `sync`: o arquivo local menor que o tamanho do CKAN deixa de ser tido como em dia. O frescor do `sync` só olhava o nome (o carimbo `@AAAAMMDD` vem do `Last-Modified` do CKAN) e o manifesto, e como a fonte não manda `Last-Modified` nem `Content-Length`, um arquivo cortado de mesmo nome nunca era baixado de novo, mesmo com o plano do `check` dizendo `download`/`ckan-changed`. Agora o arquivo é baixado de novo por cima do mesmo nome. Um arquivo local maior que o tamanho do CKAN continua em dia (o `size` do CKAN pode estar velho e rebaixar o mesmo conteúdo a cada coleta não adianta).
- Atenção: um `size` errado no CKAN, **maior** que o arquivo real, vira erro a cada coleta (o download fica menor que o esperado), com no máximo as tentativas do cliente em corpos inteiros por recurso (uma a mais se a fonte manda `ETag` forte ou `Last-Modified` e ignora `Range`), até o CKAN ser corrigido.
- `check`: o arquivo bruto no disco de tamanho diferente do CKAN, com o manifesto ainda igual ao CKAN (cortado ou trocado depois do download), passa a ser `download` com o motivo novo `size-mismatch`, em vez de `skip-up-to-date`/`ckan-fresh`. Sem o bruto (removido depois do ingest) vale só o manifesto, como antes.

### Alterado

- Depende de `quantilica-core>=0.34.0` (o piso sobe de 0.26.0): o `expected_size` do `download_with_manifest` nasce nessa versão.

## [0.5.3] - 2026-12-12

### Corrigido

- Conversão para o lake: um CSV de `volume-sat` cortado no meio de um campo entre aspas (cópia incompleta, terminando em `;"51 - 80 K` ou `"ECOVIAS DO AR` sem a aspa final) deixa de derrubar o arquivo inteiro com `Field ... is not properly escaped`. O reparo de aspas que já existia só tratava aspa solta no meio do dado; agora, se o texto termina com uma aspa aberta, a de fechamento é acrescentada ao fim da última linha, que entra com o que tem (os campos que faltam ficam nulos, e a linha sem data cai na partição de ano nulo) e todas as linhas anteriores ficam intactas. Um aviso no log informa o arquivo cortado. Nenhuma linha é descartada.

## [0.5.2] - 2026-12-11

### Alterado

- Pisos das dependências corrigidos para as menores versões com as quais a suíte passa (`polars>=1.34.0`, `quantilica-core>=0.26.0`, `quantilica-cli>=0.33.0` e `typer>=0.15.4` nas dependências de desenvolvimento). O CI passa a testar também o piso (`lowest-direct`).

### Corrigido

- O gancho `download_skip_reason` do plugin não levanta mais `AttributeError` quando o `quantilica-cli` instalado é anterior à 0.33.0 (que traz o gancho): a cópia repetida continua descartada e só o resumo do `sync` deixa de contá-la como pulada.
- `sync`: um arquivo rebaixado com os mesmos bytes deixa de virar versão nova. A fonte não tem validador confiável (o gov.br não manda `Last-Modified` e a data do CKAN muda sem o arquivo mudar), então o recurso era baixado de novo e ganhava um carimbo `@AAAAMMDD` a cada coleta: mesmo `sha256`, nome novo, e o conversor do lake, que procura o Parquet pelo nome do bruto, reabria o arquivo a cada build. Agora, depois do download, o `sha256` da cópia nova é comparado ao da versão mais recente do mesmo recurso (mesmo nome-base, mesma extensão e mesma URL no manifesto); sendo iguais (e o tamanho), só a cópia nova e o manifesto dela são descartados, o `sync` devolve o caminho da versão que já existia e a conta como pulada (`same-content`), não como baixada. Versões antigas nunca são apagadas nem têm `sha256`, `size_bytes`, `fetched_at` ou nome alterados. O recurso continua sendo baixado a cada coleta (sem validador não há como conferir antes), mas não gera mais versão.
- `check`: a conferência feita pelo item anterior fica registrada no manifesto da versão guardada (`metadata.last_checked`, UTC) e o veredito `ckan-modified-after-download` passa a comparar a data do CKAN com o maior entre `fetched_at` e `last_checked`. Sem isso, uma data do CKAN posterior ao download rebaixaria o recurso a cada coleta para sempre, mesmo com o conteúdo já conferido. Uma edição posterior do recurso no CKAN volta a ser conferida. Só a versão mais recente conta: um conteúdo que volta a uma forma anterior (A, B, A) continua gerando versão. Um arquivo antigo sem manifesto, ou de outra URL, é tratado como diferente.
- `discover`: a mensagem de erro sai pelo console Rich compartilhado, em stderr, em vez de `typer.echo`. O texto e o código de saída (1) não mudam.

## [0.5.1] - 2026-11-28

### Corrigido

- `catalog`: contagens `n_csv`/`n_json` de 12 pacotes atualizadas para o estado da fonte em 28/11 (`ciot`, `empresas-brasil-peru`, `empresas-habilitadas`, `gerenciamento-de-autorizacoes`, `monitriip-bilhetes-de-passagem`, `monitriip-servico-fretado-paradas`, `monitriip-servico-fretado-viagens`, `motoristas-habilitados`, `produtos-perigosos`, `rntrc`, `sisaut-nacional-internacional`, `veiculos-habilitados`). As contagens só alimentam o `discover` e a listagem `catalogo`; o `sync` e o `check` listam os recursos pelo CKAN, então nada baixado muda. Com isso o `discover` sai sem achados e volta a acusar o próximo crescimento.
- `discover`: passa a ter prazo total e deixa de poder ficar parado por muito tempo. Usava o cliente padrão do host (180 s por fase da conexão, 5 tentativas, pausa de `Retry-After` sem teto), sem limite para a chamada inteira; o CKAN da ANTT, atrás de um firewall de aplicação, tem latência muito variável (medida em 28/11: de 8 s a 90 s por chamada, uma `status_show` estourou 90 s). Agora o `discover` faz a consulta e a paginação do `package_search` por conta própria, com um único relógio de 300 s (`DISCOVER_DEADLINE`) para tudo: o que resta do prazo é conferido antes de cada tentativa e de cada página e a cada pedaço do corpo, que é lido em fluxo (uma resposta que pinga devagar estoura o prazo). Cada fase da conexão tem no máximo 120 s e cada página no máximo 2 tentativas (valores menores de `QUANTILICA_HTTP_TIMEOUT` e `QUANTILICA_HTTP_ATTEMPTS` valem); a pausa entre tentativas, inclusive a pedida por `Retry-After`, é de no máximo 30 s e, se for maior que o resto do prazo, o comando falha sem dormir. Limite que sobra: o prazo só é conferido entre leituras, e uma tentativa pode ficar parada em até três fases seguidas (conexão, cabeçalhos e primeira leitura do corpo), cada uma até o tempo limite da fase (120 s); o pior caso é de cerca de 480 s. As falhas viram `DiscoverError` com mensagem própria: "prazo total esgotado"; "não respondeu" (tempo ou conexão, com a causa e as tentativas); "recusou" (HTTP 403 e afins); e "resposta inválida" (corpo que não é JSON, como a página de bloqueio do firewall, `success: false`, nenhum pacote ou `count` que não é número), que nunca vira "tudo removido". O comando sai 1 só com a mensagem, sem traceback. A listagem do `sync` e do `check` (`package_show` por pacote) não mudou. Testado sem rede com transporte, relógio e pausa simulados: endereço e parâmetros, paginação de 100 em 100 com o prazo valendo para todas as páginas, `Retry-After: 3600` sem dormir mais que 30 s, prazo esgotado no meio das tentativas e no corpo, e as mensagens.

## [0.5.0] - 2026-11-28

### Adicionado

- `plugin`: declara `expected_empty_groups` com `ouvidoria`, `tecnologia` e `visualizacoes`, grupos só de catálogo (sem pacote para baixar). Com o `quantilica-cli` 0.30.0, que trata catálogo vazio como erro, eles não geram aviso nem erro. `govbr` e os grupos que baixam seguem falhando se esvaziarem. Exige `quantilica-cli>=0.30.1` no host.
- `catalog`: `group_failures(grupo)` devolve as falhas de descoberta da última listagem do grupo (`<pacote>: <causa>`).

### Corrigido

- `catalog`/`plugin`: falha de descoberta aparece. Um `package_show` que falhava (CKAN lento ou fora, bloqueio de firewall) virava `None` e o pacote sumia da lista só com um aviso; o mesmo valia para a página do gov.br (fora do ar ou sem o link do XLSX). O `sync` saía 0 com menos arquivos, ou com nenhum. Agora cada pacote que falha entra nas falhas do grupo, a linha de log sai em ERROR com o pacote e a causa, e o `sync` soma ao resultado um erro `descoberta:<grupo>` com as causas (as cinco primeiras e a contagem do resto), visível no `--summary-json`: sai 3 se algo baixou e 1 se nada baixou. Os pacotes que responderam continuam sendo coletados. A falha não vai para o cache de catálogo: a próxima listagem tenta de novo. No modo de plano, o `check` não aborta: cada pacote cuja descoberta falhou vira um item `skip-unavailable` com motivo `listing-error` (a causa em `entry["error"]` e `entry["error_class"]`), o `check` sai 0 e grava o plano dos demais; o `sync --from-plan` (`quantilica-cli` 0.30.1) conta cada item como erro do sync e sai 3 ou 1. Assim um pacote com falha permanente não derruba o plano nem manda a coleta para o `sync` completo.
- `plugin`: o frescor sem HEAD comparava só o tamanho do recurso com o do manifesto local, e um recurso corrigido com o mesmo número de bytes nunca era rebaixado. Agora, com o `last_modified` do recurso no CKAN (já na entrada) posterior ao `fetched_at` do manifesto, o veredito é `download` com o motivo `ckan-modified-after-download`, mesmo com o tamanho igual. Manifesto sem `fetched_at` legível continua valendo pelo tamanho. Nesse caso (e só nele) o item do plano traz o momento do CKAN em `remote_last_modified` (UTC), para a regra do reclassificador que compara o tamanho com o da versão guardada não desfazer um reenvio de mesmo tamanho no mesmo dia. Nos demais veredictos o campo fica vazio: o `Last-Modified` HTTP guardado tem precisão de segundos e a data do CKAN, de microssegundos, e uma diferença de décimos de segundo (ou uma edição de metadados no CKAN depois do envio) faria um recurso inalterado ser rebaixado todo dia. Testado com o `reclassify_plan` real do ingest. O `metadata_modified` não é usado: muda com edição de metadados e não indica troca do arquivo.
- `client`: `AnttClient.download_resource` chamava `download_with_manifest` com `manifest_path=` e sem `source_id`, `dataset_id` e `producer` (`TypeError` em qualquer chamada real; o teste mockava o método do core). Agora recebe `dataset_id` (obrigatório), `source_id="antt"`, `producer="antt-fetcher"`, `force` e `expected_format` (por padrão, o da extensão do destino), devolve o `Path` baixado, como o core, e deixa a conferência do conteúdo com o core: página de erro ou de bloqueio do WAF com HTTP 200 levanta `CorruptPayloadError` e não deixa arquivo nem manifesto (a conferência manual de HTML própria saiu). Testada com o `download_with_manifest` real sobre transporte simulado. Nada no monorepo a chamava.
- `client`: o cliente da descoberta (CKAN e página do gov.br) deixa de ser um `HttpClient` próprio e passa a ser o cliente padrão do host, que respeita `QUANTILICA_HTTP_*`, `QUANTILICA_SSL_VERIFY` e o bundle de CA. Sem o host instalado, cai num cliente do core com a verificação TLS lida do ambiente.

### Alterado

- Dependência de desenvolvimento: `quantilica-cli>=0.30.1`.

## [0.4.2] - 2026-11-25

### Adicionado

- O conversor declara `selects_versions = True` (em `AnttLakeConverter` e na função `convert` do plugin). `<fetcher> convert`, `<fetcher> pipeline` e `sql lake convert` passam a ler a declaração e entregam a pasta do bruto como está, em vez de uma visão só com a versão vigente de cada nome: aqui a versão vigente vem do recurso do manifesto (o mesmo nome local já serviu a recursos diferentes, um por ano), e a visão por nome descartaria recursos vigentes.

## [0.4.1] - 2026-11-19

### Adicionado

- Testes: identidade do registro conferida.

### Alterado

- `lake`: o cache dos pares de cobertura do `volume-sat` sai de dentro do lake. Antes ficava em `<conjunto>/.cobertura-pares.json`, e num lake que é descartado depois da publicação (que só envia os Parquets) ele sumia a cada build e todos os CSV diários eram relidos. Agora fica em `<cache>/antt/volume-sat/cobertura-pares.json`, com `<cache>` = `$QUANTILICA_LAKE_CACHE_DIR`, ou `$XDG_CACHE_HOME/quantilica/lake`, ou `~/.cache/quantilica/lake`. Cache ausente continua funcionando (os pares são relidos e o cache refeito). O arquivo antigo dentro do conjunto é removido na primeira conversão e nada mais é gravado ali.
- Testes: o isolamento de `QUANTILICA_LAKE_CACHE_DIR` passa para o `tests/conftest.py` (fixture automática), e nenhuma suíte grava mais no `~/.cache` real.
- CI e infraestrutura alinhados ao template (fetcher-template v0.2.1).

### Corrigido

- `lake`: o build sem mudança não lê mais o bruto. Antes de abrir o ZIP ou transcodificar o CSV, confere pelos rodapés do lake (`LakeWriter.origin_complete`, que usa o sha256 do sidecar) se o bruto já está em dia no conjunto e com todas as saídas e, estando, só conta `skipped` pelas saídas declaradas (`origin_outputs`). Cada Parquet declara as saídas do bruto no conjunto (a união dos anos de todos os membros): conversão interrompida deixa de virar pulo permanente, e lake gravado antes da declaração reconverte uma vez. Membro com erro continua sendo reportado a cada build. O filtro pelo nome vale só para CSV/JSON solto e nome do catálogo; o ZIP de nome antigo é roteado pelo rótulo do membro (só o diretório central é listado). O JSON do `volume-sat` depende da cobertura pelos CSV diários: os pares (concessionária, mês) de cada CSV e do JSON ficam num cache em arquivo (`cobertura-pares.json`, por nome, sha256 do sidecar e nome na URL de origem; ver a entrada sobre o cache em Alterado), então um build sem mudança não lê nenhum CSV diário nem o JSON; cache ausente, ilegível ou desatualizado é refeito. Mesma contagem de `converted`/`skipped`/`errors`; `force` e bruto novo seguem convertendo. Exige `quantilica-analytics>=0.15.0`.
- CI: o pyproject declara o PyPI antes do índice Quantilica (`[[tool.uv.index]]`), e o workflow perde `--index` e `--index-strategy`. Com a estratégia padrão `first-index`, o `uv sync` só consulta o índice para o que não está no PyPI (`quantilica-analytics`) e deixa de receber o 503 intermitente que o GitHub Pages devolve a caminhos inexistentes.

## [0.4.0] - 2026-11-10

### Adicionado
- O fetcher declara os fatos da fonte (`FetcherInfo`: id canônico, apelidos, órgão, licença, página e cadência) para o registro de fetchers da Quantilica.
- `docs/`: documentação dos dados conforme a norma, com uma página por dataset (12) e o esquema de referência dos doze. `tests/test_docs.py` verifica a pasta.

### Alterado
- Requer `quantilica-core>=0.19.0` (e `quantilica-cli>=0.17.0` como host).

### Corrigido
- `lake`: arquivos de nome nu (`<slug>@AAAAMMDD.csv`), gravados por versões antigas do fetcher para recursos diferentes do mesmo pacote, se sobrepunham: a seleção da versão vigente guardava só o mais recente de cada nome e descartava os demais recursos (no `rntrc`, 70 dos 71 meses; no `monitriip-servico-regular-paradas`, 45 dos 72 arquivos; também `ciot`, `volume-sat`, `volume-radar`, `quantidade-possiveis-infratores`, `acidentes-rodovias` e o ano de 2023 do `volume-trafego-praca-pedagio`). A identidade do arquivo passa a ser o recurso da fonte (URL do manifesto ao lado): versões do mesmo recurso continuam se substituindo (vale o carimbo mais novo) e recursos diferentes coexistem. Arquivo sem manifesto segue a regra do nome.
- `lake`: o mesmo recurso sob dois nomes no mesmo carimbo (o nome nu e o nome com chave de recurso, mesma URL e mesmo conteúdo, como `quantidade-possiveis-infratores@20260828.csv` e `..._ae4f9bef@20260828.csv`) entrava duas vezes. Fica um só (o de nome com chave) e o outro aparece no `inventory()` como `gemeo`. Sem manifesto (sem URL para comparar), um arquivo de nome nu com o mesmo carimbo, tamanho e `sha256` de um arquivo de nome com chave do mesmo conjunto também é `gemeo` (o caso de `volume-sat@20261103.csv`, igual ao CSV da Via040).
- `lake`: a chave do Parquet de todo arquivo com URL no manifesto passa a ser `<pacote>_<id8>`, derivada só do recurso (os 8 primeiros caracteres do id do recurso na URL; sem id na URL, o sha1 da URL normalizada: host em minúsculas, sem consulta nem barra final). Antes o nome do arquivo entrava na chave: recursos diferentes de nome nu compartilhavam (e sobrescreviam) o mesmo Parquet, e um recurso que só existia com nome nu e depois chegava com nome com chave trocava de chave e deixava o Parquet antigo, com as linhas em dobro. Dois arquivos vigentes do mesmo conjunto com a mesma chave (`<id8>` repetido, JSON e CSV de nome nu sem manifesto, o mesmo nome em duas pastas) não são convertidos e cada um vira um erro explícito; os demais arquivos e conjuntos seguem (também no `inventory()`, onde ficam sem conjunto). Arquivo sem manifesto mantém a chave do nome; nome sem carimbo usa o id do conjunto como base.
- `lake`: o `relatorio-acompanhamento-acidentes-ferroviarios-raaf` convertia 0 linhas: os arquivos do bruto usam o slug do pacote (`relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf`) e o conversor procurava o id do conjunto, diferente. O slug do pacote passa a alimentar o conjunto (`PACKAGE_DATASETS`). O arquivo de nome nu que repete, no mesmo carimbo, o conteúdo de um arquivo de nome com chave deixa de derrubar o nome nu mais antigo (outro recurso) pela regra do nome.
- `lake`: `volume-trafego-praca-pedagio`, `volume-radar` e `volume-sat` publicam o mesmo tráfego em arquivos diários e em arquivos mensais consolidados (conferido: 834.732.408 veículos nos dois arquivos de 2024 das praças; totais mensais idênticos no radar da CRT e da Via040 e no SAT da Autopista Fluminense), e os dois caíam na mesma partição `ano`, de modo que somar a partição contava o tráfego duas vezes. Os três conjuntos ganham a coluna `granularidade` (`dia` ou `mes`), que é do arquivo e não da linha: vale o que o nome do recurso diz (`_diario`, `_mensal_consolidado`) e, sem isso, o arquivo é `mes` quando pelo menos 90% das linhas têm data `mm/aaaa` ou dia 01 (os mensais antigos das praças trazem `01/MM/AAAA`, e o de 2023 tem 734 linhas em outras datas) e `dia` no resto; nula se o arquivo não tem coluna de data. Para somar o tráfego, filtre uma só granularidade. O esquema público de cada um ganha uma coluna; as partições não mudam.
- `lake`: o JSON do `volume-sat` repete concessionárias que têm CSV diário (Nova Rota do Oeste, Motiva Minas SP, EPR Via Mineira e Elovias, 719.856 registros, com as mesmas contagens de registros dos CSV), e a regra de "gêmeo" só ignorava o CSV de mesmo nome e carimbo, de modo que o resto era contado de novo. Agora o CSV diário manda: a linha do JSON só fica de fora se o CSV diário vigente da mesma concessionária cobre o mesmo mês (o CSV é lido inteiro, só as colunas de concessionária e data, em streaming; os nomes são comparados sem acento, pontuação nem `S.A.`/`S/A`), de modo que um CSV que começa em 2025 não elimina as linhas de 2024 do JSON; um JSON inteiramente coberto aparece no `inventory()` como `gemeo`. O CSV de mesmo nome e carimbo do JSON deixa de ser tratado como gêmeo dele (no bruto real é outro recurso, a Via040).
- `lake`: o Parquet do JSON do `volume-sat` dependia dos CSV diários, mas o `LakeWriter` o pulava pelo `sha256` do JSON: quando chegava o CSV de uma concessionária que o JSON já trazia, o Parquet antigo continuava com as linhas dela (dupla contagem), e um JSON que ficava todo coberto nunca perdia o Parquet (nem com `--force`). A chave do Parquet do JSON passa a incluir um hash dos pares (concessionária, mês) que saem dele (`volume-sat_<id8>_cov<hash>`), de modo que outra cobertura é outra identidade, e os Parquets de qualquer identidade anterior do JSON são removidos de todas as partições só depois de a nova ser gravada sem erro (se a escrita falha, as linhas antigas continuam no lake); a remoção só apaga Parquet cuja chave, pelo nome e pelo rodapé, é a do JSON, nunca a de outro arquivo vigente. Um JSON todo coberto fica sem Parquet.
- `lake`: uma falha ao ler a cobertura do JSON do `volume-sat` (CSV ilegível, JSON truncado) ou o hash de um arquivo derrubava o `convert` ou o `inventory` inteiros; agora vai para `errors` (o `inventory` planeja o JSON e segue) e o hash ilegível só impede a comparação de gêmeos. Um JSON com registro sem `concessionaria` ou sem data nunca é dado como todo coberto.
- Limitação conhecida, anterior a estas correções e não alterada: uma versão nova de um recurso cujas linhas mudam de partição `ano` (por exemplo, um arquivo que ganha ou perde linhas de outro ano) reescreve só as partições que passam a ter linhas: o Parquet antigo na partição que deixou de ter linhas fica lá, com as linhas da versão anterior. É anterior a estas correções (o `LakeWriter` só remove órfãos da mesma chave nas partições que reescreve) e não foi alterado; só o Parquet do JSON do `volume-sat` é limpo em todas as partições.

**Como reconverter.**
Estas correções mudam a chave do Parquet de todo arquivo com manifesto (`<pacote>_<id8>`, em vez de um nome que dependia do nome do arquivo), acrescentam a coluna `granularidade` a três datasets e tiram do `volume-sat` as linhas do JSON repetidas nos CSV. O `LakeWriter` só remove Parquets órfãos de uma mesma chave de arquivo, então reconverter por cima (mesmo com `--force`) deixaria os Parquets antigos ao lado dos novos e duplicaria linhas. **Antes de reconverter com esta versão, apague no lake** as pastas dos onze datasets já convertidos e converta de novo (`antt/` é a pasta da fonte no lake):

- `antt/volume-trafego-praca-pedagio/`, `antt/volume-radar/`, `antt/volume-sat/`: coluna nova `granularidade` e chaves novas; no `volume-sat`, também o Parquet antigo do JSON (`volume-sat.parquet`), cujas linhas agora vêm dos CSV.
- `antt/rntrc/`, `antt/ciot/`, `antt/monitriip-servico-regular-paradas/`, `antt/acidentes-rodovias/`, `antt/quantidade-possiveis-infratores/`: chaves novas, e os meses, anos e concessionárias que estavam de fora passam a entrar.
- `antt/investimentos/`, `antt/vale-pedagio-obrigatorio/`, `antt/praca-de-pedagio/`: o único arquivo de cada um ganha a chave `<pacote>_<id8>`.
- `antt/relatorio-acompanhamento-acidentes-ferroviarios-raaf/`: dataset novo; se alguém converteu os arquivos à mão com outro id, apague a pasta que tenha criado.

Não há alternativa mais barata que apagar só parte dos Parquets: todas as chaves de arquivo com manifesto mudaram.

## [0.3.2] - 2026-11-06

### Corrigido
- `lake`: os manifestos (`.manifest.json`) ao lado do bruto entravam na conversão; no `volume-sat`, que aceita JSON, cada manifesto virava um erro. A conversão ignora manifestos e `.tmp`, como o `inventory` já fazia.
- `lake`: CSV com campos entre aspas e uma aspa interna sem escape (`"barreira ou "submarino";` no `acidentes-rodovias` da Autopista, out/2026) falhava com `CSV malformed`. Linhas com número ímpar de aspas têm a aspa que não abre nem fecha campo escapada (`""`) antes da leitura, com aviso no log; as demais linhas não mudam.

## [0.3.1] - 2026-11-06

### Corrigido
- `lake`: CSV sem campos entre aspas com uma aspa solta no dado (`D"AVILA`, `SANT"ANA` nos arquivos antigos do `rntrc`) falhava com `CSV malformed`, porque a aspa abria um campo e engolia as linhas seguintes. Sem campo que comece com aspas nas primeiras linhas, o arquivo é lido sem quoting.
- `lake`: arquivos do `volume-radar` publicados sem a linha de cabeçalho (algumas concessionárias) falhavam com "partição por ano indeterminada"; agora recebem o cabeçalho dos demais arquivos do conjunto.

## [0.3.0] - 2026-11-06

### Adicionado
- `lake`: sete conjuntos passam a ser convertidos, um a um, com particao Hive `ano`: `ciot` (agregado mensal origem/destino), `vale-pedagio-obrigatorio` (ano de emissao), `investimentos` (coluna `ano`), `praca-de-pedagio` (cadastro das pracas), `quantidade-possiveis-infratores` (data da passagem), `volume-radar` (data da passagem, aceita `dd/mm/aaaa` e `mm/aaaa`) e `volume-sat` (CSV e JSON).
- `lake`: o JSON do `volume-sat` (varios documentos `{"volume_sat":[...]}` num arquivo, um registro por linha) e lido por streaming; linha fora desse formato e erro. Com CSV e JSON do mesmo carimbo, o JSON e convertido e o CSV e tratado como gemeo (o JSON ja traz as mesmas passagens), para nao duplicar volumes.
- `lake`: `inventory()` informa, para cada arquivo bruto, o conjunto que ele alimenta ou o motivo de ficar de fora (`superado`, `nao_tabular`, `gemeo`); arquivo de conjunto ainda sem conversor aparece sem conjunto e sem motivo.

### Alterado
- A saída do CLI passa a usar o console Rich em vez de `typer.echo`.

### Corrigido
- Pacotes com varios recursos (um por concessionaria: `volume-radar`, `volume-sat`, `quantidade-possiveis-infratores`, `ciot`, `volume-trafego-equivalente-praca-pedagio`...) davam o mesmo nome local a recursos diferentes, e cada download sobrescrevia o anterior (so o ultimo sobrevivia). Agora esses arquivos tem nome unico por recurso: `<pacote>_<nome-do-recurso>-<id8>@AAAAMMDD.<ext>`. Pacote com um unico recurso mantem o nome de sempre. Os arquivos antigos de nome coincidente nao sao migrados automaticamente: o conteudo que ja foi sobrescrito precisa ser baixado de novo.
- `lake`: o conjunto passa a ser reconhecido pelo prefixo do slug no nome local (com ou sem o identificador do recurso).
- `check`: com tamanho e `last_modified` do CKAN na entrada, o veredito de frescor sai do manifesto local da mesma URL, sem um HEAD por recurso (o portal leva cerca de 20 s por HEAD em horário de carga, 1453 entradas por rodada). Tamanho igual ao do manifesto é `skip-up-to-date` (`ckan-fresh`); senão é `download` (`ckan-changed` ou `ckan-not-present`). Sem validadores (ex.: o XLSX do gov.br), segue o HEAD do SDK. Nomes e caminhos locais não mudam.
- Descoberta no CKAN: os `package_show` do grupo rodam em paralelo (4 chamadas), mantendo a ordem e os ids das entradas.
- `lake`: o `rntrc` e o `ciot` (fotografias/agregados sem data de evento) continuam particionando pelo periodo do nome original da URL, lido do manifesto (`.manifest.json`) ao lado do arquivo. Sem o manifesto (ou sem periodo nele) o erro e explicito e diz que o manifesto precisa estar ao lado do arquivo; nenhum ano e inventado. Foi o que fez `rntrc@20261010.csv` falhar quando o bruto estava sozinho numa cópia remota.
- `lake`: `praca-de-pedagio` (cadastro das pracas, sem periodo no nome nem na URL) particiona pelo ano do carimbo `@AAAAMMDD`, com aviso no log e sem descartar linhas; `ano_do_pnv_snv` e a versao do mapa e nao serve de ano.

## [0.2.1] - 2026-11-04

### Corrigido
- `lake`: CSV em cp1252 com bytes indefinidos (0x8d, 0x90...) converte em vez de falhar com `'charmap' codec can't decode`; o tratador de erros não reconhecia o encoding que o Python reporta (`charmap`).
- `lake`: o conjunto vem do slug do nome local (`<slug>@AAAAMMDD`); conjuntos catalogados sem conversor (`vale-pedagio-obrigatorio`, `praca-de-pedagio`, `volume-radar`, `volume-sat`, `receita-por-praca`, `rntrc-veiculos`...) deixam de ser tomados por volume de praça ou acidentes por substring do nome e são ignorados sem erro.
- `lake`: `monitriip-servico-regular-paradas` particiona por `data_parada`; acidentes por concessionária aceita cabeçalhos de data diferentes (`data_do_acidente` etc.); o `rntrc` (fotografia) lê o período do nome original da URL no manifesto vizinho. Sem coluna nem período conhecido, segue o erro explícito, sem ano inventado.

## [0.2.0] - 2026-11-04

### Adicionado
- Catálogo completo por domínio (`catalog_<dominio>.py`, 9 grupos): os 106 pacotes do CKAN (2026-11-03) mais o conjunto `govbr`, com `tier` (`r1` baixa hoje; `listed` = listado, download em release futura). R1 passa de 5 para 35 pacotes do CKAN (+ o XLSX do gov.br); `fiscalizacao` deixa de ser vazia (8 pacotes, 5 em R1) e entram `ouvidoria`, `tecnologia`, `visualizacoes` e `govbr`.
- `govbr`: produção ferroviária origem-destino (XLSX de 9,1 MB). O nome do arquivo muda a cada mês, então a URL é resolvida pela página; o gov.br recusa HEAD (403) mas aceita GET com Range.
- `MACRO_ALIASES` (`infraestrutura`, `transporte-rodoviario`, `gestao`); `GROUP_ALIASES` agora mapeia para listas.
- `quantilica antt catalogo [grupo] [--tier]` e `quantilica antt discover [--json] [--fail-on-change]` (`antt_fetcher.discover.discover()`): pacotes novos, removidos na fonte (bruto mantido) e crescidos; resposta vazia/WAF vira erro, nunca "tudo removido".
- O `lake` continua convertendo só os 5 conjuntos originais; os demais R1 ficam como bruto.

### Corrigido
- Ids de entrada truncados em 80 caracteres perdiam o ano e colidiam (ex.: `sifama-autos-de-infracao-passageiros` gerava 1 id para 9 arquivos); o sufixo agora vem depois do corte.
- `pick_package_resources` agrupava por `name` do CKAN e fundia arquivos distintos com o mesmo nome (`radar`, `trecho-concedido`, `sat`...); agora agrupa pelo arquivo da URL, preferindo CSV a JSON e o maior `size`.
- Pacote removido do CKAN deixa de derrubar o grupo inteiro no `list`.
- Sem o extra `analysis`, o comando `convert` termina com código 1 e a instrução de instalação (`quantilica install antt --extra analysis`), sem traceback.
### Corrigido
- Política de frescor volta a F2 (`HEAD_FALLBACK_GET`): `REMOTE_ONLY` (F3, para fontes sem validadores) causava re-download diário de fontes com Last-Modified/ETag, porque descartava o Last-Modified e o nome do arquivo caía em `@hoje`.
- Aliases de grupo (`sync padrao` etc.): o `FetcherApp` recebia `alias -> str` e o
  SDK fazia `list("teses")`, resolvendo para `['t', 'e', 's', ...]` ("Grupo
  desconhecido: 't'"). O plugin agora passa `alias -> [grupo]`.
- `lake`: a partição `ano` agora é por linha (coluna de data do conjunto), não o
  ano da primeira linha do arquivo; CSV multi-ano gera uma partição por ano.
  Linha sem ano válido vai para `ano=__HIVE_DEFAULT_PARTITION__` com aviso de
  contagem (antes recebia 2024 em silêncio). `rntrc` (retrato mensal) usa o
  período declarado no nome do arquivo; sem coluna de ano nem ano único no nome
  o arquivo vira erro contado.
- `lake`: cada membro de ZIP é uma origem própria (`composite_file_key`);
  leitura em streaming (transcodificação em blocos para UTF-8/cp1252 explícito +
  `scan_csv` lazy), sem `read_bytes`/`StringIO`/`errors="replace"`; colunas
  lidas como texto. Marcador `network` registrado (fora do `pytest -q`).
- `sync` expande os pacotes CKAN em um recurso por arquivo, em vez de baixar o
  JSON de metadados do pacote.
- `ANTT_CKAN_URL` aponta para a raiz do portal (o `CkanClient` já acrescenta
  `/api/3`).

## [0.1.0] - 2026-11-01

### Adicionado
- Versão inicial do pacote `antt-fetcher` (`quantilica antt`).
- Suporte a `list`, `check`, `sync` e verificação de frescor via SDK `FetcherApp`.

- Conversor Universal Hive Parquet Lake com `DatasetSpec` em `lake.py`.

