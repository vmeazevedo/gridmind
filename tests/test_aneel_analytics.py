import duckdb
import pytest

from gridmind.analytics.aneel import (
    get_national_summary,
    get_summary_by_state,
    get_market_concentration_by_distributor,
)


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


def test_get_summary_by_state_returns_correct_metrics(tmp_path):
    file_path = tmp_path / "states.parquet"
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT 'SP' AS uf, 100.0 AS potencia_instalada_kw
            UNION ALL
            SELECT 'SP', 300.0
            UNION ALL
            SELECT 'RJ', 200.0
        )
        TO '{file_path.as_posix()}'
        (FORMAT PARQUET)
        """
    )
    connection.close()

    result = get_summary_by_state(file_path)

    assert len(result) == 2
    assert result[0]["uf"] == "SP"
    assert result[0]["total_empreendimentos"] == 2
    assert result[0]["potencia_total_mw"] == pytest.approx(0.4)
    assert result[0]["potencia_media_kw"] == pytest.approx(200.0)
    assert result[1]["uf"] == "RJ"
    assert result[1]["total_empreendimentos"] == 1
    assert result[0]["potencia_total_mw"] > result[1]["potencia_total_mw"]

def test_get_summary_by_modality_returns_correct_metrics(tmp_path):
    file_path = tmp_path / "modalities.parquet"
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT 'Geracao na propria UC' AS modalidade,
                   100.0 AS potencia_instalada_kw
            UNION ALL
            SELECT 'Geracao na propria UC', 300.0
            UNION ALL
            SELECT 'Compartilhada', 500.0
            UNION ALL
            SELECT 'Auto consumo remoto', 200.0
        )
        TO '{file_path.as_posix()}'
        (FORMAT PARQUET)
        """
    )
    connection.close()

    from gridmind.analytics.aneel import get_summary_by_modality

    result = get_summary_by_modality(file_path)

    assert len(result) == 3
    assert result[0]["modalidade"] == "Compartilhada"
    assert result[0]["total_empreendimentos"] == 1
    assert result[0]["potencia_total_mw"] == pytest.approx(0.5)
    assert result[1]["modalidade"] == "Geracao na propria UC"
    assert result[1]["total_empreendimentos"] == 2
    assert result[1]["potencia_total_mw"] == pytest.approx(0.4)
    assert result[1]["potencia_media_kw"] == pytest.approx(200.0)
    assert result[0]["potencia_total_mw"] > result[1]["potencia_total_mw"]

def test_get_summary_by_state_and_modality_returns_correct_metrics(tmp_path):
    import duckdb

    from gridmind.analytics.aneel import get_summary_by_state_and_modality

    source = tmp_path / "aneel.parquet"
    connection = duckdb.connect()
    try:
        connection.execute("""
            COPY (
                SELECT * FROM (VALUES
                    ('SP', 'Compartilhada', 1000.0),
                    ('SP', 'Compartilhada', 3000.0),
                    ('SP', 'Autoconsumo remoto', 2000.0),
                    ('RJ', 'Compartilhada', 500.0)
                ) AS t(uf, modalidade, potencia_instalada_kw)
            ) TO ? (FORMAT PARQUET)
        """, [str(source)])
    finally:
        connection.close()

    result = get_summary_by_state_and_modality(source)

    assert len(result) == 3
    assert result[0] == {
        "uf": "RJ",
        "modalidade": "Compartilhada",
        "total_empreendimentos": 1,
        "potencia_total_mw": 0.5,
        "potencia_media_kw": 500.0,
    }
    assert result[1] == {
        "uf": "SP",
        "modalidade": "Compartilhada",
        "total_empreendimentos": 2,
        "potencia_total_mw": 4.0,
        "potencia_media_kw": 2000.0,
    }
    assert result[2]["uf"] == "SP"
    assert result[2]["modalidade"] == "Autoconsumo remoto"

def test_get_summary_by_distributor_returns_correct_metrics(tmp_path):
    from gridmind.analytics.aneel import get_summary_by_distributor

    source = tmp_path / "distributors.parquet"
    connection = duckdb.connect()
    try:
        connection.execute("""
            COPY (
                SELECT * FROM (VALUES
                    ('D001', 'Distribuidora A', 1000.0),
                    ('D001', 'Distribuidora A', 3000.0),
                    ('D002', 'Distribuidora B', 2000.0)
                ) AS t(
                    distribuidora_codigo,
                    distribuidora_nome,
                    potencia_instalada_kw
                )
            ) TO ? (FORMAT PARQUET)
        """, [str(source)])
    finally:
        connection.close()

    result = get_summary_by_distributor(source)

    assert len(result) == 2
    assert result[0] == {
        "distribuidora_codigo": "D001",
        "distribuidora_nome": "Distribuidora A",
        "total_empreendimentos": 2,
        "potencia_total_mw": 4.0,
        "potencia_media_kw": 2000.0,
    }
    assert result[1] == {
        "distribuidora_codigo": "D002",
        "distribuidora_nome": "Distribuidora B",
        "total_empreendimentos": 1,
        "potencia_total_mw": 2.0,
        "potencia_media_kw": 2000.0,
    }



def test_get_summary_by_energy_source_returns_correct_metrics(tmp_path):
    from gridmind.analytics.aneel import get_summary_by_energy_source

    source = tmp_path / "energy_sources.parquet"
    connection = duckdb.connect()
    try:
        connection.execute("""
            COPY (
                SELECT * FROM (VALUES
                    ('Solar', 1000.0),
                    ('Solar', 3000.0),
                    ('Hydraulica', 2000.0),
                    (NULL, 1000.0)
                ) AS t(fonte_geracao, potencia_instalada_kw)
            ) TO ? (FORMAT PARQUET)
        """, [str(source)])
    finally:
        connection.close()

    result = get_summary_by_energy_source(source)

    assert len(result) == 3
    assert result[0]["fonte_geracao"] == "Solar"
    assert result[0]["total_empreendimentos"] == 2
    assert result[0]["potencia_total_mw"] == 4.0
    assert result[0]["potencia_media_kw"] == 2000.0
    assert abs(result[0]["participacao_percentual"] - (4000 / 7000 * 100)) < 1e-9

    assert result[1]["fonte_geracao"] == "Hydraulica"
    assert abs(result[1]["participacao_percentual"] - (2000 / 7000 * 100)) < 1e-9

    assert result[2]["fonte_geracao"] == "NAO_INFORMADO"
    assert abs(result[2]["participacao_percentual"] - (1000 / 7000 * 100)) < 1e-9

    assert abs(sum(item["participacao_percentual"] for item in result) - 100.0) < 1e-9



def test_get_summary_by_consumption_class_and_modality(tmp_path):
    from gridmind.analytics.aneel import (
        get_summary_by_consumption_class_and_modality,
    )

    source = tmp_path / "consumption_classes.parquet"
    connection = duckdb.connect()

    try:
        connection.execute("""
            COPY (
                SELECT * FROM (VALUES
                    ('Residencial', 'Geracao propria', 1000.0),
                    ('Residencial', 'Geracao propria', 3000.0),
                    ('Residencial ', 'Geracao propria', 1000.0),
                    ('Comercial', 'Compartilhada', 2000.0),
                    (NULL, NULL, 1000.0)
                ) AS t(
                    classe_consumo,
                    modalidade,
                    potencia_instalada_kw
                )
            ) TO ? (FORMAT PARQUET)
        """, [str(source)])
    finally:
        connection.close()

    result = get_summary_by_consumption_class_and_modality(source)

    assert len(result) == 3

    assert result[0]["classe_consumo"] == "Residencial"
    assert result[0]["modalidade"] == "Geracao propria"
    assert result[0]["total_empreendimentos"] == 3
    assert result[0]["potencia_total_mw"] == 5.0
    assert abs(result[0]["participacao_percentual"] - 5000 / 8000 * 100) < 1e-9

    assert result[1]["classe_consumo"] == "Comercial"
    assert result[1]["potencia_total_mw"] == 2.0

    assert result[2]["classe_consumo"] == "NAO_INFORMADO"
    assert result[2]["modalidade"] == "NAO_INFORMADO"
    assert result[2]["potencia_total_mw"] == 1.0

    assert abs(
        sum(item["participacao_percentual"] for item in result) - 100.0
    ) < 1e-9


def test_get_summary_by_consumption_class(tmp_path):
    from gridmind.analytics.aneel import get_summary_by_consumption_class

    source = tmp_path / "consumption_classes.parquet"
    connection = duckdb.connect()

    try:
        connection.execute("""
            COPY (
                SELECT * FROM (VALUES
                    ('Residencial', 1000.0),
                    ('Residencial ', 3000.0),
                    ('Comercial', 2000.0),
                    ('Rural', 1000.0),
                    (NULL, 1000.0)
                ) AS t(classe_consumo, potencia_instalada_kw)
            ) TO ? (FORMAT PARQUET)
        """, [str(source)])
    finally:
        connection.close()

    result = get_summary_by_consumption_class(source)

    assert len(result) == 4
    assert result[0]["classe_consumo"] == "Residencial"
    assert result[0]["total_empreendimentos"] == 2
    assert result[0]["potencia_total_mw"] == 4.0
    assert result[0]["potencia_media_kw"] == 2000.0
    assert abs(result[0]["participacao_percentual"] - 50.0) < 1e-9

    assert result[1]["classe_consumo"] == "Comercial"
    assert result[1]["potencia_total_mw"] == 2.0

    remaining = {
        item["classe_consumo"]: item["potencia_total_mw"]
        for item in result[2:]
    }
    assert remaining == {
        "Rural": 1.0,
        "NAO_INFORMADO": 1.0,
    }

    assert abs(
        sum(item["participacao_percentual"] for item in result) - 100.0
    ) < 1e-9


def test_get_summary_by_state_and_consumption_class(tmp_path):
    from gridmind.analytics.aneel import (
        get_summary_by_state_and_consumption_class,
    )

    source = tmp_path / "state_consumption_classes.parquet"
    connection = duckdb.connect()

    try:
        connection.execute("""
            COPY (
                SELECT * FROM (VALUES
                    ('SP', 'Residencial', 1000.0),
                    ('SP ', 'Residencial ', 3000.0),
                    ('SP', 'Comercial', 2000.0),
                    ('RJ', 'Residencial', 1000.0),
                    (NULL, NULL, 1000.0)
                ) AS t(uf, classe_consumo, potencia_instalada_kw)
            ) TO ? (FORMAT PARQUET)
        """, [str(source)])
    finally:
        connection.close()

    result = get_summary_by_state_and_consumption_class(source)

    assert len(result) == 4

    assert result[0]["uf"] == "SP"
    assert result[0]["classe_consumo"] == "Residencial"
    assert result[0]["total_empreendimentos"] == 2
    assert result[0]["potencia_total_mw"] == 4.0
    assert result[0]["potencia_media_kw"] == 2000.0
    assert abs(result[0]["participacao_percentual"] - 50.0) < 1e-9

    remaining = {
        (item["uf"], item["classe_consumo"]): item["potencia_total_mw"]
        for item in result[1:]
    }

    assert remaining == {
        ("SP", "Comercial"): 2.0,
        ("RJ", "Residencial"): 1.0,
        ("NAO_INFORMADO", "NAO_INFORMADO"): 1.0,
    }

    assert abs(
        sum(item["participacao_percentual"] for item in result) - 100.0
    ) < 1e-9


def test_get_summary_by_distributor_and_modality(tmp_path):
    from gridmind.analytics.aneel import (
        get_summary_by_distributor_and_modality,
    )

    source = tmp_path / "distributor_modalities.parquet"
    connection = duckdb.connect()

    try:
        connection.execute("""
            COPY (
                SELECT * FROM (VALUES
                    ('100', 'Distribuidora A', 'Gera??o pr?pria', 1000.0),
                    ('100', 'Distribuidora A', 'Gera??o pr?pria ', 3000.0),
                    ('100', 'Distribuidora A', 'Autoconsumo remoto', 2000.0),
                    ('200', 'Distribuidora B', 'Gera??o pr?pria', 1000.0),
                    (NULL, NULL, NULL, 1000.0)
                ) AS t(
                    distribuidora_codigo,
                    distribuidora_nome,
                    modalidade,
                    potencia_instalada_kw
                )
            ) TO ? (FORMAT PARQUET)
        """, [str(source)])
    finally:
        connection.close()

    result = get_summary_by_distributor_and_modality(source)

    assert len(result) == 4

    first = result[0]
    assert first["distribuidora_codigo"] == "100"
    assert first["distribuidora_nome"] == "Distribuidora A"
    assert first["modalidade"] == "Gera??o pr?pria"
    assert first["total_empreendimentos"] == 2
    assert first["potencia_total_mw"] == 4.0
    assert first["potencia_media_kw"] == 2000.0
    assert abs(first["participacao_percentual"] - 50.0) < 1e-9

    remaining = {
        (
            item["distribuidora_codigo"],
            item["distribuidora_nome"],
            item["modalidade"],
        ): item["potencia_total_mw"]
        for item in result[1:]
    }

    assert remaining == {
        ("100", "Distribuidora A", "Autoconsumo remoto"): 2.0,
        ("200", "Distribuidora B", "Gera??o pr?pria"): 1.0,
        ("NAO_INFORMADO", "NAO_INFORMADO", "NAO_INFORMADO"): 1.0,
    }

    assert abs(
        sum(item["participacao_percentual"] for item in result) - 100.0
    ) < 1e-9




def test_get_market_concentration_by_distributor_returns_correct_metrics(
    tmp_path,
):
    file_path = tmp_path / "concentration.parquet"
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT 'D1' AS distribuidora_codigo,
                   'Distribuidora A' AS distribuidora_nome,
                   400.0 AS potencia_instalada_kw
            UNION ALL
            SELECT 'D2', 'Distribuidora B', 300.0
            UNION ALL
            SELECT 'D3', 'Distribuidora C', 200.0
            UNION ALL
            SELECT 'D4', 'Distribuidora D', 50.0
            UNION ALL
            SELECT 'D5', 'Distribuidora E', 50.0
        )
        TO '{file_path.as_posix()}'
        (FORMAT PARQUET)
        """
    )
    connection.close()

    result = get_market_concentration_by_distributor(file_path)

    assert result["potencia_total_mw"] == pytest.approx(1.0)
    assert result["total_distribuidoras"] == 5
    assert result["cr4_percentual"] == pytest.approx(95.0)
    assert result["cr10_percentual"] == pytest.approx(100.0)
    assert result["hhi"] == pytest.approx(2950.0)

    ranking = result["ranking"]

    assert len(ranking) == 5
    assert ranking[0]["distribuidora_codigo"] == "D1"
    assert ranking[0]["participacao_percentual"] == pytest.approx(40.0)
    assert ranking[1]["distribuidora_codigo"] == "D2"
    assert ranking[1]["participacao_percentual"] == pytest.approx(30.0)



def test_market_concentration_normalizes_distributor_identity(tmp_path):
    file_path = tmp_path / "concentration_identity.parquet"
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT 'D1' AS distribuidora_codigo,
                   'Distribuidora A' AS distribuidora_nome,
                   100.0 AS potencia_instalada_kw
            UNION ALL
            SELECT 'D1', 'Distribuidora A S.A.', 200.0
            UNION ALL
            SELECT NULL, 'Distribuidora sem codigo', 50.0
            UNION ALL
            SELECT NULL, NULL, 25.0
        )
        TO '{file_path.as_posix()}'
        (FORMAT PARQUET)
        """
    )
    connection.close()

    result = get_market_concentration_by_distributor(file_path)

    assert result["potencia_total_mw"] == pytest.approx(0.375)
    assert result["total_distribuidoras"] == 3

    ranking = result["ranking"]

    assert ranking[0]["distribuidora_codigo"] == "D1"
    assert ranking[0]["potencia_total_mw"] == pytest.approx(0.3)
    assert ranking[0]["participacao_percentual"] == pytest.approx(80.0)

    assert ranking[1]["distribuidora_codigo"] == "NAO_INFORMADO"
    assert ranking[1]["distribuidora_nome"] == "Distribuidora sem codigo"

    assert ranking[2]["distribuidora_codigo"] == "NAO_INFORMADO"
    assert ranking[2]["distribuidora_nome"] == "NAO_INFORMADO"

    assert sum(
        item["participacao_percentual"] for item in ranking
    ) == pytest.approx(100.0)


def test_market_concentration_handles_zero_total_power(tmp_path):
    file_path = tmp_path / "concentration_zero.parquet"
    connection = duckdb.connect()

    connection.execute(
        f"""
        COPY (
            SELECT 'D1' AS distribuidora_codigo,
                   'Distribuidora A' AS distribuidora_nome,
                   0.0 AS potencia_instalada_kw
            UNION ALL
            SELECT 'D2', 'Distribuidora B', 0.0
        )
        TO '{file_path.as_posix()}'
        (FORMAT PARQUET)
        """
    )
    connection.close()

    result = get_market_concentration_by_distributor(file_path)

    assert result["potencia_total_mw"] == 0.0
    assert result["total_distribuidoras"] == 2
    assert result["cr4_percentual"] == 0.0
    assert result["cr10_percentual"] == 0.0
    assert result["hhi"] == 0.0

    assert all(
        item["participacao_percentual"] == 0.0
        for item in result["ranking"]
    )
from gridmind.analytics.aneel import get_power_outlier_analysis


def test_power_outlier_analysis_identifies_log_iqr_outlier(tmp_path):
    import duckdb
    import pytest

    source = tmp_path / "power_outliers.parquet"
    connection = duckdb.connect()

    try:
        connection.execute(
            """
            COPY (
                SELECT
                    'Modalidade A' AS modalidade,
                    'Microgeracao' AS porte,
                    value::DOUBLE AS potencia_instalada_kw
                FROM range(1, 41) AS values_table(value)

                UNION ALL

                SELECT
                    'Modalidade A',
                    'Microgeracao',
                    10000.0

                UNION ALL

                SELECT
                    'Modalidade B',
                    'Minigeracao',
                    value::DOUBLE
                FROM range(1, 6) AS small_table(value)
            )
            TO ?
            (FORMAT PARQUET)
            """,
            [str(source)],
        )
    finally:
        connection.close()

    result = get_power_outlier_analysis(
        source,
        min_group_size=30,
        extreme_threshold_kw=4000,
    )

    assert result["total_registros"] == 46
    assert result["registros_validos"] == 46
    assert result["registros_invalidos"] == 0
    assert result["total_potencias_extremas"] == 1

    analyzed = next(
        group for group in result["grupos"]
        if group["modalidade"] == "Modalidade A"
    )

    assert analyzed["status"] == "ANALISADO"
    assert analyzed["total_empreendimentos"] == 41
    assert analyzed["total_outliers"] >= 1
    assert analyzed["limite_superior_kw"] < 10000
    assert analyzed["outliers_percentual"] is not None

    small = next(
        group for group in result["grupos"]
        if group["modalidade"] == "Modalidade B"
    )

    assert small["status"] == "AMOSTRA_PEQUENA"
    assert small["limite_superior_kw"] is None
    assert small["total_outliers"] == 0
    assert small["outliers_percentual"] is None


def test_power_outlier_analysis_counts_invalid_power(tmp_path):
    import duckdb

    source = tmp_path / "power_invalid.parquet"
    connection = duckdb.connect()

    try:
        connection.execute(
            """
            COPY (
                SELECT
                    'Modalidade A' AS modalidade,
                    'Microgeracao' AS porte,
                    10.0 AS potencia_instalada_kw

                UNION ALL

                SELECT 'Modalidade A', 'Microgeracao', 0.0
                UNION ALL
                SELECT 'Modalidade A', 'Microgeracao', -5.0
                UNION ALL
                SELECT 'Modalidade A', 'Microgeracao', NULL
            )
            TO ?
            (FORMAT PARQUET)
            """,
            [str(source)],
        )
    finally:
        connection.close()

    result = get_power_outlier_analysis(source)

    assert result["total_registros"] == 4
    assert result["registros_validos"] == 1
    assert result["registros_invalidos"] == 3


def test_power_outlier_analysis_rejects_invalid_parameters(tmp_path):
    import duckdb
    import pytest

    source = tmp_path / "power_parameters.parquet"
    connection = duckdb.connect()

    try:
        connection.execute(
            """
            COPY (
                SELECT
                    'Modalidade A' AS modalidade,
                    'Microgeracao' AS porte,
                    10.0 AS potencia_instalada_kw
            )
            TO ?
            (FORMAT PARQUET)
            """,
            [str(source)],
        )
    finally:
        connection.close()

    with pytest.raises(ValueError):
        get_power_outlier_analysis(source, min_group_size=0)

    with pytest.raises(ValueError):
        get_power_outlier_analysis(source, extreme_threshold_kw=0)
