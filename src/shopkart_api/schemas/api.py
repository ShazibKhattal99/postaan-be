from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SignupRequest(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    phone: str = Field(pattern=r"^[6-9]\d{9}$")
    password: str = Field(min_length=8, max_length=128)
    marketing: bool = False


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserResponse(ORMModel):
    id: str
    name: str
    email: EmailStr
    phone: str
    role: str
    marketing: bool


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ProfileUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    marketing: bool = False


class AddressCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    phone: str = Field(pattern=r"^[6-9]\d{9}$")
    line1: str = Field(min_length=5, max_length=160)
    line2: str = Field(default="", max_length=160)
    city: str = Field(min_length=2, max_length=60)
    state: str = Field(min_length=2, max_length=80)
    pincode: str = Field(pattern=r"^[1-9]\d{5}$")
    label: str = Field(default="Home", pattern=r"^(Home|Work|Other)$")
    is_default: bool = False


class AddressResponse(ORMModel, AddressCreate):
    id: str


class CategoryCreate(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9-]+$", max_length=60)
    title: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=300)
    parent_id: str | None = None


class CategoryResponse(ORMModel, CategoryCreate):
    status: str


class ProductCreate(BaseModel):
    id: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]+$", max_length=60)
    sku: str = Field(min_length=2, max_length=50)
    title: str = Field(min_length=2, max_length=120)
    subtitle: str = Field(default="", max_length=180)
    brand: str = Field(default="", max_length=80)
    description: str = Field(default="", max_length=4000)
    price: Decimal = Field(ge=0)
    mrp: Decimal = Field(ge=0)
    buying_cost: Decimal = Field(default=0, ge=0)
    other_cost: Decimal = Field(default=0, ge=0)
    tax_rate: Decimal = Field(default=0, ge=0, le=100)
    category_id: str
    subcategory_id: str | None = None
    image_urls: list[str] = Field(default_factory=list, max_length=10)
    highlights: list[str] = Field(default_factory=list, max_length=20)
    delivery_type: str = Field(default="tomorrow", pattern=r"^(today|tomorrow|days)$")
    delivery_days: int | None = Field(default=None, ge=1, le=60)
    delivery_fee: Decimal = Field(default=0, ge=0)
    free_delivery: bool = True
    offer_percent: Decimal = Field(default=0, ge=0, le=99)
    campaign_name: str | None = Field(default=None, max_length=120)
    returnable: bool = True

    @field_validator("mrp")
    @classmethod
    def mrp_not_below_price(cls, value: Decimal, info: Any) -> Decimal:
        price = info.data.get("price")
        if price is not None and value < price:
            raise ValueError("MRP cannot be lower than selling price")
        return value


class ProductResponse(ORMModel, ProductCreate):
    id: str
    status: str
    average_rating: Decimal
    review_count: int
    created_at: datetime


class CartItemRequest(BaseModel):
    product_id: str
    quantity: int = Field(ge=1, le=10)


class CartLine(BaseModel):
    product: ProductResponse
    quantity: int
    line_total: Decimal


class CartResponse(BaseModel):
    items: list[CartLine]
    quantity: int
    subtotal: Decimal
    delivery_fee: Decimal
    total: Decimal


class OrderCreate(BaseModel):
    address_id: str
    request_id: str = Field(min_length=8, max_length=120)
    payment_method: str = Field(default="cod", pattern="^cod$")


class OrderEventResponse(ORMModel):
    status: str
    created_at: datetime


class OrderItemResponse(BaseModel):
    product_id: str
    snapshot: dict[str, Any]
    quantity: int
    unit_price: Decimal
    mrp: Decimal
    returnable: bool


class OrderResponse(BaseModel):
    id: str
    status: str
    payment_method: str
    payment_status: str
    address_snapshot: dict[str, Any]
    subtotal: Decimal
    delivery_fee: Decimal
    discount: Decimal
    total: Decimal
    created_at: datetime
    delivered_at: datetime | None
    return_until: datetime | None
    agent_name: str | None
    agent_reference: str | None
    items: list[OrderItemResponse] = []
    events: list[OrderEventResponse] = []


class ReturnCreate(BaseModel):
    reason: str = Field(pattern=r"^(Damaged item|Wrong item|Quality issue|Changed my mind)$")


class ReturnResponse(ORMModel):
    id: str
    order_id: str
    reason: str
    status: str
    item_ids: list[str]
    amount: Decimal
    created_at: datetime


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    title: str = Field(default="", max_length=120)
    comment: str = Field(default="", max_length=2000)


class ComplaintCreate(BaseModel):
    topic: str = Field(min_length=2, max_length=120)
    message: str = Field(min_length=5, max_length=4000)
    order_id: str | None = None


class RefillRequest(BaseModel):
    warehouse_id: str
    quantity: int = Field(ge=1)
    reorder_level: int = Field(default=5, ge=0)


class StatusUpdate(BaseModel):
    status: str


class WarehouseCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    city: str = Field(min_length=2, max_length=60)
    state: str = Field(min_length=2, max_length=80)


class WarehouseResponse(ORMModel, WarehouseCreate):
    id: str
    status: str


class OfferCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    offer_percent: Decimal = Field(gt=0, le=99)
    product_ids: list[str] = Field(default_factory=list, max_length=500)


class CampaignCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    rules: dict[str, Any] = Field(default_factory=dict)


class OfferResponse(ORMModel, OfferCreate):
    id: str
    status: str
    created_at: datetime


class CampaignResponse(ORMModel, CampaignCreate):
    id: str
    status: str
    created_at: datetime


class InventoryResponse(ORMModel):
    id: str
    product_id: str
    warehouse_id: str
    quantity: int
    reorder_level: int


class AnalyticsResponse(BaseModel):
    days: int
    total_sales: Decimal
    units_sold: int
    profit: Decimal
    loss: Decimal
    best_seller: dict[str, Any] | None
    daily: list[dict[str, Any]]
    peak_hours: list[dict[str, Any]]
    top_areas: list[dict[str, Any]]


class NotificationResponse(ORMModel):
    id: str
    audience: str
    type: str
    title: str
    message: str
    link: str | None
    is_read: bool
    created_at: datetime
