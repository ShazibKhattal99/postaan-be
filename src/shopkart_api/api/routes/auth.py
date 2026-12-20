from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import get_db_session, new_id
from shopkart_api.db.models import User
from shopkart_api.schemas.api import AuthResponse, LoginRequest, SignupRequest, UserResponse
from shopkart_api.security.tokens import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth")


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest, database: Session = Depends(get_db_session)) -> AuthResponse:
    if database.scalar(select(User).where((User.email == payload.email.lower()) | (User.phone == payload.phone))):
        raise HTTPException(status_code=409, detail="Email or phone is already registered")
    user = User(id=new_id("user"), name=payload.name.strip(), email=payload.email.lower(), phone=payload.phone, password_hash=hash_password(payload.password), marketing=payload.marketing)
    database.add(user)
    database.commit()
    database.refresh(user)
    return AuthResponse(access_token=create_access_token(user.id, user.role), user=UserResponse.model_validate(user))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, database: Session = Depends(get_db_session)) -> AuthResponse:
    user = database.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return AuthResponse(access_token=create_access_token(user.id, user.role), user=UserResponse.model_validate(user))
