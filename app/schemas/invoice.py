import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class InvoiceBase(BaseModel):
    student_user_id: str
    fee_id: int
    amount_due: Decimal = Field(..., decimal_places=2)
    due_date: datetime.date
    period_start: datetime.date | None = None
    period_end: datetime.date | None = None


class InvoiceCreate(InvoiceBase):
    pass


class InvoiceUpdate(BaseModel):
    status: str | None = Field(None, description="pending, paid, overdue, cancelled")
    amount_due: Decimal | None = None
    due_date: datetime.date | None = None


class InvoiceResponse(InvoiceBase):
    id: int
    status: str
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
