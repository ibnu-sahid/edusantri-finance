from app.api.fees import router as fees_router
from app.api.invoices import router as invoices_router
from app.api.payments import router as payments_router
from app.api.student_money import router as student_money_router
from app.api.accounting import router as accounting_router
__all__ = [
    "fees_router", "invoices_router", "payments_router",
    "student_money_router", "accounting_router",
]
