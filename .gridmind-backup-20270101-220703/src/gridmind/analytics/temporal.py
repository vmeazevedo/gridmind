from pathlib import Path

import duckdb


DEFAULT_SNAPSHOT_DIR = Path("data/snapshots/aneel_mmgd")


def get_temporal_analysis(
    snapshot_dir: Path = DEFAULT_SNAPSHOT_DIR,
) -> dict:
    """Compara snapshots mensais completos do dataset analitico da ANEEL."""
    snapshot_dir = Path(snapshot_dir)
    files = sorted(snapshot_dir.glob("????-??.parquet"))

    series = []
    connection = duckdb.connect()

    try:
        for file in files:
            month = file.stem
            result = connection.execute(
                """
                SELECT
                    COUNT(*) AS total_empreendimentos,
                    COALESCE(SUM(potencia_instalada_kw), 0)
                        AS potencia_total_kw,
                    COUNT(DISTINCT uf) AS estados,
                    COUNT(DISTINCT municipio_codigo) AS municipios,
                    COUNT(DISTINCT distribuidora_codigo) AS distribuidoras
                FROM read_parquet(?)
                """,
                [str(file.resolve())],
            ).fetchone()

            series.append({
                "mes": month,
                "total_empreendimentos": int(result[0] or 0),
                "potencia_total_mw": float(result[1] or 0) / 1000,
                "estados": int(result[2] or 0),
                "municipios": int(result[3] or 0),
                "distribuidoras": int(result[4] or 0),
            })
    finally:
        connection.close()

    for index, item in enumerate(series):
        previous = series[index - 1] if index else None

        item["variacao_empreendimentos"] = (
            item["total_empreendimentos"] - previous["total_empreendimentos"]
            if previous else None
        )
        item["variacao_potencia_mw"] = (
            item["potencia_total_mw"] - previous["potencia_total_mw"]
            if previous else None
        )
        item["variacao_empreendimentos_percentual"] = (
            100 * item["variacao_empreendimentos"]
            / previous["total_empreendimentos"]
            if previous and previous["total_empreendimentos"] else None
        )
        item["variacao_potencia_percentual"] = (
            100 * item["variacao_potencia_mw"]
            / previous["potencia_total_mw"]
            if previous and previous["potencia_total_mw"] else None
        )

    first = series[0] if series else None
    latest = series[-1] if series else None

    return {
        "status": "available" if series else "no_snapshots",
        "quantidade_snapshots": len(series),
        "primeiro_snapshot": first["mes"] if first else None,
        "ultimo_snapshot": latest["mes"] if latest else None,
        "serie": series,
        "metodologia": {
            "tipo": "estoque_por_snapshot",
            "fonte": "Parquet analitico completo da ANEEL",
            "unidade_temporal": "mensal",
            "historico_retroativo": False,
            "observacao": (
                "Cada ponto representa o estoque cadastral observado na "
                "captura daquele mes. Variacoes sao diferencas entre "
                "snapshots consecutivos disponiveis, nao novas conexoes "
                "confirmadas no mes. A serie comeca na primeira captura "
                "armazenada pelo GridMind."
            ),
        },
    }
