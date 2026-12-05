# 3.4 State Diagram

## 1. ETL Pipeline Execution Lifecycle State Diagram

This `stateDiagram-v2` models the execution states of an **`ecommerce_medallion_pipeline` DAG run** adjusted accurately to the actual Airflow implementation in [dags/ecommerce_pipeline_dag.py](../../dags/ecommerce_pipeline_dag.py), while explicitly noting external standalone states (`Extracting`, `GoldBuilding`). Note that in the current repository state (`data/raw/` absent), the DAG transitions through `SkippedRawSteps`; full DB execution inside Docker additionally requires non-interactive auth (`project/db_config.py`).

```mermaid
stateDiagram-v2
    [*] --> Idle : DAG paused or awaiting @daily schedule

    Idle --> Running : Scheduled @daily trigger or manual UI trigger
    Idle --> Extracting : [Manual] Data Engineer runs extract.ipynb
    Extracting --> Idle : Raw CSVs saved to data/raw/

    state Running {
        [*] --> CheckingRawFiles : check_raw_files_status()
        CheckingRawFiles --> TestingConnection : has_all_raw == True
        CheckingRawFiles --> SkippedRawSteps : has_all_raw == False [SKIP]

        TestingConnection --> LoadingBronze : test_connection.py OK
        LoadingBronze --> ValidatingBronze : load_bronze.py OK
        ValidatingBronze --> Transforming : validate_bronze.py OK
        Transforming --> ValidatingSilver : transform.py assertions OK
        ValidatingSilver --> QualityChecking : validate_silver.py OK

        SkippedRawSteps --> QualityChecking : check_local_data_quality()
        QualityChecking --> [*] : check_data.py finished
    }

    Running --> Completed : All DAG tasks exit 0
    Running --> Retrying : Uncaught task exception (retries <= 2)
    Retrying --> Running : After 2-minute retry_delay
    Retrying --> Failed : Retries exhausted (> 2)

    Completed --> GoldBuilding : [Manual] Run build_gold.sql
    GoldBuilding --> Completed : gold.* validated
    Failed --> Idle : Operator clears failed task
    Completed --> Idle : Ready for next @daily cycle
```

---

## 2. State Mapping vs. Proposal States

| Proposal State | Actual Pipeline Equivalent | Implementation Notes |
| :--- | :--- | :--- |
| **Idle** | DAG Scheduled / Queued | Awaits `@daily` cron tick (`catchup=False`) or manual trigger in Airflow UI. |
| **Extracting** | External / Pre-DAG | Performed manually in `extract.ipynb` before the DAG runs (not a DAG task yet). |
| **Running** | Active DAG Run | Encompasses all 7 `@task` nodes inside `ecommerce_medallion_pipeline`. |
| **Validating** | `ValidatingBronze` / `ValidatingSilver` | Performed at two checkpoints (`validate_bronze.py` and `validate_silver.py`). |
| **Transforming** | `Transforming` | `transform.py` generates `dim_customer.csv`, `dim_product.csv`, `fact_sales.csv`. |
| **Loading** | `LoadingBronze` (DAG) + `GoldBuilding` (Manual) | Bronze load runs in DAG; Gold load (`build_gold.sql`) and `incremental_load.py` run outside DAG. |
| **Quality Checking** | `QualityChecking` | `check_data.py` runs in Task 7 (`check_local_data_quality`). |
| **Retrying** | `up_for_retry` (Airflow) | Configured via `retries=2`, `retry_delay=timedelta(minutes=2)`. |
| **Completed / Failed** | `success` / `failed` (Airflow) | Persisted in PostgreSQL 15 Airflow metadata DB. |
