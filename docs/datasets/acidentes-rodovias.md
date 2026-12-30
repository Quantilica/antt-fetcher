---
dataset:
  id: "acidentes-rodovias"
  fonte: "antt"
  titulo: "Acidentes nas rodovias concedidas (demonstrativos de acidentes)"
  resumo: "Ocorrências de acidentes registradas pelas concessionárias de rodovias federais, uma linha por ocorrência, com tipo, local, veículos envolvidos e vítimas."
  orgao: "Agência Nacional de Transportes Terrestres (ANTT)"
  pagina_oficial: "https://dados.antt.gov.br/dataset/acidentes-rodovias"
  licenca: "Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas \"Request Rejected\"), o que limita a coleta."
  periodicidade: "trimestral segundo o portal"
  cobertura: {inicio: "2015", fim: em-curso}
  unidade: "uma ocorrência de acidente registrada por uma concessionária"
  granularidade: {espacial: "quilômetro da rodovia (trecho e sentido), por concessionária", temporal: "ocorrência (data e hora)"}
  formato_bruto: "CSV (cada recurso do pacote é um arquivo), Windows-1252 na maior parte (alguns UTF-8), separador ponto e vírgula, texto entre aspas só em parte dos arquivos"
  lake: {estado: convertido, particoes: ["ano"], chave: [], colunas: 24}
  unidades_de_medida: {quantidade_automoveis: "veículos", quantidade_bicicletas: "veículos", quantidade_caminhoes: "veículos", quantidade_motos: "veículos", quantidade_onibus: "veículos", quantidade_outros_veiculos: "veículos", quantidade_veiculos_tracao_animal: "veículos", quantidade_veiculos_cargas_especiais: "veículos", quantidade_tratores_maquinas: "veículos", quantidade_utilitarios: "veículos", quantidade_ilesos: "pessoas", quantidade_levemente_feridos: "pessoas", quantidade_moderadamente_feridos: "pessoas", quantidade_gravemente_feridos: "pessoas", quantidade_mortos: "pessoas"}
  dados_pessoais: nenhum
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 0.3.2
---

# Acidentes nas rodovias concedidas (demonstrativos de acidentes)

## Resumo

Registros de acidentes informados pelas concessionárias de rodovias federais à ANTT (Superintendência de Infraestrutura Rodoviária). Cada concessionária publica o seu CSV, e o dataset reúne todos num só layout. Serve para contar ocorrências, vítimas e veículos por trecho, tipo de acidente e período.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `antt/acidentes-rodovias` |
| Órgão | Agência Nacional de Transportes Terrestres (ANTT) |
| Página oficial | https://dados.antt.gov.br/dataset/acidentes-rodovias |
| Licença | Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas "Request Rejected"), o que limita a coleta. |
| Periodicidade | trimestral segundo o portal |
| Cobertura | 2015 a em-curso |
| Unidade (uma linha) | uma ocorrência de acidente registrada por uma concessionária |
| Granularidade | espacial: quilômetro da rodovia (trecho e sentido), por concessionária; temporal: ocorrência (data e hora) |
| Formato bruto | CSV (cada recurso do pacote é um arquivo), Windows-1252 na maior parte (alguns UTF-8), separador ponto e vírgula, texto entre aspas só em parte dos arquivos |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | — |
| Colunas | 24 |
| Unidades de medida | `quantidade_automoveis`: veículos; `quantidade_bicicletas`: veículos; `quantidade_caminhoes`: veículos; `quantidade_motos`: veículos; `quantidade_onibus`: veículos; `quantidade_outros_veiculos`: veículos; `quantidade_veiculos_tracao_animal`: veículos; `quantidade_veiculos_cargas_especiais`: veículos; `quantidade_tratores_maquinas`: veículos; `quantidade_utilitarios`: veículos; `quantidade_ilesos`: pessoas; `quantidade_levemente_feridos`: pessoas; `quantidade_moderadamente_feridos`: pessoas; `quantidade_gravemente_feridos`: pessoas; `quantidade_mortos`: pessoas |
| Dados pessoais | nenhum |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 0.3.2 |

## Origem e coleta

- O fetcher baixa os CSV do pacote `acidentes-rodovias` do portal de dados abertos da ANTT (`https://dados.antt.gov.br/dataset/acidentes-rodovias`): um recurso por concessionária (44 CSV), mais o dicionário de dados e o painel.
- No bruto: `acidentes-rodovias_<recurso>-<id>@AAAAMMDD.csv` (data da última modificação na fonte); alguns arquivos antigos têm o nome nu `acidentes-rodovias@AAAAMMDD.csv`.
- Cada concessionária tem o seu recurso; o conversor lê um arquivo vigente por recurso (veja os cuidados de uso).

## Conteúdo

- Unidade de análise: uma ocorrência de uma concessionária. Chave não verificada (o `numero_ocorrencia`, `n_da_ocorrencia` na fonte, é controle da concessionária, não único entre elas).
- Cobertura: as partições vão de 2015 a 2026 (amostra de 6 arquivos; 2015 é o ano mais antigo visto, o resto da cobertura depende do arquivo de cada concessionária).
- Layout: 24 colunas em quase todos os arquivos; dois arquivos de nome nu (`@20251128` e `@20260628`) têm 23, sem `tipo_de_pista`. Nenhuma outra quebra foi vista (cabeçalho conferido em todos os arquivos vigentes).
- Nulos (amostra de 14.854 linhas de 6 arquivos): `tipo_pista` é nulo em 28,2% (os arquivos que a trazem em branco) e `sentido` em 1 linha; os demais campos não têm nulo. Sem perda de linhas: o lake tem as linhas dos CSV menos o cabeçalho.

## Variáveis

Descrições do dicionário de dados da ANTT ("Dicionário de Dados - Acidentes"). O Parquet é tipado (a tabela deriva do contrato de colunas do dataset). A coluna de partição `ano` não está nos arquivos.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `data_ocorrencia` | `data` / `data_do_acidente` / `data_acidente` / `data_da_ocorrencia` | data | Data da ocorrência (dia do calendário). A fonte grava dd/mm/aaaa (o dicionário diz DD/MM/AA); o cabeçalho é `data` nos arquivos atuais e o conversor também aceita data_do_acidente, data_acidente e data_da_ocorrencia, nomes que algumas concessionárias já usaram. | — | 2010 a 2026 |
| `hora_ocorrencia` | `horario` | hora | Horário de registro da ocorrência, em hh:mm:ss, no horário local da concessionária. A data está em `data_ocorrencia`. | — | 2010 a 2026 |
| `numero_ocorrencia` | `n_da_ocorrencia` | texto | Número de controle da ocorrência na concessionária, como a fonte grava. Fica texto: tem zeros à esquerda (0015), sufixo decimal (12.0) e marcas (3198*) em alguns arquivos. | — | 2010 a 2026 |
| `tipo_ocorrencia` | `tipo_de_ocorrencia` | texto | Classificação da ocorrência: se houve ou não vítima. Cada concessionária usa o seu vocabulário (com vítima, sem vítima, códigos como AC03 - Acidente...). | — | 2010 a 2026 |
| `quilometro` | `km` | texto | Marco quilométrico do fato, como a fonte grava. Fica texto: a maior parte é km com vírgula decimal (334,5), mas parte dos arquivos usa estaca em quilômetro mais metros (0+000, 98+200) e alguns trazem prefixo de letra (a101,21), formatos que o contrato não converte sem perder o valor. | km | 2010 a 2026 |
| `trecho` | `trecho` | texto | Rodovia e estado do trecho, no formato da fonte (por exemplo BR-116/SP, 317/PR; há valores livres, como Contorno). | — | 2010 a 2026 |
| `sentido` | `sentido` | texto | Sentido da pista (Norte, Sul, Crescente, Decrescente, Todos e outros valores livres, conforme a concessionária). | — | 2010 a 2026 |
| `tipo_acidente` | `tipo_de_acidente` | texto | Classificação do tipo de acidente. Vocabulário livre, sem lista padronizada (centenas de valores distintos entre as concessionárias). | — | 2010 a 2026 |
| `quantidade_automoveis` | `automovel` | inteiro | Quantidade de automóveis envolvidos na ocorrência. | veículos | 2010 a 2026 |
| `quantidade_bicicletas` | `bicicleta` | inteiro | Quantidade de bicicletas envolvidas na ocorrência. | veículos | 2010 a 2026 |
| `quantidade_caminhoes` | `caminhao` | inteiro | Quantidade de caminhões envolvidos na ocorrência (21 linhas da fonte trazem valor negativo, mantido como veio). | veículos | 2010 a 2026 |
| `quantidade_motos` | `moto` | inteiro | Quantidade de motocicletas envolvidas na ocorrência. | veículos | 2010 a 2026 |
| `quantidade_onibus` | `onibus` | inteiro | Quantidade de ônibus envolvidos na ocorrência. | veículos | 2010 a 2026 |
| `quantidade_outros_veiculos` | `outros` | inteiro | Quantidade de outros veículos envolvidos na ocorrência. | veículos | 2010 a 2026 |
| `quantidade_veiculos_tracao_animal` | `tracao_animal` | inteiro | Quantidade de veículos de tração animal envolvidos na ocorrência. | veículos | 2010 a 2026 |
| `quantidade_veiculos_cargas_especiais` | `transporte_de_cargas_especiais` | inteiro | Quantidade de veículos de transporte de cargas especiais envolvidos na ocorrência. | veículos | 2010 a 2026 |
| `quantidade_tratores_maquinas` | `trator_maquinas` | inteiro | Quantidade de tratores e máquinas envolvidos na ocorrência. | veículos | 2010 a 2026 |
| `quantidade_utilitarios` | `utilitarios` | inteiro | Quantidade de utilitários envolvidos na ocorrência. | veículos | 2010 a 2026 |
| `quantidade_ilesos` | `ilesos` | inteiro | Número de pessoas ilesas (sem lesão ou ferimentos). | pessoas | 2010 a 2026 |
| `quantidade_levemente_feridos` | `levemente_feridos` | inteiro | Número de pessoas com lesão ou ferimentos leves. | pessoas | 2010 a 2026 |
| `quantidade_moderadamente_feridos` | `moderadamente_feridos` | inteiro | Número de pessoas com lesão ou ferimentos moderados. | pessoas | 2010 a 2026 |
| `quantidade_gravemente_feridos` | `gravemente_feridos` | inteiro | Número de pessoas com lesão ou ferimentos graves. | pessoas | 2010 a 2026 |
| `quantidade_mortos` | `mortos` | inteiro | Número de óbitos da ocorrência. | pessoas | 2010 a 2026 |
| `tipo_pista` | `tipo_de_pista` | texto | Tipo da pista (Principal ou Marginal). Não consta do dicionário da ANTT e falta nos arquivos mais antigos de algumas concessionárias; nesses fica nulo. | — | 2010 a 2026 |

## No lake

- Dataset `antt/acidentes-rodovias`, particionado por `ano`, um Parquet por arquivo de origem (um por concessionária). O nome do Parquet é `acidentes-rodovias_<id8>.parquet`, em que `<id8>` são os 8 primeiros caracteres do id do recurso na URL do manifesto (a chave vem do recurso, não do nome do arquivo).
- `ano` vem de `data` (grupo de 4 dígitos). Data com ano de 2 dígitos (o dicionário fala em `DD/MM/AA`) não gera ano e a linha iria para a partição `__HIVE_DEFAULT_PARTITION__`; não houve nas amostras.
- O Parquet é tipado pelo contrato de colunas do dataset (`src/antt_fetcher/contratos/acidentes-rodovias.columns.toml`, lido por `antt_fetcher.lake.contrato`): nomes descritivos em português, datas `date`, quantidades `int32`, valores `decimal` exato, medidas `float64`; códigos e identificadores continuam texto. `hora_ocorrencia` é `time` (`hh:mm:ss`). O quilômetro (`quilometro`) fica texto (veja os cuidados de uso).
- Arquivos com aspas internas soltas são reparados (`"barreira ou "submarino"`), com aviso no log.
- Nomes antes do lake tipado (`schema_version` 2; o lake desta fonte é reconstruído a partir do bruto, sem `--force` por cima do anterior): `automovel` → `quantidade_automoveis`, `bicicleta` → `quantidade_bicicletas`, `caminhao` → `quantidade_caminhoes`, `data` → `data_ocorrencia`, `gravemente_feridos` → `quantidade_gravemente_feridos`, `horario` → `hora_ocorrencia`, `ilesos` → `quantidade_ilesos`, `km` → `quilometro`, `levemente_feridos` → `quantidade_levemente_feridos`, `moderadamente_feridos` → `quantidade_moderadamente_feridos`, `mortos` → `quantidade_mortos`, `moto` → `quantidade_motos`, `n_da_ocorrencia` → `numero_ocorrencia`, `onibus` → `quantidade_onibus`, `outros` → `quantidade_outros_veiculos`, `tipo_de_acidente` → `tipo_acidente`, `tipo_de_ocorrencia` → `tipo_ocorrencia`, `tipo_de_pista` → `tipo_pista`, `tracao_animal` → `quantidade_veiculos_tracao_animal`, `transporte_de_cargas_especiais` → `quantidade_veiculos_cargas_especiais`, `trator_maquinas` → `quantidade_tratores_maquinas`, `utilitarios` → `quantidade_utilitarios`. Os nomes que não aparecem nesta lista não mudaram de nome (só de tipo).
- Esquema de referência (`acidentes-rodovias.schema.json`): 24 colunas, gerado de 6 arquivos de amostra.

## Cuidados de uso

- **Recursos de nome nu se somam aos demais.** O bruto tem arquivos de nome nu (`acidentes-rodovias@AAAAMMDD.csv`), gravados por versões antigas do fetcher que davam o mesmo nome a recursos diferentes do pacote (aqui, `@20251128` é o recurso `demostrativo_acidentes_eco101.csv`, 5,7 MB, e `@20260628` o `demostrativo_acidentes_viamineira.csv`). A versão vigente é escolhida por recurso (URL do manifesto ao lado), então os dois entram, cada um no seu Parquet (`acidentes-rodovias_<id8>.parquet`). Um arquivo de nome nu sem manifesto ao lado segue a regra do nome (só o mais recente de cada nome).
- **Valores livres entre concessionárias.** `tipo_ocorrencia`, `trecho`, `quilometro` e `sentido` não seguem um padrão comum (códigos `AC03 - ...`, `N04`, `334,5`); normalize antes de agregar entre concessionárias.
- **Quilômetro fica texto.** `quilometro` mistura km com vírgula decimal (`334,5`; 972.582 linhas, 99,95%), estaca em quilômetro mais metros (`0+000`, `98+200`; 438 linhas) e valores com prefixo de letra (`a101,21`; 19 linhas). Três dos 320 arquivos passam do limite de 0,1% de valores que não convertem (o pior tem 25% de estacas), e o contrato não pode declarar uma segunda coluna com o mesmo cabeçalho para guardar o texto original ao lado de uma coluna numérica; converter só a parte limpa perderia as estacas. Para o quilômetro numérico, converta o texto na leitura (`334,5` com ponto no lugar da vírgula) e trate à parte as estacas.
- **Hora é `time`.** `hora_ocorrencia` (`hh:mm:ss`) é a hora do dia, sem fuso; a data está em `data_ocorrencia`.
- **Contagens negativas.** `quantidade_caminhoes` traz o valor `-1` ou `-2` em 21 linhas, como a fonte publica.
- **`numero_ocorrencia` é texto**, com zeros à esquerda (`0015`), sufixo decimal (`12.0`) e marcas (`3198*`) em parte dos arquivos.
- **Dicionário diverge dos dados.** O dicionário diz `DD/MM/AA` para `data` e os arquivos trazem ano de 4 dígitos; `tipo_de_pista` existe nos arquivos e não no dicionário.

## Exemplos

Ocorrências e mortos por ano e concessionária-arquivo (a coluna de concessionária não existe; use o nome do arquivo de origem se precisar):

```python
import polars as pl

ac = pl.scan_parquet(
    "lake/antt/acidentes-rodovias/ano=*/*.parquet", include_file_paths="arquivo"
)
resumo = (
    ac.group_by("arquivo")
    .agg(
        pl.len().alias("ocorrencias"),
        pl.col("quantidade_mortos").cast(pl.Int64).sum().alias("mortos"),
    )
    .collect()
)
```

O exemplo mostra o padrão de leitura; foi validado sobre a conversão de amostra de 2026-11-10 (14.854 linhas).

## Referências

- Pacote: https://dados.antt.gov.br/dataset/acidentes-rodovias
- Dicionário de dados (PDF), no pacote: "Dicionário de Dados - Acidentes"
