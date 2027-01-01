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



def get_market_concentration_by_distributor(
    source: Path = PROCESSED_FILE,
) -> dict:
    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()
    try:
        rows = connection.execute(
            """
            WITH normalized_data AS (
                SELECT
                    NULLIF(TRIM(distribuidora_codigo), '')
                        AS distribuidora_codigo,
                    NULLIF(TRIM(distribuidora_nome), '')
                        AS distribuidora_nome,
                    potencia_instalada_kw
                FROM read_parquet(?)
            ),
            identified_data AS (
                SELECT
                    COALESCE(
                        distribuidora_codigo,
                        CASE
                            WHEN distribuidora_nome IS NOT NULL
                            THEN 'NOME:' || distribuidora_nome
                            ELSE 'NAO_INFORMADO'
                        END
                    ) AS identity_key,
                    distribuidora_codigo,
                    COALESCE(
                        distribuidora_nome,
                        'NAO_INFORMADO'
                    ) AS distribuidora_nome,
                    potencia_instalada_kw
                FROM normalized_data
            ),
            distributor_summary AS (
                SELECT
                    identity_key,
                    COALESCE(
                        MAX(distribuidora_codigo),
                        'NAO_INFORMADO'
                    ) AS distribuidora_codigo,
                    MAX(distribuidora_nome) AS distribuidora_nome,
                    SUM(potencia_instalada_kw) AS potencia_total_kw
                FROM identified_data
                GROUP BY identity_key
            )
            SELECT
                distribuidora_codigo,
                distribuidora_nome,
                potencia_total_kw
            FROM distributor_summary
            ORDER BY potencia_total_kw DESC
            """,
            [str(source.resolve())],
        ).fetchall()

        potencia_total_kw = sum(
            float(row[2] or 0)
            for row in rows
        )

        ranking = []
        participacoes = []

        for position, row in enumerate(rows, start=1):
            potencia_kw = float(row[2] or 0)

            participacao = (
                100.0 * potencia_kw / potencia_total_kw
                if potencia_total_kw > 0
                else 0.0
            )

            participacoes.append(participacao)

            ranking.append(
                {
                    "posicao": position,
                    "distribuidora_codigo": row[0],
                    "distribuidora_nome": row[1],
                    "potencia_total_mw": potencia_kw / 1000,
                    "participacao_percentual": participacao,
                }
            )

        return {
            "potencia_total_mw": potencia_total_kw / 1000,
            "total_distribuidoras": len(ranking),
            "cr4_percentual": sum(participacoes[:4]),
            "cr10_percentual": sum(participacoes[:10]),
            "hhi": sum(share ** 2 for share in participacoes),
            "ranking": ranking,
        }
    finally:
        connection.close()


def get_power_outlier_analysis(
    source: Path = PROCESSED_FILE,
    min_group_size: int = 30,
    extreme_threshold_kw: float = 4000.0,
) -> dict:
    """
    Identifica outliers estatísticos de potência e valores extremos.

    O IQR é calculado sobre o logaritmo natural da potência,
    segmentado por modalidade e porte.

    A classificação é estatística e não representa diagnóstico
    de irregularidade cadastral ou regulatória.
    """
    if not source.exists():
        raise FileNotFoundError(source)

    if min_group_size < 1:
        raise ValueError("min_group_size deve ser maior que zero.")

    if extreme_threshold_kw <= 0:
        raise ValueError("extreme_threshold_kw deve ser positivo.")

    connection = duckdb.connect()

    try:
        file = str(source.resolve())

        totals = connection.execute(
            """
            SELECT
                COUNT(*) AS total_registros,
                COUNT(*) FILTER (
                    WHERE potencia_instalada_kw > 0
                ) AS registros_validos,
                COUNT(*) FILTER (
                    WHERE potencia_instalada_kw IS NULL
                       OR potencia_instalada_kw <= 0
                ) AS registros_invalidos,
                COUNT(*) FILTER (
                    WHERE potencia_instalada_kw >= ?
                ) AS potencias_extremas
            FROM read_parquet(?)
            """,
            [extreme_threshold_kw, file],
        ).fetchone()

        rows = connection.execute(
            """
            WITH valid_data AS (
                SELECT
                    COALESCE(
                        NULLIF(TRIM(modalidade), ''),
                        'NAO_INFORMADO'
                    ) AS modalidade,
                    COALESCE(
                        NULLIF(TRIM(porte), ''),
                        'NAO_INFORMADO'
                    ) AS porte,
                    potencia_instalada_kw,
                    LN(potencia_instalada_kw) AS log_power
                FROM read_parquet(?)
                WHERE potencia_instalada_kw > 0
            ),
            group_statistics AS (
                SELECT
                    modalidade,
                    porte,
                    COUNT(*) AS total_empreendimentos,
                    QUANTILE_CONT(log_power, 0.25) AS q1_log,
                    QUANTILE_CONT(log_power, 0.75) AS q3_log
                FROM valid_data
                GROUP BY modalidade, porte
            ),
            thresholds AS (
                SELECT
                    modalidade,
                    porte,
                    total_empreendimentos,
                    q1_log,
                    q3_log,
                    CASE
                        WHEN total_empreendimentos >= ?
                        THEN q3_log + 1.5 * (q3_log - q1_log)
                        ELSE NULL
                    END AS upper_limit_log
                FROM group_statistics
            )
            SELECT
                t.modalidade,
                t.porte,
                t.total_empreendimentos,
                CASE
                    WHEN t.upper_limit_log IS NOT NULL
                    THEN EXP(t.q1_log)
                    ELSE NULL
                END AS q1_kw,
                CASE
                    WHEN t.upper_limit_log IS NOT NULL
                    THEN EXP(t.q3_log)
                    ELSE NULL
                END AS q3_kw,
                CASE
                    WHEN t.upper_limit_log IS NOT NULL
                    THEN EXP(t.upper_limit_log)
                    ELSE NULL
                END AS limite_superior_kw,
                COUNT(*) FILTER (
                    WHERE t.upper_limit_log IS NOT NULL
                      AND v.log_power > t.upper_limit_log
                ) AS total_outliers,
                COUNT(*) FILTER (
                    WHERE v.potencia_instalada_kw >= ?
                ) AS total_potencias_extremas
            FROM thresholds t
            INNER JOIN valid_data v
                ON t.modalidade = v.modalidade
               AND t.porte = v.porte
            GROUP BY
                t.modalidade,
                t.porte,
                t.total_empreendimentos,
                t.q1_log,
                t.q3_log,
                t.upper_limit_log
            ORDER BY
                total_outliers DESC,
                t.total_empreendimentos DESC
            """,
            [file, min_group_size, extreme_threshold_kw],
        ).fetchall()

        groups = []

        for row in rows:
            modalidade, porte, total, q1, q3, limit, outliers, extremes = row

            eligible = total >= min_group_size

            groups.append(
                {
                    "modalidade": modalidade,
                    "porte": porte,
                    "total_empreendimentos": total,
                    "q1_kw": float(q1) if q1 is not None else None,
                    "q3_kw": float(q3) if q3 is not None else None,
                    "limite_superior_kw": (
                        float(limit) if limit is not None else None
                    ),
                    "total_outliers": outliers,
                    "outliers_percentual": (
                        100.0 * outliers / total if eligible else None
                    ),
                    "total_potencias_extremas": extremes,
                    "status": (
                        "ANALISADO" if eligible else "AMOSTRA_PEQUENA"
                    ),
                }
            )

        return {
            "total_registros": totals[0],
            "registros_validos": totals[1],
            "registros_invalidos": totals[2],
            "limite_extremo_kw": float(extreme_threshold_kw),
            "total_potencias_extremas": totals[3],
            "min_group_size": min_group_size,
            "metodo": "IQR_LOG_MODALIDADE_PORTE",
            "grupos": groups,
        }

    finally:
        connection.close()
