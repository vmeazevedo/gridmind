from pathlib import Path

import pytest

from gridmind.analytics import aneel
from gridmind.services import AnalyticsService, QualityService


@pytest.mark.parametrize(
    ("method_name", "function_name"),
    [
        ("get_national_summary", "get_national_summary"),
        ("get_summary_by_state", "get_summary_by_state"),
        ("get_summary_by_modality", "get_summary_by_modality"),
        ("get_summary_by_state_and_modality", "get_summary_by_state_and_modality"),
        ("get_summary_by_distributor", "get_summary_by_distributor"),
        ("get_summary_by_energy_source", "get_summary_by_energy_source"),
        (
            "get_summary_by_consumption_class_and_modality",
            "get_summary_by_consumption_class_and_modality",
        ),
        ("get_summary_by_consumption_class", "get_summary_by_consumption_class"),
        (
            "get_summary_by_state_and_consumption_class",
            "get_summary_by_state_and_consumption_class",
        ),
        (
            "get_summary_by_distributor_and_modality",
            "get_summary_by_distributor_and_modality",
        ),
        (
            "get_market_concentration_by_distributor",
            "get_market_concentration_by_distributor",
        ),
    ],
)
def test_analytics_service_delegates_to_analytics(
    monkeypatch,
    tmp_path,
    method_name,
    function_name,
):
    source = tmp_path / "custom.parquet"
    expected = {"result": "ok"}
    calls = []

    def fake_function(received_source):
        calls.append(received_source)
        return expected

    monkeypatch.setattr(aneel, function_name, fake_function)

    service = AnalyticsService(source)

    assert getattr(service, method_name)() == expected
    assert calls == [source]


def test_analytics_service_forwards_outlier_parameters(
    monkeypatch,
    tmp_path,
):
    source = tmp_path / "custom.parquet"
    expected = {"outliers": []}
    calls = []

    def fake_function(**kwargs):
        calls.append(kwargs)
        return expected

    monkeypatch.setattr(
        aneel,
        "get_power_outlier_analysis",
        fake_function,
    )

    service = AnalyticsService(source)
    result = service.get_power_outlier_analysis(
        min_group_size=50,
        extreme_threshold_kw=5000.0,
    )

    assert result == expected
    assert calls == [
        {
            "source": source,
            "min_group_size": 50,
            "extreme_threshold_kw": 5000.0,
        }
    ]


def test_quality_service_delegates_assessment(
    monkeypatch,
    tmp_path,
):
    from gridmind.quality import aneel as quality_module

    source = tmp_path / "custom.parquet"
    expected = {"summary": {"status": "pass"}}
    calls = []

    def fake_assessment(received_source):
        calls.append(received_source)
        return expected

    monkeypatch.setattr(
        quality_module,
        "assess_aneel_quality",
        fake_assessment,
    )

    service = QualityService(source)

    assert service.assess() == expected
    assert calls == [source]


def test_quality_service_delegates_report_export(
    monkeypatch,
    tmp_path,
):
    from gridmind.quality import aneel as quality_module

    report = {"summary": {"status": "pass"}}
    destination = tmp_path / "quality.json"
    expected = destination
    calls = []

    def fake_export(*, report, destination):
        calls.append((report, destination))
        return destination

    monkeypatch.setattr(
        quality_module,
        "export_aneel_quality_report",
        fake_export,
    )

    service = QualityService()
    result = service.export_report(report, destination)

    assert result == expected
    assert calls == [(report, destination)]


def test_analytics_service_exposes_market_intelligence(
    monkeypatch,
    tmp_path,
):
    from gridmind.analytics import market

    source = tmp_path / "custom.parquet"
    expected = {"market_shares": {}, "state_profiles": []}
    calls = []

    def fake_function(received_source):
        calls.append(received_source)
        return expected

    monkeypatch.setattr(market, "get_market_intelligence", fake_function)

    service = AnalyticsService(source)

    assert service.get_market_intelligence() == expected
    assert calls == [source]
