from shopkart_api.schemas.health import HealthResponse


class HealthService:
    """System health use case; replace checks with adapters as dependencies grow."""

    def check(self) -> HealthResponse:
        return HealthResponse.healthy()
