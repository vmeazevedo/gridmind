from fastapi import APIRouter, Depends

from gridmind.api.dependencies import execute_service
from gridmind.analytics.free_market import market_quality
from gridmind.services import QualityService


def get_quality_service() -> QualityService:
    return QualityService()


router = APIRouter(
    prefix="/api/v1/quality",
    tags=["Quality"],
)


@router.get("")
def assess_quality(
    service: QualityService = Depends(get_quality_service),
):
    return execute_service(service.assess)


@router.get("/free-market")
def free_market_quality():
    return execute_service(market_quality)
