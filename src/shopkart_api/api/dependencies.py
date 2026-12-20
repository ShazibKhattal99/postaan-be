from collections.abc import Generator

from shopkart_api.services.health_service import HealthService


def get_health_service() -> Generator[HealthService, None, None]:
    """Provide the health service through FastAPI dependency injection."""
    yield HealthService()
