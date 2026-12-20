from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import get_current_user, get_db_session, new_id
from shopkart_api.db.models import Order, OrderItem, Product, Review, User
from shopkart_api.schemas.api import ReviewCreate

router = APIRouter()


@router.get("/products/{product_id}/reviews")
def reviews(product_id: str, database: Session = Depends(get_db_session)) -> list[dict[str, object]]:
    return [{"id": item.id, "rating": item.rating, "title": item.title, "comment": item.comment, "created_at": item.created_at} for item in database.scalars(select(Review).where(Review.product_id == product_id).order_by(Review.created_at.desc()))]


@router.post("/products/{product_id}/reviews", status_code=201)
def create_review(product_id: str, payload: ReviewCreate, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> dict[str, str]:
    product = database.get(Product, product_id)
    delivered = database.scalar(select(OrderItem).join(Order, Order.id == OrderItem.order_id).where(Order.user_id == user.id, Order.status == "delivered", OrderItem.product_id == product_id))
    if not product or not delivered:
        raise HTTPException(status_code=422, detail="You can review this product only after delivery")
    if database.scalar(select(Review).where(Review.product_id == product_id, Review.user_id == user.id, Review.order_id == delivered.order_id)):
        raise HTTPException(status_code=409, detail="You already reviewed this purchase")
    review = Review(id=new_id("review"), product_id=product_id, user_id=user.id, order_id=delivered.order_id, **payload.model_dump())
    database.add(review)
    product.review_count += 1
    product.average_rating = database.scalar(select(func.avg(Review.rating)).where(Review.product_id == product_id)) or payload.rating
    database.commit()
    return {"id": review.id, "status": "created"}
