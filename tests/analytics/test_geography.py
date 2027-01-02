import duckdb

from gridmind.analytics.geography import get_geographic_analysis


def _write_data(path, rows, with_modality=False):
    connection = duckdb.connect()
    try:
        extra = ", modalidade VARCHAR" if with_modality else ""
        connection.execute(f"""
            CREATE TABLE data (
                uf VARCHAR,
                municipio VARCHAR,
                municipio_codigo VARCHAR,
                potencia_instalada_kw DOUBLE,
                empreendimento_codigo VARCHAR
                {extra}
            )
        """)
        placeholders = "?, ?, ?, ?, ?" + (", ?" if with_modality else "")
        connection.executemany(
            f"INSERT INTO data VALUES ({placeholders})",
            rows,
        )
        connection.execute("COPY data TO ? (FORMAT PARQUET)", [str(path)])
    finally:
        connection.close()


def test_geography_aggregates_states_and_municipalities(tmp_path):
    source = tmp_path / "geography.parquet"
    _write_data(source, [
        ("SP", "Campinas", "3509502", 100.0, "A"),
        ("SP", "Campinas", "3509502", 200.0, "B"),
        ("RJ", "Rio de Janeiro", "3304557", 50.0, "C"),
    ])

    report = get_geographic_analysis(source)

    assert report["total_estados"] == 2
    assert report["potencia_total_mw"] == 0.35
    assert report["estados"][0]["uf"] == "SP"
    assert report["estados"][0]["total_empreendimentos"] == 2
    assert report["estados"][0]["latitude"] is not None
    assert report["municipios_top"][0]["municipio"] == "Campinas"
    assert report["municipios_top"][0]["potencia_total_mw"] == 0.3


def test_geography_respects_global_filters(tmp_path):
    source = tmp_path / "geography.parquet"
    _write_data(source, [
        ("SP", "Campinas", "3509502", 100.0, "A", "A"),
        ("RJ", "Niteroi", "3303302", 200.0, "B", "B"),
    ], with_modality=True)

    report = get_geographic_analysis(source, filters={"ufs": ["SP"]})

    assert len(report["estados"]) == 1
    assert report["estados"][0]["uf"] == "SP"
    assert report["potencia_total_mw"] == 0.1
