import duckdb
import pytest

from gridmind.analytics.aneel import (
    get_national_summary,
    get_summary_by_state,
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

