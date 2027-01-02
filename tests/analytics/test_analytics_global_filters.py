import duckdb
import pytest

from gridmind.analytics.aneel import (
    get_national_summary,
    get_summary_by_energy_source,
    get_market_concentration_by_distributor,
    get_power_outlier_analysis,
    get_filter_options,
)


@pytest.fixture
def filtered_dataset(tmp_path):
    source = tmp_path / "filtered_dataset.parquet"
    connection = duckdb.connect()

    try:
        connection.execute(
            """
            COPY (
                SELECT * FROM (VALUES
                    ('SP', 'Solar', 'Residencial', 'D1',
                     'Distribuidora 1', 100.0, 'M1',
                     'Microgeracao'),
                    ('RJ', 'Solar', 'Comercial', 'D2',
                     'Distribuidora 2', 300.0, 'M2',
                     'Microgeracao'),
                    ('SP', 'Eolica', 'Rural', 'D1',
                     'Distribuidora 1', 600.0, 'M3',
                     'Minigeracao'),
                    ('MG', 'Solar', 'Residencial', 'D3',
                     'Distribuidora 3', 200.0, 'M4',
                     'Microgeracao')
                ) AS t(
                    uf,
                    fonte_geracao,
                    classe_consumo,
                    distribuidora_codigo,
                    distribuidora_nome,
                    potencia_instalada_kw,
                    municipio_codigo,
                    porte
                )
            ) TO ? (FORMAT PARQUET)
            """,
            [str(source)],
        )
    finally:
        connection.close()

    return source


def test_national_summary_applies_global_filter(filtered_dataset):
    result = get_national_summary(
        filtered_dataset,
        filters={"ufs": ["SP"]},
    )

    assert result["total_empreendimentos"] == 2
    assert result["potencia_total_mw"] == pytest.approx(0.7)
    assert result["municipios"] == 2
    assert result["estados"] == 1
    assert result["distribuidoras"] == 1


def test_unknown_filter_returns_empty_universe(filtered_dataset):
    result = get_national_summary(
        filtered_dataset,
        filters={"ufs": ["UF_INEXISTENTE"]},
    )

    assert result["total_empreendimentos"] == 0
    assert result["potencia_total_mw"] == 0.0
    assert result["potencia_media_kw"] == 0.0


def test_energy_percentages_are_recalculated_after_filter(
    filtered_dataset,
):
    result = get_summary_by_energy_source(
        filtered_dataset,
        filters={"ufs": ["SP"]},
    )

    values = {
        item["fonte_geracao"]: item
        for item in result
    }

    assert values["Solar"]["potencia_total_mw"] == pytest.approx(0.1)
    assert values["Eolica"]["potencia_total_mw"] == pytest.approx(0.6)
    assert values["Solar"]["participacao_percentual"] == pytest.approx(
        100 / 7
    )
    assert values["Eolica"]["participacao_percentual"] == pytest.approx(
        600 / 7
    )
    assert sum(
        item["participacao_percentual"] for item in result
    ) == pytest.approx(100.0)


def test_concentration_is_recalculated_after_filter(filtered_dataset):
    result = get_market_concentration_by_distributor(
        filtered_dataset,
        filters={"ufs": ["SP"]},
    )

    assert result["total_distribuidoras"] == 1
    assert result["potencia_total_mw"] == pytest.approx(0.7)
    assert result["cr4_percentual"] == pytest.approx(100.0)
    assert result["cr10_percentual"] == pytest.approx(100.0)
    assert result["hhi"] == pytest.approx(10000.0)
    assert result["ranking"][0]["distribuidora_codigo"] == "D1"


def test_outlier_analysis_respects_global_filter(filtered_dataset):
    result = get_power_outlier_analysis(
        filtered_dataset,
        min_group_size=1,
        filters={"ufs": ["SP"]},
    )

    assert result["total_registros"] == 2
    assert result["registros_validos"] == 2


def test_filter_options_are_dynamic(filtered_dataset):
    result = get_filter_options(filtered_dataset)

    assert result["ufs"] == ["MG", "RJ", "SP"]
    assert result["modalidades"] == []
    assert result["classes_consumo"] == [
        "Comercial", "Residencial", "Rural"
    ]
    assert result["distribuidoras"] == ["D1", "D2", "D3"]
