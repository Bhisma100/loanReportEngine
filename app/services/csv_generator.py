import csv
from datetime import date,datetime
from pathlib import Path

from sqlalchemy import text

from app.database.connection import engine,settings

def generate_loan_register_csv(request_id:int,parameters:dict):

    from_date = date.fromisoformat(parameters["from_date"])
    to_date = date.fromisoformat(parameters["to_date"])

    loan_status = parameters.get("loan_status")
    branch_id = parameters.get("branch_id")

    report_directory = Path(settings.REPORT_STORAGE_PATH)
    report_directory.mkdir(parents=True,exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    file_path = report_directory / (
        f"loan_register_{request_id}_{timestamp}"
    )

    chunk_size = settings.FETCH_CHUNK_SIZE

    query = text("""
        SELECT *
        FROM loan_report_db.get_loan_register(
            CAST(:from_date AS DATE),
            CAST(:to_date AS DATE),
            CAST(:loan_status AS VARCHAR),
            CAST(:branch_id AS BIGINT)
        )
    """)

    params = {
        "from_date": from_date,
        "to_date": to_date,
        "loan_status": loan_status,
        "branch_id": branch_id,
    }

    total_records = 0

    try:
        with engine.connect() as connection:

            connection = connection.execution_options(stream_results=True,yield_per=chunk_size)
            result = connection.execute(query,params)

            with open(file_path,mode="w",newline="",encoding="utf-8") as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(result.keys())

                while True:
                    rows = result.fetchmany(chunk_size)

                    if not rows:
                        break

                    writer.writerows(rows)
                    total_records += len(rows)

            result.close()
        return {
            "file_path": str(file_path.resolve()),
            "total_records": total_records
        }
    except Exception:
        file_path.unlink(missing_ok=True)
        raise