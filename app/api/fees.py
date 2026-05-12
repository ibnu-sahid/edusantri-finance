from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AdminUser
from app.db.session import get_db
from app.models import Fee
from app.schemas import FeeCreate, FeeUpdate, FeeResponse

router = APIRouter()


@router.get("/", response_model=list[FeeResponse])
async def list_fees(
    skip: int = 0,
    limit: int = 100,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Fee).offset(skip).limit(limit)
    if is_active is not None:
        stmt = stmt.where(Fee.is_active == is_active)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/", response_model=FeeResponse, status_code=status.HTTP_201_CREATED)
async def create_fee(
    fee_in: FeeCreate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    fee = Fee(**fee_in.model_dump())
    db.add(fee)
    await db.commit()
    await db.refresh(fee)
    return fee


@router.get("/{fee_id}", response_model=FeeResponse)
async def get_fee(
    fee_id: int,
    db: AsyncSession = Depends(get_db),
):
    fee = await db.get(Fee, fee_id)
    if not fee:
        raise HTTPException(status_code=404, detail="Fee not found")
    return fee


@router.put("/{fee_id}", response_model=FeeResponse)
async def update_fee(
    fee_id: int,
    fee_in: FeeUpdate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    fee = await db.get(Fee, fee_id)
    if not fee:
        raise HTTPException(status_code=404, detail="Fee not found")
    update_data = fee_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(fee, field, value)
    await db.commit()
    await db.refresh(fee)
    return fee


@router.delete("/{fee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_fee(
    fee_id: int,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    fee = await db.get(Fee, fee_id)
    if not fee:
        raise HTTPException(status_code=404, detail="Fee not found")
    await db.delete(fee)
    await db.commit()
