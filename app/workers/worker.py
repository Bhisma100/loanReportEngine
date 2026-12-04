from concurrent.futures import ThreadPoolExecutor
import threading
from sqlalchemy import update,func

from app.workers.job_manager import claim_next_job
from app.database.connection import SessionLocal
from app.models.report_request import ReportRequest
from app.services.csv_generator import generate_loan_register_csv
from app.core.config import settings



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


def worker(worker_number: int,stop_event:threading.Event,poll_interval:int):

    worker_id = f"WORKER: {worker_number}"

    print(f"{worker_id} started and waiting for the job")

    while not stop_event.is_set():
        try:
            job = claim_next_job(worker_id)

            if job is None:
                # print(f"{worker_id}:No pending jobs found")
                # return
                stop_event.wait(poll_interval)
                continue

            print(f"{worker_id} claimed job the request id is {job['request_id']}")
            print(f"Report:{job['report_name']}")
            print(f"Parameter:{job['parameters']}")

            process_job(job)

            print(f"Process has finished:{worker_id}")
        except Exception as exc:

            print(f"{worker_id} encounter an error: {exc}")

            stop_event.wait(poll_interval)

    


def start_workers(worker_count:int = None,poll_interval:int=None):

    worker_count = settings.WORKER_COUNT or worker_count
    poll_interval = poll_interval if poll_interval is not None else settings.WORKER_POLL_INTERVAL_SECONDS

    stop_event = threading.Event()

    # with ThreadPoolExecutor(max_workers=worker_count,thread_name_prefix="ReportWorker") as executor:
    executor = ThreadPoolExecutor(max_workers=worker_count,thread_name_prefix="ReportWorker")

    print("=" * 50)
    print("LOAN REPORT WORKER ENGINE STARTED")
    print(f"Workers: {worker_count}")
    print(f"Polling interval: {poll_interval} seconds")
    print("=" * 50)

    try:
        for i in range(worker_count):
            executor.submit(worker,i+1,stop_event,poll_interval)

        stop_event.wait()    

    except KeyboardInterrupt:

        print("\nShutdown signal received")
    finally:
        print("Stopping workers....")

        stop_event.set()

        executor.shutdown(wait=True)

        print("All worker have stopped")

    # futures = [executor.submit(worker,i+1) for i in range(worker_count)]
    # for future in futures:
    #     future.result()

if __name__ == "__main__":

    start_workers(worker_count=2)