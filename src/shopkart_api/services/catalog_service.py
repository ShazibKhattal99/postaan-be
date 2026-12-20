from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import new_id
from shopkart_api.db.models import Category, Inventory, Product, Warehouse
from shopkart_api.schemas.api import CategoryCreate, ProductCreate


class CatalogService:
    def __init__(self, database: Session) -> None:
        self.database = database

    def list_products(self, query: str | None, category_id: str | None, subcategory_id: str | None) -> list[Product]:
        statement = select(Product).where(Product.status == "active")
        if query:
            needle = f"%{query.strip()}%"
            statement = statement.where(or_(Product.title.ilike(needle), Product.subtitle.ilike(needle), Product.sku.ilike(needle)))
        if category_id:
            statement = statement.where(Product.category_id == category_id)
        if subcategory_id:
            statement = statement.where(Product.subcategory_id == subcategory_id)
        return list(self.database.scalars(statement.order_by(Product.created_at.desc())))

    def get_product(self, product_id: str, include_hidden: bool = False) -> Product:
        product = self.database.get(Product, product_id)
        if not product or (not include_hidden and product.status != "active"):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
        return product

    def create_product(self, payload: ProductCreate) -> Product:
        product_id = payload.id or new_id("product")
        if self.database.get(Product, product_id):
            raise HTTPException(status_code=409, detail="Product ID already exists")
        product = Product(id=product_id, status="draft", **payload.model_dump(exclude={"id"}))
        self.database.add(product)
        self.database.commit()
        self.database.refresh(product)
        return product

    def update_product(self, product_id: str, payload: ProductCreate) -> Product:
        product = self.get_product(product_id, include_hidden=True)
        for key, value in payload.model_dump(exclude={"id"}).items():
            setattr(product, key, value)
        self.database.commit()
        self.database.refresh(product)
        return product

    def set_status(self, product_id: str, status_value: str) -> Product:
        if status_value not in {"draft", "active", "inactive", "deleted"}:
            raise HTTPException(status_code=422, detail="Invalid product status")
        product = self.get_product(product_id, include_hidden=True)
        product.status = status_value
        self.database.commit()
        return product

    def refill(self, product_id: str, warehouse_id: str, quantity: int, reorder_level: int) -> Inventory:
        if quantity < 1:
            raise HTTPException(status_code=422, detail="Quantity must be at least one")
        self.get_product(product_id, include_hidden=True)
        if not self.database.get(Warehouse, warehouse_id):
            raise HTTPException(status_code=404, detail="Warehouse not found")
        inventory = self.database.scalar(select(Inventory).where(Inventory.product_id == product_id, Inventory.warehouse_id == warehouse_id))
        if not inventory:
            inventory = Inventory(id=new_id("inventory"), product_id=product_id, warehouse_id=warehouse_id, quantity=0)
            self.database.add(inventory)
        inventory.quantity += quantity
        inventory.reorder_level = reorder_level
        self.database.commit()
        self.database.refresh(inventory)
        return inventory

    def create_category(self, payload: CategoryCreate) -> Category:
        if self.database.get(Category, payload.id):
            raise HTTPException(status_code=409, detail="Category key already exists")
        if payload.parent_id and not self.database.get(Category, payload.parent_id):
            raise HTTPException(status_code=404, detail="Parent category not found")
        category = Category(**payload.model_dump())
        self.database.add(category)
        self.database.commit()
        return category
