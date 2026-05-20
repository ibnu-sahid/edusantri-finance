from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import (
    fees_router, invoices_router, payments_router,
    student_money_router, accounting_router,
)
from app.broker import setup_rabbitmq, close_rabbitmq
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await setup_rabbitmq()
    yield
    await close_rabbitmq()
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    description="EduSantri Finance Service — Payment, tuition, and financial management.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(fees_router, prefix="/api/v1/fees", tags=["Fees"])
app.include_router(invoices_router, prefix="/api/v1/invoices", tags=["Invoices"])
app.include_router(payments_router, prefix="/api/v1/payments", tags=["Payments"])
app.include_router(student_money_router, prefix="/api/v1/student-money", tags=["Student Money"])
app.include_router(accounting_router, prefix="/api/v1/accounting", tags=["Accounting"])


@app.get("/health", tags=["Health"])
async def health_check():
    return JSONResponse(
        content={"status": "ok", "service": settings.APP_NAME, "version": "1.0.0"}
    )


@app.get("/", include_in_schema=False)
async def root():
    return JSONResponse(
        content={
            "service": settings.APP_NAME,
            "docs": "/docs",
            "health": "/health",
        }
    )
