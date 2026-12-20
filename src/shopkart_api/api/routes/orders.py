from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import get_current_user, get_db_session
from shopkart_api.db.models import Order, OrderEvent, OrderItem, ReturnRequest, User
from shopkart_api.schemas.api import OrderCreate, OrderEventResponse, OrderItemResponse, OrderResponse, ReturnCreate, ReturnResponse
from shopkart_api.services.order_service import OrderService

router = APIRouter(prefix="/orders")


def to_response(order: Order, database: Session) -> OrderResponse:
    items = list(database.scalars(select(OrderItem).where(OrderItem.order_id == order.id)))
    events = list(database.scalars(select(OrderEvent).where(OrderEvent.order_id == order.id).order_by(OrderEvent.created_at)))
    return OrderResponse(id=order.id, status=order.status, payment_method=order.payment_method, payment_status=order.payment_status, address_snapshot=order.address_snapshot, subtotal=order.subtotal, delivery_fee=order.delivery_fee, discount=order.discount, total=order.total, created_at=order.created_at, delivered_at=order.delivered_at, return_until=order.return_until, agent_name=order.agent_name, agent_reference=order.agent_reference, items=[OrderItemResponse(product_id=item.product_id, snapshot=item.snapshot, quantity=item.quantity, unit_price=item.unit_price, mrp=item.mrp, returnable=item.returnable) for item in items], events=[OrderEventResponse.model_validate(event) for event in events])


def owned_order(order_id: str, user: User, database: Session) -> Order:
    order = database.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("", response_model=OrderResponse, status_code=201)
def place_order(payload: OrderCreate, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> OrderResponse:
    return to_response(OrderService(database).place_cod_order(user, payload), database)


@router.get("", response_model=list[OrderResponse])
def list_orders(user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> list[OrderResponse]:
    return [to_response(order, database) for order in database.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc()))]


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(order_id: str, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> OrderResponse:
    return to_response(owned_order(order_id, user, database), database)


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(order_id: str, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> OrderResponse:
    return to_response(OrderService(database).cancel(user.id, order_id), database)


@router.post("/{order_id}/return", response_model=ReturnResponse, status_code=201)
def request_return(order_id: str, payload: ReturnCreate, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> ReturnResponse:
    return ReturnResponse.model_validate(OrderService(database).request_return(user.id, order_id, payload))


@router.get("/{order_id}/return", response_model=ReturnResponse | None)
def get_return(order_id: str, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> ReturnRequest | None:
    owned_order(order_id, user, database)
    return database.scalar(select(ReturnRequest).where(ReturnRequest.order_id == order_id))
