from datetime import datetime

from sqlalchemy import (BigInteger,String,Integer,Text,DateTime,func)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped,mapped_column

from app.models.base import Base
from app.core.config import settings

class ReportRequest(Base):
    __tablename__= "report_requests"

    __table_args__= {
        "schema":settings.DATABASE_SCHEMA
    }

    request_id:Mapped[int] = mapped_column(BigInteger,primary_key=True)
    report_name:Mapped[str] = mapped_column(String(100),nullable=False)
    parameters:Mapped[dict] = mapped_column(JSONB,nullable=False)
    status: Mapped[str] = mapped_column(String(20),nullable=False,server_default='pending')
    requested_by:Mapped[str|None] = mapped_column(String(100),nullable=True)
    file_path:Mapped[str|None] = mapped_column(Text,nullable=True)
    total_records: Mapped[int] = mapped_column(BigInteger,default=0,server_default="0")
    error_message:Mapped[str|None] = mapped_column(Text,nullable=False)
    retry_count:Mapped[int] = mapped_column(Integer,default=0,server_default="0")
    created_at:Mapped[datetime] = mapped_column(DateTime,server_default=func.now())
    started_at: Mapped[datetime | None] = mapped_column(DateTime,nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime,nullable=True)


