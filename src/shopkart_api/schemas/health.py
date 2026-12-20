from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: str
    service: str
    timestamp: datetime

    @classmethod
    def healthy(cls) -> "HealthResponse":
        return cls(
            status="ok",
            service="shopkart-api",
            timestamp=datetime.now(timezone.utc),
        )
