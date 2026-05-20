from decimal import Decimal

from sqlalchemy import Integer, String, func
from sqlalchemy.types import Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TimestampMixin


class StudentMoney(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "student_money"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    student_user_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    school_id: Mapped[int] = mapped_column(Integer, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    x_limit: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    accumulation: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
