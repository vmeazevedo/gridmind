from datetime import datetime
import hashlib
import json
from pathlib import Path

import duckdb


DEFAULT_SNAPSHOT_DIR = Path("data/snapshots/aneel_mmgd")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _snapshot_metrics(connection, file: Path) -> dict:
    result = connection.execute(
        """
        SELECT
            COUNT(*) AS total_empreendimentos,
            COALESCE(SUM(potencia_instalada_kw), 0) AS potencia_total_kw,
            COUNT(DISTINCT uf) AS estados,
            COUNT(DISTINCT municipio_codigo) AS municipios,
            COUNT(DISTINCT distribuidora_codigo) AS distribuidoras
        FROM read_parquet(?)
        """,
        [str(file.resolve())],
    ).fetchone()

    return {
        "snapshot_id": file.stem,
        "mes": file.stem[:7],
        "total_empreendimentos": int(result[0] or 0),
        "potencia_total_mw": float(result[1] or 0) / 1000,
        "estados": int(result[2] or 0),
        "municipios": int(result[3] or 0),
        "distribuidoras": int(result[4] or 0),
    }


def _compare_snapshots(connection, previous: Path, latest: Path) -> dict:
    query = """
        WITH old_data AS (
            SELECT empreendimento_codigo, potencia_instalada_kw
            FROM read_parquet(?)
        ),
        new_data AS (
            SELECT empreendimento_codigo, potencia_instalada_kw
            FROM read_parquet(?)
        ),
        compared AS (
            SELECT
                old_data.empreendimento_codigo AS old_id,
                new_data.empreendimento_codigo AS new_id,
                old_data.potencia_instalada_kw AS old_power,
                new_data.potencia_instalada_kw AS new_power
            FROM old_data
            FULL OUTER JOIN new_data
                ON old_data.empreendimento_codigo =
                   new_data.empreendimento_codigo
        )
        SELECT
            COUNT(*) FILTER (WHERE old_id IS NULL),
            COUNT(*) FILTER (WHERE new_id IS NULL),
            COUNT(*) FILTER (
                WHERE old_id IS NOT NULL
                  AND new_id IS NOT NULL
                  AND ABS(COALESCE(new_power, 0) - COALESCE(old_power, 0)) > 0.000001
            ),
            COALESCE(SUM(COALESCE(new_power, 0) - COALESCE(old_power, 0)), 0)
        FROM compared
    """

    row = connection.execute(
        query,
        [str(previous.resolve()), str(latest.resolve())],
    ).fetchone()

    return {
        "snapshot_anterior": previous.stem,
        "snapshot_atual": latest.stem,
        "empreendimentos_adicionados": int(row[0] or 0),
        "empreendimentos_removidos": int(row[1] or 0),
        "empreendimentos_com_potencia_alterada": int(row[2] or 0),
        "variacao_liquida_potencia_mw": float(row[3] or 0) / 1000,
        "observacao": (
            "Diferenca entre estoques cadastrais. Nao representa "
            "necessariamente novas conexoes fisicas."
        ),
    }


def get_temporal_analysis(
    snapshot_dir: Path = DEFAULT_SNAPSHOT_DIR,
) -> dict:
    snapshot_dir = Path(snapshot_dir)
    files = sorted(
        file for file in snapshot_dir.glob("*.parquet")
        if len(file.stem) == 7 or (
            len(file.stem) == 10
            and file.stem[4] == "-"
            and file.stem[7] == "-"
        )
    )

    if not files:
        return {
            "status": "no_snapshots",
            "quantidade_snapshots": 0,
            "quantidade_competencias": 0,
            "primeiro_snapshot": None,
            "ultimo_snapshot": None,
            "ultima_captura": None,
            "serie": [],
            "capturas": [],
            "comparacao_recente": None,
            "metodologia": {
                "tipo": "estoque_por_snapshot",
                "historico_retroativo": False,
            },
        }

    connection = duckdb.connect()
    captures = []

    try:
        for file in files:
            manifest = file.with_suffix(".json")
            if manifest.is_file():
                metadata = json.loads(manifest.read_text(encoding="utf-8"))
                expected_hash = metadata.get("sha256")
                if expected_hash and _sha256(file) != expected_hash:
                    raise ValueError(
                        f"Integridade SHA-256 invalida: {file.name}"
                    )

            captures.append(_snapshot_metrics(connection, file))

        comparison = (
            _compare_snapshots(connection, files[-2], files[-1])
            if len(files) >= 2 else None
        )
    finally:
        connection.close()

    # Mantem uma observacao por competencia: a captura mais recente do mes.
    by_month = {}
    for item in captures:
        by_month[item["mes"]] = item

    series = [by_month[key] for key in sorted(by_month)]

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

    first = series[0]
    latest = series[-1]

    return {
        "status": "available",
        "quantidade_snapshots": len(captures),
        "quantidade_competencias": len(series),
        "primeiro_snapshot": first["mes"],
        "ultimo_snapshot": latest["mes"],
        "ultima_captura": captures[-1]["snapshot_id"],
        "serie": series,
        "capturas": captures,
        "comparacao_recente": comparison,
        "metodologia": {
            "tipo": "estoque_por_snapshot",
            "fonte": "Parquet analitico completo da ANEEL",
            "unidade_temporal": "mensal, com capturas diarias preservadas",
            "historico_retroativo": False,
            "observacao": (
                "Cada ponto representa o estoque cadastral observado "
                "na captura. Variacoes entre capturas podem refletir "
                "inclusoes, exclusoes ou correcoes cadastrais; nao sao "
                "novas conexoes fisicas confirmadas."
            ),
        },
    }
