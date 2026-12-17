---
dataset:
  id: "praca-de-pedagio"
  fonte: "antt"
  titulo: "Praças de pedágio"
  resumo: "Cadastro das praças de pedágio das rodovias federais concedidas, com localização, sentido e situação."
  orgao: "Agência Nacional de Transportes Terrestres (ANTT)"
  pagina_oficial: "https://dados.antt.gov.br/dataset/praca-de-pedagio"
  licenca: "Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas \"Request Rejected\"), o que limita a coleta."
  periodicidade: "mensal segundo o portal (a cobertura temporal é anual)"
  cobertura: {inicio: "2026", fim: 2026}
  unidade: "uma praça de pedágio (por concessionária, rodovia, quilômetro e sentido)"
  granularidade: {espacial: "praça de pedágio (coordenadas, com UF e município)", temporal: "instantâneo; sem série temporal"}
  formato_bruto: "CSV único, Windows-1252, separador ponto e vírgula"
  lake: {estado: convertido, particoes: ["ano"], chave: [], colunas: 13}
  unidades_de_medida: {ano_pnv_snv: "ano", quilometro: "km", latitude: "graus", longitude: "graus"}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 0.3.2
---

# Praças de pedágio

## Resumo

Cadastro das praças de pedágio das rodovias federais concedidas, registrado no Sistema de Informação de Rodovias da ANTT. Serve para localizar as praças e ligar o tráfego (dataset `volume-trafego-praca-pedagio`) à rodovia e ao quilômetro.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `antt/praca-de-pedagio` |
| Órgão | Agência Nacional de Transportes Terrestres (ANTT) |
| Página oficial | https://dados.antt.gov.br/dataset/praca-de-pedagio |
| Licença | Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas "Request Rejected"), o que limita a coleta. |
| Periodicidade | mensal segundo o portal (a cobertura temporal é anual) |
| Cobertura | 2026 a 2026 |
| Unidade (uma linha) | uma praça de pedágio (por concessionária, rodovia, quilômetro e sentido) |
| Granularidade | espacial: praça de pedágio (coordenadas, com UF e município); temporal: instantâneo; sem série temporal |
| Formato bruto | CSV único, Windows-1252, separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | — |
| Colunas | 13 |
| Unidades de medida | `ano_pnv_snv`: ano; `quilometro`: km; `latitude`: graus; `longitude`: graus |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 0.3.2 |

## Origem e coleta

- O fetcher baixa o CSV `dados-dos-praas-de-pedgio.csv` do pacote `praca-de-pedagio` (`https://dados.antt.gov.br/dataset/praca-de-pedagio`); o pacote traz também um KMZ, não baixado.
- No bruto: `praca-de-pedagio@AAAAMMDD.csv`, com manifesto.

## Conteúdo

- Unidade de análise: uma praça (a combinação concessionária, praça, rodovia, quilômetro e sentido é única nas 289 linhas).
- Cobertura: instantâneo de 2026-11-03. O campo `ano_pnv_snv` (`ano_do_pnv_snv` na fonte) vai de 1996 a 2025 e não é o ano do registro.
- Layout: 13 colunas.
- Nulos (arquivo inteiro): `data_hora_inativacao` nula em 285 das 289 linhas (98,6%); as 4 preenchidas estão em linhas com `situacao = Ativo`, contradizendo o dicionário (inativação com situação inativa).

## Variáveis

Descrições do dicionário de dados da ANTT ("Dicionário de Dados - Dados dos Praças de Pedágio"). O Parquet é tipado (a tabela deriva do contrato de colunas do dataset). A coluna de partição `ano` não está nos arquivos.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `nome_concessionaria` | `concessionaria` | texto | Nome da concessionária que prestou as informações, como a fonte o publica (varia entre arquivos: com ou sem razão social completa, caixa alta ou baixa). | — | 2026 |
| `nome_praca_pedagio` | `praca_de_pedagio` | texto | Nome da praça de pedágio, como a concessionária o publica; é o mesmo nome da coluna `nome_praca_pedagio` de volume-trafego-praca-pedagio (a grafia pode variar entre os dois conjuntos). | — | 2026 |
| `ano_pnv_snv` | `ano_do_pnv_snv` | inteiro | Ano que representa as informações no Plano Nacional de Viação e Sistema Nacional de Viação (PNV/SNV): a versão do mapa da malha, não o ano do registro. | ano | 2026 |
| `rodovia` | `rodovia` | texto | Rodovia responsável pela concessionária, no formato da fonte (por exemplo BR-116; há valores livres, como Acesso para SP-278). | — | 2026 |
| `sigla_uf` | `uf` | texto | Sigla da unidade da federação da rodovia. | — | 2026 |
| `quilometro` | `km_m` | número | Quilômetro da praça na rodovia, com a metragem em fração decimal (40.5 é o quilômetro 40,5). | km | 2026 |
| `nome_municipio` | `municipal` / `Município` | texto | Nome do município onde a praça está localizada. A fonte chama a coluna de `municipal`; o dicionário a chama de Município. | — | 2026 |
| `tipo_pista` | `tipo_de_pista` | texto | Tipo da pista onde a praça está localizada (por exemplo Principal). | — | 2026 |
| `sentido` | `sentido` | texto | Sentido de cobrança da praça: Crescente, Decrescente ou Crescente/Decrescente. | — | 2026 |
| `situacao` | `situacao` | texto | Situação atual da praça (Ativo; o dicionário prevê também inativo). | — | 2026 |
| `data_hora_inativacao` | `data_da_inativacao` | data e hora | Data de registro da inativação da praça, quando inativa. A fonte grava meia-noite no fuso -03:00 (por exemplo 2026-05-07T00:00:00-03:00); o valor é convertido para UTC (03:00 UTC do mesmo dia). | — | 2026 |
| `latitude` | `latitude` | número | Latitude da praça, em graus decimais (WGS 84). | graus | 2026 |
| `longitude` | `longitude` | número | Longitude da praça, em graus decimais (WGS 84). | graus | 2026 |

## No lake

- Dataset `antt/praca-de-pedagio`, particionado por `ano`, um Parquet (`praca-de-pedagio_<id8>.parquet`, em que `<id8>` são os 8 primeiros caracteres do id do recurso na URL do manifesto).
- Dataset de fotografia sem período no nome: o `ano` é o do carimbo `@AAAAMMDD` do nome do arquivo (2026), com aviso no log, e não descarta linhas. `ano_pnv_snv` (`ano_do_pnv_snv` na fonte) não serve de partição.
- O Parquet é tipado pelo contrato de colunas do dataset (`src/antt_fetcher/contratos/praca-de-pedagio.columns.toml`, lido por `antt_fetcher.lake.contrato`): nomes descritivos em português, datas `date`, quantidades `int32`, valores `decimal` exato, medidas `float64`; códigos e identificadores continuam texto. A data de inativação traz o fuso `-03:00` e vira `timestamp_utc` (meia-noite de Brasília é 03:00 UTC).
- Nomes antes do lake tipado (`schema_version` 2; o lake desta fonte é reconstruído a partir do bruto, sem `--force` por cima do anterior): `ano_do_pnv_snv` → `ano_pnv_snv`, `concessionaria` → `nome_concessionaria`, `data_da_inativacao` → `data_hora_inativacao`, `km_m` → `quilometro`, `municipal` → `nome_municipio`, `praca_de_pedagio` → `nome_praca_pedagio`, `tipo_de_pista` → `tipo_pista`, `uf` → `sigla_uf`. Os nomes que não aparecem nesta lista não mudaram de nome (só de tipo).
- Esquema de referência (`praca-de-pedagio.schema.json`): 13 colunas, gerado da conversão do arquivo inteiro.

## Cuidados de uso

- **`ano` do lake é o da coleta**, não de uma data do dado; uma nova fotografia cairá em outro `ano` ou substituirá esta, conforme o carimbo.
- **Inativação em praça ativa.** Quatro praças com `situacao = Ativo` têm `data_hora_inativacao` preenchida (2024-07-26, 2026-05-07 e 2026-05-22); a fonte não explica.
- **Rodovia livre.** `rodovia` tem valores como `Saída para BR-153`; não é só `BR-nnn`.
- **Coluna `municipal`.** O dicionário diz `Município`; o arquivo traz `municipal`.

## Exemplos

Praças por UF e concessionária:

```python
import polars as pl

p = pl.scan_parquet("lake/antt/praca-de-pedagio/ano=2026/*.parquet")
resumo = (
    p.group_by("sigla_uf", "nome_concessionaria")
    .agg(pl.len().alias("pracas"))
    .sort("sigla_uf", "nome_concessionaria")
    .collect()
)
```

## Referências

- Pacote: https://dados.antt.gov.br/dataset/praca-de-pedagio
- Dicionário de dados (PDF), no pacote: "Dicionário de Dados - Dados dos Praças de Pedágio"
