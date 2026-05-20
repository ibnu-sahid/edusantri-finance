from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AdminUser, get_current_user
from app.core.auth_client import verify_user_exists
from app.db.session import get_db
from app.models import Invoice, Fee
from app.schemas import InvoiceCreate, InvoiceUpdate, InvoiceResponse
from app.broker import publish_event

router = APIRouter()
bearer_scheme = HTTPBearer(auto_error=True)


@router.get("/", response_model=list[InvoiceResponse])
async def list_invoices(
    skip: int = 0,
    limit: int = 100,
    student_user_id: int | None = None,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    stmt = (
        select(Invoice)
        .where(Invoice.deleted_at.is_(None))
        .offset(skip)
        .limit(limit)
    )
    if student_user_id:
        stmt = stmt.where(Invoice.student_user_id == student_user_id)
    if status:
        stmt = stmt.where(Invoice.status == status)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    invoice_in: InvoiceCreate,
    admin: AdminUser,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    db: AsyncSession = Depends(get_db),
):
    fee = await db.get(Fee, invoice_in.fee_id)
    if not fee:
        raise HTTPException(status_code=400, detail="Fee not found")
    await verify_user_exists(invoice_in.student_user_id, token=credentials.credentials)

    invoice = Invoice(**invoice_in.model_dump())
    db.add(invoice)
    await db.commit()
    await db.refresh(invoice)

    await publish_event("invoice.created", {
        "invoice_id": invoice.id,
        "student_user_id": invoice.student_user_id,
        "fee_id": invoice.fee_id,
        "amount_due": str(invoice.amount_due),
        "due_date": str(invoice.due_date),
        "status": invoice.status,
    })

    return invoice


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    invoice = await db.get(Invoice, invoice_id)
    if not invoice or invoice.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice


@router.put("/{invoice_id}", response_model=InvoiceResponse)
async def update_invoice(
    invoice_id: int,
    invoice_in: InvoiceUpdate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    invoice = await db.get(Invoice, invoice_id)
    if not invoice or invoice.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    update_data = invoice_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(invoice, field, value)
    await db.commit()
    await db.refresh(invoice)

    await publish_event("invoice.updated", {
        "invoice_id": invoice.id,
        "status": invoice.status,
    })

    return invoice


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_invoice(
    invoice_id: int,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    invoice = await db.get(Invoice, invoice_id)
    if not invoice or invoice.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    invoice.soft_delete()
    await db.commit()

    await publish_event("invoice.deleted", {"invoice_id": invoice_id})


@router.post("/mark-overdue", status_code=status.HTTP_200_OK)
async def mark_overdue_invoices(
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    today = date.today()
    stmt = (
        select(Invoice)
        .where(
            Invoice.deleted_at.is_(None),
            Invoice.due_date < today,
            Invoice.status.in_(["pending", "partial"]),
        )
    )
    result = await db.execute(stmt)
    overdue = result.scalars().all()

    count = 0
    for inv in overdue:
        inv.status = "overdue"
        count += 1

    if count:
        await db.commit()
        await publish_event("invoice.bulk_overdue", {"count": count, "date": str(today)})

    return {"marked_overdue": count, "date": str(today)}
