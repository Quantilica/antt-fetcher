---
dataset:
  id: "volume-sat"
  fonte: "antt"
  titulo: "Tráfego de veículos nos equipamentos de contagem veicular (SAT)"
  resumo: "Volume de veículos registrado pelos equipamentos de contagem veicular (SAT) das concessionárias, por equipamento, período, sentido, faixa, faixa de velocidade e tipo de veículo."
  orgao: "Agência Nacional de Transportes Terrestres (ANTT)"
  pagina_oficial: "https://dados.antt.gov.br/dataset/volume-sat"
  licenca: "Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas \"Request Rejected\"), o que limita a coleta."
  periodicidade: "mensal segundo o portal"
  cobertura: {inicio: "2024", fim: em-curso}
  unidade: "o volume de veículos de um tipo em uma faixa de velocidade, equipamento, sentido e faixa em um dia (arquivos diários e JSON) ou mês (mensais consolidados)"
  granularidade: {espacial: "equipamento (SAT), com rodovia, km e município", temporal: "dia ou mês"}
  formato_bruto: "CSV por concessionária (diário e mensal consolidado), separador ponto e vírgula, Windows-1252 ou UTF-8, mais um JSON ({\"volume_sat\":[...]}, um registro por linha, UTF-8)"
  lake: {estado: convertido, particoes: ["ano"], chave: [], colunas: 16}
  unidades_de_medida: {quilometro: "km", latitude: "graus", longitude: "graus", numero_faixa: "número da faixa", quantidade_veiculos: "veículos"}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 0.3.2
---

# Tráfego de veículos nos equipamentos de contagem veicular (SAT)

## Resumo

Tráfego de veículos nos equipamentos de contagem veicular (SAT) das concessionárias, registrado no Sistema de Informação de Rodovias (SIR) da ANTT. É o maior dos conjuntos de tráfego do fetcher (alguns GB de CSV).

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `antt/volume-sat` |
| Órgão | Agência Nacional de Transportes Terrestres (ANTT) |
| Página oficial | https://dados.antt.gov.br/dataset/volume-sat |
| Licença | Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas "Request Rejected"), o que limita a coleta. |
| Periodicidade | mensal segundo o portal |
| Cobertura | 2024 a em-curso |
| Unidade (uma linha) | o volume de veículos de um tipo em uma faixa de velocidade, equipamento, sentido e faixa em um dia (arquivos diários e JSON) ou mês (mensais consolidados) |
| Granularidade | espacial: equipamento (SAT), com rodovia, km e município; temporal: dia ou mês |
| Formato bruto | CSV por concessionária (diário e mensal consolidado), separador ponto e vírgula, Windows-1252 ou UTF-8, mais um JSON ({"volume_sat":[...]}, um registro por linha, UTF-8) |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | — |
| Colunas | 16 |
| Unidades de medida | `quilometro`: km; `latitude`: graus; `longitude`: graus; `numero_faixa`: número da faixa; `quantidade_veiculos`: veículos |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 0.3.2 |

## Origem e coleta

- O fetcher baixa os CSV e o JSON do pacote `volume-sat` (`https://dados.antt.gov.br/dataset/volume-sat`): por concessionária, um CSV diário e um mensal consolidado (59 CSV e 47 JSON no catálogo).
- No bruto: `volume-sat_<recurso>-<id>@AAAAMMDD.csv` e `volume-sat@AAAAMMDD.json` (275 MB, 719.856 registros diários de 4 concessionárias).
- O JSON repete concessionárias que têm CSV diário. O CSV manda: a linha do JSON só fica de fora se o CSV diário vigente da mesma concessionária cobre o mesmo dia (nomes comparados sem acento, pontuação nem `S.A.`/`S/A`), e um JSON inteiramente coberto não gera Parquet (`gemeo` no `inventory()`). Dias do JSON que nenhum CSV diário vigente traz entram no lake normalmente.

## Conteúdo

- Unidade de análise: uma contagem por equipamento, período, sentido, faixa, faixa de velocidade e tipo de veículo.
- Cobertura anunciada pela fonte: a partir de 2024, mensal. O que veio: 2024 a 2026 (amostra de 11 arquivos; o JSON vai de 2024-01-01 a 2026-10-27).
- Layout: 15 colunas na fonte, as mesmas dos CSV e do JSON, mais `granularidade` no lake; difere do radar por `data_de_passagem` e `faixa_de_velocidade`.
- Nulos (amostra de 12.554 linhas de 5 CSV): nenhum. O JSON tem 719.856 registros de 4 concessionárias e todos já estão nos CSV diários, com a mesma contagem (Nova Rota do Oeste 568.467, Motiva Minas SP 61.373, EPR Via Mineira 51.387, Elovias 38.629; no CSV da Motiva Minas esses registros são os de 2024 em diante, de 113.595 desde 2022).

## Variáveis

Descrições do dicionário de dados da ANTT ("Dicionário de Dados - Tráfego de Veículos SAT"). O Parquet é tipado (a tabela deriva do contrato de colunas do dataset). A coluna de partição `ano` não está nos arquivos.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `nome_concessionaria` | `concessionaria` | texto | Nome da concessionária que prestou as informações, como a fonte o publica (varia entre arquivos: com ou sem razão social completa, caixa alta ou baixa). | — | 2022 a 2026 |
| `identificador_equipamento` | `identificador` | texto | Nome do equipamento do Sistema Automático de Tráfego (SAT), como a concessionária o publica. | — | 2022 a 2026 |
| `rodovia` | `rodovia` | texto | Rodovia onde o equipamento está instalado, no formato da fonte (por exemplo BR-116). | — | 2022 a 2026 |
| `sigla_uf` | `uf` | texto | Sigla da unidade da federação da rodovia. | — | 2022 a 2026 |
| `quilometro` | `km_m` | número | Quilômetro do equipamento na rodovia, com a metragem em fração decimal (317.940 é o quilômetro 317,94). O dicionário da fonte dá vírgula decimal; os arquivos trazem ponto. | km | 2022 a 2026 |
| `nome_municipio` | `municipio` | texto | Nome do município onde o equipamento de sensoriamento de tráfego está localizado. | — | 2022 a 2026 |
| `tipo_pista` | `tipo_de_pista` | texto | Tipo da pista onde o equipamento está instalado (Principal ou Marginal). | — | 2022 a 2026 |
| `latitude` | `latitude` | número | Latitude do equipamento, em graus decimais (WGS 84). | graus | 2022 a 2026 |
| `longitude` | `longitude` | número | Longitude do equipamento, em graus decimais (WGS 84). | graus | 2022 a 2026 |
| `data_passagem` | `data_de_passagem` / `data_da_passagem` | data | Data da passagem dos veículos. Os arquivos diários trazem o dia (dd/mm/aaaa); os mensais consolidados só o mês e o ano (mm/aaaa), e então a coluna guarda o primeiro dia do mês (o JSON usa aaaa-mm-dd): a coluna `granularidade` diz qual dos dois é o arquivo. | — | 2022 a 2026 |
| `sentido_passagem` | `sentido_da_passagem` | texto | Sentido da passagem: Crescente, Decrescente ou Crescente/Decrescente (a grafia do último varia entre arquivos). | — | 2022 a 2026 |
| `numero_faixa` | `faixa_da_passagem` | inteiro | Número da faixa de rolamento em que o veículo passou (1, 2, 3 ou 4). | número da faixa | 2022 a 2026 |
| `faixa_velocidade` | `faixa_de_velocidade` | texto | Faixa de velocidade do veículo, em km/h, como rótulo da fonte (por exemplo 21 - 50 KM/h, > 160 KM/h, <= 20 KM/h). Não é a velocidade medida; em alguns arquivos o rótulo vem truncado (81 - 100 K). | — | 2022 a 2026 |
| `tipo_veiculo` | `tipo_de_veiculo` | texto | Tipo de veículo, no vocabulário da concessionária (Moto, Passeio, Comercial, Ônibus, Veículo leve, Veículo pesado, Não classificado e variações); vazio em alguns arquivos. | — | 2022 a 2026 |
| `quantidade_veiculos` | `volume_total` | inteiro | Total de veículos (volume de passagem) no equipamento, na data, faixa, faixa de velocidade e tipo de veículo. | veículos | 2022 a 2026 |
| `granularidade` | `granularidade` | texto | Granularidade do arquivo de origem, calculada pelo conversor (não existe na fonte): `dia` quando o arquivo traz a passagem dia a dia, `mes` quando é o consolidado mensal; nulo quando o arquivo não tem coluna de data. Somar `dia` e `mes` do mesmo período conta o tráfego duas vezes. | — | 2022 a 2026 |

## No lake

- Dataset `antt/volume-sat`, particionado por `ano`, um Parquet por arquivo e ano.
- `ano` vem de `data_de_passagem` (`dd/mm/aaaa`, `mm/aaaa` ou `aaaa-mm-dd`).
- `granularidade` (`dia` ou `mes`) é do arquivo, igual em todas as linhas dele: o arquivo diário e o mensal consolidado do mesmo período caem na mesma partição `ano`, e a coluna os separa. Vale o que o nome do recurso diz (`_mensal_consolidado`); sem isso, o arquivo é `mes` quando pelo menos 90% das linhas têm `mm/aaaa` ou o dia 01, e `dia` no resto. **Ressalva:** um arquivo diário cujo nome não traz `diario` e que só tenha datas no dia 01 (por exemplo, um recorte de um único dia 01) sai `mes`; o nome do recurso, quando existe, prevalece.
- O JSON é lido por streaming linha a linha e convertido para texto (`101.42`, `2`), que passa pelo mesmo contrato do CSV (`101.42` vira `float64`, `2` vira `int32`, `aaaa-mm-dd` vira `date`), menos as linhas cuja (concessionária, dia) já entra por um CSV diário. Linha fora do formato de um registro por linha é erro.
- O Parquet é tipado pelo contrato de colunas do dataset (`src/antt_fetcher/contratos/volume-sat.columns.toml`, lido por `antt_fetcher.lake.contrato`): nomes descritivos em português, datas `date`, quantidades `int32`, valores `decimal` exato, medidas `float64`; códigos e identificadores continuam texto. `data_de_passagem` (`dd/mm/aaaa`, `mm/aaaa` ou `aaaa-mm-dd`; o mensal consolidado vira o primeiro dia do mês) vira `date` em `data_passagem`; `km_m` vira `quilometro` (`float64`); `volume_total` vira `quantidade_veiculos` (`int32`); `faixa_da_passagem` vira `numero_faixa` (`int32`); `faixa_de_velocidade` vira `faixa_velocidade`. `granularidade` é calculada pelo conversor e fica texto.
- Nomes antes do lake tipado (`schema_version` 2; o lake desta fonte é reconstruído a partir do bruto, sem `--force` por cima do anterior): `concessionaria` → `nome_concessionaria`, `data_de_passagem` → `data_passagem`, `faixa_da_passagem` → `numero_faixa`, `faixa_de_velocidade` → `faixa_velocidade`, `identificador` → `identificador_equipamento`, `km_m` → `quilometro`, `municipio` → `nome_municipio`, `sentido_da_passagem` → `sentido_passagem`, `tipo_de_pista` → `tipo_pista`, `tipo_de_veiculo` → `tipo_veiculo`, `uf` → `sigla_uf`, `volume_total` → `quantidade_veiculos`. Os nomes que não aparecem nesta lista não mudaram de nome (só de tipo).
- Esquema de referência (`volume-sat.schema.json`): 16 colunas, gerado da conversão de 5 CSV de amostra (diário e mensal consolidado) e dos primeiros 3 MB do JSON.

## Cuidados de uso

- **Dupla contagem entre arquivos diário e mensal.** Para cada concessionária o pacote tem um arquivo diário e um mensal consolidado. Conferido (Autopista Fluminense, `...flum-53725139` diário, 58.553 linhas, e `...flum-2789ddd0` mensal, 2.862 linhas): os totais mensais de `quantidade_veiculos` (`volume_total` na fonte) são idênticos nos dois; o mesmo vale para Elovias, EPR Via Mineira e Nova Rota do Oeste (52.232.405, 80.409.293 e 323.911.139 veículos nos dois). Os dois caem na mesma partição `ano`: **filtre `granularidade = "dia"` (ou `"mes"`) antes de somar**, senão o tráfego é contado duas vezes.
- **O JSON repete concessionárias que também têm CSV.** O JSON traz Nova Rota do Oeste, Motiva Minas SP, EPR Via Mineira e Elovias em registros diários, e as quatro têm CSV diário vigente. O conversor não carrega as linhas do JSON dessas concessionárias nos dias que o CSV diário cobre; o que fica é o CSV, sem dupla contagem. Uma concessionária que tenha só CSV mensal consolidado não cobre o JSON diário, e dias que só o JSON traz (seja num mês inteiro ausente do CSV ou nos dias mais recentes de um mês parcial) continuam vindo do JSON.
- **Recursos de nome nu se somam aos demais.** O bruto tem arquivos de nome nu (`volume-sat@AAAAMMDD.csv`), gravados por versões antigas do fetcher que davam o mesmo nome a recursos diferentes do pacote (Ecovias Minas Goiás, MS Via, Via Bahia, Eco101, entre outros). A versão vigente é escolhida por recurso (URL do manifesto ao lado), então todos entram, cada um no seu Parquet (`volume-sat_<id8>.parquet`). Um arquivo de nome nu sem manifesto ao lado segue a regra do nome (só o mais recente); um de mesmo carimbo, tamanho e `sha256` de um arquivo com chave (como o `volume-sat@AAAAMMDD.csv` que repete o CSV da Via040) é tratado como cópia.
- **Data mista na fonte.** `dd/mm/aaaa` (diário), `mm/aaaa` (mensal) e `aaaa-mm-dd` (JSON) na mesma coluna da fonte; o lake as lê pelo contrato e as grava como `date` (o mensal consolidado vira o primeiro dia do mês).
- **`faixa_velocidade` (`faixa_de_velocidade` na fonte) é faixa** (`21 - 50 KM/h`), não velocidade medida.

## Exemplos

Volume mensal de veículos por concessionária em 2025, só nos arquivos mensais consolidados (o diário repetiria o total):

```python
import polars as pl

s = pl.scan_parquet("lake/antt/volume-sat/ano=2025/*.parquet")
mensal = (
    s.filter(pl.col("granularidade") == "mes")
    .group_by("nome_concessionaria", "data_passagem")
    .agg(pl.col("quantidade_veiculos").cast(pl.Int64).sum().alias("veiculos"))
    .sort("nome_concessionaria", "data_passagem")
    .collect()
)
```

## Referências

- Pacote: https://dados.antt.gov.br/dataset/volume-sat
- Dicionário de dados (PDF), no pacote: "Dicionário de Dados - Tráfego de Veículos SAT"
