import json
from unittest.mock import MagicMock, Mock

import duckdb
import pytest
import requests

from gridmind.ingestion import aneel
from scripts import prepare_data


def test_snapshot_bootstrap_verifies_integrity_before_publishing(tmp_path, monkeypatch):
    destination = tmp_path / "processed" / "aneel_mmgd.parquet"
    monkeypatch.setattr(prepare_data, "PROCESSED_FILE", destination)
    monkeypatch.setattr(prepare_data, "SNAPSHOT_DIR", tmp_path)
    parquet = tmp_path / "2026-03.parquet"
    with duckdb.connect() as db:
        db.execute("COPY (SELECT 1 AS empreendimento_codigo) TO ? (FORMAT PARQUET)", [str(parquet)])
    manifest = parquet.with_suffix(".json")
    manifest.write_text(json.dumps({"sha256": prepare_data.sha256(parquet)}), encoding="utf-8")
    assert prepare_data.prepare(snapshot="2026-03")["row_count"] == 1
    parquet.write_bytes(b"incomplete")
    with pytest.raises(ValueError, match="SHA-256"):
        prepare_data.prepare(snapshot="2026-03")
    with pytest.raises(ValueError, match="AAAA-MM"):
        prepare_data.prepare(snapshot="../2026-03")
    assert prepare_data.prepare()["row_count"] == 1


def test_prepare_uses_cached_raw_and_preserves_last_good_file(tmp_path, monkeypatch):
    raw = tmp_path / "raw.parquet"
    raw.touch()
    destination = tmp_path / "processed" / "aneel_mmgd.parquet"
    monkeypatch.setattr(aneel, "RAW_FILE", raw)
    monkeypatch.setattr(prepare_data, "PROCESSED_FILE", destination)
    metadata = Mock(side_effect=AssertionError("unexpected network request"))
    monkeypatch.setattr(aneel, "get_dataset_metadata", metadata)

    def transform(source, target):
        assert source == raw
        with duckdb.connect() as db:
            db.execute("COPY (SELECT 1 AS empreendimento_codigo) TO ? (FORMAT PARQUET)", [str(target)])
        return target

    monkeypatch.setattr(prepare_data, "transform_dataset", transform)
    assert prepare_data.prepare()["row_count"] == 1
    original = destination.read_bytes()
    monkeypatch.setattr(prepare_data, "transform_dataset", Mock(side_effect=ValueError("invalid data")))
    assert prepare_data.prepare()["status"] == "OK"
    monkeypatch.setattr(prepare_data, "download_dataset", lambda force: raw)
    with pytest.raises(ValueError, match="invalid data"):
        prepare_data.prepare(refresh=True)
    assert destination.read_bytes() == original


def test_interrupted_refresh_keeps_cached_raw(tmp_path, monkeypatch):
    path = tmp_path / "aneel_mmgd.parquet"
    path.write_bytes(b"previous release")
    monkeypatch.setattr(aneel, "RAW_DIR", tmp_path)
    monkeypatch.setattr(aneel, "RAW_FILE", path)
    metadata = {"resources": [{"name": aneel.RESOURCE_NAME, "url": "https://example.org/test"}]}
    monkeypatch.setattr(aneel, "get_dataset_metadata", lambda: metadata)

    def incomplete(_size):
        yield b"partial transfer"
        raise TimeoutError

    response = MagicMock()
    response.__enter__.return_value.iter_content.side_effect = incomplete
    monkeypatch.setattr(requests, "get", Mock(return_value=response))
    with pytest.raises(TimeoutError):
        aneel.download_dataset(force=True)
    assert path.read_bytes() == b"previous release"
    assert list(tmp_path.iterdir()) == [path]
