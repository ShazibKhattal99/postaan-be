from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from shopkart_api.api.dependencies import get_current_user, get_db_session, new_id
from shopkart_api.db.models import Address, User
from shopkart_api.schemas.api import AddressCreate, AddressResponse, ProfileUpdate, UserResponse

router = APIRouter()


@router.get("/profile", response_model=UserResponse)
def profile(user: User = Depends(get_current_user)) -> User:
    return user


@router.patch("/profile", response_model=UserResponse)
def update_profile(payload: ProfileUpdate, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> User:
    conflict = database.scalar(select(User).where(User.email == payload.email.lower(), User.id != user.id))
    if conflict:
        raise HTTPException(status_code=409, detail="Email is already registered")
    user.name = payload.name.strip()
    user.email = payload.email.lower()
    user.marketing = payload.marketing
    database.commit()
    database.refresh(user)
    return user


@router.get("/addresses", response_model=list[AddressResponse])
def addresses(user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> list[Address]:
    return list(database.scalars(select(Address).where(Address.user_id == user.id).order_by(Address.is_default.desc(), Address.id)))


@router.post("/addresses", response_model=AddressResponse, status_code=201)
def create_address(payload: AddressCreate, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> Address:
    existing = list(database.scalars(select(Address).where(Address.user_id == user.id)))
    if len(existing) >= 20:
        raise HTTPException(status_code=422, detail="You can save up to 20 addresses")
    if payload.is_default or not existing:
        database.execute(update(Address).where(Address.user_id == user.id).values(is_default=False))
    address = Address(id=new_id("address"), user_id=user.id, **payload.model_dump())
    database.add(address)
    database.commit()
    database.refresh(address)
    return address


@router.patch("/addresses/{address_id}", response_model=AddressResponse)
def update_address(address_id: str, payload: AddressCreate, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> Address:
    address = database.scalar(select(Address).where(Address.id == address_id, Address.user_id == user.id))
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    if payload.is_default:
        database.execute(update(Address).where(Address.user_id == user.id).values(is_default=False))
    for key, value in payload.model_dump().items():
        setattr(address, key, value)
    database.commit()
    database.refresh(address)
    return address


@router.delete("/addresses/{address_id}", status_code=204)
def delete_address(address_id: str, user: User = Depends(get_current_user), database: Session = Depends(get_db_session)) -> None:
    address = database.scalar(select(Address).where(Address.id == address_id, Address.user_id == user.id))
    if not address:
        raise HTTPException(status_code=404, detail="Address not found")
    database.delete(address)
    database.commit()
