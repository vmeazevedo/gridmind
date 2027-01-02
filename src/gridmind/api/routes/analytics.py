from fastapi import APIRouter, Depends, HTTPException, Query

from gridmind.analytics.free_market import market_report
from gridmind.services import AnalyticsService
from gridmind.api.dependencies import execute_service


def get_analytics_service() -> AnalyticsService:
    return AnalyticsService()


def get_analytics_filters(
    ufs: list[str] | None = Query(default=None),
    modalidades: list[str] | None = Query(default=None),
    classes_consumo: list[str] | None = Query(default=None),
    distribuidoras: list[str] | None = Query(default=None),
) -> dict:
    return {
        "ufs": ufs,
        "modalidades": modalidades,
        "classes_consumo": classes_consumo,
        "distribuidoras": distribuidoras,
    }


def execute_analytics(method, filters):
    if any(values for values in filters.values()):
        return execute_service(lambda: method(filters=filters))
    return execute_service(method)


router = APIRouter(
    prefix="/api/v1/analytics",
    tags=["Analytics"],
)


@router.get("/free-market")
def free_market(
    uf: str = Query("BR", pattern="^[A-Z]{2}$"),
    period: str | None = Query(None, pattern=r"^[0-9]{4}-(0[1-9]|1[0-2])$"),
    months: int = Query(24, ge=1, le=120),
):
    """EPE consumption, consumer stock and monthly comparisons by UF or Brazil."""
    try:
        return execute_service(lambda: market_report(uf, period, months))
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/filters")
def filter_options(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(service.get_filter_options)


@router.get("/national")
def national_summary(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(service.get_national_summary, filters)


@router.get("/states")
def summary_by_state(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(service.get_summary_by_state, filters)


@router.get("/modalities")
def summary_by_modality(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(service.get_summary_by_modality, filters)


@router.get("/states/modalities")
def summary_by_state_and_modality(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(
        service.get_summary_by_state_and_modality, filters
    )


@router.get("/distributors")
def summary_by_distributor(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(service.get_summary_by_distributor, filters)


@router.get("/energy-sources")
def summary_by_energy_source(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(
        service.get_summary_by_energy_source, filters
    )


@router.get("/consumption-classes/modalities")
def summary_by_consumption_class_and_modality(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(
        service.get_summary_by_consumption_class_and_modality,
        filters,
    )


@router.get("/consumption-classes")
def summary_by_consumption_class(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(
        service.get_summary_by_consumption_class, filters
    )


@router.get("/states/consumption-classes")
def summary_by_state_and_consumption_class(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(
        service.get_summary_by_state_and_consumption_class,
        filters,
    )


@router.get("/distributors/modalities")
def summary_by_distributor_and_modality(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(
        service.get_summary_by_distributor_and_modality,
        filters,
    )


@router.get("/market-intelligence")
def market_intelligence(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(service.get_market_intelligence, filters)


@router.get("/market-concentration")
def market_concentration(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(
        service.get_market_concentration_by_distributor,
        filters,
    )


@router.get("/geography")
def geographic_analysis(
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_analytics(service.get_geographic_analysis, filters)


@router.get("/temporal")
def temporal_analysis(
    service: AnalyticsService = Depends(get_analytics_service),
):
    return execute_service(service.get_temporal_analysis)


@router.get("/power-outliers")
def power_outliers(
    min_group_size: int = Query(default=30, ge=1),
    extreme_threshold_kw: float = Query(default=4000.0, gt=0),
    filters: dict = Depends(get_analytics_filters),
    service: AnalyticsService = Depends(get_analytics_service),
):
    def operation(**kwargs):
        return service.get_power_outlier_analysis(
            min_group_size=min_group_size,
            extreme_threshold_kw=extreme_threshold_kw,
            **kwargs,
        )

    return execute_analytics(operation, filters)
