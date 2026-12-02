from dataclasses import dataclass


from dataclasses import dataclass


@dataclass(frozen=True)
class GeneratorConfig:

    TOTAL_BRANCHES: int = 500
    TOTAL_CUSTOMERS: int = 100_000
    TOTAL_LOANS: int = 500_000

    INSTALLMENTS_PER_LOAN: int = 10

    CUSTOMER_BATCH_SIZE: int = 10_000
    LOAN_BATCH_SIZE: int = 2_000

    RANDOM_SEED: int = 42