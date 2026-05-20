import datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, String, Integer, func
from sqlalchemy.types import Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin


class Invoice(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    student_user_id: Mapped[int] = mapped_column(Integer, index=True)
    fee_id: Mapped[int] = mapped_column(
        ForeignKey("fees.id", ondelete="RESTRICT"), index=True
    )
    amount_due: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    due_date: Mapped[datetime.date] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    period_start: Mapped[datetime.date | None] = mapped_column(Date)
    period_end: Mapped[datetime.date | None] = mapped_column(Date)

    fee = relationship("Fee", back_populates="invoices")
    payments = relationship("Payment", back_populates="invoice", cascade="all, delete-orphan")
