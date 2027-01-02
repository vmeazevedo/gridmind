import json
from datetime import date
from unittest.mock import MagicMock, Mock

import duckdb
import pytest
import requests

from gridmind.ingestion import http, sector
from gridmind.quality.release import check_series
from scripts import refresh_data


def test_retries_restart_download_and_skip_forbidden(monkeypatch, tmp_path):
    first = MagicMock()
    second = MagicMock()

    def interrupted(size):
        yield b"partial"
        raise requests.Timeout()

    first.__enter__.return_value.iter_content.side_effect = interrupted
    second.__enter__.return_value.iter_content.return_value = [b"complete"]
    get = Mock(side_effect=[first, second])
    pause = Mock()
    monkeypatch.setattr(http.requests, "get", get)
    monkeypatch.setattr(http, "sleep", pause)
    file = tmp_path / "file"
    http.fetch("https://example.org", timeout=2, destination=file)
    assert file.read_bytes() == b"complete"
    pause.assert_called_once_with(1)
    response = requests.Response()
    response.status_code = 403
    get.side_effect = None
    get.return_value = first
    first.__enter__.return_value.raise_for_status.side_effect = requests.HTTPError(response=response)
    with pytest.raises(requests.HTTPError):
        http.fetch("https://example.org", timeout=2)
    assert get.call_count == 3


def test_failed_batch_restores_previous_files(tmp_path):
    current = tmp_path / "published"
    current.write_bytes(b"good")
    candidate = tmp_path / "staged"
    candidate.write_bytes(b"new")
    with pytest.raises(FileNotFoundError):
        refresh_data.publish([(candidate, current), (tmp_path / "missing", tmp_path / "other")])
    assert current.read_bytes() == b"good"


def test_consolidated_refresh_preserves_last_good_release(tmp_path, monkeypatch):
    monkeypatch.setattr(refresh_data, "SOURCES", ["ccee"])
    file = tmp_path / "prices.csv"
    header = "MES_REFERENCIA;SUBMERCADO;PLD_MEDIA_MES\n"
    january = "".join(f"202501;{code};100,51\n" for code in ("SE", "S", "NE", "N"))
    file.write_text(header + january + january.replace("202501", "202502"))
    assert refresh_data.run(ccee_files=[file], root=tmp_path)
    target = tmp_path / "processed/ccee.parquet"
    manifest = tmp_path / "quality/ccee.json"
    valid = target.read_bytes(), manifest.read_bytes()
    info = json.loads(manifest.read_text(encoding="utf-8"))
    assert info["method"] == "local" and info["reference"] == "2025-02-01"
    assert info["outputs"][0]["sha256"] == refresh_data.sha256(target)
    for partial in (january, january.splitlines()[0], january.replace("202501", "202503") + january):
        file.write_text(header + partial)
        assert not refresh_data.run(ccee_files=[file], root=tmp_path)
        assert (target.read_bytes(), manifest.read_bytes()) == valid
    assert refresh_data.run(audit_only=True, root=tmp_path)
    target.write_bytes(b"unexpected data")
    assert not refresh_data.run(audit_only=True, root=tmp_path)
    audit = json.loads((tmp_path / "quality/audit.json").read_text())
    assert "SHA-256" in audit["sources"]["ccee"]["error"]
    assert json.loads((tmp_path / "quality/refresh.json").read_text())["sources"]["ccee"]["status"] == "failed"


def test_csv_schema_drift_and_duplicate_headers(tmp_path):
    path = tmp_path / "ons.csv"
    for header in ("id_subsistema;din_instante;new_name", "id_subsistema;id_subsistema;val_cargaenergiamwmed"):
        path.write_text(header + "\nN;2025-01-31;10\n")
        with pytest.raises(ValueError, match="Schema"):
            list(sector.ons_rows(path))


def test_epe_total_is_compared_to_classes_only(tmp_path):
    path = tmp_path / "epe.parquet"
    values = [("TOTAL", 100), ("RESIDENCIAL", 10), ("INDUSTRIAL", 40), ("COMERCIAL", 30), ("OUTROS", 20)]
    with duckdb.connect() as db:
        db.execute("CREATE TABLE data(period DATE, category VARCHAR, value DOUBLE)")
        db.executemany("INSERT INTO data VALUES (?, ?, ?)", [(date(2025, 1, 1), k, v) for k, v in values])
        db.execute("COPY data TO ? (FORMAT PARQUET)", [str(path)])
        assert not check_series("epe", path)["errors"]
        db.execute("UPDATE data SET value = 200 WHERE category = 'TOTAL'")
        db.execute("COPY data TO ? (FORMAT PARQUET)", [str(path)])
        assert check_series("epe", path)["errors"]
