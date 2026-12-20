from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import get_db_session, new_id, require_admin
from shopkart_api.db.models import Campaign, Category, Complaint, Inventory, Offer, Order, OrderItem, Product, User, Warehouse
from shopkart_api.schemas.api import AnalyticsResponse, CampaignCreate, CampaignResponse, CategoryCreate, CategoryResponse, ComplaintCreate, InventoryResponse, OfferCreate, OfferResponse, ProductCreate, ProductResponse, RefillRequest, StatusUpdate, WarehouseCreate, WarehouseResponse
from shopkart_api.services.catalog_service import CatalogService
from shopkart_api.services.order_service import OrderService

router = APIRouter(prefix="/admin")


@router.post("/categories", response_model=CategoryResponse, status_code=201)
def create_category(payload: CategoryCreate, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> Category:
    return CatalogService(database).create_category(payload)


@router.get("/categories", response_model=list[CategoryResponse])
def admin_categories(_: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> list[Category]:
    return list(database.scalars(select(Category).order_by(Category.title)))


@router.post("/products", response_model=ProductResponse, status_code=201)
def create_product(payload: ProductCreate, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> Product:
    return CatalogService(database).create_product(payload)


@router.patch("/products/{product_id}", response_model=ProductResponse)
def update_product(product_id: str, payload: ProductCreate, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> Product:
    return CatalogService(database).update_product(product_id, payload)


@router.patch("/products/{product_id}/status", response_model=ProductResponse)
def update_product_status(product_id: str, payload: StatusUpdate, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> Product:
    return CatalogService(database).set_status(product_id, payload.status)


@router.post("/products/{product_id}/refill", response_model=InventoryResponse, status_code=201)
def refill_stock(product_id: str, payload: RefillRequest, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> Inventory:
    return CatalogService(database).refill(product_id, payload.warehouse_id, payload.quantity, payload.reorder_level)


@router.post("/warehouses", response_model=WarehouseResponse, status_code=201)
def create_warehouse(payload: WarehouseCreate, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> Warehouse:
    warehouse = Warehouse(id=new_id("warehouse"), **payload.model_dump())
    database.add(warehouse)
    database.commit()
    return warehouse


@router.get("/warehouses", response_model=list[WarehouseResponse])
def list_warehouses(_: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> list[Warehouse]:
    return list(database.scalars(select(Warehouse).order_by(Warehouse.name)))


@router.post("/offers", status_code=201)
def create_offer(payload: OfferCreate, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> dict[str, object]:
    offer = Offer(id=new_id("offer"), **payload.model_dump())
    database.add(offer)
    for product_id in payload.product_ids:
        product = database.get(Product, product_id)
        if product:
            product.offer_percent = payload.offer_percent
            product.campaign_name = payload.name
            product.price = (product.mrp * (Decimal(100) - payload.offer_percent) / Decimal(100)).quantize(Decimal("0.01"))
    database.commit()
    return {"id": offer.id, "name": offer.name, "status": offer.status}


@router.get("/offers", response_model=list[OfferResponse])
def list_offers(_: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> list[Offer]:
    return list(database.scalars(select(Offer).order_by(Offer.created_at.desc())))


@router.post("/campaigns", status_code=201)
def create_campaign(payload: CampaignCreate, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> dict[str, object]:
    campaign = Campaign(id=new_id("campaign"), name=payload.name, starts_at=payload.starts_at, ends_at=payload.ends_at, rules=payload.rules, status="active")
    database.add(campaign)
    database.commit()
    return {"id": campaign.id, "name": campaign.name, "status": campaign.status}


@router.get("/campaigns", response_model=list[CampaignResponse])
def list_campaigns(_: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> list[Campaign]:
    return list(database.scalars(select(Campaign).order_by(Campaign.created_at.desc())))


@router.post("/orders/{order_id}/advance")
def advance_order(order_id: str, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> dict[str, str]:
    order = OrderService(database).advance(order_id)
    return {"id": order.id, "status": order.status}


@router.get("/orders")
def list_admin_orders(query: str | None = None, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> list[dict[str, object]]:
    orders = list(database.scalars(select(Order).order_by(Order.created_at.desc()).limit(500)))
    needle = (query or "").lower()
    return [{"id": order.id, "status": order.status, "payment_status": order.payment_status, "total": order.total, "created_at": order.created_at, "address": order.address_snapshot} for order in orders if not needle or needle in f"{order.id} {order.address_snapshot}".lower()]


@router.get("/complaints", response_model=None)
def list_complaints(_: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> list[Complaint]:
    return list(database.scalars(select(Complaint).order_by(Complaint.created_at.desc())))


@router.patch("/complaints/{complaint_id}/resolve")
def resolve_complaint(complaint_id: str, _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> dict[str, str]:
    complaint = database.get(Complaint, complaint_id)
    if not complaint:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Complaint not found")
    complaint.status = "resolved"
    complaint.resolved_at = datetime.now(timezone.utc)
    database.commit()
    return {"id": complaint.id, "status": complaint.status}


@router.get("/analytics", response_model=AnalyticsResponse)
def analytics(days: int = Query(default=30, ge=1, le=365), _: User = Depends(require_admin), database: Session = Depends(get_db_session)) -> AnalyticsResponse:
    cutoff = datetime.now(timezone.utc).timestamp() - days * 86400
    orders = [order for order in database.scalars(select(Order).where(Order.status != "cancelled")) if order.created_at.timestamp() >= cutoff]
    items = [item for order in orders for item in database.scalars(select(OrderItem).where(OrderItem.order_id == order.id))]
    sales = sum((order.total for order in orders), Decimal(0))
    cost = sum((item.cost_price * item.quantity for item in items), Decimal(0))
    products = {}
    for item in items:
        products[item.product_id] = products.get(item.product_id, 0) + item.quantity
    best = max(products.items(), key=lambda entry: entry[1], default=None)
    return AnalyticsResponse(days=days, total_sales=sales, units_sold=sum(products.values()), profit=sales - cost if sales >= cost else Decimal(0), loss=cost - sales if cost > sales else Decimal(0), best_seller={"product_id": best[0], "units": best[1]} if best else None, daily=[], peak_hours=[], top_areas=[])
