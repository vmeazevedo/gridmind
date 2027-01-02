import duckdb
import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from gridmind.api.app import app
from gridmind.ingestion import sector


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(sector, "PROCESSED", tmp_path)
    with TestClient(app) as client:
        yield client


def test_ccee_multiple_files_and_failed_refresh(client, tmp_path):
    first = tmp_path / "2024.csv"
    second = tmp_path / "2025.csv"
    header = "MES_REFERENCIA;SUBMERCADO;PLD_MEDIA_MES\n"
    first.write_text(header + "202412;SE;40,15\n", encoding="utf-8-sig")
    second.write_text(header + "202501;S;51.23\n202501;NE;50,10\n", encoding="utf-8")
    assert sector.ingest("ccee", [first, second]) == 3
    with pytest.raises(duckdb.ConstraintException):
        sector.ingest("ccee", [first, first])
    data = client.get("/api/v1/sources/ccee?periods=1").json()
    assert data["unit"] == "R$/MWh"
    assert [(r["period"], r["category"], r["value"]) for r in data["items"]] == [
        ("2025-01-01", "NE", 50.1), ("2025-01-01", "S", 51.23)
    ]
    assert len(client.get("/api/v1/sources/ccee").json()["items"]) == 3


def test_ons_zero_months_and_catalog(client, tmp_path):
    assert client.get("/api/v1/sources/ons").status_code == 404
    assert client.get("/api/v1/sources/unknown").status_code == 404
    assert client.get("/api/v1/sources/ons?periods=0").status_code == 422
    path = tmp_path / "ons.csv"
    path.write_text(
        "id_subsistema;din_instante;val_cargaenergiamwmed\n"
        "N ;2024-02-29;2150.14\nN ;2024-03-31;0E-8\n", encoding="utf-8"
    )
    assert sector.ingest("ons", [path]) == 1
    catalog = client.get("/api/v1/sources").json()
    assert [s["id"] for s in catalog if s["available"]] == ["ons"]
    item = client.get("/api/v1/sources/ons").json()["items"][0]
    assert item["period"] == "2024-02-01"
    assert item["category"] == "N"


def test_siga_only_operating_plants(client, tmp_path):
    path = tmp_path / "siga.csv"
    path.write_text(
        "DatGeracaoConjuntoDados;SigUFPrincipal;DscFaseUsina;MdaPotenciaFiscalizadaKw;CodCEG\n"
        "2025-05-10;SP;Operação;120,5;A\n2025-05-10;SP;Operação;120,5;A\n2025-05-10;SP;Operação;80;B\n"
        "2025-05-10;SP;Construção;180;C\n", encoding="utf-8"
    )
    assert sector.ingest("aneel_siga", [path]) == 1
    with path.open("a", encoding="utf-8") as output:
        output.write("2025-05-10;SP;Operação;999;A\n")
    with pytest.raises(ValueError, match="divergente"):
        sector.ingest("aneel_siga", [path])
    item = client.get("/api/v1/sources/aneel_siga").json()["items"][0]
    assert item["period"] == "2025-05-10"
    assert item["value"] == 200.5


def test_epe_ignores_annual_totals_and_blank_months(client, tmp_path):
    workbook = Workbook()
    workbook.remove(workbook.active)
    for name in ("BRASIL", "RESIDENCIAL", "INDUSTRIAL", "COMERCIAL", "OUTROS"):
        sheet = workbook.create_sheet("TOTAL" if name == "BRASIL" else name)
        sheet.append(["EPE"])
        sheet.append(["Consumo de energia elétrica na rede (MWh)"])
        sheet.append([None, "2025*"])
        sheet.append([None, *"JAN FEV MAR ABR MAI JUN JUL AGO SET OUT NOV DEZ ANO".split()])
        sheet.append([f"TOTAL {name}", 101, *([None] * 11), 101])
    path = tmp_path / "epe.xlsx"
    workbook.save(path)
    assert sector.ingest("epe", [path]) == 5
    items = client.get("/api/v1/sources/epe").json()["items"]
    assert all(item["provisional"] and item["period"] == "2025-01-01" for item in items)
