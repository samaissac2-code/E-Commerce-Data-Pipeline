# 1.8 Software Architecture & 5.4 Integration Architecture

## 1. Architectural Style & Justification

The **E-Commerce Data Integration & Analytics Pipeline** implements a **Hybrid Medallion Batch ETL/ELT Architecture** (`Bronze` → `Silver` → `Gold`) orchestrated by a **DAG-Based Workflow Scheduler (Apache Airflow)**.

### Why This Architecture Fits the Project
1. **Progressive Data Refinement (Medallion Pattern)**:
   * **Bronze** preserves raw CRM/ERP extracts verbatim in Azure SQL (`bronze.*`) for auditability and replay.
   * **Silver** represents conformed, validated intermediate structures (`silver.*` in Azure SQL and cleaned Pandas transformations in `transform.py`).
   * **Gold** delivers a business-ready **Star Schema** (`gold.dim_customers`, `gold.dim_products`, `gold.dim_date`, `gold.fact_sales`) optimized for analytical queries and Power BI reporting.
2. **Separation of Ingestion, Validation, Transformation, and Serving**: Modular Python scripts (`load_bronze.py`, `validate_bronze.py`, `transform.py`, `validate_silver.py`, `check_data.py`) and T-SQL ELT scripts (`build_gold.sql`) allow independent debugging and validation gates between stages.
3. **Why Not Microservices or Streaming?** E-commerce CRM/ERP source extracts arrive as batch CSV snapshots and daily REST API pulls (`@daily` schedule). A lightweight batch Medallion pipeline avoids unnecessary streaming infrastructure complexity (Kafka/Spark) while cleanly supporting `60,398+` sales transactions.

---

## 2. Eight-Layer Architectural Breakdown

### Layer 1: Data Sources Layer `[Implemented]`
* **CRM System Extracts** (GitHub CSVs via `extract.ipynb`): `crm_cust_info.csv` (`18,494` rows), `crm_prd_info.csv` (`397` rows), `crm_sales_details.csv` (`60,398` rows).
* **ERP System Extracts** (GitHub CSVs via `extract.ipynb`): `erp_cust_az12.csv` (`18,484` rows), `erp_loc_a101.csv` (`18,484` rows), `erp_px_cat_g1v2.csv` (`37` rows).
* **External REST API** (`https://dummyjson.com/products` via `extract.ipynb`): `products_api.csv` (`30` rows, `22` attributes).
* **Incremental Delta Drop** (`data/incremental/*.csv` used by `incremental_load.py`).

### Layer 2: Extraction Layer `[Implemented]` *(Standalone)*
* **Mechanism**: Jupyter Notebook `extract.ipynb` (archived in [extract.zip](../../extract.zip)) uses `pandas.read_csv(url)` for the 6 CSV sources and `requests.get(api_url)` + `pd.DataFrame(data["products"])` for the DummyJSON API, landing 7 CSVs into `data/raw/`.
* **Gap**: Not yet converted to a standalone `.py` script or scheduled task inside `ecommerce_pipeline_dag.py`.

### Layer 3: Validation and Cleaning Layer `[Implemented]`
* **Pre- & Post-Load CSV Auditing (`check_data.py`)**: Checks expected row counts, missing values, and duplicate rows across all 7 raw CSVs and 3 processed Gold CSVs.
* **Bronze Parity Validation (`validate_bronze.py`)**: Compares row counts between `data/raw/*.csv` and `bronze.*` in Azure SQL.
* **Silver Key Validation (`validate_silver.py`)**: Verifies `NULL` key count `= 0` and duplicate key count `= 0` across all 6 `silver.*` tables.
* **Pandas Cleaning (`transform.py`)**: Strips whitespace, drops null `cst_id`, deduplicates customers, removes `NAS`/`-` prefixes, standardizes gender/countries, nullifies future birth dates, fixes product `prd_end_dt`, and repairs `sls_sales`/`sls_price`.

### Layer 4: Transformation Layer `[Partially Implemented]`
* **Local Dimensional Transformation (`transform.py`)**: Merges CRM + ERP customer/location datasets into `dim_customer.csv`, filters active product versions + category attributes into `dim_product.csv`, and normalizes sales dates/metrics into `fact_sales.csv` inside `data/processed/`.
* **Warehouse ELT Transformation (`build_gold.sql`)**: Joins `silver.*` tables in Azure SQL, assigns `IDENTITY(1,1)` surrogate keys, repairs order dates (`SO64339`, `SO65340`, `OUTER APPLY`), generates `gold.dim_date`, and populates `gold.fact_sales`.
* **Gap**: No script inside this repository handles the `bronze.*` → `silver.*` Azure SQL transformation load (`table_silver (1).sql` and `validate_silver.py` exist, while `test_logging.py` only simulates Silver logging).

### Layer 5: Database / Data Warehouse Layer `[Implemented]`
* **Azure SQL Data Warehouse (`ECommerceDataWarehouse` on `depi-ecommerce-server-2026.database.windows.net`)**:
  * `bronze` schema (6 raw staging tables)
  * `silver` schema (6 staged tables)
  * `gold` schema (4 Star Schema tables: `dim_customers`, `dim_products`, `dim_date`, `fact_sales`)
* **PostgreSQL 15 (`postgres:15` Docker container)**: Hosts Apache Airflow metadata tables (`AIRFLOW__DATABASE__SQL_ALCHEMY_CONN`).

### Layer 6: Orchestration Layer `[Partially Implemented]`
* **Apache Airflow 2.10.2 (`LocalExecutor`)** in Docker Compose ([docker-compose.yaml](../../docker-compose.yaml) & [dags/ecommerce_pipeline_dag.py](../../dags/ecommerce_pipeline_dag.py)):
  * Mounts `./project` to `/opt/airflow/project` and executes **only** `project/test_connection.py`, `project/load_bronze.py`, `project/validate_bronze.py`, `project/transform.py`, `project/validate_silver.py`, and `project/check_data.py` daily (`@daily`), checking the 6 `REQUIRED_RAW_FILES` in `/opt/airflow/project/data/raw` and triggering a `[SKIP]` fallback when raw CSVs are absent (the current repository state).
  * **Root vs. `project/` Divergence**: Root `load_bronze.py` and `transform.py` hardcode Windows paths (`D:\DEPI_project\data\...`), whereas `project/load_bronze.py` and `project/transform.py` use relative `BASE_DIR` paths.
  * **Gaps**: `extract.ipynb`, `incremental_load.py`, `build_gold.sql`, `gold_*.sql`, and `test_logging.py` are not invoked by the DAG; `project/db_config.py` is unused; and database scripts hardcode `Authentication=ActiveDirectoryInteractive`, which blocks unattended execution inside headless Docker containers until refactored to `project/db_config.py` + Linux ODBC Driver 17/18.

### Layer 7: Logging and Monitoring Layer `[Partially Implemented]`
* **File Logging (`logging_config.py`)**: Writes structured `timestamp | level | message` entries to `logs/pipeline.log` (relative to working directory).
* **Airflow Webserver UI (`http://localhost:8080`)**: Monitors DAG runs, task states, retries, and container task logs.
* **Gaps**: `transform.py` prints to stdout instead of writing to `logging_config.py`, and `project/check_data.py` configures its own file handler targeting `project/logs/pipeline.log` (`BASE_DIR / "logs"`) rather than root `./logs/pipeline.log`.

### Layer 8: Analytics Layer `[Partially Implemented]`
* **Power BI Desktop (`ECommerce_Gold_Model.pbix`)**: Connects to the 4 Gold tables (`gold dim_customers`, `gold dim_products`, `gold dim_date`, `gold fact_sales`). Currently holds the data model layout (`DiagramLayout`) and an empty `Page 1` report canvas awaiting visual KPIs/charts.

---

## 3. Section 5.4 Integration Architecture

The table and flow below describe exactly how components communicate in the current codebase:

| Source Component | Target Component | Protocol / Interface | Data Format / Mechanism | Status |
| :--- | :--- | :--- | :--- | :--- |
| **GitHub Raw & DummyJSON API** | `extract.ipynb` | HTTPS (`pandas.read_csv`, `requests.get`) | CSV text & JSON payload → `data/raw/*.csv` | `[Implemented]` |
| **Airflow Scheduler / TaskFlow** | Python ETL Scripts | In-process `runpy.run_path(..., "__main__")` | XCom dict (`raw_status`) passed across `@task` functions | `[Implemented]` |
| **Airflow Webserver / Scheduler** | PostgreSQL 15 | SQLAlchemy + `psycopg2` (`postgresql+psycopg2://`) | Airflow DAG run & task state metadata | `[Implemented]` |
| **Python ETL (`load_bronze`, `validate_*`, `incremental_load`)** | Azure SQL (`ECommerceDataWarehouse`) | `pyodbc` + ODBC Driver 17 (`Encrypt=yes`, `ActiveDirectoryInteractive`) | Parameterized T-SQL (`fast_executemany=True`) & `SELECT` queries | `[Implemented]` *(Host)* / `[Not Implemented / Proposed]` *(Unattended Docker blocked by `ActiveDirectoryInteractive` & missing Linux ODBC driver)* |
| **`transform.py`** | Local Filesystem (`data/processed/`) | Pandas (`read_csv`, `to_csv`) & NumPy | Cleaned `dim_customer.csv`, `dim_product.csv`, `fact_sales.csv` | `[Implemented]` |
| **`build_gold.sql` / `gold_*.sql`** | Azure SQL (`silver.*` → `gold.*`) | T-SQL batch execution (SSMS / Azure Data Studio) | `INSERT INTO ... SELECT`, `OUTER APPLY`, `TRY_CONVERT` | `[Implemented]` *(Manual)* |
| **Azure SQL `gold.*`** | Power BI Desktop (`ECommerce_Gold_Model.pbix`) | Power BI SQL Server Connector | Tabular Star Schema import/model | `[Partially Implemented]` |
