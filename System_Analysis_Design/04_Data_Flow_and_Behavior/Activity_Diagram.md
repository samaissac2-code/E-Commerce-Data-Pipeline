# 3.3 Activity Diagram

## 1. End-to-End ETL Workflow Activity Diagram

This Activity Diagram models the complete ETL workflow across standalone preparation, the Airflow DAG (`ecommerce_medallion_pipeline`), and post-DAG Gold warehouse validation, including all decision branches, `[SKIP]` fallback behavior, retry handling, and failure paths.

```mermaid
flowchart TD
    START(["Start Pipeline Cycle"]) --> EXT_STEP["[Standalone] Run extract.ipynb\nFetch 6 GitHub CSVs + DummyJSON API"]
    EXT_STEP --> RAW_LAND["Save 7 CSVs to data/raw/"]
    RAW_LAND --> AF_TRIG["Airflow DAG Triggered (@daily or Manual)"]

    AF_TRIG --> CHK_RAW["Task 1: check_raw_files_status()\nVerify 6 REQUIRED_RAW_FILES"]
    CHK_RAW --> DEC_RAW{"All 6 raw\nfiles present?"}

    DEC_RAW -- "No (has_all_raw = False)" --> SKIP_PATH["Tasks 2-6 log [SKIP]\nBypass DB & Transform tasks"]
    SKIP_PATH --> DQ_TASK

    DEC_RAW -- "Yes (has_all_raw = True)" --> CONN_TASK["Task 2: test_connection()\nConnect to Azure SQL via pyodbc"]
    CONN_TASK --> DEC_CONN{"Connection\nsucceeded?"}
    DEC_CONN -- "No" --> ERR_CONN["Log connection failure"]
    ERR_CONN --> RETRY_CHK

    DEC_CONN -- "Yes" --> LOAD_B["Task 3: load_bronze()\nVerify empty bronze.* & fast_executemany INSERT"]
    LOAD_B --> DEC_LOAD{"Insert\nsucceeded?"}
    DEC_LOAD -- "No (e.g. non-empty table)" --> ROLLBACK_B["conn.rollback() & log_error()"]
    ROLLBACK_B --> RETRY_CHK

    DEC_LOAD -- "Yes" --> VAL_B["Task 4: validate_bronze()\nCompare CSV counts vs bronze.* counts"]
    VAL_B --> DEC_VB{"Row counts\nmatch?"}
    DEC_VB -- "No" --> LOG_VB_ERR["Log [FAIL] row count mismatch"]
    LOG_VB_ERR --> TRANS_TASK
    DEC_VB -- "Yes" --> TRANS_TASK["Task 5: transform_data()\nClean CRM/ERP data & assert PK/FK integrity"]

    TRANS_TASK --> DEC_TR{"Assertions\npassed?"}
    DEC_TR -- "No (AssertionError)" --> RETRY_CHK
    DEC_TR -- "Yes" --> VAL_S["Task 6: validate_silver()\nCheck NULL & duplicate keys on silver.*"]

    VAL_S --> DQ_TASK["Task 7: check_local_data_quality()\nRun check_data.py on raw & processed CSVs"]
    DQ_TASK --> GOLD_STEP["[Manual SQL] Execute build_gold.sql\n& gold_relationship_validation.sql"]
    GOLD_STEP --> END_OK(["End: Pipeline Completed Successfully"])

    RETRY_CHK{"Airflow retries\n< 2 remaining?"}
    RETRY_CHK -- "Yes" --> WAIT_RETRY["Wait retry_delay (2 min) & Retry Task"]
    WAIT_RETRY --> AF_TRIG
    RETRY_CHK -- "No" --> END_FAIL(["End: Pipeline Failed"])
```

---

## 2. Key Workflow Paths Explained

1. **Normal Success Path**: Extraction (`extract.ipynb`) → Raw file verification → Azure SQL connectivity check → Bronze bulk load & row-count validation → Pandas cleaning/transformation & assertion checks → Silver key validation → Local CSV quality audit (`check_data.py`) → Manual Gold Star Schema build (`build_gold.sql`).
2. **Safe Fallback Path (`[SKIP]`)**: Explicitly built into [dags/ecommerce_pipeline_dag.py](../../dags/ecommerce_pipeline_dag.py) so container runs without the 6 `REQUIRED_RAW_FILES` in `/opt/airflow/project/data/raw` (the current repository state) skip Tasks 2–6 cleanly without failing `check_local_data_quality`. Note also that unattended Docker execution of Tasks 2–4 and 6 requires migrating from `ActiveDirectoryInteractive` to `project/db_config.py` with Linux ODBC drivers.
3. **Failure & Retry Path**: Exceptions raised to Airflow trigger up to `2` automatic retries with a `2-minute` delay (`default_args` in `ecommerce_pipeline_dag.py`). Note that `load_bronze.py` and `validate_bronze.py` currently catch exceptions internally and log to `logs/pipeline.log` rather than re-raising, which is flagged in our Testing & Architecture deliverables as an error-propagation improvement item.
