from fastapi import FastAPI

from shopkart_api.api.router import api_router
from shopkart_api.core.config import get_settings


def create_app() -> FastAPI:
    """Create the API application through an explicit composition root."""
    settings = get_settings()
    application = FastAPI(
        title="ShopKart API",
        version="0.1.0",
        docs_url="/docs" if settings.environment != "production" else None,
        redoc_url="/redoc" if settings.environment != "production" else None,
    )
    application.include_router(api_router, prefix=settings.api_prefix)
    return application


app = create_app()
