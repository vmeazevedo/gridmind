from fastapi import APIRouter, Depends, Query

from gridmind.services import AnalyticsService
from gridmind.api.dependencies import execute_service


def get_analytics_service() -> AnalyticsService:
    return AnalyticsService()


router = APIRouter(
    prefix="/api/v1/analytics",
    tags=["Analytics"],
)


@router.get("/national")
def national_summary(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(service.get_national_summary)


@router.get("/states")
def summary_by_state(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(service.get_summary_by_state)


@router.get("/modalities")
def summary_by_modality(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(service.get_summary_by_modality)


@router.get("/states/modalities")
def summary_by_state_and_modality(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(service.get_summary_by_state_and_modality)


@router.get("/distributors")
def summary_by_distributor(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(service.get_summary_by_distributor)


@router.get("/energy-sources")
def summary_by_energy_source(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(service.get_summary_by_energy_source)


@router.get("/consumption-classes/modalities")
def summary_by_consumption_class_and_modality(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(
        service.get_summary_by_consumption_class_and_modality
    )


@router.get("/consumption-classes")
def summary_by_consumption_class(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(service.get_summary_by_consumption_class)


@router.get("/states/consumption-classes")
def summary_by_state_and_consumption_class(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(
        service.get_summary_by_state_and_consumption_class
    )


@router.get("/distributors/modalities")
def summary_by_distributor_and_modality(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(
        service.get_summary_by_distributor_and_modality
    )


@router.get("/market-concentration")
def market_concentration(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(
        service.get_market_concentration_by_distributor
    )


@router.get("/power-outliers")
def power_outliers(
    min_group_size: int = Query(default=30, ge=1),
    extreme_threshold_kw: float = Query(default=4000.0, gt=0),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(
        lambda: service.get_power_outlier_analysis(
            min_group_size=min_group_size,
            extreme_threshold_kw=extreme_threshold_kw,
        )
    )
