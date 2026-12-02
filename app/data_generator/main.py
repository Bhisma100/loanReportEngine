import random
import time

from datetime import date, timedelta
from decimal import Decimal
from app.core.config import settings

from faker import Faker

from sqlalchemy import (
    MetaData,
    Table,
    insert,
    select,
    func
)

from app.database.connection import engine
from app.data_generator.config import GeneratorConfig


fake = Faker("en_IN")
config = GeneratorConfig()

rng = random.Random(config.RANDOM_SEED)
fake.seed_instance(config.RANDOM_SEED)


STATES = {
    "Delhi": ["New Delhi", "Dwarka", "Rohini"],
    "Uttar Pradesh": ["Lucknow", "Kanpur", "Varanasi"],
    "Bihar": ["Patna", "Gaya", "Muzaffarpur"],
    "Rajasthan": ["Jaipur", "Jodhpur", "Udaipur"],
    "Madhya Pradesh": ["Bhopal", "Indore", "Gwalior"],
    "Haryana": ["Gurugram", "Faridabad", "Rohtak"],
    "West Bengal": ["Kolkata", "Howrah", "Durgapur"],
    "Maharashtra": ["Mumbai", "Pune", "Nagpur"],
}


def get_tables():

    metadata = MetaData(
        schema=settings.DATABASE_SCHEMA
    )

    branches = Table(
        "branches", metadata, autoload_with=engine
    )

    customers = Table(
        "customers", metadata, autoload_with=engine
    )

    loans = Table(
        "customer_loans", metadata, autoload_with=engine
    )

    installments = Table(
        "loan_installments", metadata, autoload_with=engine
    )

    return branches, customers, loans, installments


def insert_returning_ids(connection, table, rows, id_column):

    statement = insert(table).returning(
        table.c[id_column],
        sort_by_parameter_order=True
    )

    return connection.execute(
        statement, rows
    ).scalars().all()


def validate_empty_tables(tables):

    with engine.connect() as connection:

        for table in tables:

            count = connection.execute(
                select(func.count()).select_from(table)
            ).scalar_one()

            if count > 0:
                raise RuntimeError(
                    f"Table '{table.name}' is not empty. "
                    "Use an empty database for initial generation."
                )



def generate_branches(branch_table):

    print("\nGenerating branches...")

    rows = []

    for i in range(config.TOTAL_BRANCHES):

        state = rng.choice(list(STATES.keys()))
        city = rng.choice(STATES[state])

        rows.append({
            "branch_name": f"{city} Branch {i + 1}",
            "state": state,
            "city": city
        })

    with engine.begin() as connection:

        branch_ids = insert_returning_ids(
            connection,
            branch_table,
            rows,
            "branch_id"
        )

    print(f"Generated {len(branch_ids):,} branches")

    return branch_ids



def generate_customers(customer_table, branch_ids):

    print("\nGenerating customers...")

    customer_ids = []

    for start in range(
        0,
        config.TOTAL_CUSTOMERS,
        config.CUSTOMER_BATCH_SIZE
    ):

        batch_count = min(
            config.CUSTOMER_BATCH_SIZE,
            config.TOTAL_CUSTOMERS - start
        )

        rows = []

        for _ in range(batch_count):

            rows.append({
                "customer_name": fake.name(),
                "mobile_number": fake.numerify(
                    text="9#########"
                ),
                "branch_id": rng.choice(branch_ids)
            })

        with engine.begin() as connection:

            ids = insert_returning_ids(
                connection,
                customer_table,
                rows,
                "customer_id"
            )

        customer_ids.extend(ids)

        print(
            f"Customers generated: "
            f"{len(customer_ids):,}/{config.TOTAL_CUSTOMERS:,}"
        )

    return customer_ids




def generate_loan_record(customer_id, today):

    loan_status = rng.choices(
        ["ACTIVE", "CLOSED", "OVERDUE", "DEFAULTED"],
        weights=[45, 35, 15, 5]
    )[0]

    start_date = date(2018, 1, 1)

    if loan_status == "CLOSED":
        end_date = today - timedelta(days=300)

    elif loan_status in ("OVERDUE", "DEFAULTED"):
        end_date = today - timedelta(days=90)

    else:
        end_date = today

    total_days = (end_date - start_date).days

    disbursement_date = (
        start_date + timedelta(
            days=rng.randint(0, max(0, total_days))
        )
    )

    maturity_date = disbursement_date + timedelta(days=300)

    closure_date = (
        maturity_date if loan_status == "CLOSED" else None
    )

    loan_amount = Decimal(
        rng.randrange(5000, 150001)
    ).quantize(Decimal("0.01"))

    interest_rate = Decimal(
        str(round(rng.uniform(8, 24), 2))
    )

    return {
        "customer_id": customer_id,
        "loan_amount": loan_amount,
        "interest_rate": interest_rate,
        "disbursement_date": disbursement_date,
        "maturity_date": maturity_date,
        "closure_date": closure_date,
        "loan_status": loan_status
    }



def generate_installment_records(
    loan_id,
    loan,
    today
):

    records = []

    loan_amount = loan["loan_amount"]

    due_amount = (
        loan_amount / config.INSTALLMENTS_PER_LOAN
    ).quantize(Decimal("0.01"))

    loan_status = loan["loan_status"]

    disbursement_date = loan["disbursement_date"]


    overdue_from = rng.randint(1, 10)

    for installment_no in range(
        1,
        config.INSTALLMENTS_PER_LOAN + 1
    ):

        due_date = (
            disbursement_date
            + timedelta(days=30 * installment_no)
        )

        status = "PENDING"
        paid_amount = Decimal("0.00")
        payment_date = None

        if loan_status == "CLOSED":

            status = "PAID"
            paid_amount = due_amount
            payment_date = due_date

        elif due_date > today:

            status = "PENDING"

        elif loan_status == "ACTIVE":

            status = "PAID"
            paid_amount = due_amount
            payment_date = due_date

        elif loan_status == "OVERDUE":

            if installment_no >= overdue_from:

                if rng.random() < 0.10:
                    status = "PARTIAL"
                    paid_amount = (
                        due_amount * Decimal("0.40")
                    ).quantize(Decimal("0.01"))
                    payment_date = today

                else:
                    status = "OVERDUE"

            else:

                status = "PAID"
                paid_amount = due_amount
                payment_date = due_date

        elif loan_status == "DEFAULTED":

            if installment_no >= overdue_from:

                status = "OVERDUE"

            else:

                status = "PAID"
                paid_amount = due_amount
                payment_date = due_date

        records.append({
            "loan_id": loan_id,
            "installment_number": installment_no,
            "due_date": due_date,
            "due_amount": due_amount,
            "paid_amount": paid_amount,
            "payment_date": payment_date,
            "status": status
        })

    return records


def generate_loans(loan_table, installment_table, customer_ids):

    print("\nGenerating loans and installments...")

    today = date.today()

    total_installments = 0

    for start in range(
        0,
        config.TOTAL_LOANS,
        config.LOAN_BATCH_SIZE
    ):

        batch_count = min(
            config.LOAN_BATCH_SIZE,
            config.TOTAL_LOANS - start
        )

        loan_rows = []

        for _ in range(batch_count):

            customer_id = rng.choice(customer_ids)

            loan = generate_loan_record(
                customer_id,
                today
            )

            loan_rows.append(loan)

        installment_rows = []

        with engine.begin() as connection:

            loan_ids = insert_returning_ids(
                connection,
                loan_table,
                loan_rows,
                "loan_id"
            )

            if len(loan_ids) != len(loan_rows):
                raise RuntimeError("Loan ID count mismatch")

            for loan_id, loan in zip(loan_ids, loan_rows):

                records = generate_installment_records(
                    loan_id,
                    loan,
                    today
                )

                installment_rows.extend(records)

            connection.execute(
                insert(installment_table),
                installment_rows
            )

        total_installments += len(installment_rows)

        print(
            f"Loans generated: "
            f"{start + batch_count:,}/{config.TOTAL_LOANS:,} | "
            f"Installments: {total_installments:,}"
        )


def main():

    start_time = time.perf_counter()

    print("=" * 55)
    print("LOAN REPORT ENGINE - DATA GENERATOR")
    print("=" * 55)

    tables = get_tables()

    validate_empty_tables(tables)

    branch_table, customer_table, loan_table, installment_table = tables

    branch_ids = generate_branches(branch_table)

    customer_ids = generate_customers(
        customer_table,
        branch_ids
    )

    generate_loans(
        loan_table,
        installment_table,
        customer_ids
    )

    elapsed = time.perf_counter() - start_time

    print("\n" + "=" * 55)
    print("DATA GENERATION COMPLETED")
    print(f"Execution time: {elapsed:.2f} seconds")
    print("=" * 55)


if __name__ == "__main__":
    main()