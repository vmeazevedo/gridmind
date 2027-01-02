"""HTTP client for the GridMind API."""

import requests


class GridMindAPIError(RuntimeError):
    """Raised when the GridMind API cannot provide a valid response."""


class GridMindAPIClient:
    FILTER_NAMES = (
        "ufs",
        "modalidades",
        "classes_consumo",
        "distribuidoras",
    )

    def __init__(self, base_url: str = "http://127.0.0.1:8000", timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @classmethod
    def filter_params(cls, filters=None):
        filters = filters or {}
        return {
            name: filters[name]
            for name in cls.FILTER_NAMES
            if filters.get(name)
        }

    def get(self, endpoint: str, params: dict | None = None):
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as exc:
            raise GridMindAPIError(
                f"API request failed for {endpoint}: {exc}"
            ) from exc
        except ValueError as exc:
            raise GridMindAPIError(
                f"API returned invalid JSON for {endpoint}."
            ) from exc

    def health(self):
        return self.get("/health")

    def sources(self):
        return self.get("/api/v1/sources")

    def indicators(self, source: str):
        return self.get(f"/api/v1/sources/{source}")

    def free_market(self, uf="BR", period=None, months=24):
        return self.get("/api/v1/analytics/free-market", {
            "uf": uf, "period": period, "months": months,
        })

    def market_quality(self):
        return self.get("/api/v1/quality/free-market")

    def filter_options(self):
        return self.get("/api/v1/analytics/filters")

    def national_summary(self, filters=None):
        return self.get("/api/v1/analytics/national", self.filter_params(filters))

    def states(self, filters=None):
        return self.get("/api/v1/analytics/states", self.filter_params(filters))

    def modalities(self, filters=None):
        return self.get("/api/v1/analytics/modalities", self.filter_params(filters))

    def energy_sources(self, filters=None):
        return self.get("/api/v1/analytics/energy-sources", self.filter_params(filters))

    def distributors(self, filters=None):
        return self.get("/api/v1/analytics/distributors", self.filter_params(filters))

    def market_concentration(self, filters=None):
        return self.get(
            "/api/v1/analytics/market-concentration",
            self.filter_params(filters),
        )

    def market_intelligence(self, filters=None):
        return self.get(
            "/api/v1/analytics/market-intelligence",
            self.filter_params(filters),
        )

    def quality(self):
        return self.get("/api/v1/quality")
