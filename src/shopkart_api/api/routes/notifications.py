from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import get_current_user, get_db_session
from shopkart_api.db.models import Notification, User
from shopkart_api.schemas.api import NotificationResponse

router = APIRouter(prefix="/notifications")


@router.get("", response_model=list[NotificationResponse])
def list_notifications(user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> list[Notification]:
    return list(database.scalars(select(Notification).where((Notification.user_id == user.id) | (Notification.audience == "all")).order_by(Notification.created_at.desc()).limit(100)))


@router.post("/{notification_id}/read", response_model=NotificationResponse)
def mark_read(notification_id: str, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> Notification:
    notification = database.scalar(select(Notification).where(Notification.id == notification_id, Notification.user_id == user.id))
    if not notification:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.is_read = True
    database.commit()
    database.refresh(notification)
    return notification
