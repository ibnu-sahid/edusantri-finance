import datetime
from decimal import Decimal

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.types import Numeric
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, SoftDeleteMixin, TimestampMixin


class StudentMoneyMutation(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "student_money_mutations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    student_user_id: Mapped[int] = mapped_column(Integer, index=True)
    school_id: Mapped[int] = mapped_column(Integer, index=True)
    date: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    user_id: Mapped[int | None] = mapped_column(Integer)
    card_id: Mapped[str | None] = mapped_column(String(20))
    open: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    debit: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    credit: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    close: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    note: Mapped[str | None] = mapped_column(Text)
