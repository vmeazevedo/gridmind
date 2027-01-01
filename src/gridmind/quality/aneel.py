import json
from datetime import datetime, timezone
from pathlib import Path

import duckdb


PROCESSED_FILE = Path("data/processed/aneel_mmgd.parquet")

ANEEL_DATASET_ID = "relacao-de-empreendimentos-de-geracao-distribuida"
ANEEL_METADATA_API = (
    "https://dadosabertos.aneel.gov.br/api/3/action/"
    f"package_show?id={ANEEL_DATASET_ID}"
)
ANEEL_RESOURCE_NAME = "empreendimento-geracao-distribuida.parquet"

UF_CODES = {
    "RO": 11, "AC": 12, "AM": 13, "RR": 14, "PA": 15,
    "AP": 16, "TO": 17, "MA": 21, "PI": 22, "CE": 23,
    "RN": 24, "PB": 25, "PE": 26, "AL": 27, "SE": 28,
    "BA": 29, "MG": 31, "ES": 32, "RJ": 33, "SP": 35,
    "PR": 41, "SC": 42, "RS": 43, "MS": 50, "MT": 51,
    "GO": 52, "DF": 53,
}

UF_REGION_CODES = {
    "RO": 2, "AC": 2, "AM": 2, "RR": 2, "PA": 2, "AP": 2, "TO": 2,
    "MA": 3, "PI": 3, "CE": 3, "RN": 3, "PB": 3, "PE": 3,
    "AL": 3, "SE": 3, "BA": 3,
    "MG": 5, "ES": 5, "RJ": 5, "SP": 5,
    "PR": 4, "SC": 4, "RS": 4,
    "MS": 1, "MT": 1, "GO": 1, "DF": 1,
}

REGION_NAMES = {
    1: "'Centro Oeste'",
    2: "'Norte'",
    3: "'Nordeste'",
    4: "'Sul'",
    5: "'Sudeste'",
}

EXPECTED_COLUMNS = {
    "data_atualizacao", "periodo_referencia",
    "distribuidora_codigo", "distribuidora_nome",
    "classe_consumo_codigo", "classe_consumo",
    "uf_codigo", "uf", "regiao_codigo", "regiao",
    "municipio_codigo", "municipio", "tipo_consumidor",
    "empreendimento_codigo", "data_atualizacao_cadastral",
    "modalidade", "unidades_consumeras_com_credito",
    "tipo_geracao", "fonte_geracao", "porte",
    "potencia_instalada_kw", "subestacao",
    "coordenada_leste", "coordenada_norte",
}


def _add_check(checks, rule_id, severity, description, observed, total):
    observed = int(observed or 0)
    checks.append({
        "rule_id": rule_id,
        "severity": severity,
        "description": description,
        "observed": observed,
        "total": int(total),
        "passed": observed == 0,
    })


def assess_aneel_quality(source: Path = PROCESSED_FILE) -> dict:
    """Assess an ANEEL MMGD Parquet dataset without modifying its contents."""
    source = Path(source)

    if not source.exists():
        raise FileNotFoundError(source)

    connection = duckdb.connect()

    try:
        parquet = "read_parquet(?)"
        parameters = [str(source.resolve())]

        schema = connection.execute(
            f"DESCRIBE SELECT * FROM {parquet}",
            parameters,
        ).fetchall()

        columns = [row[0] for row in schema]
        missing_columns = sorted(EXPECTED_COLUMNS - set(columns))

        if missing_columns:
            raise ValueError(
                "Dataset is missing required columns: "
                + ", ".join(missing_columns)
            )

        total = connection.execute(
            f"SELECT COUNT(*) FROM {parquet}",
            parameters,
        ).fetchone()[0]

        if total == 0:
            raise ValueError("Dataset contains no records")

        checks = []

        def count_where(condition):
            return connection.execute(
                f"SELECT COUNT(*) FROM {parquet} WHERE {condition}",
                parameters,
            ).fetchone()[0]

        def case_expression(column, mapping):
            return (
                f"CASE {column} "
                + " ".join(
                    f"WHEN '{key}' THEN {value}"
                    for key, value in mapping.items()
                )
                + " END"
            )

        _add_check(
            checks, "ANEEL001", "error",
            "Missing enterprise identifier",
            count_where(
                "empreendimento_codigo IS NULL "
                "OR TRIM(empreendimento_codigo) = ''"
            ), total,
        )

        duplicate_ids = connection.execute(
            f"""
            SELECT COALESCE(SUM(n - 1), 0)
            FROM (
                SELECT COUNT(*) AS n
                FROM {parquet}
                WHERE empreendimento_codigo IS NOT NULL
                GROUP BY empreendimento_codigo
                HAVING COUNT(*) > 1
            )
            """,
            parameters,
        ).fetchone()[0]

        _add_check(
            checks, "ANEEL002", "error",
            "Repeated enterprise identifiers (excess records)",
            duplicate_ids, total,
        )

        quoted_columns = ", ".join(
            '"' + column.replace('"', '""') + '"'
            for column in columns
        )

        duplicate_rows = connection.execute(
            f"""
            SELECT COALESCE(SUM(n - 1), 0)
            FROM (
                SELECT COUNT(*) AS n
                FROM {parquet}
                GROUP BY {quoted_columns}
                HAVING COUNT(*) > 1
            )
            """,
            parameters,
        ).fetchone()[0]

        _add_check(
            checks, "ANEEL003", "error",
            "Fully duplicated records (excess records)",
            duplicate_rows, total,
        )

        valid_ufs = ", ".join(f"'{uf}'" for uf in UF_CODES)

        _add_check(
            checks, "ANEEL004", "error",
            "Missing or invalid state abbreviation",
            count_where(f"uf IS NULL OR uf NOT IN ({valid_ufs})"),
            total,
        )

        _add_check(
            checks, "ANEEL005", "error",
            "State code inconsistent with state abbreviation",
            count_where(
                f"uf IN ({valid_ufs}) AND "
                f"uf_codigo IS DISTINCT FROM "
                f"({case_expression('uf', UF_CODES)})"
            ), total,
        )

        _add_check(
            checks, "ANEEL006", "error",
            "Region code inconsistent with state",
            count_where(
                f"uf IN ({valid_ufs}) AND "
                f"regiao_codigo IS DISTINCT FROM "
                f"({case_expression('uf', UF_REGION_CODES)})"
            ), total,
        )

        _add_check(
            checks, "ANEEL007", "error",
            "Region name inconsistent with region code",
            count_where(
                "regiao_codigo IN (1, 2, 3, 4, 5) AND "
                "regiao IS DISTINCT FROM "
                f"({case_expression('regiao_codigo', REGION_NAMES)})"
            ), total,
        )

        _add_check(
            checks, "ANEEL008", "error",
            "Missing municipality code",
            count_where("municipio_codigo IS NULL"), total,
        )

        _add_check(
            checks, "ANEEL009", "error",
            "Missing or non-positive installed capacity",
            count_where(
                "potencia_instalada_kw IS NULL "
                "OR potencia_instalada_kw <= 0"
            ), total,
        )

        _add_check(
            checks, "ANEEL010", "error",
            "Missing or non-positive consumer units with credit",
            count_where(
                "unidades_consumeras_com_credito IS NULL "
                "OR unidades_consumeras_com_credito <= 0"
            ), total,
        )

        _add_check(
            checks, "ANEEL011", "error",
            "Only one coordinate is present",
            count_where(
                "(coordenada_leste IS NULL AND coordenada_norte IS NOT NULL) "
                "OR (coordenada_leste IS NOT NULL AND coordenada_norte IS NULL)"
            ), total,
        )

        _add_check(
            checks, "ANEEL012", "error",
            "Coordinates outside broad geographic bounds of Brazil",
            count_where(
                "coordenada_leste IS NOT NULL "
                "AND coordenada_norte IS NOT NULL "
                "AND (coordenada_leste NOT BETWEEN -75 AND -30 "
                "OR coordenada_norte NOT BETWEEN -35 AND 7)"
            ), total,
        )

        _add_check(
            checks, "ANEEL101", "warning",
            "Missing distributor code",
            count_where("distribuidora_codigo IS NULL"), total,
        )

        _add_check(
            checks, "ANEEL102", "warning",
            "Missing consumer type",
            count_where("tipo_consumidor IS NULL"), total,
        )

        _add_check(
            checks, "ANEEL103", "warning",
            "Suspicious cadastral update date (1900-01-01)",
            count_where(
                "data_atualizacao_cadastral = DATE '1900-01-01'"
            ), total,
        )

        for column in ("modalidade", "tipo_geracao", "fonte_geracao"):
            _add_check(
                checks, f"ANEEL104_{column.upper()}", "warning",
                f"Unreported category in {column}",
                count_where(
                    f"UPPER(TRIM({column})) = 'NAO_INFORMADO'"
                ), total,
            )

        text_columns = (
            "distribuidora_codigo", "distribuidora_nome",
            "classe_consumo_codigo", "classe_consumo",
            "uf", "regiao", "municipio", "modalidade",
            "tipo_geracao", "fonte_geracao", "porte",
        )

        whitespace_condition = " OR ".join(
            f"({column} IS NOT NULL AND {column} != TRIM({column}))"
            for column in text_columns
        )

        _add_check(
            checks, "ANEEL105", "warning",
            "Text fields with leading or trailing whitespace",
            count_where(whitespace_condition), total,
        )

        coverage = {}

        for column in ("subestacao", "coordenada_leste", "coordenada_norte"):
            missing = count_where(f"{column} IS NULL")
            present = total - missing
            coverage[column] = {
                "present": present,
                "missing": missing,
                "coverage_pct": round(present / total * 100, 4),
            }

        metadata = connection.execute(
            f"""
            SELECT
                MIN(data_atualizacao),
                MAX(data_atualizacao),
                COUNT(DISTINCT periodo_referencia),
                MIN(periodo_referencia),
                MAX(periodo_referencia)
            FROM {parquet}
            """,
            parameters,
        ).fetchone()

        error_count = sum(
            item["observed"] for item in checks
            if item["severity"] == "error"
        )
        warning_count = sum(
            item["observed"] for item in checks
            if item["severity"] == "warning"
        )

        return {
            "dataset": "ANEEL MMGD",
            "source": str(source),
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "provenance": {
                "provider": "Ag\u00eancia Nacional de Energia El\u00e9trica (ANEEL)",
                "dataset_id": ANEEL_DATASET_ID,
                "metadata_api": ANEEL_METADATA_API,
                "resource_name": ANEEL_RESOURCE_NAME,
                "resource_url": None,
                "downloaded_at": None,
                "download_tracking": "not_available",
            },
            "metadata": {
                "total_records": total,
                "snapshot_date_min": str(metadata[0]),
                "snapshot_date_max": str(metadata[1]),
                "reference_period_count": metadata[2],
                "reference_period_min": metadata[3],
                "reference_period_max": metadata[4],
            },
            "summary": {
                "total_checks": len(checks),
                "error_rules": sum(
                    1 for item in checks
                    if item["severity"] == "error" and item["observed"] > 0
                ),
                "warning_rules": sum(
                    1 for item in checks
                    if item["severity"] == "warning" and item["observed"] > 0
                ),
                "error_observations": error_count,
                "warning_observations": warning_count,
                "status": (
                    "failed" if error_count else
                    "warning" if warning_count else
                    "passed"
                ),
            },
            "coverage": coverage,
            "checks": checks,
        }

    finally:
        connection.close()





def export_aneel_quality_report(
    report: dict,
    destination: Path = Path("reports/aneel_quality_report.json"),
) -> Path:
    """Export an ANEEL quality report as UTF-8 JSON."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    destination.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    return destination
