from typing import Annotated

from fastapi import APIRouter, Depends

from shopkart_api.api.dependencies import get_health_service
from shopkart_api.schemas.health import HealthResponse
from shopkart_api.services.health_service import HealthService

router = APIRouter()


@router.get("/health", response_model=HealthResponse, summary="Check API health")
def health_check(
    service: Annotated[HealthService, Depends(get_health_service)],
) -> HealthResponse:
    return service.check()
