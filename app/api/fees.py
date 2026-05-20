from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AdminUser, get_current_user
from app.db.session import get_db
from app.models import Fee
from app.schemas import FeeCreate, FeeUpdate, FeeResponse
from app.broker import publish_event

router = APIRouter()


@router.get("/", response_model=list[FeeResponse])
async def list_fees(
    skip: int = 0,
    limit: int = 100,
    is_active: bool | None = None,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    stmt = (
        select(Fee)
        .where(Fee.deleted_at.is_(None))
        .offset(skip)
        .limit(limit)
    )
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

    await publish_event("fee.created", {
        "fee_id": fee.id,
        "name": fee.name,
        "amount": str(fee.amount),
        "period": fee.period,
    })

    return fee


@router.get("/{fee_id}", response_model=FeeResponse)
async def get_fee(
    fee_id: int,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    fee = await db.get(Fee, fee_id)
    if not fee or fee.deleted_at is not None:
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
    if not fee or fee.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Fee not found")
    update_data = fee_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(fee, field, value)
    await db.commit()
    await db.refresh(fee)

    await publish_event("fee.updated", {
        "fee_id": fee.id,
        "name": fee.name,
    })

    return fee


@router.delete("/{fee_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_fee(
    fee_id: int,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    fee = await db.get(Fee, fee_id)
    if not fee or fee.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Fee not found")
    fee.soft_delete()
    await db.commit()

    await publish_event("fee.deleted", {"fee_id": fee_id})
