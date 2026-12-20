from datetime import timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import new_id
from shopkart_api.db.models import Address, CartItem, Inventory, Notification, Order, OrderEvent, OrderItem, Product, ReturnRequest, User
from shopkart_api.db.models import now_utc
from shopkart_api.schemas.api import OrderCreate, ReturnCreate

ORDER_STEPS = ["placed", "processing", "packed", "assigned", "out_for_delivery", "delivered"]
RETURN_STEPS = ["requested", "pickup_scheduled", "received", "refunded"]


def money(value: Decimal | int | float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


class OrderService:
    def __init__(self, database: Session) -> None:
        self.database = database

    def _notify(self, user_id: str | None, audience: str, kind: str, title: str, message: str, link: str | None = None) -> None:
        self.database.add(Notification(id=new_id("notification"), user_id=user_id, audience=audience, type=kind, title=title, message=message, link=link))

    def cart(self, user: User) -> list[tuple[CartItem, Product]]:
        rows = self.database.execute(select(CartItem, Product).join(Product, Product.id == CartItem.product_id).where(CartItem.user_id == user.id)).all()
        return [(line, product) for line, product in rows if product.status == "active"]

    def cart_summary(self, user: User) -> dict[str, object]:
        rows = self.cart(user)
        quantity = sum(line.quantity for line, _ in rows)
        subtotal = sum((product.price * line.quantity for line, product in rows), Decimal(0))
        delivery_fee = Decimal(0) if subtotal >= 499 or quantity == 0 else Decimal(40)
        return {"rows": rows, "quantity": quantity, "subtotal": money(subtotal), "delivery_fee": money(delivery_fee), "total": money(subtotal + delivery_fee)}

    def add_to_cart(self, user: User, product_id: str, quantity: int) -> None:
        product = self.database.get(Product, product_id)
        if not product or product.status != "active":
            raise HTTPException(status_code=404, detail="Product is not available")
        line = self.database.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id))
        next_quantity = (line.quantity if line else 0) + quantity
        if next_quantity > 10:
            raise HTTPException(status_code=422, detail="Maximum quantity is 10")
        if line:
            line.quantity = next_quantity
        else:
            self.database.add(CartItem(id=new_id("cart"), user_id=user.id, product_id=product_id, quantity=quantity))
        self.database.commit()

    def set_cart_quantity(self, user: User, product_id: str, quantity: int) -> None:
        line = self.database.scalar(select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id))
        if not line:
            raise HTTPException(status_code=404, detail="Cart item not found")
        if quantity == 0:
            self.database.delete(line)
        elif quantity <= 10:
            line.quantity = quantity
        else:
            raise HTTPException(status_code=422, detail="Maximum quantity is 10")
        self.database.commit()

    def place_cod_order(self, user: User, payload: OrderCreate) -> Order:
        duplicate = self.database.scalar(select(Order).where(Order.request_id == payload.request_id))
        if duplicate:
            return duplicate
        address = self.database.scalar(select(Address).where(Address.id == payload.address_id, Address.user_id == user.id))
        if not address:
            raise HTTPException(status_code=422, detail="Choose a saved delivery address")
        summary = self.cart_summary(user)
        rows = summary["rows"]
        if not rows:
            raise HTTPException(status_code=422, detail="Your cart is empty")
        for line, product in rows:
            if line.quantity > 10:
                raise HTTPException(status_code=422, detail="Quantity limit exceeded")
            stock = sum((inventory.quantity for inventory in self.database.scalars(select(Inventory).where(Inventory.product_id == product.id))), 0)
            if stock < line.quantity:
                raise HTTPException(status_code=409, detail=f"Only {stock} unit(s) available for {product.title}")
        order_id = new_id("order")
        now = now_utc()
        order = Order(id=order_id, user_id=user.id, request_id=payload.request_id, address_snapshot={"name": address.name, "phone": address.phone, "line1": address.line1, "line2": address.line2, "city": address.city, "state": address.state, "pincode": address.pincode, "label": address.label}, subtotal=summary["subtotal"], delivery_fee=summary["delivery_fee"], discount=Decimal(0), total=summary["total"], payment_method="cod", payment_status="cash_due", status="placed", created_at=now)
        self.database.add(order)
        self.database.add(OrderEvent(id=new_id("event"), order_id=order_id, status="placed", created_at=now))
        for line, product in rows:
            remaining = line.quantity
            inventories = list(self.database.scalars(select(Inventory).where(Inventory.product_id == product.id).order_by(Inventory.quantity.desc())))
            for inventory in inventories:
                used = min(inventory.quantity, remaining)
                inventory.quantity -= used
                remaining -= used
                if remaining == 0:
                    break
            self.database.add(OrderItem(id=new_id("order_item"), order_id=order_id, product_id=product.id, snapshot={"id": product.id, "title": product.title, "subtitle": product.subtitle, "image_urls": product.image_urls, "sku": product.sku}, quantity=line.quantity, unit_price=product.price, mrp=product.mrp, cost_price=product.buying_cost + product.other_cost, returnable=product.returnable))
            self.database.delete(line)
        self._notify(user.id, "customer", "order.placed", "Order placed", f"Your order {order_id} was placed successfully.", f"/orders/{order_id}")
        self.database.commit()
        self.database.refresh(order)
        return order

    def advance(self, order_id: str) -> Order:
        order = self.database.get(Order, order_id)
        if not order or order.status in {"delivered", "cancelled"}:
            raise HTTPException(status_code=404, detail="Active order not found")
        next_index = ORDER_STEPS.index(order.status) + 1
        next_status = ORDER_STEPS[next_index]
        now = now_utc()
        order.status = next_status
        if next_status == "assigned":
            order.agent_name = "Pending assignment"
            order.agent_reference = f"AG-{order.id[-4:]}"
        if next_status == "delivered":
            order.delivered_at = now
            order.return_until = now + timedelta(days=7)
            order.payment_status = "cash_collected"
        self.database.add(OrderEvent(id=new_id("event"), order_id=order.id, status=next_status, created_at=now))
        self._notify(order.user_id, "customer", "order.status", "Order update", f"Order {order.id} is now {next_status.replace('_', ' ')}.", f"/orders/{order.id}")
        self.database.commit()
        self.database.refresh(order)
        return order

    def cancel(self, user_id: str, order_id: str) -> Order:
        order = self.database.get(Order, order_id)
        if not order or order.user_id != user_id:
            raise HTTPException(status_code=404, detail="Order not found")
        if order.status not in {"placed", "processing"}:
            raise HTTPException(status_code=422, detail="Cancellation is available until packing begins")
        order.status = "cancelled"
        order.payment_status = "cancelled"
        for item in self.database.scalars(select(OrderItem).where(OrderItem.order_id == order.id)):
            inventory = self.database.scalar(select(Inventory).where(Inventory.product_id == item.product_id).order_by(Inventory.quantity.desc()))
            if inventory:
                inventory.quantity += item.quantity
        self.database.add(OrderEvent(id=new_id("event"), order_id=order.id, status="cancelled", created_at=now_utc()))
        self.database.commit()
        return order

    def request_return(self, user_id: str, order_id: str, payload: ReturnCreate) -> ReturnRequest:
        order = self.database.get(Order, order_id)
        if not order or order.user_id != user_id:
            raise HTTPException(status_code=404, detail="Order not found")
        if order.status != "delivered" or not order.return_until or now_utc() > order.return_until:
            raise HTTPException(status_code=422, detail="This order is outside the 7-day return window")
        if self.database.scalar(select(ReturnRequest).where(ReturnRequest.order_id == order_id)):
            raise HTTPException(status_code=409, detail="Return already requested")
        items = list(self.database.scalars(select(OrderItem).where(OrderItem.order_id == order_id, OrderItem.returnable.is_(True))))
        if not items:
            raise HTTPException(status_code=422, detail="No items in this order are returnable")
        request = ReturnRequest(id=new_id("return"), order_id=order_id, reason=payload.reason, item_ids=[item.id for item in items], amount=sum((item.unit_price * item.quantity for item in items), Decimal(0)))
        self.database.add(request)
        self._notify(user_id, "customer", "return.requested", "Return requested", f"Your return for order {order_id} is under review.", f"/orders/{order_id}")
        self.database.commit()
        self.database.refresh(request)
        return request
