import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class StudentMoneyCreate(BaseModel):
    student_user_id: int
    school_id: int
    amount: Decimal = Field(default=Decimal("0"))
    x_limit: Decimal = Field(default=Decimal("0"))


class StudentMoneyUpdate(BaseModel):
    x_limit: Decimal | None = Field(None)


class StudentMoneyResponse(BaseModel):
    id: int
    student_user_id: int
    school_id: int
    amount: Decimal
    x_limit: Decimal
    accumulation: Decimal
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class StudentMoneyMutationCreate(BaseModel):
    student_user_id: int
    school_id: int
    user_id: int | None = None
    card_id: str | None = None
    debit: Decimal = Field(default=Decimal("0"))
    credit: Decimal = Field(default=Decimal("0"))
    note: str | None = None


class StudentMoneyMutationResponse(BaseModel):
    id: int
    student_user_id: int
    school_id: int
    date: datetime.datetime
    user_id: int | None
    card_id: str | None
    open: Decimal
    debit: Decimal
    credit: Decimal
    close: Decimal
    note: str | None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
