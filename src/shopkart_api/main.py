from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shopkart_api.api.router import api_router
from shopkart_api.core.config import get_settings
from shopkart_api.db import models  # noqa: F401 - registers all models
from shopkart_api.db.base import Base
from shopkart_api.db.seed import seed_database
from shopkart_api.db.session import SessionLocal, engine


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as database:
        seed_database(database)
    yield


def create_app() -> FastAPI:
    """Create the API application through an explicit composition root."""
    settings = get_settings()
    application = FastAPI(
        title="ShopKart API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/docs" if settings.environment != "production" else None,
        redoc_url="/redoc" if settings.environment != "production" else None,
    )
    application.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
    application.include_router(api_router, prefix=settings.api_prefix)
    return application


app = create_app()
