---
dataset:
  id: "quantidade-possiveis-infratores"
  fonte: "antt"
  titulo: "Quantidade de possíveis infratores por excesso de velocidade nos radares"
  resumo: "Contagem de veículos passando acima da velocidade permitida nos radares das concessionárias, por equipamento, dia, sentido, faixa, faixa de velocidade e tipo de veículo."
  orgao: "Agência Nacional de Transportes Terrestres (ANTT)"
  pagina_oficial: "https://dados.antt.gov.br/dataset/quantidade-possiveis-infratores"
  licenca: "Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas \"Request Rejected\"), o que limita a coleta."
  periodicidade: "mensal segundo o portal"
  cobertura: {inicio: "2022", fim: em-curso}
  unidade: "a contagem de veículos de um tipo em uma faixa de velocidade, equipamento, sentido e faixa em um dia"
  granularidade: {espacial: "equipamento (radar), com rodovia, km e município", temporal: "dia"}
  formato_bruto: "CSV por concessionária, separador ponto e vírgula, Windows-1252 ou UTF-8"
  lake: {estado: convertido, particoes: ["ano"], chave: [], colunas: 15}
  unidades_de_medida: {quilometro: "km", latitude: "graus", longitude: "graus", numero_faixa: "número da faixa", quantidade_veiculos: "veículos"}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 0.3.2
---

# Quantidade de possíveis infratores por excesso de velocidade nos radares

## Resumo

Quantidade de possíveis infratores por excesso de velocidade nos radares de controle das concessionárias, registrada no Sistema de Informação de Rodovias (SIR) da ANTT. Cada concessionária publica o seu arquivo.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `antt/quantidade-possiveis-infratores` |
| Órgão | Agência Nacional de Transportes Terrestres (ANTT) |
| Página oficial | https://dados.antt.gov.br/dataset/quantidade-possiveis-infratores |
| Licença | Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas "Request Rejected"), o que limita a coleta. |
| Periodicidade | mensal segundo o portal |
| Cobertura | 2022 a em-curso |
| Unidade (uma linha) | a contagem de veículos de um tipo em uma faixa de velocidade, equipamento, sentido e faixa em um dia |
| Granularidade | espacial: equipamento (radar), com rodovia, km e município; temporal: dia |
| Formato bruto | CSV por concessionária, separador ponto e vírgula, Windows-1252 ou UTF-8 |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | — |
| Colunas | 15 |
| Unidades de medida | `quilometro`: km; `latitude`: graus; `longitude`: graus; `numero_faixa`: número da faixa; `quantidade_veiculos`: veículos |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 0.3.2 |

## Origem e coleta

- O fetcher baixa os CSV do pacote `quantidade-possiveis-infratores` (`https://dados.antt.gov.br/dataset/quantidade-possiveis-infratores`): um recurso por concessionária (21 CSV e 21 JSON).
- No bruto: `quantidade-possiveis-infratores_<recurso>-<id>@AAAAMMDD.csv`; arquivos antigos têm o nome nu.

## Conteúdo

- Unidade de análise: uma contagem diária por equipamento, sentido, faixa, faixa de velocidade e tipo de veículo. Chave não verificada.
- Cobertura anunciada pela fonte: a partir de 2022, mensal. O que veio: partições 2022, 2024, 2025 e 2026 na amostra de 3 arquivos (Via Cristais, Concebra e Transbrasiliana), pelos arquivos vigentes.
- Layout: 15 colunas em todos os arquivos conferidos.
- Nulos (amostra de 20.493 linhas de 3 arquivos): nenhum.

## Variáveis

Descrições do dicionário de dados da ANTT ("Dicionário de Dados - Quantidade de Possíveis Infratores"). O Parquet é tipado (a tabela deriva do contrato de colunas do dataset). A coluna de partição `ano` não está nos arquivos.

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
| `data_passagem` | `data_da_passagem` | data | Data da passagem dos veículos. Os arquivos diários trazem o dia (dd/mm/aaaa); os mensais consolidados só o mês e o ano (mm/aaaa), e então a coluna guarda o primeiro dia do mês. | — | 2022 a 2026 |
| `sentido_passagem` | `sentido_da_passagem` | texto | Sentido da passagem: Crescente, Decrescente ou Crescente/Decrescente (a grafia do último varia entre arquivos). | — | 2022 a 2026 |
| `numero_faixa` | `faixa_da_passagem` | inteiro | Número da faixa de rolamento em que o veículo passou (1, 2, 3 ou 4). | número da faixa | 2022 a 2026 |
| `faixa_velocidade` | `velocidade` | texto | Faixa de velocidade do veículo, em km/h, como rótulo da fonte (por exemplo 21 - 50 KM/h, > 160 KM/h, <= 20 KM/h). Não é a velocidade medida; em alguns arquivos o rótulo vem truncado (81 - 100 K). | — | 2022 a 2026 |
| `tipo_veiculo` | `tipo_de_veiculo` | texto | Tipo de veículo, no vocabulário da concessionária (Moto, Passeio, Comercial, Ônibus, Veículo leve, Veículo pesado, Não classificado e variações); vazio em alguns arquivos. | — | 2022 a 2026 |
| `quantidade_veiculos` | `volume_total` | inteiro | Total de veículos (volume de passagem) no equipamento, na data, faixa, faixa de velocidade e tipo de veículo, no conjunto dos possíveis infratores. | veículos | 2022 a 2026 |

## No lake

- Dataset `antt/quantidade-possiveis-infratores`, particionado por `ano`, um Parquet por arquivo.
- `ano` vem de `data_da_passagem` (grupo de 4 dígitos).
- O Parquet é tipado pelo contrato de colunas do dataset (`src/antt_fetcher/contratos/quantidade-possiveis-infratores.columns.toml`, lido por `antt_fetcher.lake.contrato`): nomes descritivos em português, datas `date`, quantidades `int32`, valores `decimal` exato, medidas `float64`; códigos e identificadores continuam texto. `data_da_passagem` (`dd/mm/aaaa`; nos mensais consolidados, `mm/aaaa`, que vira o primeiro dia do mês) vira `date`; `km_m` vira `quilometro` (`float64`); `volume_total` vira `quantidade_veiculos` (`int32`); `faixa_da_passagem` vira `numero_faixa` (`int32`).
- Nomes antes do lake tipado (`schema_version` 2; o lake desta fonte é reconstruído a partir do bruto, sem `--force` por cima do anterior): `concessionaria` → `nome_concessionaria`, `data_da_passagem` → `data_passagem`, `faixa_da_passagem` → `numero_faixa`, `identificador` → `identificador_equipamento`, `km_m` → `quilometro`, `municipio` → `nome_municipio`, `sentido_da_passagem` → `sentido_passagem`, `tipo_de_pista` → `tipo_pista`, `tipo_de_veiculo` → `tipo_veiculo`, `uf` → `sigla_uf`, `velocidade` → `faixa_velocidade`, `volume_total` → `quantidade_veiculos`. Os nomes que não aparecem nesta lista não mudaram de nome (só de tipo).
- Esquema de referência (`quantidade-possiveis-infratores.schema.json`): 15 colunas, gerado de 3 arquivos de amostra.

## Cuidados de uso

- **Recursos de nome nu se somam aos demais.** O bruto tem arquivos de nome nu (`quantidade-possiveis-infratores@AAAAMMDD.csv`), gravados por versões antigas do fetcher que davam o mesmo nome a recursos diferentes do pacote (Eco050, Rodovia do Aço, Autopista Fluminense, MS Via, Eco101 e Ecoponte, entre outros). A versão vigente é escolhida por recurso (URL do manifesto ao lado), então todos entram, cada um no seu Parquet (`quantidade-possiveis-infratores_<id8>.parquet`). Um arquivo de nome nu sem manifesto ao lado segue a regra do nome (só o mais recente de cada nome).
- **Cópia sob dois nomes.** `quantidade-possiveis-infratores@20260828.csv` (Autopista Fluminense) e o recurso `...aut-ae4f9bef@20260828` têm a mesma URL e o mesmo hash. O conversor trata como um só: entra o de nome com chave, e o de nome nu aparece como `gemeo` no `inventory()`. O mesmo vale, sem manifesto, para um arquivo de nome nu de mesmo carimbo, tamanho e `sha256` de um de nome com chave.
- **Velocidade é faixa.** `faixa_velocidade` (`velocidade` na fonte) traz faixas como `81 - 100 KM/h`, não a velocidade medida.

## Exemplos

Possíveis infratores por faixa de velocidade nos arquivos de 2022:

```python
import polars as pl

q = pl.scan_parquet("lake/antt/quantidade-possiveis-infratores/ano=2022/*.parquet")
resumo = (
    q.group_by("faixa_velocidade")
    .agg(pl.col("quantidade_veiculos").cast(pl.Int64).sum().alias("veiculos"))
    .sort("veiculos", descending=True)
    .collect()
)
```

## Referências

- Pacote: https://dados.antt.gov.br/dataset/quantidade-possiveis-infratores
- Dicionário de dados (PDF), no pacote: "Dicionário de Dados - Quantidade de Possíveis Infratores"
