from pathlib import Path
import duckdb

PROCESSED_FILE = Path("data/processed/aneel_mmgd.parquet")


def get_national_summary(source: Path = PROCESSED_FILE) -> dict:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            SELECT
                COUNT(*) AS total_empreendimentos,
                SUM(potencia_instalada_kw) AS potencia_total_kw,
                AVG(potencia_instalada_kw) AS potencia_media_kw,
                COUNT(DISTINCT municipio_codigo) AS municipios,
                COUNT(DISTINCT uf) AS estados,
                COUNT(DISTINCT distribuidora_codigo) AS distribuidoras
            FROM read_parquet(?)
            """,
            [str(source.resolve())],
        ).fetchone()
        return {
            "total_empreendimentos": result[0],
            "potencia_total_mw": float(result[1] / 1000),
            "potencia_media_kw": float(result[2]),
            "municipios": result[3],
            "estados": result[4],
            "distribuidoras": result[5],
        }
    finally:
        connection.close()


def get_summary_by_state(
    source: Path = PROCESSED_FILE,
) -> list[dict]:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            SELECT
                uf,
                COUNT(*) AS total_empreendimentos,
                SUM(potencia_instalada_kw) AS potencia_total_kw,
                AVG(potencia_instalada_kw) AS potencia_media_kw
            FROM read_parquet(?)
            GROUP BY uf
            ORDER BY potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        return [
            {
                "uf": row[0],
                "total_empreendimentos": row[1],
                "potencia_total_mw": float(row[2] / 1000),
                "potencia_media_kw": float(row[3]),
            }
            for row in result
        ]
    finally:
        connection.close()


def get_summary_by_modality(
    source: Path = PROCESSED_FILE,
) -> list[dict]:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            SELECT
                modalidade,
                COUNT(*) AS total_empreendimentos,
                SUM(potencia_instalada_kw) AS potencia_total_kw,
                AVG(potencia_instalada_kw) AS potencia_media_kw
            FROM read_parquet(?)
            GROUP BY modalidade
            ORDER BY potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        return [
            {
                "modalidade": row[0],
                "total_empreendimentos": row[1],
                "potencia_total_mw": float(row[2] / 1000),
                "potencia_media_kw": float(row[3]),
            }
            for row in result
        ]
    finally:
        connection.close()

def get_summary_by_state_and_modality(
    source: Path = PROCESSED_FILE,
) -> list[dict]:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            SELECT
                uf,
                modalidade,
                COUNT(*) AS total_empreendimentos,
                SUM(potencia_instalada_kw) AS potencia_total_kw,
                AVG(potencia_instalada_kw) AS potencia_media_kw
            FROM read_parquet(?)
            GROUP BY uf, modalidade
            ORDER BY uf, potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        return [
            {
                "uf": row[0],
                "modalidade": row[1],
                "total_empreendimentos": row[2],
                "potencia_total_mw": float(row[3] / 1000),
                "potencia_media_kw": float(row[4]),
            }
            for row in result
        ]
    finally:
        connection.close()

def get_summary_by_distributor(
    source: Path = PROCESSED_FILE,
) -> list[dict]:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            SELECT
                COALESCE(distribuidora_codigo, 'NAO_INFORMADO')
                    AS distribuidora_codigo,
                COALESCE(distribuidora_nome, 'NAO_INFORMADO')
                    AS distribuidora_nome,
                COUNT(*) AS total_empreendimentos,
                SUM(potencia_instalada_kw) AS potencia_total_kw,
                AVG(potencia_instalada_kw) AS potencia_media_kw
            FROM read_parquet(?)
            GROUP BY 1, 2
            ORDER BY potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        return [
            {
                "distribuidora_codigo": row[0],
                "distribuidora_nome": row[1],
                "total_empreendimentos": row[2],
                "potencia_total_mw": float(row[3] / 1000),
                "potencia_media_kw": float(row[4]),
            }
            for row in result
        ]
    finally:
        connection.close()


def get_summary_by_energy_source(
    source: Path = PROCESSED_FILE,
) -> list[dict]:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            WITH source_summary AS (
                SELECT
                    COALESCE(fonte_geracao, 'NAO_INFORMADO') AS fonte_geracao,
                    COUNT(*) AS total_empreendimentos,
                    SUM(potencia_instalada_kw) AS potencia_total_kw,
                    AVG(potencia_instalada_kw) AS potencia_media_kw
                FROM read_parquet(?)
                GROUP BY 1
            )
            SELECT
                fonte_geracao,
                total_empreendimentos,
                potencia_total_kw,
                potencia_media_kw,
                100.0 * potencia_total_kw
                    / SUM(potencia_total_kw) OVER () AS participacao_percentual
            FROM source_summary
            ORDER BY potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        return [
            {
                "fonte_geracao": row[0],
                "total_empreendimentos": row[1],
                "potencia_total_mw": float(row[2] / 1000),
                "potencia_media_kw": float(row[3]),
                "participacao_percentual": float(row[4]),
            }
            for row in result
        ]
    finally:
        connection.close()


def get_summary_by_consumption_class_and_modality(
    source: Path = PROCESSED_FILE,
) -> list[dict]:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            WITH grouped_data AS (
                SELECT
                    COALESCE(
                        NULLIF(TRIM(classe_consumo), ''),
                        'NAO_INFORMADO'
                    ) AS classe_consumo,
                    COALESCE(
                        NULLIF(TRIM(modalidade), ''),
                        'NAO_INFORMADO'
                    ) AS modalidade,
                    COUNT(*) AS total_empreendimentos,
                    SUM(potencia_instalada_kw) AS potencia_total_kw,
                    AVG(potencia_instalada_kw) AS potencia_media_kw
                FROM read_parquet(?)
                GROUP BY 1, 2
            )
            SELECT
                classe_consumo,
                modalidade,
                total_empreendimentos,
                potencia_total_kw,
                potencia_media_kw,
                100.0 * potencia_total_kw
                    / SUM(potencia_total_kw) OVER ()
                    AS participacao_percentual
            FROM grouped_data
            ORDER BY potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        return [
            {
                "classe_consumo": row[0],
                "modalidade": row[1],
                "total_empreendimentos": row[2],
                "potencia_total_mw": float(row[3] / 1000),
                "potencia_media_kw": float(row[4]),
                "participacao_percentual": float(row[5]),
            }
            for row in result
        ]
    finally:
        connection.close()


def get_summary_by_consumption_class(
    source: Path = PROCESSED_FILE,
) -> list[dict]:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            WITH grouped_data AS (
                SELECT
                    COALESCE(
                        NULLIF(TRIM(classe_consumo), ''),
                        'NAO_INFORMADO'
                    ) AS classe_consumo,
                    COUNT(*) AS total_empreendimentos,
                    SUM(potencia_instalada_kw) AS potencia_total_kw,
                    AVG(potencia_instalada_kw) AS potencia_media_kw
                FROM read_parquet(?)
                GROUP BY 1
            )
            SELECT
                classe_consumo,
                total_empreendimentos,
                potencia_total_kw,
                potencia_media_kw,
                100.0 * potencia_total_kw
                    / SUM(potencia_total_kw) OVER ()
                    AS participacao_percentual
            FROM grouped_data
            ORDER BY potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        return [
            {
                "classe_consumo": row[0],
                "total_empreendimentos": row[1],
                "potencia_total_mw": float(row[2] / 1000),
                "potencia_media_kw": float(row[3]),
                "participacao_percentual": float(row[4]),
            }
            for row in result
        ]
    finally:
        connection.close()


def get_summary_by_state_and_consumption_class(
    source: Path = PROCESSED_FILE,
) -> list[dict]:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            WITH grouped_data AS (
                SELECT
                    COALESCE(
                        NULLIF(TRIM(uf), ''),
                        'NAO_INFORMADO'
                    ) AS uf,
                    COALESCE(
                        NULLIF(TRIM(classe_consumo), ''),
                        'NAO_INFORMADO'
                    ) AS classe_consumo,
                    COUNT(*) AS total_empreendimentos,
                    SUM(potencia_instalada_kw) AS potencia_total_kw,
                    AVG(potencia_instalada_kw) AS potencia_media_kw
                FROM read_parquet(?)
                GROUP BY 1, 2
            )
            SELECT
                uf,
                classe_consumo,
                total_empreendimentos,
                potencia_total_kw,
                potencia_media_kw,
                100.0 * potencia_total_kw
                    / SUM(potencia_total_kw) OVER ()
                    AS participacao_percentual
            FROM grouped_data
            ORDER BY potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        return [
            {
                "uf": row[0],
                "classe_consumo": row[1],
                "total_empreendimentos": row[2],
                "potencia_total_mw": float(row[3] / 1000),
                "potencia_media_kw": float(row[4]),
                "participacao_percentual": float(row[5]),
            }
            for row in result
        ]
    finally:
        connection.close()


def get_summary_by_distributor_and_modality(
    source: Path = PROCESSED_FILE,
) -> list[dict]:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        result = connection.execute(
            """
            WITH grouped_data AS (
                SELECT
                    COALESCE(
                        NULLIF(TRIM(distribuidora_codigo), ''),
                        'NAO_INFORMADO'
                    ) AS distribuidora_codigo,
                    COALESCE(
                        NULLIF(TRIM(distribuidora_nome), ''),
                        'NAO_INFORMADO'
                    ) AS distribuidora_nome,
                    COALESCE(
                        NULLIF(TRIM(modalidade), ''),
                        'NAO_INFORMADO'
                    ) AS modalidade,
                    COUNT(*) AS total_empreendimentos,
                    SUM(potencia_instalada_kw) AS potencia_total_kw,
                    AVG(potencia_instalada_kw) AS potencia_media_kw
                FROM read_parquet(?)
                GROUP BY 1, 2, 3
            )
            SELECT
                distribuidora_codigo,
                distribuidora_nome,
                modalidade,
                total_empreendimentos,
                potencia_total_kw,
                potencia_media_kw,
                100.0 * potencia_total_kw
                    / SUM(potencia_total_kw) OVER ()
                    AS participacao_percentual
            FROM grouped_data
            ORDER BY potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        return [
            {
                "distribuidora_codigo": row[0],
                "distribuidora_nome": row[1],
                "modalidade": row[2],
                "total_empreendimentos": row[3],
                "potencia_total_mw": float(row[4] / 1000),
                "potencia_media_kw": float(row[5]),
                "participacao_percentual": float(row[6]),
            }
            for row in result
        ]
    finally:
        connection.close()
