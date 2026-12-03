from fastapi import FastAPI, HTTPException

from app.core.config import settings
from app.database.connection import engine
from app.api.report import router as report_router

from sqlalchemy import text

app = FastAPI(title=settings.APP_NAME)

app.include_router(report_router,prefix="/api/v1")


@app.get("/health")
def health_check():

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status":"healthy",
            "database":"connected"
        }
    except Exception:

        return {
            "status":"unhealthy",
            "database":"disconnected"
        }