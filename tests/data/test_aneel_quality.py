import duckdb
import pytest

from gridmind.quality.aneel import (
    assess_aneel_quality,
    export_aneel_quality_report,
)


def create_parquet(path):
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT
                DATE '2026-12-31' AS data_atualizacao,
                '12/2026' AS periodo_referencia,
                'D1' AS distribuidora_codigo,
                'Distribuidora 1' AS distribuidora_nome,
                'RE' AS classe_consumo_codigo,
                'Residencial' AS classe_consumo,
                35 AS uf_codigo,
                'SP' AS uf,
                5 AS regiao_codigo,
                'Sudeste' AS regiao,
                3550308 AS municipio_codigo,
                'Sao Paulo' AS municipio,
                'RE' AS tipo_consumidor,
                'GD.SP.000.001' AS empreendimento_codigo,
                DATE '2026-12-01' AS data_atualizacao_cadastral,
                'Geracao na propria UC' AS modalidade,
                1 AS unidades_consumeras_com_credito,
                'UFV' AS tipo_geracao,
                'Radiação solar' AS fonte_geracao,
                'Microgeracao' AS porte,
                10.0 AS potencia_instalada_kw,
                NULL::VARCHAR AS subestacao,
                NULL::DOUBLE AS coordenada_leste,
                NULL::DOUBLE AS coordenada_norte

            UNION ALL

            SELECT
                DATE '2026-12-31',
                '12/2026',
                NULL,
                'Distribuidora 2',
                'RE',
                'Residencial',
                35,
                'SP',
                5,
                'Sudeste',
                3550308,
                'Sao Paulo',
                NULL,
                'GD.SP.000.002',
                DATE '1900-01-01',
                'NAO_INFORMADO',
                1,
                'UFV',
                'Radiação solar',
                'Microgeracao',
                0.0,
                NULL,
                NULL,
                NULL
        )
        TO '{path.as_posix()}'
        (FORMAT PARQUET)
        """
    )

    connection.close()


def test_assess_aneel_quality_returns_report(tmp_path):
    file_path = tmp_path / "quality.parquet"
    create_parquet(file_path)

    result = assess_aneel_quality(file_path)

    assert result["dataset"] == "ANEEL MMGD"
    assert result["metadata"]["total_records"] == 2
    assert result["metadata"]["reference_period_min"] == "12/2026"
    assert result["summary"]["total_checks"] > 0
    assert result["summary"]["status"] == "failed"
    assert result["coverage"]["subestacao"]["missing"] == 2


def test_assess_aneel_quality_detects_expected_issues(tmp_path):
    file_path = tmp_path / "issues.parquet"
    create_parquet(file_path)

    result = assess_aneel_quality(file_path)
    checks = {item["rule_id"]: item for item in result["checks"]}

    assert checks["ANEEL009"]["observed"] == 1
    assert checks["ANEEL101"]["observed"] == 1
    assert checks["ANEEL102"]["observed"] == 1
    assert checks["ANEEL103"]["observed"] == 1
    assert checks["ANEEL104_MODALIDADE"]["observed"] == 1


def test_assess_aneel_quality_raises_when_file_is_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        assess_aneel_quality(tmp_path / "missing.parquet")


def test_assess_aneel_quality_rejects_missing_columns(tmp_path):
    file_path = tmp_path / "incomplete.parquet"
    connection = duckdb.connect()
    connection.execute(
        f"""
        COPY (SELECT 1 AS empreendimento_codigo)
        TO '{file_path.as_posix()}'
        (FORMAT PARQUET)
        """
    )
    connection.close()

    with pytest.raises(ValueError, match="missing required columns"):
        assess_aneel_quality(file_path)



def test_export_aneel_quality_report_creates_valid_json(tmp_path):
    import json

    file_path = tmp_path / "quality.parquet"
    report_path = tmp_path / "reports" / "quality.json"
    create_parquet(file_path)

    report = assess_aneel_quality(file_path)
    exported_path = export_aneel_quality_report(report, report_path)

    assert exported_path.exists()

    exported = json.loads(exported_path.read_text(encoding="utf-8"))

    assert exported["dataset"] == "ANEEL MMGD"
    assert exported["metadata"]["total_records"] == 2
    assert exported["provenance"]["dataset_id"] == (
        "relacao-de-empreendimentos-de-geracao-distribuida"
    )
    assert exported["provenance"]["resource_url"] is None
    assert exported["provenance"]["downloaded_at"] is None
    assert exported["summary"]["status"] == "failed"
