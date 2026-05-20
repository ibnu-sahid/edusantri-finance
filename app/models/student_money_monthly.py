import datetime
from decimal import Decimal

from sqlalchemy import Date, Integer
from sqlalchemy.types import Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TimestampMixin


class StudentMoneyMonthly(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "student_money_monthlies"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    student_user_id: Mapped[int] = mapped_column(Integer, index=True)
    school_id: Mapped[int] = mapped_column(Integer, index=True)
    date: Mapped[datetime.date] = mapped_column(Date)
    open: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    debit: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    credit: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    close: Mapped[Decimal] = mapped_column(Numeric(12, 2))
