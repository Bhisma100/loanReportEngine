from fastapi import APIRouter,HTTPException,Depends,status
from sqlalchemy.orm import Session

from app.database.connection import get_db

from app.schemas.report import ReportRequestResponse,CreateReportRequest,LoanReportFilters
from app.services.report_service import create_report_request

router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)

@router.post("/", response_model=ReportRequestResponse, status_code=status.HTTP_201_CREATED)
def submit_report(request: CreateReportRequest, db: Session = Depends(get_db)):

    try:

        report = create_report_request(db, request)
        return report
    
    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Something went wrong , unable to create report request"
        ) from e