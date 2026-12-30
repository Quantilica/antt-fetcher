---
dataset:
  id: "vale-pedagio-obrigatorio"
  fonte: "antt"
  titulo: "Vale-Pedágio Obrigatório (VPO)"
  resumo: "Emissões mensais de Vale-Pedágio Obrigatório agregadas por categoria do transportador e modelo."
  orgao: "Agência Nacional de Transportes Terrestres (ANTT)"
  pagina_oficial: "https://dados.antt.gov.br/dataset/vale-pedagio-obrigatorio"
  licenca: "Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas \"Request Rejected\"), o que limita a coleta."
  periodicidade: "mensal segundo o portal"
  cobertura: {inicio: "2025-04", fim: em-curso}
  unidade: "as emissões de VPO de um mês, uma categoria de transportador e um modelo"
  granularidade: {espacial: "nacional", temporal: "mês"}
  formato_bruto: "CSV único, Windows-1252, separador ponto e vírgula, sem aspas"
  lake: {estado: convertido, particoes: ["ano"], chave: ["ano", "mes", "categoria_transportador", "modelo_vpo"], colunas: 7}
  unidades_de_medida: {ano: "ano", mes: "mês", quantidade_transportadores: "transportadores", quantidade_veiculos: "veículos", quantidade_vpos: "VPOs", valor_vpos: "não informada pela fonte"}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 0.3.2
---

# Vale-Pedágio Obrigatório (VPO)

## Resumo

Dados mensais das emissões de Vale-Pedágio Obrigatório (VPO), por categoria do transportador e modelo, da ANTT (Superintendência de Cargas). O pacote no portal não lista recursos e não publica dicionário; as descrições abaixo vêm só dos cabeçalhos do arquivo.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `antt/vale-pedagio-obrigatorio` |
| Órgão | Agência Nacional de Transportes Terrestres (ANTT) |
| Página oficial | https://dados.antt.gov.br/dataset/vale-pedagio-obrigatorio |
| Licença | Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas "Request Rejected"), o que limita a coleta. |
| Periodicidade | mensal segundo o portal |
| Cobertura | 2025-04 a em-curso |
| Unidade (uma linha) | as emissões de VPO de um mês, uma categoria de transportador e um modelo |
| Granularidade | espacial: nacional; temporal: mês |
| Formato bruto | CSV único, Windows-1252, separador ponto e vírgula, sem aspas |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | `ano`, `mes`, `categoria_transportador`, `modelo_vpo` |
| Colunas | 7 |
| Unidades de medida | `ano`: ano; `mes`: mês; `quantidade_transportadores`: transportadores; `quantidade_veiculos`: veículos; `quantidade_vpos`: VPOs; `valor_vpos`: não informada pela fonte |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 0.3.2 |

## Origem e coleta

- O fetcher baixa um CSV único (`vpo-vale-pedagio-obrigatorio.csv`) do endereço registrado no pacote `vale-pedagio-obrigatorio` (`https://dados.antt.gov.br/dataset/vale-pedagio-obrigatorio`). O pacote exibe 0 recursos na API do portal em 2026-11-10; o arquivo existe no endereço de download.
- No bruto: `vale-pedagio-obrigatorio@AAAAMMDD.csv` (data da última modificação), com manifesto.

## Conteúdo

- Unidade de análise: o conjunto de emissões de um mês, uma categoria de transportador e um modelo (a combinação é única nas 75 linhas conferidas).
- Cobertura anunciada pela fonte: mensal. O que veio: abril de 2025 a outubro de 2026 (19 meses), **com outubro de 2026 parcial**, pois o arquivo é de 2026-10-06.
- Layout: 8 colunas; 75 linhas, que é o total de linhas do CSV menos o cabeçalho. Sem nulos.

## Variáveis

Cabeçalhos do CSV (sem dicionário da fonte): onde a coluna não é definida pela fonte, a descrição diz "sem dicionário publicado". O Parquet é tipado (a tabela deriva do contrato de colunas do dataset). `ano` é a partição (vem de `Ano de Emissão`) e não fica dentro dos arquivos.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `ano` | `Ano de Emissão` | inteiro | Ano de emissão do Vale-Pedágio Obrigatório. É a partição `ano`: a coluna não fica dentro do Parquet. | ano | — |
| `mes` | `Mês de Emissão` | inteiro | Mês de emissão do Vale-Pedágio Obrigatório, de 1 a 12 (a fonte não usa zero à esquerda). | mês | 2025 a 2026 |
| `categoria_transportador` | `Categoria do Transportador` | texto | Categoria do transportador: ETC (empresa de transporte rodoviário de cargas), CTC (cooperativa), TAC (transportador autônomo) ou Não Informado. | — | 2025 a 2026 |
| `modelo_vpo` | `Modelo do VPO` | texto | Modelo do Vale-Pedágio Obrigatório (por exemplo Tag). | — | 2025 a 2026 |
| `quantidade_transportadores` | `Nº de Transportadores` | inteiro | Número de transportadores no mês e na categoria. | transportadores | 2025 a 2026 |
| `quantidade_veiculos` | `Nº de Veículos` | inteiro | Número de veículos no mês e na categoria. | veículos | 2025 a 2026 |
| `quantidade_vpos` | `Nº de VPOs` | inteiro | Número de Vales-Pedágio Obrigatórios emitidos no mês e na categoria. | VPOs | 2025 a 2026 |
| `valor_vpos` | `Valor dos VPOs` | decimal | Valor dos Vales-Pedágio Obrigatórios emitidos no mês e na categoria. A fonte não informa a unidade nem a moeda (a leitura como reais não está confirmada). Ponto decimal, com uma ou duas casas. | não informada pela fonte | 2025 a 2026 |

## No lake

- Dataset `antt/vale-pedagio-obrigatorio`, particionado por `ano` (de `ano_de_emissao`, partições 2025 e 2026), um Parquet por ano e arquivo (`vale-pedagio-obrigatorio_<id8>.parquet`, em que `<id8>` são os 8 primeiros caracteres do id do recurso na URL do manifesto).
- O Parquet é tipado pelo contrato de colunas do dataset (`src/antt_fetcher/contratos/vale-pedagio-obrigatorio.columns.toml`, lido por `antt_fetcher.lake.contrato`): nomes descritivos em português, datas `date`, quantidades `int32`, valores `decimal` exato, medidas `float64`; códigos e identificadores continuam texto. `Ano de Emissão` é a partição `ano` (a coluna não é gravada nos dados); `Mês de Emissão` é `mes` (`int32`, de 1 a 12).
- Nomes antes do lake tipado (`schema_version` 2; o lake desta fonte é reconstruído a partir do bruto, sem `--force` por cima do anterior): `ano_de_emissao` → `ano`, `categoria_do_transportador` → `categoria_transportador`, `mes_de_emissao` → `mes`, `modelo_do_vpo` → `modelo_vpo`, `no_de_transportadores` → `quantidade_transportadores`, `no_de_veiculos` → `quantidade_veiculos`, `no_de_vpos` → `quantidade_vpos`, `valor_dos_vpos` → `valor_vpos`. Os nomes que não aparecem nesta lista não mudaram de nome (só de tipo).
- Esquema de referência (`vale-pedagio-obrigatorio.schema.json`): 7 colunas (o contrato tem 8; `ano` é a partição), gerado da conversão do arquivo inteiro.

## Cuidados de uso

- **Mês corrente parcial.** O último mês do arquivo (outubro de 2026) tem só os dias até a data de geração; não o compare com meses fechados.
- **Unidade do valor não informada.** A fonte não diz se `valor_vpos` é a soma em reais; a leitura como reais não está confirmada.
- **`Não Informado`** aparece como categoria do transportador (mantido como texto).
- **O pacote está sem recursos na API.** Se o endereço de download mudar, o fetcher não o encontra pelo catálogo do portal.

## Exemplos

Valor total de VPOs por mês (unidade conforme a fonte, não confirmada):

```python
import polars as pl

v = pl.scan_parquet(
    "lake/antt/vale-pedagio-obrigatorio/ano=*/*.parquet", include_file_paths="arquivo"
)
mensal = (
    v.with_columns(ano=pl.col("arquivo").str.extract(r"ano=(\d{4})").cast(pl.Int32))
    .group_by("ano", "mes")
    .agg(pl.col("valor_vpos").sum().alias("valor"))
    .sort("ano", "mes")
    .collect()
)
```

## Referências

- Pacote: https://dados.antt.gov.br/dataset/vale-pedagio-obrigatorio
- Dicionário de dados: não publicado pela fonte
