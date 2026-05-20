from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, SoftDeleteMixin, TimestampMixin


class AccountingCoa(Base, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "accounting_coas"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    school_id: Mapped[int] = mapped_column(Integer, index=True)
    code: Mapped[str] = mapped_column(String(20))
    is_header: Mapped[bool | None] = mapped_column(Boolean, default=None)
    name: Mapped[str] = mapped_column(String(50))
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("accounting_coas.id", ondelete="SET NULL"), index=True
    )
    type: Mapped[str] = mapped_column(
        String(1), default="d", comment="d = debit, c = credit"
    )

    parent = relationship("AccountingCoa", remote_side="AccountingCoa.id", back_populates="children")
    children = relationship("AccountingCoa", back_populates="parent", cascade="all, delete-orphan")
