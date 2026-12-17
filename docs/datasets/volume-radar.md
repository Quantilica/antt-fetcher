---
dataset:
  id: "volume-radar"
  fonte: "antt"
  titulo: "Tráfego de veículos nos radares de controle de velocidade"
  resumo: "Volume de veículos registrado pelos radares de controle de velocidade das concessionárias, por equipamento, período, sentido, faixa, faixa de velocidade e tipo de veículo."
  orgao: "Agência Nacional de Transportes Terrestres (ANTT)"
  pagina_oficial: "https://dados.antt.gov.br/dataset/volume-radar"
  licenca: "Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas \"Request Rejected\"), o que limita a coleta."
  periodicidade: "mensal segundo o portal"
  cobertura: {inicio: "2022", fim: em-curso}
  unidade: "o volume de veículos de um tipo em uma faixa de velocidade, equipamento, sentido e faixa em um dia (arquivos diários) ou mês (mensais consolidados)"
  granularidade: {espacial: "equipamento (radar), com rodovia, km e município", temporal: "dia ou mês"}
  formato_bruto: "CSV por concessionária (parte dos arquivos sem a linha de cabeçalho), separador ponto e vírgula, Windows-1252 ou UTF-8"
  lake: {estado: convertido, particoes: ["ano"], chave: [], colunas: 16}
  unidades_de_medida: {quilometro: "km", latitude: "graus", longitude: "graus", numero_faixa: "número da faixa", quantidade_veiculos: "veículos"}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 0.3.2
---

# Tráfego de veículos nos radares de controle de velocidade

## Resumo

Tráfego de veículos nos radares de controle de velocidade das concessionárias, registrado no Sistema de Informação de Rodovias (SIR) da ANTT. Para cada concessionária há um arquivo diário e um mensal consolidado.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `antt/volume-radar` |
| Órgão | Agência Nacional de Transportes Terrestres (ANTT) |
| Página oficial | https://dados.antt.gov.br/dataset/volume-radar |
| Licença | Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas "Request Rejected"), o que limita a coleta. |
| Periodicidade | mensal segundo o portal |
| Cobertura | 2022 a em-curso |
| Unidade (uma linha) | o volume de veículos de um tipo em uma faixa de velocidade, equipamento, sentido e faixa em um dia (arquivos diários) ou mês (mensais consolidados) |
| Granularidade | espacial: equipamento (radar), com rodovia, km e município; temporal: dia ou mês |
| Formato bruto | CSV por concessionária (parte dos arquivos sem a linha de cabeçalho), separador ponto e vírgula, Windows-1252 ou UTF-8 |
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

- O fetcher baixa os CSV do pacote `volume-radar` (`https://dados.antt.gov.br/dataset/volume-radar`): um recurso por concessionária e por granularidade (44 CSV e 44 JSON, estes não convertidos).
- No bruto: `volume-radar_<recurso>-<id>@AAAAMMDD.csv`; arquivos antigos têm o nome nu.
- Parte dos arquivos foi publicada **sem a linha de cabeçalho** (todos os 5 mensais abertos); o conversor aplica o cabeçalho do dicionário quando a primeira linha tem 15 campos e não é um nome de coluna.

## Conteúdo

- Unidade de análise: uma contagem por equipamento, período, sentido, faixa, faixa de velocidade e tipo de veículo. Chave não verificada.
- Cobertura anunciada pela fonte: a partir de 2022, mensal. O que veio nos 5 arquivos mensais abertos: 2022, 2025 e 2026; a cobertura de cada concessionária não foi levantada.
- Layout: 15 colunas na fonte, mais `granularidade` no lake. Os 5 arquivos abertos são mensais consolidados (`mm/aaaa` em `data_da_passagem`) e sem cabeçalho.
- Nulos (amostra de 5.297 linhas de 5 arquivos): `tipo_veiculo` nulo em 960 (18,1%), de uma concessionária que deixa o campo vazio; sem outro nulo. O lake tem exatamente as linhas do CSV, porque não há cabeçalho a descontar.

## Variáveis

Descrições do dicionário de dados da ANTT ("Dicionário de Dados - Tráfego de Veículos nos Radares"). O Parquet é tipado (a tabela deriva do contrato de colunas do dataset). A coluna de partição `ano` não está nos arquivos.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `nome_concessionaria` | `concessionaria` | texto | Nome da concessionária que prestou as informações, como a fonte o publica (varia entre arquivos: com ou sem razão social completa, caixa alta ou baixa). | — | 2022 a 2026 |
| `identificador_equipamento` | `identificador` | texto | Nome do equipamento (radar), como a concessionária o publica. | — | 2022 a 2026 |
| `rodovia` | `rodovia` | texto | Rodovia onde o equipamento está instalado, no formato da fonte (por exemplo BR-116). | — | 2022 a 2026 |
| `sigla_uf` | `uf` | texto | Sigla da unidade da federação da rodovia. | — | 2022 a 2026 |
| `quilometro` | `km_m` | número | Quilômetro do equipamento na rodovia, com a metragem em fração decimal (317.940 é o quilômetro 317,94). O dicionário da fonte dá vírgula decimal; os arquivos trazem ponto. | km | 2022 a 2026 |
| `nome_municipio` | `municipio` | texto | Nome do município onde o equipamento de sensoriamento de tráfego está localizado. | — | 2022 a 2026 |
| `tipo_pista` | `tipo_de_pista` | texto | Tipo da pista onde o equipamento está instalado (Principal ou Marginal). | — | 2022 a 2026 |
| `latitude` | `latitude` | número | Latitude do equipamento, em graus decimais (WGS 84). | graus | 2022 a 2026 |
| `longitude` | `longitude` | número | Longitude do equipamento, em graus decimais (WGS 84). | graus | 2022 a 2026 |
| `data_passagem` | `data_da_passagem` / `mes_ano` / `data` | data | Data da passagem dos veículos. Os arquivos diários trazem o dia (dd/mm/aaaa); os mensais consolidados só o mês e o ano (mm/aaaa), e então a coluna guarda o primeiro dia do mês: a coluna `granularidade` diz qual dos dois é o arquivo. | — | 2022 a 2026 |
| `sentido_passagem` | `sentido_da_passagem` | texto | Sentido da passagem: Crescente, Decrescente ou Crescente/Decrescente (a grafia do último varia entre arquivos). | — | 2022 a 2026 |
| `numero_faixa` | `faixa_da_passagem` | inteiro | Número da faixa de rolamento em que o veículo passou (1, 2, 3 ou 4). | número da faixa | 2022 a 2026 |
| `faixa_velocidade` | `velocidade` | texto | Faixa de velocidade do veículo, em km/h, como rótulo da fonte (por exemplo 21 - 50 KM/h, > 160 KM/h, <= 20 KM/h). Não é a velocidade medida; em alguns arquivos o rótulo vem truncado (81 - 100 K). | — | 2022 a 2026 |
| `tipo_veiculo` | `tipo_de_veiculo` | texto | Tipo de veículo, no vocabulário da concessionária (Moto, Passeio, Comercial, Ônibus, Veículo leve, Veículo pesado, Não classificado e variações); vazio em alguns arquivos. | — | 2022 a 2026 |
| `quantidade_veiculos` | `volume_total` | inteiro | Total de veículos (volume de passagem) no equipamento, na data, faixa, faixa de velocidade e tipo de veículo. | veículos | 2022 a 2026 |
| `granularidade` | `granularidade` | texto | Granularidade do arquivo de origem, calculada pelo conversor (não existe na fonte): `dia` quando o arquivo traz a passagem dia a dia, `mes` quando é o consolidado mensal; nulo quando o arquivo não tem coluna de data. Somar `dia` e `mes` do mesmo período conta o tráfego duas vezes. | — | 2022 a 2026 |

## No lake

- Dataset `antt/volume-radar`, particionado por `ano`, um Parquet por arquivo.
- `ano` vem de `data_da_passagem` (`dd/mm/aaaa` ou `mm/aaaa`).
- `granularidade` (`dia` ou `mes`) é do arquivo, igual em todas as linhas dele: o arquivo diário e o mensal consolidado do mesmo período caem na mesma partição `ano`, e a coluna os separa. Vale o que o nome do recurso diz (`_mensal_consolidado`); sem isso, o arquivo é `mes` quando pelo menos 90% das linhas têm `mm/aaaa` ou o dia 01, e `dia` no resto. **Ressalva:** um arquivo diário cujo nome não traz `diario` e que só tenha datas no dia 01 (por exemplo, um recorte de um único dia 01) sai `mes`; o nome do recurso, quando existe, prevalece.
- Arquivo sem cabeçalho: a primeira linha com 15 campos que não é o cabeçalho recebe os nomes do dicionário, na ordem. Se a ordem real das colunas diferisse, as colunas ficariam trocadas; nos 5 arquivos abertos a ordem coincide com a do dicionário.
- O Parquet é tipado pelo contrato de colunas do dataset (`src/antt_fetcher/contratos/volume-radar.columns.toml`, lido por `antt_fetcher.lake.contrato`): nomes descritivos em português, datas `date`, quantidades `int32`, valores `decimal` exato, medidas `float64`; códigos e identificadores continuam texto. `data_da_passagem` (`dd/mm/aaaa`; nos mensais consolidados, `mm/aaaa`, que vira o primeiro dia do mês) vira `date` em `data_passagem`; `km_m` vira `quilometro` (`float64`); `volume_total` vira `quantidade_veiculos` (`int32`); `faixa_da_passagem` vira `numero_faixa` (`int32`). `granularidade` é calculada pelo conversor e fica texto.
- Nomes antes do lake tipado (`schema_version` 2; o lake desta fonte é reconstruído a partir do bruto, sem `--force` por cima do anterior): `concessionaria` → `nome_concessionaria`, `data_da_passagem` → `data_passagem`, `faixa_da_passagem` → `numero_faixa`, `identificador` → `identificador_equipamento`, `km_m` → `quilometro`, `municipio` → `nome_municipio`, `sentido_da_passagem` → `sentido_passagem`, `tipo_de_pista` → `tipo_pista`, `tipo_de_veiculo` → `tipo_veiculo`, `uf` → `sigla_uf`, `velocidade` → `faixa_velocidade`, `volume_total` → `quantidade_veiculos`. Os nomes que não aparecem nesta lista não mudaram de nome (só de tipo).
- Esquema de referência (`volume-radar.schema.json`): 16 colunas, gerado de 6 arquivos de amostra (diários e mensais consolidados, com e sem cabeçalho).

## Cuidados de uso

- **Dupla contagem entre arquivos diário e mensal.** O pacote traz, por concessionária, um arquivo diário (`volume-radar-<c>.csv`) e um mensal consolidado (`volume-radar-<c>_mensal_consolidado.csv`) para quase todas; os dois estão vigentes no bruto e caem na mesma partição `ano`. Conferido (2026-11-10) na CRT e na Via040: o total mensal de `quantidade_veiculos` (`volume_total` na fonte) é idêntico nos dois arquivos (7.297.396 e 558.649 veículos). **Filtre `granularidade = "dia"` (ou `"mes"`) antes de somar**, senão o tráfego é contado duas vezes.
- **Recursos de nome nu se somam aos demais.** O bruto tem arquivos de nome nu (`volume-radar@AAAAMMDD.csv`), gravados por versões antigas do fetcher que davam o mesmo nome a recursos diferentes do pacote (MS Via, Autopista Fluminense mensal, Ecoponte, Eco101 e outros). A versão vigente é escolhida por recurso (URL do manifesto ao lado), então todos entram, cada um no seu Parquet (`volume-radar_<id8>.parquet`). Um arquivo de nome nu sem manifesto ao lado segue a regra do nome (só o mais recente de cada nome).
- **Velocidade é faixa e data pode ser só mês.** `faixa_velocidade` (`velocidade` na fonte) é um rótulo de faixa; nos arquivos mensais consolidados `data_passagem` é o primeiro dia do mês (a fonte traz `mm/aaaa`), e `granularidade` registra se o arquivo é diário ou mensal.
- **Volume por linha é agregado** (até 892.624 veículos por linha nos mensais).

## Exemplos

Volume mensal por concessionária em 2025, só nos arquivos mensais consolidados (o diário repetiria o total):

```python
import polars as pl

r = pl.scan_parquet("lake/antt/volume-radar/ano=2025/*.parquet")
mensal = (
    r.filter(pl.col("granularidade") == "mes")
    .group_by("nome_concessionaria", "data_passagem")
    .agg(pl.col("quantidade_veiculos").cast(pl.Int64).sum().alias("veiculos"))
    .sort("nome_concessionaria", "data_passagem")
    .collect()
)
```

## Referências

- Pacote: https://dados.antt.gov.br/dataset/volume-radar
- Dicionário de dados (PDF), no pacote: "Dicionário de Dados - Tráfego de Veículos nos Radares"
