import pytest
from fastapi.testclient import TestClient

from gridmind.api.app import app
from gridmind.api.routes.analytics import get_analytics_service
from gridmind.api.routes.quality import get_quality_service


class FakeAnalyticsService:
    def __getattr__(self, name):
        def operation(*args, **kwargs):
            return {"method": name, "kwargs": kwargs}
        return operation


class FakeQualityService:
    def assess(self):
        return {"summary": {"status": "passed"}}


@pytest.fixture
def client():
    app.dependency_overrides[get_analytics_service] = (
        lambda: FakeAnalyticsService()
    )
    app.dependency_overrides[get_quality_service] = (
        lambda: FakeQualityService()
    )
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("endpoint", [
    "/health",
    "/api/v1/analytics/filters",
    "/api/v1/analytics/national",
    "/api/v1/analytics/states",
    "/api/v1/analytics/modalities",
    "/api/v1/analytics/states/modalities",
    "/api/v1/analytics/distributors",
    "/api/v1/analytics/energy-sources",
    "/api/v1/analytics/consumption-classes",
    "/api/v1/analytics/consumption-classes/modalities",
    "/api/v1/analytics/states/consumption-classes",
    "/api/v1/analytics/distributors/modalities",
    "/api/v1/analytics/market-intelligence",
    "/api/v1/analytics/market-concentration",
    "/api/v1/analytics/temporal",
    "/api/v1/analytics/power-outliers",
    "/api/v1/analytics/geography",
    "/api/v1/quality",
])
def test_api_routes_return_success(client, endpoint):
    assert client.get(endpoint).status_code == 200


def test_api_forwards_repeated_global_filters(client):
    response = client.get(
        "/api/v1/analytics/states",
        params=[
            ("ufs", "SP"),
            ("ufs", "RJ"),
            ("modalidades", "AUTOCONSUMO_LOCAL"),
        ],
    )

    assert response.status_code == 200
    filters = response.json()["kwargs"]["filters"]
    assert filters["ufs"] == ["SP", "RJ"]
    assert filters["modalidades"] == ["AUTOCONSUMO_LOCAL"]


@pytest.mark.parametrize("params", [
    {"min_group_size": 0},
    {"min_group_size": -1},
    {"extreme_threshold_kw": 0},
    {"extreme_threshold_kw": -10},
])
def test_api_rejects_invalid_outlier_parameters(client, params):
    assert client.get(
        "/api/v1/analytics/power-outliers",
        params=params,
    ).status_code == 422


def test_openapi_schema_contains_routes(client):
    schema = client.get("/openapi.json").json()
    assert "/api/v1/analytics/national" in schema["paths"]
    assert "/api/v1/analytics/geography" in schema["paths"]
    assert "/api/v1/quality" in schema["paths"]


def test_swagger_documentation_is_available(client):
    assert client.get("/docs").status_code == 200


def test_missing_dataset_returns_503(client):
    class UnavailableService:
        def get_national_summary(self):
            raise FileNotFoundError("dataset.parquet")

    app.dependency_overrides[get_analytics_service] = (
        lambda: UnavailableService()
    )
    response = client.get("/api/v1/analytics/national")
    assert response.status_code == 503
    assert response.json()["detail"] == "GridMind dataset is unavailable."


def test_unknown_route_returns_404(client):
    assert client.get("/api/v1/endpoint-inexistente").status_code == 404
