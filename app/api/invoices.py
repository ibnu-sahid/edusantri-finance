from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import AdminUser
from app.core.auth_client import verify_user_exists
from app.db.session import get_db
from app.models import Invoice, Fee
from app.schemas import InvoiceCreate, InvoiceUpdate, InvoiceResponse

router = APIRouter()
bearer_scheme = HTTPBearer(auto_error=True)


@router.get("/", response_model=list[InvoiceResponse])
async def list_invoices(
    skip: int = 0,
    limit: int = 100,
    student_user_id: str | None = None,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Invoice).offset(skip).limit(limit)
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
    return invoice


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db),
):
    invoice = await db.get(Invoice, invoice_id)
    if not invoice:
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
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    update_data = invoice_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(invoice, field, value)
    await db.commit()
    await db.refresh(invoice)
    return invoice
