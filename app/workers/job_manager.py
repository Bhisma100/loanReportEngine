from sqlalchemy import select,func
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal  
from app.models.report_request import ReportRequest


def claim_next_job(worker_id:str):

    with SessionLocal() as db:

        with db.begin():
            statement = (select(ReportRequest).where(ReportRequest.status=="PENDING")
                         .order_by(ReportRequest.created_at,ReportRequest.request_id)
                         .limit(1)
                         .with_for_update(skip_locked=True)
                         )

            job = db.execute(statement).scalar_one_or_none()

            if job is None:
                return None

            job.status = "PROCESSING"
            job.started_at = func.now()

            claimed_job = {
                "request_id":job.request_id,
                "report_name":job.report_name,
                "parameters":job.parameters,
                "requested_by":job.requested_by,
                "worker_id":worker_id
            }

        return claimed_job