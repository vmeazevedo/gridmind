import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from gridmind.analytics.free_market import growth, ratio

from gridmind.api.app import app
from gridmind.ingestion import sector
from gridmind.ingestion.free_market import STATES, ingest_market


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(sector, "PROCESSED", tmp_path)
    with TestClient(app) as http:
        yield http


def workbook_file(tmp_path, *, invalid=False, alerts=False):
    book = Workbook()
    book.remove(book.active)
    data = {
        "CONSUMO LIVRE POR UF": [20, 25, 30],
        "CONSUMO CATIVO POR UF": [80, 75, 70],
        "CONSUMO POR UF": [100, 100, 100],
        "CONSUMIDORES LIVRES POR UF": [2, 3, 5],
        "CONSUMIDORES CATIVOS POR UF": [18, 17, 15],
    }
    for title, values in data.items():
        sheet = book.create_sheet(title)
        sheet.append(["EPE"])
        sheet.append(["Número de consumidores" if title.startswith("CONSUMIDORES") else "(MWh)"])
        sheet.append([])
        sheet.append([])
        sheet.append([None, "2024", "2024", "2025*", "2025*"])
        sheet.append([None, "JAN", "DEZ", "JAN", "FEV"])
        sheet.append(["TOTAL POR UF", *[v * 27 for v in values], None])
        for state, uf in STATES.items():
            row = values.copy()
            if invalid and uf == "RJ":
                row[0] = -1
            if alerts and uf == "SP":
                if title == "CONSUMIDORES LIVRES POR UF":
                    row = [None, 0, 5.5]
                elif title == "CONSUMO LIVRE POR UF":
                    row = [None, 25, 40]
            sheet.append([state, *row, None])
    path = tmp_path / "market.xlsx"
    book.save(path)
    return path


def test_market_coverage_comparisons_and_filters(client, tmp_path):
    assert ingest_market([workbook_file(tmp_path)]) == 84
    endpoint = "/api/v1/analytics/free-market"
    report = client.get(endpoint, params={"months": 1}).json()
    assert report["periods"] == ["2025-01", "2024-12", "2024-01"]
    assert len(report["series"]) == 1
    assert len(report["states"]) == 27
    item = report["series"][0]
    assert item["uf"] == "BR"
    assert item["provisional"]
    assert item["participacao_livre_pct"] == 30
    assert item["participacao_consumidores_livres_pct"] == 25
    assert item["variacao_participacao_ano_pp"] == 10
    assert item["variacao_consumo_livre_ano_pct"] == 50
    assert item["saldo_livres_mes"] == 54
    assert item["saldo_livres_ano"] == 81
    assert item["mwh_por_consumidor_livre"] == 6
    assert item["mwh_por_consumidor_cativo"] == pytest.approx(70 / 15)
    sp = client.get(endpoint, params={"uf": "SP", "period": "2024-12"}).json()
    assert sp["series"][0]["consumidores_livres"] == 3
    assert sp["series"][0]["saldo_livres_mes"] is None
    assert sp["series"][0]["variacao_consumo_livre_ano_pct"] is None
    assert not sp["series"][0]["provisional"]
    for params in ({"uf": "XX"}, {"period": "2024-02"}, {"period": "2024-13"}, {"months": 0}):
        assert client.get(endpoint, params=params).status_code == 422


def test_missing_values_quality_and_failed_replacement(client, tmp_path):
    assert client.get("/api/v1/analytics/free-market").status_code == 503
    assert client.get("/api/v1/quality/free-market").status_code == 503
    ingest_market([workbook_file(tmp_path, alerts=True)])
    with pytest.raises(ValueError, match="Valor inválido"):
        ingest_market([workbook_file(tmp_path, invalid=True)])
    rows = client.get("/api/v1/analytics/free-market?uf=SP").json()["series"]
    assert rows[0]["consumidores_livres"] == 5.5
    assert rows[1]["mwh_por_consumidor_livre"] is None
    assert rows[2]["participacao_livre_pct"] is None
    checks = client.get("/api/v1/quality/free-market").json()["checks"]
    assert {item["rule"]: item["observed"] for item in checks} == {
        "missing": 1, "balance": 1, "fractional": 1,
        "without_consumers": 1, "incomplete": 2, "state_sum": 3, "gaps": 1,
    }


def test_missing_national_cell_and_invalid_denominators(client, tmp_path):
    path = workbook_file(tmp_path)
    book = load_workbook(path)
    book["CONSUMO POR UF"]["D7"] = None
    book.save(path)
    ingest_market([path])
    row = client.get("/api/v1/analytics/free-market").json()["series"][0]
    assert row["consumo_total_mwh"] is None
    assert row["participacao_livre_pct"] is None
    checks = client.get("/api/v1/quality/free-market").json()["checks"]
    by_rule = {check["rule"]: check["observed"] for check in checks}
    assert by_rule["incomplete"] == 1
    assert by_rule["state_sum"] == 0
    for base in [0, None, -1, float("inf"), float("nan")]:
        assert ratio(1, base) is None
        assert growth(1, base) is None
    assert growth(0, 12) == -100
    assert ratio(0, 12) == 0
