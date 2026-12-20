from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import get_current_user, get_db_session
from shopkart_api.db.models import User
from shopkart_api.schemas.api import CartLine, CartResponse, CartItemRequest, ProductResponse
from shopkart_api.services.order_service import OrderService

router = APIRouter(prefix="/cart")


def _response(user: User, database: Session) -> CartResponse:
    summary = OrderService(database).cart_summary(user)
    lines = [CartLine(product=ProductResponse.model_validate(product), quantity=line.quantity, line_total=product.price * line.quantity) for line, product in summary["rows"]]
    return CartResponse(items=lines, quantity=summary["quantity"], subtotal=summary["subtotal"], delivery_fee=summary["delivery_fee"], total=summary["total"])


@router.get("", response_model=CartResponse)
def get_cart(user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> CartResponse:
    return _response(user, database)


@router.post("/items", response_model=CartResponse)
def add_item(payload: CartItemRequest, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> CartResponse:
    service = OrderService(database)
    service.add_to_cart(user, payload.product_id, payload.quantity)
    return _response(user, database)


@router.put("/items/{product_id}", response_model=CartResponse)
def set_item(product_id: str, payload: CartItemRequest, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> CartResponse:
    service = OrderService(database)
    service.set_cart_quantity(user, product_id, payload.quantity)
    return _response(user, database)


@router.delete("/items/{product_id}", response_model=CartResponse)
def remove_item(product_id: str, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> CartResponse:
    service = OrderService(database)
    service.set_cart_quantity(user, product_id, 0)
    return _response(user, database)
