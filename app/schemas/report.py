from datetime import date,datetime
from typing import Literal

from pydantic import BaseModel,Field,model_validator

LoanStatus = Literal[
    "ACTIVE",
    "CLOSED",
    "OVERDUE",
    "DEFAULTED"
]

class LoanReportFilters(BaseModel):

    from_date: date
    to_date: date

    loan_status: LoanStatus | None = None

    branch_id: int | None = Field(default=None,gt=0)

    @classmethod
    @model_validator(mode="after")
    def validate_dates(self):
        if self.from_date > self.to_date:
            raise ValueError(
                "from date cannot be greater than to_date"
            )
        return self

class CreateReportRequest(BaseModel):

    report_name : Literal["loan_register"] = "loan_register"
    requested_by : str | None = None
    filters:LoanReportFilters

class ReportRequestResponse(BaseModel):

    request_id: int
    report_name: str
    status: str
    created_at: datetime | None = None
