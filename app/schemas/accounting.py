import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class AccountingCoaCreate(BaseModel):
    school_id: int
    code: str = Field(..., max_length=20)
    is_header: bool | None = None
    name: str = Field(..., max_length=50)
    parent_id: int | None = None
    type: str = Field(default="d", pattern=r"^[dc]$")


class AccountingCoaUpdate(BaseModel):
    name: str | None = Field(None, max_length=50)
    is_header: bool | None = None
    parent_id: int | None = None
    type: str | None = Field(None, pattern=r"^[dc]$")


class AccountingCoaResponse(BaseModel):
    id: int
    school_id: int
    code: str
    is_header: bool | None
    name: str
    parent_id: int | None
    type: str
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class AccountingJournalCreate(BaseModel):
    school_id: int
    accounting_coa_id: int
    type: str = Field(..., pattern=r"^[dc]$")
    amount: Decimal = Field(...)
    note: str | None = None


class AccountingJournalResponse(BaseModel):
    id: int
    group_id: int
    school_id: int
    date: datetime.datetime
    user_id: int | None
    accounting_coa_id: int
    type: str
    amount: Decimal
    note: str | None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)
