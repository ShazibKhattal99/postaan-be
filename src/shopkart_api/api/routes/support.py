from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import get_current_user, get_db_session, new_id
from shopkart_api.db.models import Complaint, User
from shopkart_api.schemas.api import ComplaintCreate

router = APIRouter(prefix="/support")


@router.post("/complaints", status_code=201)
def create_complaint(payload: ComplaintCreate, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> dict[str, str]:
    complaint = Complaint(id=new_id("complaint"), user_id=user.id, **payload.model_dump())
    database.add(complaint)
    database.commit()
    return {"id": complaint.id, "status": complaint.status}
