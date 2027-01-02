from fastapi.testclient import TestClient

from gridmind.api.app import app
from gridmind.api.routes.analytics import get_analytics_service
from gridmind.api.routes.quality import get_quality_service


client = TestClient(app)


class FakeAnalyticsService:
    def get_national_summary(self):
        return {"records": 100, "states": 27}

    def get_market_intelligence(self):
        return {
            "universo": {"total_empreendimentos": 10},
            "market_shares": {},
            "state_profiles": [],
        }

    def get_power_outlier_analysis(
        self,
        min_group_size=30,
        extreme_threshold_kw=4000.0,
    ):
        return {
            "min_group_size": min_group_size,
            "extreme_threshold_kw": extreme_threshold_kw,
        }


class FakeQualityService:
    def assess(self):
        return {"summary": {"status": "warning"}}


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "service": "gridmind-api",
        "status": "ok",
        "health": "/health",
        "docs": "/docs",
        "openapi": "/openapi.json",
    }


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "gridmind-api",
    }


def test_national_analytics_endpoint():
    app.dependency_overrides[get_analytics_service] = (
        lambda: FakeAnalyticsService()
    )

    try:
        response = client.get("/api/v1/analytics/national")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"records": 100, "states": 27}


def test_outlier_endpoint_forwards_query_parameters():
    app.dependency_overrides[get_analytics_service] = (
        lambda: FakeAnalyticsService()
    )

    try:
        response = client.get(
            "/api/v1/analytics/power-outliers",
            params={
                "min_group_size": 50,
                "extreme_threshold_kw": 5000,
            },
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "min_group_size": 50,
        "extreme_threshold_kw": 5000.0,
    }


def test_outlier_endpoint_rejects_invalid_parameters():
    response = client.get(
        "/api/v1/analytics/power-outliers",
        params={"min_group_size": 0},
    )

    assert response.status_code == 422


def test_quality_endpoint():
    app.dependency_overrides[get_quality_service] = (
        lambda: FakeQualityService()
    )

    try:
        response = client.get("/api/v1/quality")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"summary": {"status": "warning"}}


def test_missing_dataset_returns_service_unavailable():
    class UnavailableAnalyticsService:
        def get_national_summary(self):
            raise FileNotFoundError("dataset.parquet")

    app.dependency_overrides[get_analytics_service] = (
        lambda: UnavailableAnalyticsService()
    )

    try:
        response = client.get("/api/v1/analytics/national")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {
        "detail": "GridMind dataset is unavailable."
    }


def test_market_intelligence_endpoint():
    app.dependency_overrides[get_analytics_service] = (
        lambda: FakeAnalyticsService()
    )

    try:
        response = client.get("/api/v1/analytics/market-intelligence")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["universo"]["total_empreendimentos"] == 10
