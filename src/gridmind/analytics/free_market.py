"""Monthly EPE indicators for the free and regulated electricity markets."""

from datetime import date
from math import isfinite

import duckdb

from gridmind.ingestion import sector
from gridmind.ingestion.free_market import SHEETS
from gridmind.quality.aneel import UF_REGION_CODES


REGIONS = {1: "Centro-Oeste", 2: "Norte", 3: "Nordeste", 4: "Sul", 5: "Sudeste"}


def read_market(path=None):
    path = path or sector.PROCESSED / "epe_market.parquet"
    if not path.is_file():
        raise FileNotFoundError(path)
    with duckdb.connect() as db:
        db.execute("SET TimeZone='UTC'")
        result = db.execute("SELECT * FROM read_parquet(?) ORDER BY period DESC, uf", [str(path)])
        columns = [column[0] for column in result.description]
        return [dict(zip(columns, row)) for row in result.fetchall()]


def ratio(value, total):
    if value is None or total is None or total <= 0 or not isfinite(total):
        return None
    result = value / total
    return result if isfinite(result) else None


def difference(current, previous):
    if current is None or previous is None:
        return None
    return current - previous


def indicators(row):
    free = row["consumidores_livres"]
    captive = row["consumidores_cativos"]
    volume = row["consumo_livre_mwh"]
    total = row["consumo_total_mwh"]
    return {
        **row,
        "participacao_livre_pct": ratio(100 * volume, total) if volume is not None else None,
        "participacao_consumidores_livres_pct": (
            ratio(100 * free, free + captive) if free is not None and captive is not None else None
        ),
        "mwh_por_consumidor_livre": ratio(volume, free),
        "mwh_por_consumidor_cativo": ratio(row["consumo_cativo_mwh"], captive),
    }


def compare(current, history):
    period = current["period"]
    month = period.replace(month=period.month - 1) if period.month > 1 else date(period.year - 1, 12, 1)
    previous = history.get((month, current["uf"]), {})
    annual = history.get((period.replace(year=period.year - 1), current["uf"]), {})
    previous_share = annual.get("participacao_livre_pct")
    consumers = current["consumidores_livres"]
    return {
        **current,
        "saldo_livres_mes": difference(consumers, previous.get("consumidores_livres")),
        "saldo_livres_ano": difference(consumers, annual.get("consumidores_livres")),
        "variacao_participacao_ano_pp": difference(current["participacao_livre_pct"], previous_share),
        "variacao_consumo_livre_ano_pct": growth(current["consumo_livre_mwh"], annual.get("consumo_livre_mwh")),
    }


def growth(value, base):
    factor = ratio(value, base)
    if factor is None:
        return None
    change = 100 * (factor - 1)
    return change if isfinite(change) else None


def market_report(uf: str = "BR", period: str | None = None, months: int = 24):
    records = read_market()
    history = {(row["period"], row["uf"]): indicators(row) for row in records}
    if len(history) != len(records):
        raise ValueError("Chave de mês e UF duplicada na EPE")
    periods = [row["period"] for row in records if row["uf"] == "BR"]
    if not periods:
        raise ValueError("Série nacional da EPE ausente")
    reference = date.fromisoformat(period + "-01") if period else periods[0]
    if reference not in periods or (reference, uf) not in history:
        raise ValueError("UF ou mês fora da cobertura da EPE")
    if any((day, uf) not in history for day in periods) or any(
        (reference, state) not in history for state in UF_REGION_CODES
    ):
        raise ValueError("Cobertura estadual incompleta na EPE")
    start = periods.index(reference)
    series = [compare(history[day, uf], history) for day in periods[start:start + months]]
    ranking = []
    for state, region in UF_REGION_CODES.items():
        item = compare(history[reference, state], history)
        ranking.append({"regiao": REGIONS[region], **item})
    ranking.sort(key=lambda row: (
        row["participacao_livre_pct"] is not None, row["participacao_livre_pct"] or 0
    ), reverse=True)
    return {
        "periods": [day.strftime("%Y-%m") for day in periods],
        "series": series,
        "states": ranking,
        "source": sector.SOURCES["epe"].page,
    }


def market_quality(path=None):
    records = read_market(path)
    checks = {
        "missing": "Observações com campos ausentes",
        "balance": "Consumo livre + cativo difere do total em mais de 0,01 MWh",
        "fractional": "Contagens fracionárias de consumidores",
        "without_consumers": "Consumo positivo com zero consumidores no segmento",
        "incomplete": "Somas estaduais sem cobertura completa para conferência",
        "state_sum": "Soma das UFs diverge do Brasil em mais de 0,01 na unidade de origem",
        "gaps": "Intervalos com meses ausentes",
    }
    issues = {key: [] for key in checks}
    totals = {}
    by_month = {}
    for row in records:
        period = row["period"]
        ref = f"{row['uf']} · {period:%m/%Y}"
        if row["uf"] == "BR":
            totals[period] = row
        else:
            by_month.setdefault(period, []).append(row)
        if any(row[field] is None for field in SHEETS.values()):
            issues["missing"].append(ref)
        free, captive, total = (row[key] for key in ("consumo_livre_mwh", "consumo_cativo_mwh", "consumo_total_mwh"))
        if None not in (free, captive, total) and abs(free + captive - total) > 0.01:
            issues["balance"].append(ref)
        counts = (row["consumidores_livres"], row["consumidores_cativos"])
        if any(value is not None and value % 1 for value in counts):
            issues["fractional"].append(ref)
        if any(value and count == 0 for value, count in zip((free, captive), counts)):
            issues["without_consumers"].append(ref)
    for period, national in totals.items():
        for field in SHEETS.values():
            states = by_month.get(period, [])
            if national[field] is None or len(states) != len(UF_REGION_CODES):
                issues["incomplete"].append(f"{period:%m/%Y} · {field} (incompleto)")
                continue
            values = [state[field] for state in states]
            if None in values:
                issues["incomplete"].append(f"{period:%m/%Y} · {field}")
            elif abs(sum(values) - national[field]) > 0.01:
                issues["state_sum"].append(f"{period:%m/%Y} · {field}")
    dates = sorted(totals)
    for previous, current in zip(dates, dates[1:]):
        if (current.year - previous.year) * 12 + current.month - previous.month > 1:
            issues["gaps"].append(f"{previous:%m/%Y} – {current:%m/%Y}")
    return {
        "records": len(records),
        "periods": len(dates),
        "checks": [
            {"rule": key, "description": label, "observed": len(issues[key]), "examples": issues[key][:3]}
            for key, label in checks.items()
        ],
    }
