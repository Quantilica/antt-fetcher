# antt-fetcher

[![CI](https://github.com/Quantilica/antt-fetcher/actions/workflows/test.yml/badge.svg)](https://github.com/Quantilica/antt-fetcher/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)

Coletor e conversor Lake Hive para dados abertos de **Agência Nacional de Transportes Terrestres (ANTT)** (`antt`), parte do ecossistema [Quantilica](https://quantilica.com).

## Instalação

### Via CLI Quantilica (recomendado)

```bash
quantilica install antt
```

Para instalar com suporte à conversão Parquet Lake:

```bash
quantilica install antt --extra analysis
```

### Como biblioteca Python

```bash
uv add antt-fetcher --index https://index.quantilica.com/simple/
```

Com o extra de análise analítica:

```bash
uv add 'antt-fetcher[analysis]' --index https://index.quantilica.com/simple/
```

## Uso via CLI

```bash
# Listar os arquivos dos pacotes R1 (os que baixam hoje)
quantilica antt list

# Catálogo completo (R1 + listados) e descoberta de novidades na fonte
# (o discover tem prazo total de 300 s e sai 1 com mensagem se a fonte não responder)
quantilica antt catalogo fiscalizacao
quantilica antt discover

# Verificar novos arquivos e frescor
quantilica antt check

# Sincronizar arquivos para o diretório local bruto
quantilica antt sync -o /data/antt

# Converter acervo bruto para o Universal Hive Parquet Lake
quantilica antt convert -i /data/antt --lake /data/lake
```

## Parquet tipado e contrato de colunas

O Parquet do lake é **tipado** e tem nomes descritivos em português (`concessionaria` → `nome_concessionaria`; `volume_total` → `quantidade_veiculos`; `km_m` → `quilometro`; `uf` → `sigla_uf`). Datas viram `date` (`dd/mm/aaaa`, `aaaa-mm-dd` e `mm/aaaa`, este como o primeiro dia do mês), quantidades viram `int32`, valores viram `decimal` exato, coordenadas e medidas viram `float64` e os indicadores `Sim`/`Não` viram lógicos; códigos e identificadores (número do RNTRC, NCM, placa, IMEI, CNPJ e CEP com a máscara da fonte) continuam texto, exatamente como a fonte os publica.

Cada um dos 12 datasets tem um contrato de colunas, um arquivo `contratos/<dataset_id>.columns.toml` empacotado com o fetcher. Ele é a fonte única de nomes e tipos: diz o nome da coluna no lake, o nome (ou nomes, por era) na fonte, o tipo, o formato da data, o separador decimal, a descrição e a unidade que alimentam a documentação. O conversor o lê por `antt_fetcher.lake.contrato(dataset_id)` e o aplica na escrita; o rodapé do Parquet registra `quantilica.schema_version`, `quantilica.contract.version` e a contagem de valores que viraram nulo por falha de conversão (`quantilica.cast_nulls`).

- Uma coluna do CSV que o contrato não declara **faz a conversão do arquivo falhar**, com o nome da coluna na mensagem: declare-a no contrato (e suba `contract_version`) antes de reconverter.
- Um valor que não converte para o tipo derruba o arquivo quando passa de 0,1% das linhas; abaixo disso vira nulo e é contado no rodapé.
- Mudar o contrato (versão ou conteúdo) faz o próximo `convert` reconverter os arquivos, sem `--force`.
- A coluna `ano` da partição não fica dentro do Parquet; em `vale-pedagio-obrigatorio` ela vem de `Ano de Emissão`. Eras com cabeçalhos diferentes (`categoria` e `categoria_eixo`, os layouts do RNTRC e da RAAF) são uma coluna só, com todos os cabeçalhos em `nome_na_fonte`.
- O instante do Monitriip (`data_hora_parada`, `dd-mm-aaaa hh:mm:ss`) é `timestamp` e as horas do dia (`hora_ocorrencia`, `hora_viagem_programada`) são `time`. Latitude, longitude e PDOP do Monitriip declaram `separador_decimal = "ambos"`, porque a fonte mistura ponto e vírgula entre arquivos.
- Única coluna que fica texto por falta de formato: o quilômetro de `acidentes-rodovias` (`quilometro`), que mistura km com vírgula, estaca `km+metros` e prefixos de letra.
- CNPJ, CPF e CEP do RNTRC vêm com máscara na fonte e não são desfeitos: as colunas se chamam `cpf_cnpj_transportador` e `cep_formatado`, e não `cnpj` e `cep` (o glossário pede 14 e 8 posições sem máscara).

## Cobertura do catálogo

O CKAN da ANTT publica 106 pacotes (2026-11-03); o catálogo cobre os 106 mais o
XLSX do gov.br.

| Grupo | Pacotes | R1 (baixa) | Listado |
|---|---:|---:|---:|
| rodovias | 53 | 11 | 42 |
| cargas | 10 | 3 | 7 |
| passageiros | 22 | 14 | 8 |
| ferrovias | 6 | 2 | 4 |
| fiscalizacao | 8 | 5 | 3 |
| ouvidoria | 2 | 0 | 2 |
| tecnologia | 2 | 0 | 2 |
| visualizacoes | 3 | 0 | 3 |
| govbr | 1 | 1 | 0 |

`list` e `sync` operam só no tier R1 (35 pacotes do CKAN + o XLSX do gov.br).
Quatro pacotes não têm CSV nem JSON (só PDF, KMZ ou painel) e ficam apenas
listados. O portal está atrás de um WAF (F5): respostas "Request Rejected" são
tratadas como falha transitória, nunca como arquivo.

## Documentação dos dados

O que cada dataset contém, de onde vem, como chega ao lake e os cuidados de uso: [docs/README.md](docs/README.md).

## Licença

Distribuído sob licença MIT. Consulte [LICENSE](LICENSE) para mais detalhes.
