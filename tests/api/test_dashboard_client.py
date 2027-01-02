import pytest
import requests

from gridmind.dashboard.client import GridMindAPIClient, GridMindAPIError


class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_get_uses_base_url_endpoint_params_and_timeout(monkeypatch):
    captured = {}

    def fake_get(url, params=None, timeout=None):
        captured["url"] = url
        captured["params"] = params
        captured["timeout"] = timeout
        return FakeResponse({"status": "ok"})

    monkeypatch.setattr(requests, "get", fake_get)

    client = GridMindAPIClient("http://localhost:8000/", timeout=12)
    result = client.get("/health", params={"check": "full"})

    assert result == {"status": "ok"}
    assert captured == {
        "url": "http://localhost:8000/health",
        "params": {"check": "full"},
        "timeout": 12,
    }


def test_national_summary_uses_expected_endpoint(monkeypatch):
    requested = []

    def fake_get(url, params=None, timeout=None):
        requested.append(url)
        return FakeResponse({"total_empreendimentos": 10})

    monkeypatch.setattr(requests, "get", fake_get)

    client = GridMindAPIClient()
    result = client.national_summary()

    assert result == {"total_empreendimentos": 10}
    assert requested == [
        "http://127.0.0.1:8000/api/v1/analytics/national"
    ]


def test_request_error_is_wrapped(monkeypatch):
    def fake_get(url, params=None, timeout=None):
        raise requests.ConnectionError("connection refused")

    monkeypatch.setattr(requests, "get", fake_get)

    client = GridMindAPIClient()

    with pytest.raises(GridMindAPIError, match="API request failed"):
        client.health()


def test_invalid_json_is_wrapped(monkeypatch):
    def fake_get(url, params=None, timeout=None):
        return FakeResponseWithInvalidJSON()

    class FakeResponseWithInvalidJSON(FakeResponse):
        def __init__(self):
            super().__init__({})

        def json(self):
            raise ValueError("invalid JSON")

    monkeypatch.setattr(requests, "get", fake_get)

    client = GridMindAPIClient()

    with pytest.raises(GridMindAPIError, match="invalid JSON"):
        client.health()
