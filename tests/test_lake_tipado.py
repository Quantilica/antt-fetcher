"""Testes do Parquet tipado do lake da ANTT (contratos de colunas)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time
from decimal import Decimal
from importlib import resources
from pathlib import Path

import pytest

pytest.importorskip("quantilica.analytics.lake")

import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from lake_modulos import remendar  # noqa: E402
from quantilica.analytics.lake import check_dataset  # noqa: E402
from quantilica.analytics.lake_nomes import (  # noqa: E402
    nome_conforma,
    tipo_logico_de_arrow,
    tipos_logicos_esperados,
)
from quantilica.analytics.schema import DataContract  # noqa: E402

from antt_fetcher.lake import SOURCE_ID, contrato, converter  # noqa: E402

DATE = "date32[day]"
DEC2 = "decimal128(18, 2)"
TS_UTC = "timestamp[us, tz=UTC]"
TS = "timestamp[us]"
TIME = "time64[us]"

# Colunas do contrato que são a partição ``ano``: não ficam dentro do Parquet.
PARTICAO = {"ano"}


@dataclass(frozen=True)
class Case:
    """Um CSV sintético que imita o real e o Parquet que ele deve dar."""

    dataset_id: str
    group: str
    file_name: str
    header: str
    rows: tuple[str, ...]
    schema: dict[str, str]
    first_row: dict[str, object]
    partition: str
    # URL do manifesto: o ano vem do período do nome original (ciot, rntrc).
    url: str | None = None
    encoding: str = "utf-8"
    extra: dict[str, object] = field(default_factory=dict)

    @property
    def csv(self) -> str:
        return "\n".join((self.header, *self.rows)) + "\n"


_RAAF = "relatorio-de-acompanhamento-de-acidentes-ferroviarios-raaf"
RAAF_ID = "relatorio-acompanhamento-acidentes-ferroviarios-raaf"

_ACID_COLS = (
    "data;horario;n_da_ocorrencia;tipo_de_ocorrencia;km;trecho;sentido;"
    "tipo_de_acidente;automovel;bicicleta;caminhao;moto;onibus;outros;"
    "tracao_animal;transporte_de_cargas_especiais;trator_maquinas;utilitarios;"
    "ilesos;levemente_feridos;moderadamente_feridos;gravemente_feridos;mortos;"
    "tipo_de_pista"
)
_EQUIP_COLS = (
    "concessionaria;identificador;rodovia;uf;km_m;municipio;tipo_de_pista;"
    "latitude;longitude;{data};sentido_da_passagem;faixa_da_passagem;{faixa};"
    "tipo_de_veiculo;volume_total"
)
_EQUIP_SCHEMA = {
    "nome_concessionaria": "string",
    "identificador_equipamento": "string",
    "rodovia": "string",
    "sigla_uf": "string",
    "quilometro": "double",
    "nome_municipio": "string",
    "tipo_pista": "string",
    "latitude": "double",
    "longitude": "double",
    "data_passagem": DATE,
    "sentido_passagem": "string",
    "numero_faixa": "int32",
    "faixa_velocidade": "string",
    "tipo_veiculo": "string",
    "quantidade_veiculos": "int32",
}
_EQUIP_FIRST = {
    "nome_concessionaria": "VIA CRISTAIS",
    "identificador_equipamento": "D0880",
    "quilometro": 462.95,
    "latitude": -19.420795,
    "data_passagem": date(2025, 12, 31),
    "numero_faixa": 1,
    "faixa_velocidade": "101 - 120 ",
    "quantidade_veiculos": 2,
}
_EQUIP_ROWS = (
    "VIA CRISTAIS;D0880;BR-40;MG;462.950;Sete Lagoas;Principal;-19.420795;"
    "-44.339028;31/12/2025;Crescente;1;101 - 120 ;Comercial;2",
    "VIA CRISTAIS;D0881;BR-40;MG;463.100;Sete Lagoas;Marginal;-19.421;-44.34;"
    "30/12/2025;Decrescente;2;21 - 50 KM;;15",
)

CASES = (
    Case(
        dataset_id="volume-trafego-praca-pedagio",
        group="rodovias",
        file_name="volume-trafego-praca-pedagio@20261101.csv",
        header=(
            "concessionaria;mes_ano;sentido;praca;tipo_cobranca;categoria;"
            "tipo_de_veiculo;volume_total"
        ),
        rows=(
            "AUTOPISTA FERNÃO DIAS;26/02/2024;Crescente;P01 - Floresta;Automática;"
            "Categoria 6;Passeio;1234,00",
            "AUTOPISTA FERNÃO DIAS;27/02/2024;crescente ;P01 - Floresta;OCR/PLACA;"
            "Veículo Comercial 3 eixos;COMERCIAL;-108,50",
        ),
        schema={
            "nome_concessionaria": "string",
            "data_trafego": DATE,
            "sentido": "string",
            "nome_praca_pedagio": "string",
            "tipo_cobranca": "string",
            "categoria_veiculo": "string",
            "tipo_veiculo": "string",
            "quantidade_veiculos": DEC2,
            "granularidade": "string",
        },
        first_row={
            "nome_concessionaria": "AUTOPISTA FERNÃO DIAS",
            "data_trafego": date(2024, 2, 26),
            "tipo_cobranca": "Automática",
            "quantidade_veiculos": Decimal("1234.00"),
            "granularidade": "dia",
        },
        partition="ano=2024",
    ),
    Case(
        dataset_id="acidentes-rodovias",
        group="rodovias",
        file_name="acidentes-rodovias@20261101.csv",
        header=_ACID_COLS,
        rows=(
            "12/05/2024;18:40:05;0015;sem vítima;334,5;BR-116/SP;Norte;"
            "Colisão traseira;2;0;1;0;0;0;0;0;0;0;3;1;0;0;0;Principal",
            "13/05/2024;07:01:00;12.0;com vítima;98+200;317/PR;Sul;Capotamento;"
            "1;0;0;1;0;0;0;0;0;0;0;0;1;0;1;",
        ),
        schema={
            "data_ocorrencia": DATE,
            "hora_ocorrencia": TIME,
            "numero_ocorrencia": "string",
            "tipo_ocorrencia": "string",
            "quilometro": "string",
            "trecho": "string",
            "sentido": "string",
            "tipo_acidente": "string",
            "quantidade_automoveis": "int32",
            "quantidade_bicicletas": "int32",
            "quantidade_caminhoes": "int32",
            "quantidade_motos": "int32",
            "quantidade_onibus": "int32",
            "quantidade_outros_veiculos": "int32",
            "quantidade_veiculos_tracao_animal": "int32",
            "quantidade_veiculos_cargas_especiais": "int32",
            "quantidade_tratores_maquinas": "int32",
            "quantidade_utilitarios": "int32",
            "quantidade_ilesos": "int32",
            "quantidade_levemente_feridos": "int32",
            "quantidade_moderadamente_feridos": "int32",
            "quantidade_gravemente_feridos": "int32",
            "quantidade_mortos": "int32",
            "tipo_pista": "string",
        },
        first_row={
            "data_ocorrencia": date(2024, 5, 12),
            "hora_ocorrencia": time(18, 40, 5),
            "numero_ocorrencia": "0015",
            "quilometro": "334,5",
            "quantidade_automoveis": 2,
            "quantidade_caminhoes": 1,
            "quantidade_ilesos": 3,
            "tipo_pista": "Principal",
        },
        partition="ano=2024",
    ),
    Case(
        dataset_id="rntrc",
        group="cargas",
        file_name="rntrc@20261101.csv",
        header=(
            "nome_transportador;numero_rntrc;data_primeiro_cadastro;situacao_rntrc;"
            "cpfcnpjtransportador;categoria_transportador;cep;municipio;uf;"
            "equiparado;data_situacao_rntrc"
        ),
        rows=(
            "TRANSPORTES EXEMPLO LTDA;008981916;21/12/2006;ATIVO;"
            "08.754.736/0001-67;ETC;14080-080;RIBEIRÃO PRETO;SP;Sim;13/03/2024",
            "JOSE DA SILVA;000000002;05/04/2019;PENDENTE;123.***.***-45;TAC;-;"
            "CAMPINAS;SP;Não;20/03/2024",
        ),
        schema={
            "nome_transportador": "string",
            "numero_rntrc": "string",
            "data_primeiro_cadastro": DATE,
            "data_validade_rntrc": DATE,
            "situacao_rntrc": "string",
            "cpf_cnpj_transportador": "string",
            "categoria_transportador": "string",
            "cep_formatado": "string",
            "nome_municipio": "string",
            "sigla_uf": "string",
            "equiparado": "bool",
            "data_situacao_rntrc": DATE,
        },
        first_row={
            "numero_rntrc": "008981916",
            "data_primeiro_cadastro": date(2006, 12, 21),
            "data_validade_rntrc": None,  # só os arquivos até abril de 2024 a têm
            "cpf_cnpj_transportador": "08.754.736/0001-67",
            "cep_formatado": "14080-080",
            "nome_municipio": "RIBEIRÃO PRETO",
            "equiparado": True,
            "data_situacao_rntrc": date(2024, 3, 13),
        },
        partition="ano=2024",
        url="https://x/download/transportadores_rntrc_12_2024.csv",
    ),
    Case(
        dataset_id="monitriip-servico-regular-paradas",
        group="passageiros",
        file_name="monitriip-servico-regular-paradas@20210105.csv",
        header=(
            "codigo_viagem;cnpj;placa;motivo_parada;latitude;longitude;pdop;"
            "data_parada;numero_imei;nu_linha;tipo_viagem;data_viagem_progamada;"
            "hora_viagem_progamada;sentido_linha"
        ),
        rows=(
            "3061055;23542573000142;LTZ8136;10;-19.91762161254880000000;"
            "-43.95440292358400000000;0.000000;10-12-2020 20:35:44;354167109450972;"
            "06024741;Regular;2020-12-10;20:30:00.0000000;1",
            "3061056;23542573000142;LTZ8136;0;-19,91762161254880000000;"
            "-43,95440292358400000000;1,200000;11-12-2020 08:00:00;b56e2edd284925cf;"
            "06024741;Extra01;2020-12-11;08:00:00;0",
        ),
        schema={
            "codigo_viagem": "string",
            "cnpj": "string",
            "placa": "string",
            "codigo_motivo_parada": "string",
            "latitude": "double",
            "longitude": "double",
            "pdop": "double",
            "data_hora_parada": TS,
            "numero_imei": "string",
            "numero_linha": "string",
            "tipo_viagem": "string",
            "data_viagem_programada": DATE,
            "hora_viagem_programada": TIME,
            "sentido_linha_volta": "bool",
        },
        first_row={
            "cnpj": "23542573000142",
            "latitude": -19.9176216125488,
            "pdop": 0.0,
            "data_hora_parada": datetime(2020, 12, 10, 20, 35, 44),
            "numero_linha": "06024741",
            "data_viagem_programada": date(2020, 12, 10),
            "sentido_linha_volta": True,
        },
        partition="ano=2020",
    ),
    Case(
        dataset_id=RAAF_ID,
        group="ferrovias",
        file_name=f"{_RAAF}@20250710.csv",
        header=(
            "Gravidade;Concessionaria;Data_Ocorrencia;Hora_Ocorrencia;UF;Municipio;"
            "Linha;Quilômetro_Inicial;Quilômetro_Final;Estação_Anterior;"
            "Estação_Posterior;Perímetro_Urbano;Causa_direta;Causa_contibutiva;"
            "Natureza;Interrupção;N_Trem;Prefixo;Double_Stack;Serviço_Transporte;"
            "N_feridos;N_obitos;Mercadoria;Equipagem;Outra_Ferrovia;PN;"
            "Prejuízo_Financeiro"
        ),
        rows=(
            "Sim;FCA;02/01/2024;13:45;MG;Itumirim;Araguari - Ponte;12.500;12.900;"
            "Itumirim;Lavras;Trecho Corrido (Itumirim);Falha Humana;"
            "Falta de atenção à circulação (por terceiros);Atropelamento;20.0;1;"
            "A026;Não;Cargas;2.0;1.0;Soja a granel;;;Sim;918,00",
            "Não;EFC;15/03/2024;00:00;;;;0;;;;;;;;0.0;;;;;0;0;;;RMS;Não;",
        ),
        schema={
            "acidente_grave": "bool",
            "sigla_concessionaria": "string",
            "data_ocorrencia": DATE,
            "hora_ocorrencia": TIME,
            "sigla_uf": "string",
            "nome_municipio": "string",
            "nome_linha": "string",
            "quilometro_inicial": "double",
            "quilometro_final": "double",
            "nome_estacao_anterior": "string",
            "nome_estacao_posterior": "string",
            "perimetro_urbano": "string",
            "causa_direta": "string",
            "causa_contributiva": "string",
            "natureza": "string",
            "interrupcao": "double",
            "quantidade_trens": "int32",
            "prefixo_trem": "string",
            "double_stack": "string",
            "servico_transporte": "string",
            "quantidade_feridos": "int32",
            "quantidade_obitos": "int32",
            "mercadoria": "string",
            "equipagem": "string",
            "sigla_outra_ferrovia": "string",
            "ocorreu_em_passagem_em_nivel": "bool",
            "valor_prejuizo_financeiro": DEC2,
            "indice_acidentes_por_milhao_trem_km": "double",
        },
        first_row={
            "acidente_grave": True,
            "sigla_concessionaria": "FCA",
            "data_ocorrencia": date(2024, 1, 2),
            "quilometro_inicial": 12.5,
            "quilometro_final": 12.9,
            "interrupcao": 20.0,
            "quantidade_trens": 1,
            "quantidade_feridos": 2,
            "quantidade_obitos": 1,
            "ocorreu_em_passagem_em_nivel": True,
            "valor_prejuizo_financeiro": Decimal("918.00"),
            "indice_acidentes_por_milhao_trem_km": None,
        },
        partition="ano=2024",
    ),
    Case(
        dataset_id="ciot",
        group="cargas",
        file_name="ciot@20261010.csv",
        header=(
            "municipio_origem;uf_origem;municipio_destino;uf_destino;ncm_carga;"
            "quantidade_ciots;quantidade_trc;quantidade_contratantes"
        ),
        rows=(
            '"Abadia de Goiás";"GO";"Paulínia";"SP";"00.01";3;2;1',
            '"Abadia de Goiás";"GO";"Goiânia";"GO";"07.02";2;2;1',
        ),
        schema={
            "nome_municipio_origem": "string",
            "sigla_uf_origem": "string",
            "nome_municipio_destino": "string",
            "sigla_uf_destino": "string",
            "codigo_ncm_carga": "string",
            "quantidade_ciots": "int32",
            "quantidade_transportadores": "int32",
            "quantidade_contratantes": "int32",
        },
        first_row={
            "nome_municipio_destino": "Paulínia",
            "codigo_ncm_carga": "00.01",
            "quantidade_ciots": 3,
            "quantidade_transportadores": 2,
        },
        partition="ano=2026",
        url="https://x/download/09_2026_ciots.csv",
        encoding="cp1252",
    ),
    Case(
        dataset_id="vale-pedagio-obrigatorio",
        group="cargas",
        file_name="vale-pedagio-obrigatorio@20261006.csv",
        header=(
            "Ano de Emissão;Mês de Emissão;Categoria do Transportador;"
            "Modelo do VPO;Nº de Transportadores;Nº de Veículos;Nº de VPOs;"
            "Valor dos VPOs"
        ),
        rows=(
            "2025;4;CTC;Tag;168;3286;6627;2083658.08",
            "2025;5;ETC;Tag;47651;168796;403917;140038674.8",
        ),
        schema={
            "mes": "int32",
            "categoria_transportador": "string",
            "modelo_vpo": "string",
            "quantidade_transportadores": "int32",
            "quantidade_veiculos": "int32",
            "quantidade_vpos": "int32",
            "valor_vpos": DEC2,
        },
        first_row={
            "mes": 4,
            "categoria_transportador": "CTC",
            "quantidade_vpos": 6627,
            "valor_vpos": Decimal("2083658.08"),
        },
        partition="ano=2025",
        encoding="cp1252",
    ),
    Case(
        dataset_id="investimentos",
        group="rodovias",
        file_name="investimentos@20260522.csv",
        header="concessionaria;ano;Valor",
        rows=(
            "AUTOPISTA FERNÃO DIAS;2010;176811000",
            "CONCEBRA;2010;",
        ),
        schema={
            "nome_concessionaria": "string",
            "valor_investimento": DEC2,
        },
        first_row={
            "nome_concessionaria": "AUTOPISTA FERNÃO DIAS",
            "valor_investimento": Decimal("176811000.00"),
        },
        partition="ano=2010",
        encoding="cp1252",
    ),
    Case(
        dataset_id="praca-de-pedagio",
        group="rodovias",
        file_name="praca-de-pedagio@20261103.csv",
        header=(
            "concessionaria;praca_de_pedagio;ano_do_pnv_snv;rodovia;uf;km_m;"
            "municipal;tipo_de_pista;sentido;situacao;data_da_inativacao;"
            "latitude;longitude"
        ),
        rows=(
            "CONCEBRA;P1 CRISTALINA;2019;BR-050;GO;40.5;Cristalina;Principal;"
            "Crescente/Decrescente;Ativo;;-16.123456;-47.654321",
            "CONCEBRA;P2 CRISTALINA;2019;BR-050;GO;80.0;Cristalina;Principal;"
            "Crescente;Inativo;2024-07-26T00:00:00-03:00;-16.2;-47.7",
        ),
        schema={
            "nome_concessionaria": "string",
            "nome_praca_pedagio": "string",
            "ano_pnv_snv": "int32",
            "rodovia": "string",
            "sigla_uf": "string",
            "quilometro": "double",
            "nome_municipio": "string",
            "tipo_pista": "string",
            "sentido": "string",
            "situacao": "string",
            "data_hora_inativacao": TS_UTC,
            "latitude": "double",
            "longitude": "double",
        },
        first_row={
            "ano_pnv_snv": 2019,
            "quilometro": 40.5,
            "nome_municipio": "Cristalina",
            "data_hora_inativacao": None,
            "longitude": -47.654321,
        },
        partition="ano=2026",  # ano do carimbo @20261103
    ),
    Case(
        dataset_id="quantidade-possiveis-infratores",
        group="rodovias",
        file_name="quantidade-possiveis-infratores@20261028.csv",
        header=_EQUIP_COLS.format(data="data_da_passagem", faixa="velocidade"),
        rows=_EQUIP_ROWS,
        schema=_EQUIP_SCHEMA,
        first_row=_EQUIP_FIRST,
        partition="ano=2025",
    ),
    Case(
        dataset_id="volume-radar",
        group="rodovias",
        file_name="volume-radar@20260928.csv",
        header=_EQUIP_COLS.format(data="data_da_passagem", faixa="velocidade"),
        rows=_EQUIP_ROWS,
        schema={**_EQUIP_SCHEMA, "granularidade": "string"},
        first_row={**_EQUIP_FIRST, "granularidade": "dia"},
        partition="ano=2025",
    ),
    Case(
        dataset_id="volume-sat",
        group="rodovias",
        file_name="volume-sat@20261103.csv",
        header=_EQUIP_COLS.format(data="data_de_passagem", faixa="faixa_de_velocidade"),
        rows=_EQUIP_ROWS,
        schema={**_EQUIP_SCHEMA, "granularidade": "string"},
        first_row={**_EQUIP_FIRST, "granularidade": "dia"},
        partition="ano=2025",
    ),
)
CASE_IDS = [c.dataset_id for c in CASES]


def _write_raw(raw: Path, case: Case, *, csv: str | None = None) -> Path:
    folder = raw / case.group
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / case.file_name
    path.write_bytes((csv if csv is not None else case.csv).encode(case.encoding))
    if case.url:
        Path(f"{path}.manifest.json").write_text(
            json.dumps({"url": case.url}), encoding="utf-8"
        )
    return path


def _parquets(lake: Path, dataset_id: str) -> list[Path]:
    return sorted((lake / SOURCE_ID / dataset_id).rglob("*.parquet"))


def _convert(tmp_path: Path, case: Case, *, csv: str | None = None):
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    _write_raw(raw, case, csv=csv)
    result = converter.convert(raw, lake, datasets=[case.dataset_id])
    return result, lake


def _footer(parquet: Path) -> dict[str, str]:
    return {
        k.decode(): v.decode()
        for k, v in (pq.read_schema(parquet).metadata or {}).items()
    }


# --- contratos empacotados com o fetcher ----------------------------------------------


def test_cases_cover_every_dataset() -> None:
    assert set(CASE_IDS) == set(converter.datasets())
    assert len(CASES) == 12


@pytest.mark.parametrize("dataset_id", converter.datasets())
def test_contract_is_packaged_and_found_by_importlib_resources(
    dataset_id: str,
) -> None:
    resource = (
        resources.files("antt_fetcher") / "contratos" / f"{dataset_id}.columns.toml"
    )
    assert resource.is_file()

    contract = contrato(dataset_id)

    assert isinstance(contract, DataContract)
    assert contract.dataset_id == dataset_id
    assert contract.version == 2
    assert contract.conformado
    assert contract.colunas_extras == "erro"
    assert contrato(dataset_id) is contract  # em cache


def test_every_packaged_contract_belongs_to_a_dataset() -> None:
    folder = resources.files("antt_fetcher") / "contratos"
    names = {
        item.name.removesuffix(".columns.toml")
        for item in folder.iterdir()
        if item.name.endswith(".columns.toml")
    }
    assert names == set(converter.datasets())


def test_missing_contract_is_an_error() -> None:
    with pytest.raises(FileNotFoundError, match="nao-existe"):
        contrato("nao-existe")


@pytest.mark.parametrize("dataset_id", converter.datasets())
def test_contract_definition_names_and_descriptions(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    contract.check_definition()
    for f in contract.fields:
        assert f.description, f"{dataset_id}.{f.name} sem descricao"
        assert f.nome_na_fonte, f"{dataset_id}.{f.name} sem nome_na_fonte"
        assert nome_conforma(f.name), f"{dataset_id}.{f.name} fora do padrão"
        # A descrição vai para os docs: frase com ponto final.
        assert f.description.rstrip().endswith("."), f"{dataset_id}.{f.name}"
        if f.tipo and f.tipo.startswith(("decimal", "float", "int")):
            assert f.unidade, f"{dataset_id}.{f.name}"


@pytest.mark.parametrize("dataset_id", converter.datasets())
def test_contract_survives_a_toml_round_trip(dataset_id: str) -> None:
    contract = contrato(dataset_id)

    again = DataContract.from_toml(contract.to_toml())

    assert again.sha256() == contract.sha256()
    assert [f.name for f in again.fields] == [f.name for f in contract.fields]


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_numeric_columns_declare_the_decimal_separator(case: Case) -> None:
    """Sem ``separador_decimal`` o modo automático trata 1,000 e 1.234 como
    ambíguos; a coluna cuja fonte mistura ponto e vírgula (sem milhar) declara
    ``"ambos"``."""
    mistos = {
        ("monitriip-servico-regular-paradas", n)
        for n in ("latitude", "longitude", "pdop")
    }
    for f in contrato(case.dataset_id).fields:
        if f.tipo in ("float64", "int32", "int64") or (f.tipo or "").startswith(
            "decimal"
        ):
            if (case.dataset_id, f.name) in mistos:
                assert f.separador_decimal == "ambos"
            else:
                assert f.separador_decimal in (",", "."), f"{case.dataset_id}.{f.name}"


# --- uma conversão por dataset --------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_dataset_is_converted_with_names_and_types_of_the_contract(
    case: Case, tmp_path: Path
) -> None:
    result, lake = _convert(tmp_path, case)

    assert (result.converted, result.skipped, result.errors) == (1, 0, [])
    [parquet] = _parquets(lake, case.dataset_id)
    assert parquet.parent.name == case.partition
    schema = pq.read_schema(parquet)
    missing = set(json.loads(_footer(parquet).get("quantilica.missing_columns", "[]")))
    expected_schema = {k: v for k, v in case.schema.items() if k not in missing}
    assert {f.name: str(f.type) for f in schema} == expected_schema
    # Ordem das colunas = ordem do contrato (sem a partição ``ano`` e ausentes da era).
    assert schema.names == [
        f.name
        for f in contrato(case.dataset_id).fields
        if f.name not in PARTICAO and f.name not in missing
    ]
    for f in schema:
        assert not pa.types.is_large_string(f.type), f.name
        assert not pa.types.is_null(f.type), f.name
        assert not pa.types.is_dictionary(f.type), f.name
        expected = tipos_logicos_esperados(f.name)
        if expected is not None:
            assert tipo_logico_de_arrow(str(f.type)) in expected, f.name
    assert check_dataset(lake / SOURCE_ID / case.dataset_id) == []


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_dataset_values_are_parsed(case: Case, tmp_path: Path) -> None:
    _, lake = _convert(tmp_path, case)

    [parquet] = _parquets(lake, case.dataset_id)
    table = pq.read_table(parquet)
    assert table.num_rows == len(case.rows)
    missing = set(json.loads(_footer(parquet).get("quantilica.missing_columns", "[]")))
    first = {name: table.column(name)[0].as_py() for name in table.schema.names}
    for name, expected in case.first_row.items():
        if name in missing:
            assert name not in first
        else:
            assert first[name] == expected, name


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_footer_records_schema_contract_and_converter(
    case: Case, tmp_path: Path
) -> None:
    _, lake = _convert(tmp_path, case)

    [parquet] = _parquets(lake, case.dataset_id)
    meta = _footer(parquet)
    assert meta["quantilica.schema_version"] == "2"
    assert meta["quantilica.contract.version"] == "2"
    assert meta["quantilica.contract.id"] == case.dataset_id
    assert meta["quantilica.source_id"] == SOURCE_ID
    assert meta["quantilica.dataset_id"] == case.dataset_id
    assert meta["quantilica.contract.sha256"] == contrato(case.dataset_id).sha256()
    assert "antt-fetcher" in meta["quantilica.converter"]
    assert "quantilica.cast_nulls" not in meta or not json.loads(
        meta["quantilica.cast_nulls"]
    )
    descriptor = json.loads(
        (lake / SOURCE_ID / case.dataset_id / "_dataset.json").read_text()
    )
    assert descriptor["schema_version"] == 2
    assert descriptor["contract_version"] == 2
    assert descriptor["dataset_id"] == case.dataset_id


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_raw_header_with_accents_and_other_case_still_matches(
    case: Case, tmp_path: Path
) -> None:
    csv = "\n".join((case.header.upper(), *case.rows)) + "\n"

    result, lake = _convert(tmp_path, case, csv=csv)

    assert result.errors == []
    [parquet] = _parquets(lake, case.dataset_id)
    missing = set(json.loads(_footer(parquet).get("quantilica.missing_columns", "[]")))
    expected_schema = {k: v for k, v in case.schema.items() if k not in missing}
    assert {f.name: str(f.type) for f in pq.read_schema(parquet)} == expected_schema


# --- valores, eras e casos de cada dataset -------------------------------------------


def _case(dataset_id: str) -> Case:
    return next(c for c in CASES if c.dataset_id == dataset_id)


def _rows(tmp_path: Path, case: Case, *, csv: str | None = None) -> list[dict]:
    _, lake = _convert(tmp_path, case, csv=csv)
    return [
        row
        for parquet in _parquets(lake, case.dataset_id)
        for row in pq.read_table(parquet).to_pylist()
    ]


def test_second_row_keeps_marks_nulls_and_signs(tmp_path: Path) -> None:
    rows = _rows(tmp_path, _case("volume-trafego-praca-pedagio"))
    assert rows[1]["quantidade_veiculos"] == Decimal("-108.50")
    assert rows[1]["sentido"] == "crescente "  # mirror: sem aparar espaço
    assert rows[1]["tipo_veiculo"] == "COMERCIAL"


def test_praca_volume_monthly_file_and_second_era_of_the_category(
    tmp_path: Path,
) -> None:
    case = _case("volume-trafego-praca-pedagio")
    csv = (
        "concessionaria;mes_ano;sentido;praca;tipo_cobranca;categoria_eixo;"
        "tipo_de_veiculo;volume_total\n"
        "NOVA 364;03/2024;Crescente;P1;Manual;10;Passeio;50,00\n"
        "NOVA 364;03/2024;Crescente;P1;Manual;Veículo Comercial 2 eixos;Passeio;7,00\n"
    )
    rows = _rows(tmp_path, case, csv=csv)
    assert [r["data_trafego"] for r in rows] == [date(2024, 3, 1)] * 2  # mm/aaaa
    assert [r["categoria_veiculo"] for r in rows] == [
        "10",
        "Veículo Comercial 2 eixos",
    ]
    assert {r["granularidade"] for r in rows} == {"mes"}


def test_acidentes_without_pista_column_and_odd_km_stay_text(tmp_path: Path) -> None:
    case = _case("acidentes-rodovias")
    cols = _ACID_COLS.rsplit(";", 1)[0]
    csv = (
        cols + "\n12/05/2024;18:40:05;3198*;AC03 - Acidente;a101,21;BR-040/DF;Norte;"
        "Colisão;1;0;-1;0;0;0;0;0;0;0;0;0;0;0;0\n"
    )
    [row] = _rows(tmp_path, case, csv=csv)
    assert "tipo_pista" not in row
    assert row["numero_ocorrencia"] == "3198*"
    assert row["quilometro"] == "a101,21"
    assert row["quantidade_caminhoes"] == -1  # negativo da fonte, mantido


def test_rntrc_old_era_has_validity_and_no_address_columns(tmp_path: Path) -> None:
    case = _case("rntrc")
    csv = (
        "nome_transportador;numero_rntrc;data_primeiro_cadastro;validade_rntrc;"
        "situacao_rntrc\n"
        "\tCLAUDINO ZILIOTTO;008981916;21/12/2006;30/08/2023;ATIVO\n"
    )
    [row] = _rows(tmp_path, case, csv=csv)
    assert row["nome_transportador"] == "\tCLAUDINO ZILIOTTO"  # espelha a fonte
    assert row["data_validade_rntrc"] == date(2023, 8, 30)
    assert "cpf_cnpj_transportador" not in row
    assert "equiparado" not in row


def test_rntrc_flag_and_masks(tmp_path: Path) -> None:
    rows = _rows(tmp_path, _case("rntrc"))
    assert rows[1]["equiparado"] is False
    assert rows[1]["cpf_cnpj_transportador"] == "123.***.***-45"  # CPF como veio
    assert rows[1]["cep_formatado"] == "-"
    assert rows[1]["numero_rntrc"] == "000000002"  # zeros à esquerda


def test_monitriip_reads_both_decimal_separators(tmp_path: Path) -> None:
    rows = _rows(tmp_path, _case("monitriip-servico-regular-paradas"))
    assert rows[0]["latitude"] == rows[1]["latitude"] == -19.9176216125488
    assert rows[1]["pdop"] == 1.2
    assert rows[1]["numero_imei"] == "b56e2edd284925cf"  # hexadecimal, texto
    assert rows[1]["sentido_linha_volta"] is False
    assert rows[1]["hora_viagem_programada"] == time(8, 0)
    assert rows[0]["hora_viagem_programada"] == time(20, 30)  # fração zerada
    assert rows[1]["data_hora_parada"] == datetime(2020, 12, 11, 8, 0, 0)


def test_raaf_index_table_has_only_three_columns(tmp_path: Path) -> None:
    case = _case(RAAF_ID)
    path = tmp_path / "raw" / "ferrovias" / f"{_RAAF}_indice-a78db647@20250710.csv"
    path.parent.mkdir(parents=True)
    path.write_text(
        "concessionaria;ano;indice_de_acidentes_por_milhao_de_trem_km\n"
        "EFC;2006;7,4341957894177515\n",
        encoding="utf-8",
    )
    result = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert result.errors == []
    [parquet] = _parquets(tmp_path / "lake", case.dataset_id)
    assert parquet.parent.name == "ano=2006"
    [row] = pq.read_table(parquet).to_pylist()
    assert row["sigla_concessionaria"] == "EFC"
    assert row["indice_acidentes_por_milhao_trem_km"] == 7.4341957894177515
    assert "data_ocorrencia" not in row
    assert "acidente_grave" not in row


def test_raaf_second_row_empty_values_and_dirty_flag(tmp_path: Path) -> None:
    rows = _rows(tmp_path, _case(RAAF_ID))
    assert rows[1]["acidente_grave"] is False
    assert rows[1]["quilometro_inicial"] == 0.0
    assert rows[1]["valor_prejuizo_financeiro"] is None
    assert rows[1]["sigla_outra_ferrovia"] == "RMS"


def test_raaf_dirty_double_stack_stays_text(tmp_path: Path) -> None:
    case = _case(RAAF_ID)
    csv = case.csv.replace(";Não;Cargas;", ";Não Não;Cargas;", 1)
    rows = _rows(tmp_path, case, csv=csv)
    assert rows[0]["double_stack"] == "Não Não"


def test_ciot_ncm_keeps_the_dot_and_cp1252_text(tmp_path: Path) -> None:
    rows = _rows(tmp_path, _case("ciot"))
    assert [r["codigo_ncm_carga"] for r in rows] == ["00.01", "07.02"]
    assert rows[1]["nome_municipio_destino"] == "Goiânia"


def test_vale_year_column_is_the_partition(tmp_path: Path) -> None:
    case = _case("vale-pedagio-obrigatorio")
    _, lake = _convert(tmp_path, case)
    [parquet] = _parquets(lake, case.dataset_id)
    assert "ano" not in pq.read_schema(parquet).names
    rows = pq.read_table(parquet).to_pylist()
    assert rows[1]["valor_vpos"] == Decimal("140038674.80")  # uma casa na fonte


def test_investimentos_empty_value_is_null(tmp_path: Path) -> None:
    rows = _rows(tmp_path, _case("investimentos"))
    assert rows[1]["valor_investimento"] is None


def test_praca_inactivation_converts_offset_to_utc(tmp_path: Path) -> None:
    rows = _rows(tmp_path, _case("praca-de-pedagio"))
    assert rows[1]["data_hora_inativacao"] == datetime(2024, 7, 26, 3, 0, tzinfo=UTC)
    assert rows[1]["situacao"] == "Inativo"


@pytest.mark.parametrize(
    "dataset_id", ["quantidade-possiveis-infratores", "volume-radar", "volume-sat"]
)
def test_equipment_monthly_date_is_first_day_and_empty_vehicle_type_is_null(
    dataset_id: str, tmp_path: Path
) -> None:
    case = _case(dataset_id)
    csv = case.csv.replace("30/12/2025", "12/2025")
    rows = _rows(tmp_path, case, csv=csv)
    assert rows[1]["data_passagem"] == date(2025, 12, 1)
    assert rows[1]["tipo_veiculo"] is None  # vazio na fonte
    assert rows[1]["quilometro"] == 463.1
    if dataset_id != "quantidade-possiveis-infratores":
        # A granularidade é do arquivo: 1 de 2 linhas com mês só não o torna mensal.
        assert rows[1]["granularidade"] == "dia"


def test_radar_file_with_only_month_dates_is_monthly(tmp_path: Path) -> None:
    case = _case("volume-radar")
    csv = case.csv.replace("31/12/2025", "12/2025").replace("30/12/2025", "12/2025")
    rows = _rows(tmp_path, case, csv=csv)
    assert {r["data_passagem"] for r in rows} == {date(2025, 12, 1)}
    assert {r["granularidade"] for r in rows} == {"mes"}


def test_sat_json_numbers_are_typed_like_the_csv(tmp_path: Path) -> None:
    raw = tmp_path / "raw" / "rodovias"
    raw.mkdir(parents=True)
    (raw / "volume-sat@20261103.json").write_text(
        '{"volume_sat":[{"concessionaria":"ELOVIAS","identificador":"X1",'
        '"rodovia":"BR-116","uf":"SP","km_m":"217.980","municipio":"Duque de Caxias",'
        '"tipo_de_pista":"Principal","latitude":"-22.1","longitude":"-43.2",'
        '"data_de_passagem":"2025-10-30","sentido_da_passagem":"Crescente",'
        '"faixa_da_passagem":1,"faixa_de_velocidade":"21 - 50 KM/h",'
        '"tipo_de_veiculo":"Moto","volume_total":7}]}\n',
        encoding="utf-8",
    )
    result = converter.convert(tmp_path / "raw", tmp_path / "lake")
    assert result.errors == []
    [parquet] = _parquets(tmp_path / "lake", "volume-sat")
    [row] = pq.read_table(parquet).to_pylist()
    assert row["data_passagem"] == date(2025, 10, 30)
    assert row["numero_faixa"] == 1
    assert row["quantidade_veiculos"] == 7
    assert row["granularidade"] == "dia"


# --- falhas de cast ------------------------------------------------------------------


def _many_accidents(n: int, *, bad_dates: int) -> str:
    case = _case("acidentes-rodovias")
    base = case.rows[0]
    rows = [
        base.replace("12/05/2024", "31/02/2024" if i < bad_dates else "12/05/2024")
        for i in range(n)
    ]
    return "\n".join((case.header, *rows)) + "\n"


def test_few_invalid_values_become_null_and_are_counted(tmp_path: Path) -> None:
    case = _case("acidentes-rodovias")
    # A data impossível (31/02/2024) ainda traz o ano 2024 no texto: a linha fica
    # na partição de 2024, com a data nula.
    csv = _many_accidents(3000, bad_dates=1)  # 0,03%: abaixo de max_invalid_frac

    result, lake = _convert(tmp_path, case, csv=csv)

    assert result.errors == []
    tables = [pq.read_table(p) for p in _parquets(lake, case.dataset_id)]
    assert sum(t.column("data_ocorrencia").null_count for t in tables) == 1
    metas = [_footer(p) for p in _parquets(lake, case.dataset_id)]
    nulls = {}
    for meta in metas:
        for k, v in json.loads(meta["quantilica.cast_nulls"]).items():
            nulls[k] = nulls.get(k, 0) + v
    assert nulls == {"data_ocorrencia": 1}
    assert check_dataset(lake / SOURCE_ID / case.dataset_id) == []


def test_many_invalid_values_fail_the_conversion_with_the_column(
    tmp_path: Path,
) -> None:
    case = _case("acidentes-rodovias")
    csv = _many_accidents(100, bad_dates=5)  # 5%: acima do limite

    result, lake = _convert(tmp_path, case, csv=csv)

    assert result.converted == 0
    [error] = result.errors
    assert case.file_name in error
    assert "data_ocorrencia" in error
    assert "31/02/2024" in error  # o exemplo vem na mesma linha
    assert not _parquets(lake, case.dataset_id)


def test_unknown_flag_value_is_a_cast_failure(tmp_path: Path) -> None:
    case = _case("rntrc")
    csv = case.csv.replace(";Sim;", ";Talvez;", 1)

    result, _ = _convert(tmp_path, case, csv=csv)

    assert result.converted == 0
    assert len(result.errors) == 1
    assert "equiparado" in result.errors[0]


def test_comma_decimal_in_a_dot_column_is_a_cast_failure(tmp_path: Path) -> None:
    case = _case("investimentos")
    csv = case.csv.replace("176811000", "1.768,11")

    result, _ = _convert(tmp_path, case, csv=csv)

    assert result.converted == 0
    assert "valor_investimento" in result.errors[0]


# --- a fonte ganha uma coluna ---------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_new_source_column_fails_with_a_useful_message(
    case: Case, tmp_path: Path
) -> None:
    header = case.header + ";Coluna Nova da ANTT"
    rows = tuple(f"{row};x" for row in case.rows)

    result, lake = _convert(tmp_path, case, csv="\n".join((header, *rows)) + "\n")

    assert result.converted == 0
    [error] = result.errors
    assert case.file_name in error
    assert "coluna_nova_da_antt" in error  # nome normalizado do cabeçalho
    assert "não declara" in error
    assert not _parquets(lake, case.dataset_id)


def test_html_error_page_is_rejected(tmp_path: Path) -> None:
    case = _case("investimentos")

    result, lake = _convert(
        tmp_path, case, csv="<!DOCTYPE html>\n<html><body>Server Error</body></html>\n"
    )

    assert result.converted == 0
    assert len(result.errors) == 1
    assert not _parquets(lake, case.dataset_id)


# --- reconversão ----------------------------------------------------------------------


def test_second_run_skips_and_edited_contract_reconverts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    case = _case("investimentos")
    raw, lake = tmp_path / "raw", tmp_path / "lake"
    _write_raw(raw, case)
    assert converter.convert(raw, lake).converted == 1

    again = converter.convert(raw, lake, datasets=[case.dataset_id])
    assert (again.converted, again.skipped) == (0, 1)

    # Contrato editado (outra versão): a conversão anterior deixa de valer.
    edited = DataContract.from_toml(
        contrato(case.dataset_id)
        .to_toml()
        .replace("contract_version = 2", "contract_version = 3")
    )
    remendar(monkeypatch, "contrato", lambda _id: edited)
    redone = converter.convert(raw, lake, datasets=[case.dataset_id])
    assert (redone.converted, redone.skipped, redone.errors) == (1, 0, [])
