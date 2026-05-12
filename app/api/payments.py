from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import CurrentUser, AdminUser
from app.db.session import get_db
from app.models import Payment, Invoice
from app.schemas import PaymentCreate, PaymentResponse

router = APIRouter()


@router.get("/", response_model=list[PaymentResponse])
async def list_payments(
    skip: int = 0,
    limit: int = 100,
    invoice_id: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Payment).offset(skip).limit(limit)
    if invoice_id:
        stmt = stmt.where(Payment.invoice_id == invoice_id)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
async def create_payment(
    payment_in: PaymentCreate,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
):
    invoice = await db.get(Invoice, payment_in.invoice_id)
    if not invoice:
        raise HTTPException(status_code=400, detail="Invoice not found")
    if invoice.status == "paid":
        raise HTTPException(status_code=400, detail="Invoice already paid")
    if invoice.status == "cancelled":
        raise HTTPException(status_code=400, detail="Cannot pay cancelled invoice")

    payment = Payment(
        invoice_id=payment_in.invoice_id,
        amount_paid=payment_in.amount_paid,
        payment_method=payment_in.payment_method,
        reference_number=payment_in.reference_number,
        notes=payment_in.notes,
        created_by=current_user.get("sub"),
    )
    db.add(payment)

    total_paid_result = await db.execute(
        select(Payment).where(Payment.invoice_id == payment_in.invoice_id)
    )
    total_paid = sum((p.amount_paid for p in total_paid_result.scalars().all()), Decimal("0"))
    total_paid += payment_in.amount_paid

    if total_paid >= invoice.amount_due:
        invoice.status = "paid"
    else:
        invoice.status = "partial"

    await db.commit()
    await db.refresh(payment)
    return payment


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
):
    payment = await db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment
