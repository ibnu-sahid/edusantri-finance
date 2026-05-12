from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class FeeBase(BaseModel):
    name: str
    amount: Decimal = Field(..., decimal_places=2)
    period: str = Field(..., description="monthly, quarterly, annual, one_time")
    description: str | None = None
    is_active: bool = True


class FeeCreate(FeeBase):
    pass


class FeeUpdate(BaseModel):
    name: str | None = None
    amount: Decimal | None = None
    period: str | None = None
    description: str | None = None
    is_active: bool | None = None


class FeeResponse(FeeBase):
    id: int

    model_config = ConfigDict(from_attributes=True)
