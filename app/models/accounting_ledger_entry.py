import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.types import Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin


class AccountingLedgerEntry(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "accounting_ledger_entries"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    school_id: Mapped[int] = mapped_column(Integer, index=True)
    date: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    accounting_coa_id: Mapped[int] = mapped_column(
        ForeignKey("accounting_coas.id", ondelete="RESTRICT"), index=True
    )
    user_id: Mapped[int | None] = mapped_column(Integer)
    open: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    debit: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    credit: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    close: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    note: Mapped[str | None] = mapped_column(Text)

    coa = relationship("AccountingCoa")
