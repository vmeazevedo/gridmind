import duckdb
import pytest

from gridmind.analytics.market import get_market_intelligence


def make_dataset(path):
    target = str(path).replace("'", "''")
    connection = duckdb.connect()
    try:
        connection.execute(
            f"""
            COPY (
                SELECT * FROM (VALUES
                    ('SP', 'M1', 'D1', 'Distribuidora 1', '3550308', 500.0),
                    ('SP', 'M1', 'D1', 'Distribuidora 1', '3550308', 500.0),
                    ('SP', 'M2', 'D2', 'Distribuidora 2', '3509502', 2000.0),
                    ('RJ', 'M1', 'D3', 'Distribuidora 3', '3304557', 1000.0)
                ) AS t(
                    uf,
                    modalidade,
                    distribuidora_codigo,
                    distribuidora_nome,
                    municipio_codigo,
                    potencia_instalada_kw
                )
            )
            TO '{target}' (FORMAT PARQUET)
            """
        )
    finally:
        connection.close()


def test_market_intelligence_calculates_market_shares_and_profiles(tmp_path):
    source = tmp_path / "market.parquet"
    make_dataset(source)

    result = get_market_intelligence(source)

    assert result["universo"]["total_empreendimentos"] == 4
    assert result["universo"]["potencia_total_mw"] == pytest.approx(4.0)

    states = result["market_shares"]["estados"]
    sp = next(item for item in states if item["codigo"] == "SP")

    assert sp["participacao_potencia_percentual"] == pytest.approx(75)
    assert sp["participacao_empreendimentos_percentual"] == pytest.approx(75)

    distributors = result["market_shares"]["distribuidoras"]
    assert distributors[0]["codigo"] == "D2"
    assert distributors[0]["participacao_potencia_percentual"] == pytest.approx(50)

    profiles = {item["uf"]: item for item in result["state_profiles"]}
    sp_profile = profiles["SP"]

    assert sp_profile["total_empreendimentos"] == 3
    assert sp_profile["potencia_total_mw"] == pytest.approx(3.0)
    assert sp_profile["municipios_com_mmgd"] == 2
    assert sp_profile["empreendimentos_por_municipio"] == pytest.approx(1.5)
    assert sp_profile["potencia_mw_por_municipio"] == pytest.approx(1.5)
    assert sp_profile["hhi_distribuidoras"] == pytest.approx(5555.555555555555)


def test_market_intelligence_respects_global_filters(tmp_path):
    source = tmp_path / "market_filtered.parquet"
    make_dataset(source)

    result = get_market_intelligence(source, filters={"ufs": ["SP"]})

    assert result["universo"]["total_empreendimentos"] == 3
    assert result["universo"]["potencia_total_mw"] == pytest.approx(3.0)
    assert len(result["market_shares"]["estados"]) == 1
    assert result["market_shares"]["estados"][0]["codigo"] == "SP"
    assert result["market_shares"]["estados"][0]["participacao_potencia_percentual"] == pytest.approx(100)
    assert all(item["uf"] == "SP" for item in result["state_profiles"])


def test_market_intelligence_handles_empty_filtered_universe(tmp_path):
    source = tmp_path / "market_empty.parquet"
    make_dataset(source)

    result = get_market_intelligence(source, filters={"ufs": ["XX"]})

    assert result["universo"]["total_empreendimentos"] == 0
    assert result["universo"]["potencia_total_mw"] == 0
    assert result["market_shares"]["estados"] == []
    assert result["state_profiles"] == []
    assert result["interpretacao"]["crescimento"].startswith("N?o calculado")
