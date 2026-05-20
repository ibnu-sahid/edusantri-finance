from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AdminUser, CurrentUser, get_current_user
from app.db.session import get_db
from app.models import Payment, Invoice
from app.schemas import PaymentCreate, PaymentUpdate, PaymentResponse
from app.broker import publish_event

router = APIRouter()


@router.get("/", response_model=list[PaymentResponse])
async def list_payments(
    skip: int = 0,
    limit: int = 100,
    invoice_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    stmt = (
        select(Payment)
        .where(Payment.deleted_at.is_(None))
        .offset(skip)
        .limit(limit)
    )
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
        payment_method=payment_in.payment_method.value,
        reference_number=payment_in.reference_number,
        notes=payment_in.notes,
        created_by=current_user.get("sub"),
    )
    db.add(payment)

    total_paid_result = await db.execute(
        select(Payment).where(Payment.invoice_id == payment_in.invoice_id)
    )
    total_paid = sum(
        (p.amount_paid for p in total_paid_result.scalars().all()), Decimal("0")
    )
    total_paid += payment_in.amount_paid

    if total_paid >= invoice.amount_due:
        invoice.status = "paid"
    else:
        invoice.status = "partial"

    await db.commit()
    await db.refresh(payment)

    await publish_event("payment.created", {
        "payment_id": payment.id,
        "invoice_id": payment.invoice_id,
        "amount_paid": str(payment.amount_paid),
        "payment_method": payment.payment_method,
        "created_by": payment.created_by,
        "invoice_status": invoice.status,
    })

    return payment


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: int,
    db: AsyncSession = Depends(get_db),
    _auth: dict = Depends(get_current_user),
):
    payment = await db.get(Payment, payment_id)
    if not payment or payment.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Payment not found")
    return payment


@router.put("/{payment_id}", response_model=PaymentResponse)
async def update_payment(
    payment_id: int,
    payment_in: PaymentUpdate,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    payment = await db.get(Payment, payment_id)
    if not payment or payment.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Payment not found")

    update_data = payment_in.model_dump(exclude_unset=True)
    if "payment_method" in update_data and update_data["payment_method"] is not None:
        update_data["payment_method"] = update_data["payment_method"].value
    for field, value in update_data.items():
        setattr(payment, field, value)

    await db.commit()
    await db.refresh(payment)

    await publish_event("payment.updated", {
        "payment_id": payment.id,
        "invoice_id": payment.invoice_id,
        "amount_paid": str(payment.amount_paid),
    })

    return payment


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def soft_delete_payment(
    payment_id: int,
    admin: AdminUser,
    db: AsyncSession = Depends(get_db),
):
    payment = await db.get(Payment, payment_id)
    if not payment or payment.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Payment not found")

    payment.soft_delete()
    await db.commit()

    await publish_event("payment.deleted", {"payment_id": payment_id})
