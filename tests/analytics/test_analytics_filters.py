from gridmind.analytics.filters import build_filter_clause


def test_build_filter_clause_combines_dimensions_with_and():
    clause, parameters = build_filter_clause(
        ufs=["SP", "RJ"],
        modalidades=["Solar"],
        classes_consumo=["Residencial"],
        distribuidoras=["D1", "D2"],
    )

    assert clause.count(" AND ") == 3
    assert parameters == [
        "SP", "RJ", "Solar", "Residencial", "D1", "D2"
    ]


def test_build_filter_clause_uses_or_within_dimensions():
    clause, parameters = build_filter_clause(ufs=["SP", "RJ"])

    assert " IN (?, ?)" in clause
    assert parameters == ["SP", "RJ"]


def test_build_filter_clause_without_filters():
    clause, parameters = build_filter_clause()

    assert clause == ""
    assert parameters == []


def test_build_filter_clause_ignores_empty_lists():
    clause, parameters = build_filter_clause(
        ufs=[],
        modalidades=None,
        classes_consumo=["Residencial"],
    )

    assert "classe_consumo" in clause
    assert "uf" not in clause
    assert parameters == ["Residencial"]


def test_build_filter_clause_normalizes_missing_values():
    clause, parameters = build_filter_clause(
        ufs=["NAO_INFORMADO"]
    )

    assert "COALESCE(NULLIF(TRIM(CAST(uf AS VARCHAR)), ''), '')" not in clause
    assert "NAO_INFORMADO" in clause
    assert parameters == ["NAO_INFORMADO"]



def test_query_engine_applies_filters_to_parquet_scans(tmp_path):
    import duckdb

    from gridmind.query import QueryEngine

    source = tmp_path / "engine_filters.parquet"
    connection = duckdb.connect()

    try:
        connection.execute(
            """
            COPY (
                SELECT * FROM (VALUES
                    ('SP', 100.0),
                    ('SP', 200.0),
                    ('RJ', 300.0)
                ) AS t(uf, potencia_instalada_kw)
            ) TO ? (FORMAT PARQUET)
            """,
            [str(source)],
        )
    finally:
        connection.close()

    with QueryEngine(source, filters={"ufs": ["SP"]}) as engine:
        result = engine.execute(
            """
            SELECT COUNT(*), SUM(potencia_instalada_kw)
            FROM read_parquet(?)
            """,
            [engine.source_parameter],
        ).fetchone()

    assert result == (2, 300.0)


def test_query_engine_filters_multiple_parquet_scans(tmp_path):
    import duckdb

    from gridmind.query import QueryEngine

    source = tmp_path / "engine_multiple_filters.parquet"
    connection = duckdb.connect()

    try:
        connection.execute(
            """
            COPY (
                SELECT * FROM (VALUES
                    ('SP', 100.0),
                    ('RJ', 200.0),
                    ('SP', 300.0)
                ) AS t(uf, potencia_instalada_kw)
            ) TO ? (FORMAT PARQUET)
            """,
            [str(source)],
        )
    finally:
        connection.close()

    with QueryEngine(source, filters={"ufs": ["SP"]}) as engine:
        result = engine.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM read_parquet(?)),
                (SELECT SUM(potencia_instalada_kw) FROM read_parquet(?))
            """,
            [engine.source_parameter, engine.source_parameter],
        ).fetchone()

    assert result == (2, 400.0)


def test_query_engine_preserves_parameter_order_with_filters(tmp_path):
    import duckdb

    from gridmind.query import QueryEngine

    source = tmp_path / "engine_parameter_order.parquet"
    connection = duckdb.connect()

    try:
        connection.execute(
            """
            COPY (
                SELECT * FROM (VALUES
                    ('SP', 100.0),
                    ('RJ', 5000.0),
                    ('SP', 6000.0)
                ) AS t(uf, potencia_instalada_kw)
            ) TO ? (FORMAT PARQUET)
            """,
            [str(source)],
        )
    finally:
        connection.close()

    with QueryEngine(source, filters={"ufs": ["SP"]}) as engine:
        result = engine.execute(
            """
            SELECT COUNT(*)
            FROM read_parquet(?)
            WHERE potencia_instalada_kw >= ?
            """,
            [engine.source_parameter, 4000.0],
        ).fetchone()[0]

    assert result == 1

def test_query_engine_filters_cte_and_join_with_aliases(tmp_path):
    import duckdb

    from gridmind.query import QueryEngine

    source = tmp_path / "engine_cte_join.parquet"
    connection = duckdb.connect()

    try:
        connection.execute(
            """
            COPY (
                SELECT * FROM (VALUES
                    ('SP', 100.0),
                    ('RJ', 200.0),
                    ('SP', 300.0)
                ) AS t(uf, potencia_instalada_kw)
            ) TO ? (FORMAT PARQUET)
            """,
            [str(source)],
        )
    finally:
        connection.close()

    with QueryEngine(source, filters={"ufs": ["SP"]}) as engine:
        result = engine.execute(
            """
            WITH selected AS (
                SELECT uf, potencia_instalada_kw
                FROM read_parquet(?) AS p
            )
            SELECT COUNT(*)
            FROM selected AS s
            JOIN read_parquet(?) AS q
                ON s.uf = q.uf
            WHERE s.potencia_instalada_kw >= ?
            """,
            [engine.source_parameter, engine.source_parameter, 200.0],
        ).fetchone()[0]

    assert result == 2

