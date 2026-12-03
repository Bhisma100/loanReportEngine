from sqlalchemy.orm import Session

from app.models.report_request import ReportRequest
from app.schemas.report import CreateReportRequest


def create_report_request(db:Session,request:CreateReportRequest):

    report = ReportRequest(
        report_name = request.report_name,
        parameters = request.filters.model_dump(
            mode="json"
        ),
        requested_by = request.requested_by,
        status = "PENDING"
    )

    db.add(report)

    db.commit()

    db.refresh(report)

    return report