import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.types import Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin


class AccountingJournal(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "accounting_journals"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    group_id: Mapped[int] = mapped_column(Integer, index=True)
    school_id: Mapped[int] = mapped_column(Integer, index=True)
    date: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    user_id: Mapped[int | None] = mapped_column(Integer)
    accounting_coa_id: Mapped[int] = mapped_column(
        ForeignKey("accounting_coas.id", ondelete="RESTRICT"), index=True
    )
    type: Mapped[str] = mapped_column(String(1), comment="d = debit, c = credit")
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    note: Mapped[str | None] = mapped_column(Text)

    coa = relationship("AccountingCoa")
