---
dataset:
  id: "relatorio-acompanhamento-acidentes-ferroviarios-raaf"
  fonte: "antt"
  titulo: "Acidentes ferroviários (RAAF)"
  resumo: "Registros de acidentes nos trechos concedidos às operadoras ferroviárias (Relatório de Acompanhamento de Acidentes Ferroviários) e índice anual de acidentes por concessionária."
  orgao: "Agência Nacional de Transportes Terrestres (ANTT)"
  pagina_oficial: "https://dados.antt.gov.br/dataset/relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf"
  licenca: "Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas \"Request Rejected\"), o que limita a coleta."
  periodicidade: "semestral segundo o portal"
  cobertura: {inicio: "2004", fim: em-curso}
  unidade: "um acidente ferroviário (tabela de acidentes) ou o índice anual de uma concessionária (tabela de índice)"
  granularidade: {espacial: "linha ferroviária, município e UF", temporal: "ocorrência (data e hora); ano no índice"}
  formato_bruto: "CSV, Windows-1252, separador ponto e vírgula, campos de texto entre aspas e números sem aspas"
  lake: {estado: convertido, particoes: ["ano"], chave: [], colunas: 28}
  unidades_de_medida: {quilometro_inicial: "km", quilometro_final: "km", interrupcao: "não informada pela fonte", quantidade_trens: "trens", quantidade_feridos: "pessoas", quantidade_obitos: "pessoas", valor_prejuizo_financeiro: "não informada pela fonte", indice_acidentes_por_milhao_trem_km: "acidentes por milhão de trem-km"}
  dados_pessoais:
    - {coluna: "equipagem", categoria: "nome do maquinista ou condutor (pessoa física)"}
  eras:
    - {desde: "2020-12", mudanca: "o layout de acidentes ganha `Quilômetro_Final`, `Causa_contibutiva`, `N_Trem`, `Double_Stack` e `Prejuízo_Financeiro` (27 colunas, antes 22)"}
  revisado_em: 2026-11-10
  versao_fetcher: 0.3.2
---

# Acidentes ferroviários (RAAF)

## Resumo

Registros de acidentes ocorridos nos trechos concedidos às operadoras ferroviárias, com o processo de monitoramento e análise do Sistema de Acompanhamento de Fiscalização do Transporte Ferroviário (SAFF), mais o índice anual de acidentes por milhão de trem-km. Os arquivos do bruto usam o slug do pacote (`relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf`) e o dataset do lake tem outro id (`relatorio-acompanhamento-acidentes-ferroviarios-raaf`); o conversor liga um ao outro.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `antt/relatorio-acompanhamento-acidentes-ferroviarios-raaf` |
| Órgão | Agência Nacional de Transportes Terrestres (ANTT) |
| Página oficial | https://dados.antt.gov.br/dataset/relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf |
| Licença | Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas "Request Rejected"), o que limita a coleta. |
| Periodicidade | semestral segundo o portal |
| Cobertura | 2004 a em-curso |
| Unidade (uma linha) | um acidente ferroviário (tabela de acidentes) ou o índice anual de uma concessionária (tabela de índice) |
| Granularidade | espacial: linha ferroviária, município e UF; temporal: ocorrência (data e hora); ano no índice |
| Formato bruto | CSV, Windows-1252, separador ponto e vírgula, campos de texto entre aspas e números sem aspas |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | — |
| Colunas | 28 |
| Unidades de medida | `quilometro_inicial`: km; `quilometro_final`: km; `interrupcao`: não informada pela fonte; `quantidade_trens`: trens; `quantidade_feridos`: pessoas; `quantidade_obitos`: pessoas; `valor_prejuizo_financeiro`: não informada pela fonte; `indice_acidentes_por_milhao_trem_km`: acidentes por milhão de trem-km |
| Dados pessoais | `equipagem` (nome do maquinista ou condutor (pessoa física)) |
| Eras | 2020-12: o layout de acidentes ganha `Quilômetro_Final`, `Causa_contibutiva`, `N_Trem`, `Double_Stack` e `Prejuízo_Financeiro` (27 colunas, antes 22) |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 0.3.2 |

## Origem e coleta

- O fetcher baixa os recursos CSV do pacote `relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf` (`https://dados.antt.gov.br/dataset/relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf`): "Índice de Acidentes Ferroviários de 2006 a 2019" e "Acidentes Ferroviários - Dezembro de 2020 em diante" (5 CSV e 5 JSON no catálogo).
- No bruto: `relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf@AAAAMMDD.csv` (nome nu) e `..._<recurso>-<id>@AAAAMMDD.csv`.
- No bruto, o nome nu foi usado por recursos diferentes: `@20231130` (acidentes de 2004 a nov/2020, 22 colunas, 10.824 linhas), `@20250710` e `@20260410` (acidentes de dez/2020 em diante, 27 colunas, 3.305 e 3.710 linhas).

## Conteúdo

- Unidade de análise: um acidente (tabela de acidentes) ou um par concessionária e ano (índice, 182 linhas na versão de julho de 2025). O arquivo de índice de 2026 (`...8f8f2a80@20260410`) tem só o cabeçalho, sem linhas.
- Cobertura: acidentes de 2004 a nov/2020 no arquivo de 2023 e de dez/2020 em diante nos de 2025 e 2026; índice de 2006 a 2019.
- Eras: 22 colunas até nov/2020 e 27 a partir de dez/2020 (o dicionário também tem duas versões).
- O que chega ao lake (conversão local dos 7 arquivos do bruto, 2026-11-10): 10.824 linhas de acidentes de 2004 a nov/2020, 3.305 e 3.710 linhas de acidentes de dez/2020 em diante (os recursos de julho de 2025 e de abril de 2026), 182 linhas do índice de 2006 a 2019 e nenhuma do índice de 2026 (só o cabeçalho). Um nome nu que repete, no mesmo carimbo, o conteúdo de um recurso com chave não entra uma segunda vez.

## Variáveis

Colunas dos CSV do bruto (normalizadas como o conversor faria) e descrições do dicionário de dados da ANTT (dois PDFs de acidentes; o PDF do índice repete o texto do de 2004 a 2020 e não descreve as colunas do índice). A tabela é verificada contra o esquema de referência (`relatorio-acompanhamento-acidentes-ferroviarios-raaf.schema.json`).

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `acidente_grave` | `Gravidade` | lógico | Indicador de gravidade do acidente: a fonte rotula a coluna de Gravidade e a preenche com Sim ou Não, sem definir o critério; lido como acidente grave (verdadeiro) ou não (falso). | — | 2004 a 2026 |
| `sigla_concessionaria` | `Concessionaria` | texto | Sigla (abreviação) da concessionária responsável pela operação da ferrovia (FCA, FTL, EFC, RMS e outras). No índice de acidentes, a concessionária do índice. | — | 2004 a 2026 |
| `data_ocorrencia` | `Data_Ocorrencia` | data | Data em que o acidente ferroviário ocorreu. | — | 2004 a 2026 |
| `hora_ocorrencia` | `Hora_Ocorrencia` | texto | Horário em que o acidente ferroviário ocorreu, como a fonte grava (hh:mm). Fica texto porque o contrato não tem tipo de hora do dia; a data está em `data_ocorrencia`. | — | 2004 a 2026 |
| `sigla_uf` | `UF` | texto | Sigla da unidade da federação em que o acidente ocorreu. | — | 2004 a 2026 |
| `nome_municipio` | `Municipio` | texto | Nome do município do acidente (o dicionário o descreve como a região geográfica do acidente); a fonte grava sem acento em muitos casos. | — | 2004 a 2026 |
| `nome_linha` | `Linha` | texto | Nome da linha da ferrovia em que o acidente ocorreu (por exemplo Araraquara - Ponte). | — | 2004 a 2026 |
| `quilometro_inicial` | `Quilômetro_Inicial` | número | Quilômetro em que o acidente começou na linha, a partir do ponto de referência da concessionária. | km | 2004 a 2026 |
| `quilometro_final` | `Quilômetro_Final` | número | Quilômetro em que o acidente terminou na linha. Só existe nos arquivos de acidentes de dezembro de 2020 em diante; nos demais fica nulo. | km | 2020 a 2026 |
| `nome_estacao_anterior` | `Estação_Anterior` | texto | Nome da estação ferroviária antes do local do acidente. | — | 2004 a 2026 |
| `nome_estacao_posterior` | `Estação_Posterior` | texto | Nome da estação para a qual os trens se dirigiam a partir do ponto do acidente; vazio em parte das linhas. | — | 2004 a 2026 |
| `perimetro_urbano` | `Perímetro_Urbano` | texto | Texto livre sobre o perímetro urbano do acidente (nome da cidade, do trecho ou da estação, por exemplo Trecho Corrido (Arapongas)). O dicionário a descreve como indicador de área urbana, mas os arquivos trazem o local. | — | 2004 a 2026 |
| `causa_direta` | `Causa_direta` | texto | Razão primária que levou ao acidente (Falha Humana, Via Permanente, Atos de vandalismo e outras). | — | 2004 a 2026 |
| `causa_contributiva` | `Causa_contibutiva` | texto | Detalhes adicionais sobre a causa do acidente, com uma ou mais causas separadas por vírgula. A fonte grafa o cabeçalho como contibutiva. Só existe nos arquivos de acidentes de dezembro de 2020 em diante. | — | 2020 a 2026 |
| `natureza` | `Natureza` | texto | Classificação da natureza do acidente (Abalroamento, Atropelamento, Incêndio e outras). | — | 2004 a 2026 |
| `interrupcao` | `Interrupção` | número | Valor numérico da interrupção do tráfego causada pelo acidente (o dicionário trata a coluna como numérica; o valor 0.0 é sem interrupção). A fonte não informa a unidade. | não informada pela fonte | 2004 a 2026 |
| `quantidade_trens` | `N_Trem` | inteiro | Quantidade de trens envolvidos diretamente no acidente. Só existe nos arquivos de acidentes de dezembro de 2020 em diante. | trens | 2020 a 2026 |
| `prefixo_trem` | `Prefixo` | texto | Prefixo (código) da composição ou do comboio envolvido, como a concessionária o grafa. | — | 2004 a 2026 |
| `double_stack` | `Double_Stack` | texto | Se os vagões eram do tipo Double Stack (Sim ou Não; quatro linhas trazem Não Não, mantidas como vieram). Só existe nos arquivos de acidentes de dezembro de 2020 em diante. | — | 2020 a 2026 |
| `servico_transporte` | `Serviço_Transporte` | texto | Tipo de serviço ferroviário (Cargas, Passageiros, Auto de Linha, Máquina de Serviço e outros). | — | 2004 a 2026 |
| `quantidade_feridos` | `N_feridos` | inteiro | Número de pessoas que sofreram ferimentos no acidente. | pessoas | 2004 a 2026 |
| `quantidade_obitos` | `N_obitos` | inteiro | Número de vítimas fatais do acidente. | pessoas | 2004 a 2026 |
| `mercadoria` | `Mercadoria` | texto | Tipo de carga ou mercadoria transportada no momento do acidente, em texto livre. | — | 2004 a 2026 |
| `equipagem` | `Equipagem` | texto | Equipagem do trem: o dicionário diz que é o nome do maquinista ou condutor, e os arquivos trazem nomes de pessoas (em parte das linhas) ou vazio. | — | 2004 a 2026 |
| `sigla_outra_ferrovia` | `Outra_Ferrovia` | texto | Sigla da concessionária da outra ferrovia, quando a linha é compartilhada (direito de passagem ou tráfego mútuo). | — | 2004 a 2026 |
| `ocorreu_em_passagem_em_nivel` | `PN` | lógico | Se o acidente ocorreu em passagem em nível (PN): Sim ou Não. | — | 2004 a 2026 |
| `valor_prejuizo_financeiro` | `Prejuízo_Financeiro` | decimal | Estimativa do dano financeiro do acidente (infraestrutura, limpeza, perda de mercadoria, despesas médicas e outros), com vírgula decimal. A fonte não informa a unidade nem a moeda (a leitura como reais não está confirmada). Só existe nos arquivos de acidentes de dezembro de 2020 em diante. | não informada pela fonte | 2020 a 2026 |
| `indice_acidentes_por_milhao_trem_km` | `indice_de_acidentes_por_milhao_de_trem_km` | número | Índice de acidentes por milhão de trem-km da concessionária no ano (o ano é a partição `ano`). Só existe nos arquivos do índice de acidentes, que têm três colunas: concessionária, ano e índice. | acidentes por milhão de trem-km | — |

## No lake

- Dataset `antt/relatorio-acompanhamento-acidentes-ferroviarios-raaf`, particionado por `ano`, um Parquet por arquivo de origem. O `ano` vem de `data_ocorrencia` nas tabelas de acidentes e da coluna `ano` no índice.
- O id do dataset difere do slug do pacote: o conversor liga o slug do pacote do nome local (`relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf`) ao id do dataset (`PACKAGE_DATASETS`). Antes dessa ligação o `inventory()` listava os 7 arquivos sem conjunto e nenhuma linha chegava ao lake.
- Três tabelas de layouts diferentes (22, 27 e 3 colunas) caem no mesmo dataset e no mesmo contrato: o esquema de referência (28 colunas) é a união delas, e todo Parquet tem as 28 (as que a tabela não traz ficam nulas, com o tipo do contrato).
- O Parquet é tipado pelo contrato de colunas do dataset (`src/antt_fetcher/contratos/relatorio-acompanhamento-acidentes-ferroviarios-raaf.columns.toml`, lido por `antt_fetcher.lake.contrato`): nomes descritivos em português, datas `date`, quantidades `int32`, valores `decimal` exato, medidas `float64`; códigos e identificadores continuam texto. `Gravidade` e `PN` (`Sim`/`Não`) viram lógicos (`acidente_grave`, `ocorreu_em_passagem_em_nivel`); `Prejuízo_Financeiro` (vírgula decimal) vira `decimal(18,2)`; quilômetros e `Interrupção` (ponto decimal, às vezes `20.0`) viram `float64`; contagens com `.0` (`2.0`) viram `int32`. Hora (`hora_ocorrencia`), `perimetro_urbano` e `double_stack` ficam texto.
- Nomes antes do lake tipado (`schema_version` 2; o lake desta fonte é reconstruído a partir do bruto, sem `--force` por cima do anterior): `causa_contibutiva` → `causa_contributiva`, `concessionaria` → `sigla_concessionaria`, `estacao_anterior` → `nome_estacao_anterior`, `estacao_posterior` → `nome_estacao_posterior`, `gravidade` → `acidente_grave`, `linha` → `nome_linha`, `municipio` → `nome_municipio`, `n_feridos` → `quantidade_feridos`, `n_obitos` → `quantidade_obitos`, `n_trem` → `quantidade_trens`, `outra_ferrovia` → `sigla_outra_ferrovia`, `pn` → `ocorreu_em_passagem_em_nivel`, `prefixo` → `prefixo_trem`, `prejuizo_financeiro` → `valor_prejuizo_financeiro`, `uf` → `sigla_uf`. Os nomes que não aparecem nesta lista não mudaram de nome (só de tipo).
- Esquema de referência (`relatorio-acompanhamento-acidentes-ferroviarios-raaf.schema.json`): 28 colunas, gerado da conversão local dos arquivos do bruto.

## Cuidados de uso

- **Três tabelas num dataset.** Acidentes até nov/2020 (22 colunas), acidentes de dez/2020 em diante (27) e índice (3, com `ano` como partição) têm esquemas distintos; leia pelo nome do arquivo de origem ou filtre pelas colunas que só uma tabela tem (`indice_acidentes_por_milhao_trem_km` só no índice; `quantidade_trens` só nos acidentes de dez/2020 em diante).
- **Versões do mesmo período repetem linhas.** O portal lista juntos "Acidentes Ferroviários - Dezembro de 2020 a Junho de 2025" e "... a Janeiro de 2026", dois recursos distintos em que o segundo contém o primeiro (as partições de 2021 a 2024 têm o mesmo número de linhas nos dois, e 2025 tem 326 contra 687). Os dois são vigentes e entram, cada um no seu Parquet: contar a partição inteira conta os acidentes de dez/2020 a jun/2025 duas vezes; use só o recurso mais novo. O mesmo vale para o índice (recursos de 2025 e de 2026).
- **Índice vazio em 2026.** O recurso do índice na versão de abril de 2026 tem só o cabeçalho.
- **Dicionário imperfeito.** O dicionário descreve `Municipio` como "a região geográfica", `Interrupção` como numérica e `Equipagem` como nome do maquinista; nas linhas conferidas `Interrupção` é um número decimal (por exemplo `20.0`, sem unidade informada) e `Equipagem` traz nomes de pessoas em 85% das linhas (15.247 de 17.839).
- **Pessoais.** `equipagem` é o nome do maquinista ou condutor, segundo o dicionário, e vem preenchido com nomes de pessoas na maior parte das linhas; o lake espelha a fonte, sem filtro.
- **Hora é texto.** `hora_ocorrencia` (`hh:mm`) fica texto: o contrato não tem tipo de hora do dia, e a data está em `data_ocorrencia`.
- **`perimetro_urbano` é local, não indicador.** O dicionário o descreve como indicador de área urbana, mas os arquivos trazem texto livre com o local (3.308 valores distintos).
- **`double_stack`** tem quatro linhas `Não Não`, mantidas como vieram; por isso a coluna é texto e não lógica.
- **Moeda do prejuízo.** `valor_prejuizo_financeiro` não tem moeda informada pela fonte.

## Exemplos

Acidentes por concessionária desde dezembro de 2020, lendo só o recurso mais novo (`..._b3851bf8.parquet`) para não repetir o período coberto pelo recurso anterior:

```python
import polars as pl

ac = pl.scan_parquet(
    "lake/antt/relatorio-acompanhamento-acidentes-ferroviarios-raaf/ano=*/*b3851bf8.parquet"
)
resumo = (
    ac.group_by("sigla_concessionaria")
    .agg(pl.len().alias("acidentes"))
    .sort("acidentes", descending=True)
    .collect()
)
```

## Referências

- Pacote: https://dados.antt.gov.br/dataset/relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf
- Dicionários de dados (PDF), no pacote: "Índice de Acidentes Ferroviários de 2006 a 2019", "Acidentes Ferroviários - 2004 a novembro de 2020" e "Acidentes Ferroviários - Dezembro de 2020 a julho de 2024"
