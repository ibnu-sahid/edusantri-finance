import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentCreate(BaseModel):
    invoice_id: int
    amount_paid: Decimal = Field(..., decimal_places=2)
    payment_method: str = Field(..., description="cash, transfer, etc.")
    reference_number: str | None = None
    notes: str | None = None


class PaymentResponse(BaseModel):
    id: int
    invoice_id: int
    amount_paid: Decimal
    payment_date: datetime.datetime
    payment_method: str
    reference_number: str | None
    notes: str | None
    created_by: str | None

    model_config = ConfigDict(from_attributes=True)
