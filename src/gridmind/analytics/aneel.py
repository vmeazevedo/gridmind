from pathlib import Path

import duckdb


PROCESSED_FILE = Path("data/processed/aneel_mmgd.parquet")


def get_national_summary(
    source: Path = PROCESSED_FILE,
) -> dict:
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

