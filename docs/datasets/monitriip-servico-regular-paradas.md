---
dataset:
  id: "monitriip-servico-regular-paradas"
  fonte: "antt"
  titulo: "Monitriip — serviço regular, paradas"
  resumo: "Paradas das viagens do transporte rodoviário regular interestadual e internacional de passageiros, registradas pelo equipamento embarcado do Monitriip, uma linha por parada."
  orgao: "Agência Nacional de Transportes Terrestres (ANTT)"
  pagina_oficial: "https://dados.antt.gov.br/dataset/monitriip-servico-regular-paradas"
  licenca: "Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas \"Request Rejected\"), o que limita a coleta."
  periodicidade: "mensal, a partir da segunda quinzena do mês, segundo o portal"
  cobertura: {inicio: "2019", fim: em-curso}
  unidade: "uma parada de uma viagem do serviço regular, com posição e horário"
  granularidade: {espacial: "ponto de parada (latitude e longitude)", temporal: "instante da parada (data e hora)"}
  formato_bruto: "CSV por mês (um recurso por mês), UTF-8, separador ponto e vírgula"
  lake: {estado: convertido, particoes: ["ano"], chave: [], colunas: 14}
  unidades_de_medida: {latitude: "graus", longitude: "graus", pdop: "adimensional"}
  dados_pessoais:
    - {coluna: "placa", categoria: "placa do veículo (identifica o veículo e, indiretamente, o motorista)"}
    - {coluna: "numero_imei", categoria: "identificador do equipamento"}
    - {coluna: "latitude", categoria: "localização"}
    - {coluna: "longitude", categoria: "localização"}
    - {coluna: "codigo_viagem", categoria: "identificador da viagem"}
  eras: []
  revisado_em: 2026-11-10
  versao_fetcher: 0.3.2
---

# Monitriip — serviço regular, paradas

## Resumo

Paradas das viagens do serviço regular de transporte rodoviário interestadual e internacional coletivo de passageiros, coletadas pelo Monitriip (Sistema de Monitoramento do Transporte Rodoviário Interestadual e Internacional Coletivo de Passageiros) da ANTT. Cada linha é uma parada com posição, motivo e horário.

## Ficha técnica

<!-- gerado:ficha -->

| Campo | Valor |
|---|---|
| Dataset | `antt/monitriip-servico-regular-paradas` |
| Órgão | Agência Nacional de Transportes Terrestres (ANTT) |
| Página oficial | https://dados.antt.gov.br/dataset/monitriip-servico-regular-paradas |
| Licença | Creative Commons Attribution (CC BY), conforme o conjunto no portal de dados abertos da ANTT: http://www.opendefinition.org/licenses/cc-by. Nenhuma restrição de uso ou redistribuição foi encontrada além da atribuição; o portal fica atrás de um firewall que rejeita acessos automatizados em excesso (respostas "Request Rejected"), o que limita a coleta. |
| Periodicidade | mensal, a partir da segunda quinzena do mês, segundo o portal |
| Cobertura | 2019 a em-curso |
| Unidade (uma linha) | uma parada de uma viagem do serviço regular, com posição e horário |
| Granularidade | espacial: ponto de parada (latitude e longitude); temporal: instante da parada (data e hora) |
| Formato bruto | CSV por mês (um recurso por mês), UTF-8, separador ponto e vírgula |
| Estado no lake | convertido |
| Partições | `ano` |
| Chave | — |
| Colunas | 14 |
| Unidades de medida | `latitude`: graus; `longitude`: graus; `pdop`: adimensional |
| Dados pessoais | `placa` (placa do veículo (identifica o veículo e, indiretamente, o motorista)); `numero_imei` (identificador do equipamento); `latitude` (localização); `longitude` (localização); `codigo_viagem` (identificador da viagem) |
| Eras | nenhuma |
| Revisado em | 2026-11-10 |
| Versão do fetcher | 0.3.2 |

## Origem e coleta

- O fetcher baixa os CSV do pacote `monitriip-servico-regular-paradas` (`https://dados.antt.gov.br/dataset/monitriip-servico-regular-paradas`), um recurso por mês desde janeiro de 2019 (71 CSV).
- No bruto: `monitriip-servico-regular-paradas_<mês>---viagens-do-servico-regular---par-<id>@AAAAMMDD.csv`; os arquivos antigos têm o nome nu `monitriip-servico-regular-paradas@AAAAMMDD.csv`, que recebeu meses diferentes ao longo do tempo.
- O pacote tem 71 meses, de 01/2019 a 12/2024 (sem 10/2024); cada mês é um arquivo de cerca de 100 MB. O conversor lê um arquivo vigente por mês. A cópia de nome nu de novembro de 2020 (`@20210105`) tem a mesma URL do recurso com chave e não entra duas vezes.

## Conteúdo

- Unidade de análise: uma parada. Chave não verificada.
- Cobertura anunciada pela fonte: anual a partir de 2019, atualização mensal. **O que o lake pode ter: 2019-01 a 2024-12**, exceto 2024-10 (que o pacote não tem). Nada depois de dezembro de 2024.
- Layout: 14 colunas, iguais nos cabeçalhos dos 71 arquivos vigentes (2 arquivos de abril e maio de 2020 abertos inteiros). O dicionário lista 14 campos com `data_viagem_programada`; o arquivo traz `data_viagem_progamada`.
- Nulos (amostra de 102.874 linhas de 2 arquivos): nenhum. Coordenadas: a longitude chega a `0.0` e a latitude a `2.80` em linhas isoladas, valores que não condizem com o território das linhas (não investigado).

## Variáveis

Descrições do dicionário de dados da ANTT ("Dicionário de Dados - Viagens do Serviço Regular - Paradas"). O Parquet é tipado (a tabela deriva do contrato de colunas do dataset). A coluna de partição `ano` não está nos arquivos.

| Coluna no lake | Na fonte | Tipo | Descrição | Unidade / códigos | Período |
|---|---|---|---|---|---|
| `codigo_viagem` | `codigo_viagem` | texto | Código de identificação da viagem do serviço regular; todas as paradas da mesma viagem repetem o código. | — | 2018 a 2025 |
| `cnpj` | `cnpj` | texto | CNPJ da transportadora, com 14 dígitos e sem máscara. | — | 2018 a 2025 |
| `placa` | `placa` | texto | Placa do veículo, nos padrões antigo (AAA0000) e Mercosul (AAA0A00); alguns valores trazem erros de digitação da fonte, mantidos como vieram. | — | 2018 a 2025 |
| `codigo_motivo_parada` | `motivo_parada` | texto | Código do motivo da parada, de 0 a 10. O dicionário da fonte não lista os significados. | — | 2018 a 2025 |
| `latitude` | `latitude` | número | Latitude do ponto da parada, em graus decimais (WGS 84), com até 20 casas decimais. A fonte mistura ponto e vírgula como separador decimal entre arquivos; os dois são lidos. | graus | 2018 a 2025 |
| `longitude` | `longitude` | número | Longitude do ponto da parada, em graus decimais (WGS 84), com até 20 casas decimais. A fonte mistura ponto e vírgula como separador decimal entre arquivos; os dois são lidos. | graus | 2018 a 2025 |
| `pdop` | `pdop` | número | PDOP (Position Dilution of Precision) do receptor de posicionamento no momento da parada: quanto menor, mais precisa a posição. A fonte mistura ponto e vírgula como separador decimal entre arquivos; os dois são lidos. | adimensional | 2018 a 2025 |
| `momento_parada` | `data_parada` | texto | Data e hora da parada, no horário local da fonte (Brasília, UTC-3), como a fonte grava: dd-mm-aaaa hh:mm:ss (por exemplo 10-12-2020 20:35:44). Fica texto porque o motor de tipos ainda não lê instante com hífen entre dia, mês e ano; o ano da partição `ano` sai desta coluna. | — | 2018 a 2025 |
| `numero_imei` | `numero_imei` | texto | Número IMEI do equipamento de transmissão (15 dígitos); alguns equipamentos trazem um identificador hexadecimal no lugar. | — | 2018 a 2025 |
| `numero_linha` | `nu_linha` | texto | Número da linha do serviço regular, com 8 dígitos e zeros à esquerda, como a fonte grava. | — | 2018 a 2025 |
| `tipo_viagem` | `tipo_viagem` | texto | Tipo da viagem: Regular ou Extra seguido de número de ordem (Extra01, Extra02 e assim por diante). | — | 2018 a 2025 |
| `data_viagem_programada` | `data_viagem_progamada` / `data_viagem_programada` | data | Data programada da viagem. A fonte grafa o cabeçalho como progamada. | — | 2018 a 2025 |
| `hora_viagem_programada` | `hora_viagem_progamada` / `hora_viagem_programada` | texto | Hora programada da viagem, como a fonte grava (hh:mm:ss, com ou sem fração de segundo zerada). A fonte grafa o cabeçalho como progamada. Fica texto porque o contrato não tem tipo de hora do dia; a data está em `data_viagem_programada`. | — | 2018 a 2025 |
| `sentido_linha_volta` | `sentido_linha` | lógico | Sentido da viagem na linha: falso para ida (0 na fonte) e verdadeiro para volta (1 na fonte). | — | 2018 a 2025 |

## No lake

- Dataset `antt/monitriip-servico-regular-paradas`, particionado por `ano`, um Parquet por arquivo (um por mês). O nome do Parquet é `monitriip-servico-regular-paradas_<id8>.parquet`, em que `<id8>` são os 8 primeiros caracteres do id do recurso na URL do manifesto (a chave vem do recurso, não do nome do arquivo).
- `ano` vem de `data_parada` (grupo de 4 dígitos, aqui `dd-mm-aaaa hh:mm:ss`).
- O Parquet é tipado pelo contrato de colunas do dataset (`src/antt_fetcher/contratos/monitriip-servico-regular-paradas.columns.toml`, lido por `antt_fetcher.lake.contrato`): nomes descritivos em português, datas `date`, quantidades `int32`, valores `decimal` exato, medidas `float64`; códigos e identificadores continuam texto. Latitude, longitude e PDOP são `float64`: a fonte mistura ponto e vírgula como separador decimal entre arquivos, e as três colunas ficam sem `separador_decimal` no contrato para o modo automático ler os dois (os valores têm 6 ou 20 casas, nunca ambíguas). `data_viagem_programada` é `date`; `sentido_linha_volta` é lógico (`1` volta, `0` ida). `data_parada` (`momento_parada`) e `hora_viagem_programada` ficam texto.
- Nomes antes do lake tipado (`schema_version` 2; o lake desta fonte é reconstruído a partir do bruto, sem `--force` por cima do anterior): `data_parada` → `momento_parada`, `data_viagem_progamada` → `data_viagem_programada`, `hora_viagem_progamada` → `hora_viagem_programada`, `motivo_parada` → `codigo_motivo_parada`, `nu_linha` → `numero_linha`, `sentido_linha` → `sentido_linha_volta`. Os nomes que não aparecem nesta lista não mudaram de nome (só de tipo).
- Esquema de referência (`monitriip-servico-regular-paradas.schema.json`): 14 colunas, gerado de 2 arquivos de amostra (abril e maio de 2020).

## Cuidados de uso

- **Nomes nus de meses diferentes.** O bruto tem arquivos de nome nu (`monitriip-servico-regular-paradas@AAAAMMDD.csv`), gravados por versões antigas do fetcher que davam o mesmo nome a recursos diferentes do pacote (um por mês, de 12/2020 a 12/2024). A versão vigente é escolhida por recurso (URL do manifesto ao lado), então todos entram, cada um no seu Parquet. Um arquivo de nome nu sem manifesto ao lado segue a regra do nome (só o mais recente de cada nome).
- **Cópia do mesmo mês com nome nu e com chave.** `monitriip-servico-regular-paradas@20210105.csv` e o recurso de novembro de 2020 têm a mesma URL e o mesmo hash no manifesto (96.359.391 bytes). O conversor trata como um só (mesmo que os tamanhos dos arquivos divirjam) e usa o de nome com chave; o de nome nu aparece como `gemeo` no `inventory()`.
- **Dado pessoal indireto.** Placa, IMEI e coordenadas por horário permitem seguir um veículo.
- **Instante da parada é texto.** `momento_parada` (`data_parada` na fonte) traz `dd-mm-aaaa hh:mm:ss`, horário de Brasília, e fica texto porque o motor de tipos ainda não lê instante com hífen entre dia, mês e ano (só com barra); quando o formato existir a coluna passa a `data_hora_parada` (`timestamp`). O `ano` da partição já sai dela. `data_viagem_programada` (`data_viagem_progamada` na fonte) é `date` (`aaaa-mm-dd`) e `hora_viagem_programada` é texto (`hh:mm:ss`, às vezes com fração zerada).
- **Decimais mistos.** `latitude`, `longitude` e `pdop` chegam com ponto em alguns arquivos e com vírgula em outros (cerca de 3,5% das linhas); o lake lê os dois.

## Exemplos

Paradas por motivo em abril de 2020 (partição `ano=2020`; a coluna `momento_parada` filtra o mês):

```python
import polars as pl

p = pl.scan_parquet("lake/antt/monitriip-servico-regular-paradas/ano=2020/*.parquet")
resumo = (
    p.filter(pl.col("momento_parada").str.slice(3, 7) == "04-2020")
    .group_by("codigo_motivo_parada")
    .agg(pl.len().alias("paradas"))
    .sort("paradas", descending=True)
    .collect()
)
```

## Referências

- Pacote: https://dados.antt.gov.br/dataset/monitriip-servico-regular-paradas
- Dicionário de dados (PDF), no pacote: "Dicionário de Dados - Viagens do Serviço Regular - Paradas"
