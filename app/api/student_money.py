from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func as sa_func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AdminUser, CurrentUser, get_current_user
from app.db.session import get_db
from app.models import StudentMoney, StudentMoneyMutation, StudentMoneyMonthly
from app.schemas import (
    StudentMoneyCreate, StudentMoneyUpdate, StudentMoneyResponse,
    StudentMoneyMutationCreate, StudentMoneyMutationResponse,
)
from app.broker import publish_event

router = APIRouter()


@router.get("/", response_model=list[StudentMoneyResponse])
async def list_wallets(
    skip: int = 0,
    limit: int = 100,
    school_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    stmt = (
        select(StudentMoney)
        .where(StudentMoney.deleted_at.is_(None))
        .offset(skip)
        .limit(limit)
    )
    if school_id:
        stmt = stmt.where(StudentMoney.school_id == school_id)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/", response_model=StudentMoneyResponse, status_code=status.HTTP_201_CREATED)
async def create_wallet(
    wallet_in: StudentMoneyCreate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(
        select(StudentMoney).where(StudentMoney.student_user_id == wallet_in.student_user_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Wallet for this student already exists")

    wallet = StudentMoney(**wallet_in.model_dump())
    db.add(wallet)
    await db.commit()
    await db.refresh(wallet)

    await publish_event("wallet.created", {
        "wallet_id": wallet.id,
        "student_user_id": wallet.student_user_id,
        "amount": str(wallet.amount),
    })

    return wallet


@router.get("/{student_user_id}", response_model=StudentMoneyResponse)
async def get_wallet(
    student_user_id: int,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    result = await db.execute(
        select(StudentMoney).where(
            StudentMoney.student_user_id == student_user_id,
            StudentMoney.deleted_at.is_(None),
        )
    )
    wallet = result.scalar_one_or_none()
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    return wallet


@router.put("/{student_user_id}", response_model=StudentMoneyResponse)
async def update_wallet(
    student_user_id: int,
    wallet_in: StudentMoneyUpdate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(StudentMoney).where(
            StudentMoney.student_user_id == student_user_id,
            StudentMoney.deleted_at.is_(None),
        )
    )
    wallet = result.scalar_one_or_none()
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")

    update_data = wallet_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(wallet, field, value)

    await db.commit()
    await db.refresh(wallet)
    return wallet


@router.get("/{student_user_id}/mutations", response_model=list[StudentMoneyMutationResponse])
async def list_mutations(
    student_user_id: int,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    result = await db.execute(
        select(StudentMoneyMutation)
        .where(
            StudentMoneyMutation.student_user_id == student_user_id,
            StudentMoneyMutation.deleted_at.is_(None),
        )
        .order_by(StudentMoneyMutation.date.desc())
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


@router.post("/{student_user_id}/mutations", response_model=StudentMoneyMutationResponse, status_code=status.HTTP_201_CREATED)
async def create_mutation(
    student_user_id: int,
    mutation_in: StudentMoneyMutationCreate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(StudentMoney).where(
            StudentMoney.student_user_id == student_user_id,
            StudentMoney.deleted_at.is_(None),
        )
    )
    wallet = result.scalar_one_or_none()
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")

    # Validate amounts
    if mutation_in.debit <= 0 and mutation_in.credit <= 0:
        raise HTTPException(status_code=400, detail="debit or credit must be positive")

    # Calculate running balance
    open_balance = wallet.amount
    if mutation_in.debit > 0:
        wallet.amount += mutation_in.debit
        wallet.accumulation += mutation_in.debit
    if mutation_in.credit > 0:
        if wallet.amount < mutation_in.credit:
            raise HTTPException(status_code=400, detail="Insufficient balance")
        wallet.amount -= mutation_in.credit
    close_balance = wallet.amount

    mutation = StudentMoneyMutation(
        student_user_id=student_user_id,
        school_id=mutation_in.school_id,
        user_id=mutation_in.user_id,
        card_id=mutation_in.card_id,
        open=open_balance,
        debit=mutation_in.debit,
        credit=mutation_in.credit,
        close=close_balance,
        note=mutation_in.note,
    )
    db.add(mutation)
    await db.commit()
    await db.refresh(mutation)

    await publish_event("wallet.mutation.created", {
        "mutation_id": mutation.id,
        "student_user_id": student_user_id,
        "debit": str(mutation.debit),
        "credit": str(mutation.credit),
        "balance": str(wallet.amount),
    })

    return mutation
