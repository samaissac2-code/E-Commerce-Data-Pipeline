# 1.5 Use Case Diagram & Descriptions

## 1. Actors Identified

Strictly aligned with the actual system boundaries and stakeholders:
1. **Data Engineer** (Primary Human Actor): Triggers manual scripts (`extract.ipynb`, `incremental_load.py`, `build_gold.sql`), runs/monitors the Airflow DAG (`ecommerce_medallion_pipeline`), inspects `logs/pipeline.log`, and reviews data quality reports.
2. **Apache Airflow Scheduler** (System Actor): Automated time-based orchestrator (`@daily`) that triggers DAG tasks, manages retries (`retries=2`), and records task execution state.
3. **Business Analyst** (Secondary Human Actor): Connects Power BI Desktop (`ECommerce_Gold_Model.pbix`) to the Gold Star Schema (`gold.fact_sales`, `gold.dim_customers`, `gold.dim_products`, `gold.dim_date`) to build and view analytical reports.
4. **External Data Sources** (External System Actor): GitHub raw CSV repository (`DataWithBaraa/sql-data-warehouse-project`) and `DummyJSON` REST API (`https://dummyjson.com/products`) supplying raw data.

---

## 2. Use Case Diagram

> **Diagram Note**: Mermaid does not provide a dedicated UML Use Case oval glyph; standard Mermaid `flowchart LR` is used with rounded/stadium nodes to represent use cases and clear actor-to-use-case associations, distinguishing `[Implemented]`, `[Partially Implemented]`, and `[Proposed]` triggers.

```mermaid
flowchart LR
    DE(["Data Engineer"])
    SCHED(["Airflow Scheduler\n(@daily)"])
    BA(["Business Analyst"])
    EXT(["External Data Sources\n(GitHub CSVs & DummyJSON API)"])

    subgraph SYS ["E-Commerce Data Integration & Analytics Pipeline"]
        UC1(["UC-01: Extract Data\n[Standalone Notebook]"])
        UC2(["UC-02: Validate Data\n[Bronze / Silver DB]"])
        UC3(["UC-03: Clean & Transform Data\n[transform.py]"])
        UC4(["UC-04: Load Data\n[Bronze / Incremental / Gold]"])
        UC5(["UC-05: Run ETL Pipeline\n[Airflow DAG]"])
        UC6(["UC-06: Monitor Pipeline Execution\n[Airflow Web UI]"])
        UC7(["UC-07: View Logs\n[pipeline.log & Airflow]"])
        UC8(["UC-08: Perform Data Quality Checks\n[check_data.py & Gold SQL]"])
        UC9(["UC-09: Generate Analytical Reports\n[Power BI Gold Model]"])
    end

    DE --> UC1
    DE --> UC4
    DE --> UC5
    DE --> UC6
    DE --> UC7
    DE --> UC8

    SCHED --> UC5
    UC5 -.->|includes| UC2
    UC5 -.->|includes| UC3
    UC5 -.->|includes| UC4
    UC5 -.->|includes| UC8

    UC1 <--> EXT
    BA --> UC9
    UC9 -.->|depends on| UC4
```

### Diagram Explanation
* **Orchestrated Scope (`UC-05`)**: The Airflow DAG `ecommerce_medallion_pipeline` currently orchestrates connection testing, Bronze loading (`UC-04`), Bronze validation (`UC-02`), Pandas transformation (`UC-03`), Silver validation (`UC-02`), and local data quality checks (`UC-08`).
* **Standalone / Manual Scope**: Raw extraction (`UC-01` via `extract.ipynb`), incremental Bronze loading (`UC-04` via `incremental_load.py`), and Gold Star Schema SQL execution (`UC-04` via `build_gold.sql`) are invoked manually outside the current DAG.
* **Analytics (`UC-09`)**: The Business Analyst interacts solely with the curated Gold layer via Power BI Desktop.

---

## 3. Detailed Use Case Descriptions

### UC-01: Extract Data
* **Status**: `[Implemented]` *(Standalone Notebook: `extract.ipynb` inside [extract.zip](../../extract.zip))*
* **Primary Actor**: Data Engineer | **Secondary Actor**: External Data Sources (GitHub, DummyJSON API)
* **Preconditions**: Internet connectivity and Python environment with `pandas` and `requests`.
* **Main Flow**:
  1. Data Engineer executes `extract.ipynb`.
  2. System creates `data/raw/` directory if absent.
  3. System fetches 6 CSV files via `pd.read_csv(url)` (`crm_cust_info`, `crm_prd_info`, `crm_sales_details`, `erp_cust_az12`, `erp_loc_a101`, `erp_px_cat_g1v2`) and saves them locally.
  4. System sends HTTP `GET` request to `https://dummyjson.com/products`, parses JSON `["products"]`, and saves `data/raw/products_api.csv` (`30` rows, `22` columns).
* **Alternate / Exception Flows**: Network failure or HTTP error aborts notebook cell execution (no retry/timeout wrapper currently implemented).
* **Postconditions**: 7 raw CSV files exist in `data/raw/`.

### UC-02: Validate Data
* **Status**: `[Implemented]` ([validate_bronze.py](../../validate_bronze.py), [validate_silver.py](../../validate_silver.py); executed by DAG from `project/`)
* **Primary Actor**: Airflow Scheduler / Data Engineer
* **Preconditions**: Target `bronze.*` or `silver.*` tables exist in Azure SQL (`ECommerceDataWarehouse`) and raw CSVs exist in `data/raw/` (for Bronze validation).
* **Main Flow**:
  1. **Bronze Validation**: Connects via `pyodbc`, reads each of the 6 raw CSVs, compares `len(df)` against `SELECT COUNT(*) FROM bronze.<table>`, logs `[PASS]` or `[FAIL]` to `logs/pipeline.log`.
  2. **Silver Validation**: Queries each of the 6 `silver.*` tables for total rows, `NULL` candidate primary keys, and duplicate key groups (`GROUP BY ... HAVING COUNT(*) > 1`), printing `[PASS]` or `[WARNING]`.
* **Exception Flows**: Connection timeout or missing CSV logs an error via `log_error()` and prints failure details.
* **Postconditions**: Validation results recorded in stdout and `logs/pipeline.log`.

### UC-03: Clean and Transform Data
* **Status**: `[Implemented]` ([project/transform.py](../../project/transform.py))
* **Primary Actor**: Airflow Scheduler / Data Engineer
* **Preconditions**: All 6 CRM and ERP CSV files exist in `data/raw/`.
* **Main Flow**:
  1. System cleans customer data (drops 4 null `cst_id`, deduplicates 6 rows, strips whitespace, strips `NAS` and `-` prefixes, maps gender, nullifies 16 future `BDATE`, standardizes `CNTRY`, merges CRM+ERP+Location).
  2. System cleans product data (fills null `prd_cost` with `0`, maps `prd_line`, splits `cat_code` & `product_key`, recalculates `prd_end_dt`, retains current versions only (`295` rows), joins `erp_px_cat_g1v2`).
  3. System cleans sales data (parses `%Y%m%d` dates, recalculates inconsistent `sls_sales` and missing/non-positive `sls_price`, retains all `60,398` rows).
  4. System runs 5 built-in `assert` checks (key uniqueness, referential integrity, non-null sales/price) and writes `dim_customer.csv`, `dim_product.csv`, and `fact_sales.csv` to `data/processed/`.
* **Exception Flows**: Failed `assert` raises `AssertionError` and aborts execution before completion.
* **Postconditions**: 3 clean processed CSV files saved in `data/processed/`.

### UC-04: Load Data
* **Status**: `[Partially Implemented]` ([project/load_bronze.py](../../project/load_bronze.py), [incremental_load.py](../../incremental_load.py), [build_gold.sql](../../build_gold.sql))
* **Primary Actor**: Data Engineer / Airflow Scheduler
* **Preconditions**: Target schemas/tables created in Azure SQL; source CSVs or `silver.*` tables populated.
* **Main Flow**:
  1. **Initial Bronze Load (`load_bronze.py`)**: Checks target table is empty (`existing_rows == 0`), bulk-inserts rows using `cursor.fast_executemany = True`, commits transaction, logs row count.
  2. **Incremental Bronze Load (`incremental_load.py`)**: Validates `data/incremental/*.csv` schema against `INFORMATION_SCHEMA.COLUMNS`, diffs composite keys against existing `bronze.*` rows, inserts only new records.
  3. **Gold Warehouse Load (`build_gold.sql`)**: Creates `gold.dim_customers`, `gold.dim_products`, `gold.dim_date`, `gold.fact_sales` if absent, repairs malformed dates (`SO64339`, `SO65340`, `OUTER APPLY`), and inserts transformed records from `silver.*`. *(Note: Silver population script is missing from repository.)*
* **Exception Flows**: Non-empty Bronze table raises exception and triggers `conn.rollback()`; schema/key violation in incremental load aborts transaction.
* **Postconditions**: Azure SQL Bronze or Gold tables updated.

### UC-05: Run ETL Pipeline
* **Status**: `[Partially Implemented]` ([dags/ecommerce_pipeline_dag.py](../../dags/ecommerce_pipeline_dag.py))
* **Primary Actor**: Airflow Scheduler (automatic `@daily`) or Data Engineer (manual trigger in Airflow UI)
* **Preconditions**: Docker Compose stack (`postgres`, `airflow-webserver`, `airflow-scheduler`) running and DAG unpaused.
* **Main Flow**:
  1. `check_raw_files_status` checks the 6 `REQUIRED_RAW_FILES` (`crm_cust_info.csv`, `crm_prd_info.csv`, `crm_sales_details.csv`, `erp_cust_az12.csv`, `erp_loc_a101.csv`, `erp_px_cat_g1v2.csv`) in `/opt/airflow/project/data/raw` (note: `products_api.csv` is not checked by the DAG).
  2. If present, executes `project/test_connection.py` → `project/load_bronze.py` → `project/validate_bronze.py` → `project/transform.py` → `project/validate_silver.py` → `project/check_data.py`.
  3. If missing (which is the current repository state, since `data/raw` is not committed), tasks `test_connection` through `validate_silver` log `[SKIP]` and return cleanly; `check_local_data_quality` still runs.
  4. **Docker Auth Limitation**: Even when raw files are staged, database tasks hardcode `Authentication=ActiveDirectoryInteractive` and will block unattended Docker execution until refactored to `project/db_config.py` + Linux ODBC drivers.
* **Exception Flows**: Task exception triggers up to `2` Airflow retries (`retry_delay=2 minutes`).
* **Postconditions**: DAG run transitions to `success` or `failed`.

### UC-06: Monitor Pipeline Execution
* **Status**: `[Implemented]` *(via Airflow UI in [docker-compose.yaml](../../docker-compose.yaml) port `8080`)*
* **Primary Actor**: Data Engineer
* **Preconditions**: `airflow-webserver` healthy on `http://localhost:8080`; user authenticated (`airflow`/`airflow`).
* **Main Flow**:
  1. Data Engineer opens Airflow Web UI (`http://localhost:8080`).
  2. Views `ecommerce_medallion_pipeline` Grid/Graph view, task durations, retry counts, and run statuses (`success`, `running`, `failed`, `up_for_retry`).
* **Postconditions**: Engineer identifies pipeline status or failing task.

### UC-07: View Logs
* **Status**: `[Implemented]` ([logging_config.py](../../logging_config.py), [logs/pipeline.log](../../logs/pipeline.log))
* **Primary Actor**: Data Engineer
* **Preconditions**: At least one script or DAG execution has occurred.
* **Main Flow**:
  1. Engineer inspects `logs/pipeline.log` locally or task logs inside the Airflow Web UI (`./logs:/opt/airflow/logs`).
  2. Reviews timestamped entries (`YYYY-MM-DD HH:MM:SS | LEVEL | message`) including row counts, missing-value warnings, and ODBC error tracebacks.
* **Postconditions**: Root cause of warnings or failures is identified.

### UC-08: Perform Data Quality Checks
* **Status**: `[Implemented]` ([check_data.py](../../check_data.py), [gold_validation.sql](../../gold_validation.sql), [gold_relationship_validation.sql](../../gold_relationship_validation.sql))
* **Primary Actor**: Data Engineer / Airflow Scheduler
* **Preconditions**: Raw/processed CSVs exist locally (`check_data.py`) or Gold tables exist in Azure SQL (`gold_*.sql`).
* **Main Flow**:
  1. `check_data.py` checks 7 raw CSVs (row count parity, nulls, duplicates), 3 processed Gold CSVs, PK uniqueness (`cst_id`, `product_key`), and referential integrity (`sls_cust_id`, `sls_prd_key`).
  2. Gold SQL scripts verify row counts, check for `NULL` surrogate keys (`customer_key`, `product_key`), validate `dim_date` joins (`order_date_key`, `shipping_date_key`, `due_date_key`), and confirm dimension PK uniqueness.
* **Postconditions**: Quality verdicts (`PASSED` / `WARNING` / `FAILED`) printed and logged.

### UC-09: Generate Analytical Reports
* **Status**: `[Partially Implemented]` ([ECommerce_Gold_Model.pbix](../../ECommerce_Gold_Model.pbix))
* **Primary Actor**: Business Analyst
* **Preconditions**: Azure SQL Gold Star Schema populated (`gold.dim_customers`, `gold.dim_products`, `gold.dim_date`, `gold.fact_sales`); Power BI Desktop installed.
* **Main Flow**:
  1. Business Analyst opens `ECommerce_Gold_Model.pbix` and refreshes data from Azure SQL Gold tables.
  2. *(Proposed/Pending)* Builds interactive KPI cards, sales trend charts, and category/country breakdowns on `Page 1` using the 4-table Star Schema model (`[Not Implemented / Proposed]`).
* **Postconditions**: Analytical insights shared with stakeholders.
