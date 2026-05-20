import datetime
from enum import Enum
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PaymentMethod(str, Enum):
    cash = "cash"
    transfer = "transfer"
    qris = "qris"
    virtual_account = "virtual_account"
    debit_card = "debit_card"
    auto_debit = "auto_debit"


class PaymentCreate(BaseModel):
    invoice_id: int
    amount_paid: Decimal = Field(...)
    payment_method: PaymentMethod
    reference_number: str | None = None
    notes: str | None = None


class PaymentUpdate(BaseModel):
    amount_paid: Decimal | None = Field(None)
    payment_method: PaymentMethod | None = None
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
