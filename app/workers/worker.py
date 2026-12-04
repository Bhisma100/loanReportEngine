from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import update,func

from app.workers.job_manager import claim_next_job
from app.database.connection import SessionLocal
from app.models.report_request import ReportRequest
from app.services.csv_generator import generate_loan_register_csv



def update_job_status(request_id:int,status:str,file_path:str=None,total_records:int=0,error_message:str=None):
    
    with SessionLocal.begin() as db:
        statement = update(ReportRequest) \
                    .where(ReportRequest.request_id == request_id) \
                    .values(
                         status = status,
                         file_path = file_path,
                         total_records = total_records,
                         error_message = error_message,
                         completed_at = func.now()
                    )
        db.execute(statement)

def process_job(job:dict):

    request_id = job["request_id"]

    try:
        print(f"Processing job {request_id}")

        if job["report_name"] != "loan_register":
            raise ValueError(
                f"unsupported report: {job['report_name']}"
            )

        result = generate_loan_register_csv(request_id,job["parameters"])

        update_job_status(
            request_id=request_id,
            status="COMPLETED",
            file_path=result["file_path"],
            total_records=result["total_records"]
        )

        print(f"Job {request_id} completed sucessfully")
        print(f"File: {result["file_path"]}")
        print(f"Records : {result["total_records"]}")

    except Exception as exc:
        print(f"Job {request_id} failed: {exc}")

        try:
            update_job_status(
                request_id=request_id,
                status="FAILED",
                error_message=str(exc)[:2000]
            )
        except Exception as update_exc:
            print(
                f"Could not update failure status for job"
                f"{request_id}: {update_exc}"
            )


def worker(worker_number: int):

    worker_id = f"WORKER-{worker_number}"

    print(f"{worker_id} started")

    job = claim_next_job(worker_id)

    if job is None:
        print(f"{worker_id}:No pending jobs found")
        return

    print(f"{worker_id} claimed job the request id is {job['request_id']}")
    print(f"Report:{job['report_name']}")
    print(f"Parameter:{job['parameters']}")

    process_job(job)

    print(f"Process has finished:{worker_id}")

    


def start_workers(worker_count:int = 2):

    with ThreadPoolExecutor(max_workers=worker_count,thread_name_prefix="ReportWorker") as executor:

        futures = [executor.submit(worker,i+1) for i in range(worker_count)]

        for future in futures:
            future.result()

if __name__ == "__main__":

    start_workers(worker_count=2)