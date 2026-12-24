from decimal import Decimal
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import new_id
from shopkart_api.core.config import get_settings
from shopkart_api.db.models import Category, Inventory, Product, User, Warehouse
from shopkart_api.security.tokens import hash_password

CATEGORIES = {
    "mobiles": ("Mobiles & tablets", "Your next upgrade starts here."),
    "fashion": ("Fashion", "Everyday style at prices you will love."),
    "electronics": ("Electronics", "Small upgrades. Big possibilities."),
    "home": ("Home & kitchen", "Thoughtful finds for your space."),
    "beauty": ("Beauty & care", "Make a little time for yourself."),
    "grocery": ("Grocery", "Stock up on everyday essentials."),
    "books": ("Books & stationery", "A fresh page, a new favourite."),
}

PRODUCTS = [
    ("phone", "Nova 5G smartphone", "128 GB · Midnight blue", 12999, 15999, "mobiles", "Smartphones", 12),
    ("buds", "Wireless earbuds", "Noise cancellation · 30-hour battery", 1299, 2199, "electronics", "Audio", 15),
    ("chair", "Ergonomic office chair", "Breathable mesh · Adjustable height", 4999, 7999, "home", "Furniture", 5),
    ("skin", "Daily skincare set", "Cleanser & moisturiser · 2 pieces", 699, 999, "beauty", "Skincare", 18),
    ("watch", "Smart watch", "Fitness tracking · Graphite", 1899, 3499, "electronics", "Wearables", 8),
    ("coffee", "Coffee maker", "12-cup brewer · Black", 2499, 3990, "home", "Appliances", 6),
    ("shoes", "Everyday running shoes", "Lightweight · Size 8", 1599, 2999, "fashion", "Footwear", 10),
    ("camera", "Instant camera", "Capture little moments · Sand", 5999, 8999, "electronics", "Cameras", 4),
    ("wash", "Hand wash refill", "Gentle care · 500 ml", 149, 299, "beauty", "Personal care", 25),
    ("baskets", "Storage baskets", "Woven finish · Set of 2", 299, 599, "home", "Storage", 20),
    ("charger", "Fast charger", "20W USB-C adapter", 199, 399, "mobiles", "Accessories", 25),
    ("planner", "Daily planner", "Undated · Hardcover", 99, 199, "books", "Stationery", 30),
    ("mango", "Alphonso mangoes", "Fresh produce · 1 kg", 399, 699, "grocery", "Fruit", 12),
    ("tablet", "Nova Tab 10", "10-inch display · 64 GB", 8999, 11999, "mobiles", "Tablets", 5),
    ("shirt", "Everyday cotton tee", "Relaxed fit · Size M", 399, 699, "fashion", "Clothing", 16),
    ("book", "The little reading collection", "Three paperback stories", 249, 449, "books", "Fiction", 14),
    ("rice", "Everyday basmati rice", "Long grain · 1 kg", 129, 169, "grocery", "Pantry", 22),
    ("case", "Clear phone case", "For Nova 5G · Soft TPU", 79, 199, "mobiles", "Accessories", 20),
]


def _subcategory_id(category_id: str, title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return f"{category_id}-{slug}"


def seed_database(database: Session) -> None:
    for key, (title, description) in CATEGORIES.items():
        if not database.get(Category, key):
            database.add(Category(id=key, title=title, description=description))
    database.flush()
    warehouse = database.scalar(select(Warehouse).limit(1))
    if not warehouse:
        warehouse = Warehouse(id="warehouse-main", name="Main warehouse", city="Pune", state="Maharashtra")
        database.add(warehouse)
        database.flush()
    for product_id, title, subtitle, price, mrp, category_id, subcategory, stock in PRODUCTS:
        subcategory_id = _subcategory_id(category_id, subcategory)
        if not database.get(Category, subcategory_id):
            database.add(Category(id=subcategory_id, title=subcategory, description=f"{subcategory} products.", parent_id=category_id))
            database.flush()
        if database.get(Product, product_id):
            existing = database.get(Product, product_id)
            if not existing.subcategory_id:
                existing.subcategory_id = subcategory_id
            continue
        product = Product(id=product_id, sku=f"SK-{product_id.upper()}", title=title, subtitle=subtitle, description=subtitle, price=Decimal(price), mrp=Decimal(mrp), buying_cost=Decimal(price) * Decimal("0.65"), other_cost=Decimal(0), category_id=category_id, subcategory_id=subcategory_id, image_urls=[], highlights=[subtitle], free_delivery=True, returnable=category_id != "grocery", status="active")
        database.add(product)
        database.flush()
        database.add(Inventory(id=new_id("inventory"), product_id=product.id, warehouse_id=warehouse.id, quantity=stock, reorder_level=5))
    settings = get_settings()
    admin = database.scalar(select(User).where(User.id == "admin"))
    if not admin:
        admin = database.scalar(select(User).where(User.email == settings.admin_email))
    if not admin:
        admin = User(id="admin", name="ShopKart Admin", phone="9999999999", role="admin")
        database.add(admin)

    # Keep the single bootstrap admin aligned with the credentials configured in
    # the deployment environment. This also lets an operator rotate credentials
    # without manually editing the database row.
    admin.name = "ShopKart Admin"
    admin.email = settings.admin_email.lower()
    admin.password_hash = hash_password(settings.admin_password)
    admin.role = "admin"
    database.commit()
