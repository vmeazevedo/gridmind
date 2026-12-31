import duckdb
import pytest

from gridmind.analytics.aneel import get_national_summary


def create_parquet(path):
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT
                '001' AS empreendimento_codigo,
                100.0 AS potencia_instalada_kw,
                '3550308' AS municipio_codigo,
                'SP' AS uf,
                'D1' AS distribuidora_codigo

            UNION ALL

            SELECT
                '002', 300.0, '3304557', 'RJ', 'D2'
        )
        TO '{path.as_posix()}'
        (FORMAT PARQUET)
        """
    )

    connection.close()


def test_get_national_summary_returns_correct_metrics(tmp_path):
    file_path = tmp_path / "analytics.parquet"
    create_parquet(file_path)

    result = get_national_summary(file_path)

    assert result["total_empreendimentos"] == 2
    assert result["potencia_total_mw"] == pytest.approx(0.4)
    assert result["potencia_media_kw"] == pytest.approx(200.0)
    assert result["municipios"] == 2
    assert result["estados"] == 2
    assert result["distribuidoras"] == 2


def test_get_national_summary_raises_when_file_is_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        get_national_summary(tmp_path / "missing.parquet")
