from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import get_db_session
from shopkart_api.db.models import Category, Product
from shopkart_api.schemas.api import CategoryResponse, ProductResponse
from shopkart_api.services.catalog_service import CatalogService

router = APIRouter()


@router.get("/categories", response_model=list[CategoryResponse])
def list_categories(database: Session = Depends(get_db_session)) -> list[Category]:
    return list(database.scalars(select(Category).where(Category.status == "active").order_by(Category.title)))


@router.get("/products", response_model=list[ProductResponse])
def list_products(query: str | None = Query(default=None, max_length=100), category_id: str | None = None, subcategory_id: str | None = None, database: Session = Depends(get_db_session)) -> list[Product]:
    return CatalogService(database).list_products(query, category_id, subcategory_id)


@router.get("/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: str, database: Session = Depends(get_db_session)) -> Product:
    return CatalogService(database).get_product(product_id)
