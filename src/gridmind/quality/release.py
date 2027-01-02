"""Reconcile published series at their native grain before replacement."""

from math import fsum, isclose, isfinite
from pathlib import Path

import duckdb

from gridmind.analytics import aneel
from gridmind.analytics.free_market import market_quality
from gridmind.quality.aneel import UF_CODES, assess_aneel_quality


def check_mmgd(path: Path):
    report = assess_aneel_quality(path)
    national = aneel.get_national_summary(path)
    failures = [check["rule_id"] for check in report["checks"]
                if check["severity"] == "error" and check["observed"]]
    dimensions = {}
    for name, aggregate in {
        "uf": aneel.get_summary_by_state,
        "modalidade": aneel.get_summary_by_modality,
        "classe": aneel.get_summary_by_consumption_class,
        "fonte": aneel.get_summary_by_energy_source,
        "distribuidora": aneel.get_summary_by_distributor,
        "uf_modalidade": aneel.get_summary_by_state_and_modality,
        "uf_classe": aneel.get_summary_by_state_and_consumption_class,
        "classe_modalidade": aneel.get_summary_by_consumption_class_and_modality,
        "distribuidora_modalidade": aneel.get_summary_by_distributor_and_modality,
    }.items():
        rows = aggregate(path)
        count = sum(row["total_empreendimentos"] for row in rows)
        power = fsum(row["potencia_total_mw"] for row in rows)
        dimensions[name] = {"groups": len(rows), "records": count, "mw": power}
        if count != national["total_empreendimentos"] or not isclose(
            power, national["potencia_total_mw"], rel_tol=0, abs_tol=0.00001
        ):
            failures.append(name)
    if report["metadata"]["reference_period_count"] != 1 or dimensions["uf"]["groups"] != 27:
        failures.append("cobertura")
    return {
        "records": report["metadata"]["total_records"],
        "reference": report["metadata"]["snapshot_date_max"],
        "national": national, "dimensions": dimensions, "checks": report["checks"],
        "errors": failures,
    }


def check_series(source: str, path: Path):
    with duckdb.connect() as db:
        rows = db.execute("""
            SELECT period, category, value FROM read_parquet(?) ORDER BY period, category
        """, [str(path)]).fetchall()
    expected = {
        "aneel_siga": set(UF_CODES),
        "ons": {"N", "NE", "S", "SE"},
        "ccee": {"N", "NE", "S", "SE"},
        "epe": {"TOTAL", "COMERCIAL", "INDUSTRIAL", "RESIDENCIAL", "OUTROS"},
    }[source]
    observations = {}
    for period, label, value in rows:
        if period is None or value is None or not isfinite(value):
            raise ValueError(f"Valor ou período inválido em {source}")
        categories = observations.setdefault(period, {})
        if label in categories:
            raise ValueError(f"Chave duplicada em {source}: {period} {label}")
        categories[label] = value
    if not observations:
        raise ValueError(f"Série vazia em {source}")
    errors = []
    previous = None
    for period, values in observations.items():
        if values.keys() != expected:
            errors.append(f"Cobertura inválida em {period}: {sorted(expected ^ values.keys())}")
        elif source == "epe":
            classes = fsum(value for key, value in values.items() if key != "TOTAL")
            if abs(classes - values["TOTAL"]) > 0.01:
                errors.append(f"Classes divergem do total em {period}")
        if previous:
            interval = (period.year - previous.year) * 12 + period.month - previous.month
            if source == "aneel_siga" or interval != 1:
                errors.append(f"Intervalo inválido entre {previous} e {period}")
        previous = period
    result = {
        "records": len(rows), "periods": len(observations),
        "reference": str(rows[-1][0]), "latest": observations[rows[-1][0]], "errors": errors,
    }
    if source in ("ons", "aneel_siga"):
        result["latest_total"] = fsum(result["latest"].values())
    return result


def check_market(directory: Path):
    path = directory / "epe_market.parquet"
    report = market_quality(path)
    errors = [check["rule"] for check in report["checks"]
              if check["rule"] in {"balance", "state_sum", "gaps"} and check["observed"]]
    with duckdb.connect() as db:
        db.read_parquet(str(path)).create_view("market")
        reference, incomplete = db.execute("""
            SELECT max(period), count(*) FILTER (WHERE n <> 28 OR regions <> 28 OR national <> 1)
            FROM (SELECT period, count(*) n, count(DISTINCT uf) regions,
                         count(*) FILTER (WHERE uf = 'BR') national FROM market GROUP BY period)
        """).fetchone()
        unmatched, matched = db.execute("""
            SELECT count(*) FILTER (WHERE value IS NULL OR consumo_total_mwh IS NULL
                                      OR abs(value - consumo_total_mwh) > 0.01), count(*)
            FROM market LEFT JOIN read_parquet(?) AS classes ON market.period = classes.period AND category = 'TOTAL'
            WHERE uf = 'BR'
        """, [str(directory / "epe.parquet")]).fetchone()
        invalid_totals = db.execute("""
            SELECT count(*) FROM market
            WHERE uf = 'BR' AND (consumo_total_mwh IS NULL OR consumo_livre_mwh IS NULL
                  OR consumo_cativo_mwh IS NULL OR consumidores_livres IS NULL OR consumidores_cativos IS NULL)
        """).fetchone()[0]
    if invalid_totals:
        errors.append(f"Totais nacionais incompletos em {invalid_totals} meses")
    if incomplete or unmatched or matched != report["periods"]:
        errors.append("cobertura ou total nacional divergente entre abas")
    return {**report, "reference": str(reference), "errors": errors}
