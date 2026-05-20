from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AdminUser, get_current_user
from app.db.session import get_db
from app.models import AccountingCoa, AccountingJournal
from app.schemas import (
    AccountingCoaCreate, AccountingCoaUpdate, AccountingCoaResponse,
    AccountingJournalCreate, AccountingJournalResponse,
)

router = APIRouter()


# ── Chart of Accounts ──────────────────────────────────────


@router.get("/coas", response_model=list[AccountingCoaResponse])
async def list_coas(
    school_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    stmt = select(AccountingCoa).where(AccountingCoa.deleted_at.is_(None))
    if school_id:
        stmt = stmt.where(AccountingCoa.school_id == school_id)
    stmt = stmt.order_by(AccountingCoa.code)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/coas", response_model=AccountingCoaResponse, status_code=status.HTTP_201_CREATED)
async def create_coa(
    coa_in: AccountingCoaCreate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    coa = AccountingCoa(**coa_in.model_dump())
    db.add(coa)
    await db.commit()
    await db.refresh(coa)
    return coa


@router.get("/coas/{coa_id}", response_model=AccountingCoaResponse)
async def get_coa(
    coa_id: int,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    coa = await db.get(AccountingCoa, coa_id)
    if not coa or coa.deleted_at is not None:
        raise HTTPException(status_code=404, detail="COA not found")
    return coa


@router.put("/coas/{coa_id}", response_model=AccountingCoaResponse)
async def update_coa(
    coa_id: int,
    coa_in: AccountingCoaUpdate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    coa = await db.get(AccountingCoa, coa_id)
    if not coa or coa.deleted_at is not None:
        raise HTTPException(status_code=404, detail="COA not found")
    update_data = coa_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(coa, field, value)
    await db.commit()
    await db.refresh(coa)
    return coa


@router.delete("/coas/{coa_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_coa(
    coa_id: int,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    coa = await db.get(AccountingCoa, coa_id)
    if not coa or coa.deleted_at is not None:
        raise HTTPException(status_code=404, detail="COA not found")
    coa.soft_delete()
    await db.commit()


# ── General Journal ─────────────────────────────────────────


@router.get("/journals", response_model=list[AccountingJournalResponse])
async def list_journals(
    skip: int = 0,
    limit: int = 100,
    school_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    stmt = (
        select(AccountingJournal)
        .where(AccountingJournal.deleted_at.is_(None))
        .order_by(AccountingJournal.date.desc())
        .offset(skip)
        .limit(limit)
    )
    if school_id:
        stmt = stmt.where(AccountingJournal.school_id == school_id)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/journals", response_model=AccountingJournalResponse, status_code=status.HTTP_201_CREATED)
async def create_journal(
    journal_in: AccountingJournalCreate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    coa = await db.get(AccountingCoa, journal_in.accounting_coa_id)
    if not coa:
        raise HTTPException(status_code=400, detail="COA not found")

    # Get next group_id
    result = await db.execute(select(func.coalesce(func.max(AccountingJournal.group_id), 0)))
    next_group = result.scalar() + 1

    journal = AccountingJournal(
        group_id=next_group,
        school_id=journal_in.school_id,
        accounting_coa_id=journal_in.accounting_coa_id,
        type=journal_in.type,
        amount=journal_in.amount,
        note=journal_in.note,
    )
    db.add(journal)
    await db.commit()
    await db.refresh(journal)
    return journal
