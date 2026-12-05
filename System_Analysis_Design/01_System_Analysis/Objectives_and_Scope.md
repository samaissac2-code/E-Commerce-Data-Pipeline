# 1.2 Project Objectives & 1.3 System Scope

## 1.2 Project Objectives

The primary objective of the **E-Commerce Data Integration & Analytics Pipeline** is to establish a repeatable, auditable, automated Medallion-architecture ETL/ELT pipeline that converts raw, error-prone CRM/ERP extracts into a trusted Star Schema data warehouse for business intelligence.

### Specific Objectives & Expected Benefits

| Objective ID | Objective Description | Measurable / Observable Outcome in Project | Status |
| :--- | :--- | :--- | :--- |
| **OBJ-01** | **Automate Multi-Source Extraction** | Extract 6 CRM/ERP CSV datasets (`~97,294` total raw rows) and external product JSON from DummyJSON API into `data/raw/`. | `[Partially Implemented]` (`extract.ipynb` manual) |
| **OBJ-02** | **Preserve Raw Fidelity in Bronze Layer** | Load raw CSVs unaltered into Azure SQL `bronze.*` tables using fast bulk inserts (`fast_executemany`) and verify 100% row-count parity. | `[Implemented]` (`load_bronze.py`, `validate_bronze.py`) |
| **OBJ-03** | **Standardize & Cleanse Operational Data** | Eliminate whitespace, duplicates, future birth dates, invalid product end dates, inconsistent gender/country codes, and sales/price mismatches. | `[Implemented]` (`transform.py`, `Readme Transofmation.pdf`) |
| **OBJ-04** | **Build an Analytical Star Schema (Gold Layer)** | Model `gold.fact_sales` (`60,398` rows), `gold.dim_customers` (`18,484` rows), `gold.dim_products` (`295` rows), and `gold.dim_date` with surrogate keys. | `[Implemented]` (`build_gold.sql`) |
| **OBJ-05** | **Enforce Automated Data Quality Gates** | Validate row counts, primary key uniqueness, non-null keys, and 100% referential integrity across CSVs and Azure SQL schemas. | `[Implemented]` (`check_data.py`, `validate_*.py`, `gold_*.sql`) |
| **OBJ-06** | **Support Incremental Ingestion** | Append only newly arrived primary-key records from `data/incremental/` into `bronze.*` without duplicating existing rows. | `[Partially Implemented]` (`incremental_load.py` standalone) |
| **OBJ-07** | **Orchestrate & Monitor Execution** | Schedule daily runs (`@daily`) with retry logic (`retries=2`) and centralized file logging (`logs/pipeline.log`) via Dockerized Apache Airflow. | `[Partially Implemented]` (`ecommerce_pipeline_dag.py`) |
| **OBJ-08** | **Enable Self-Service BI Analytics** | Expose the Gold Star Schema to Power BI (`ECommerce_Gold_Model.pbix`) for revenue, product, customer, and time-series reporting. | `[Partially Implemented]` (semantic model ready; visuals pending) |

---

## 1.3 System Scope

### In-Scope Features

#### A. Currently Implemented In-Scope Features
1. **Batch Extraction via Notebook (`extract.ipynb`)**: Downloading 6 CRM/ERP CSV files from GitHub and fetching 30 product records from `https://dummyjson.com/products`.
2. **Azure SQL Schema & DDL Provisioning**: Creation of `bronze`, `silver`, and `gold` schemas (`create_schema (1).sql`) and corresponding tables (`table_bronze (1).sql`, `table_silver (1).sql`, `build_gold.sql`).
3. **Bronze Bulk Loading & Row-Count Validation**: Loading raw CSVs into Azure SQL `bronze.*` (`load_bronze.py`) and verifying source-to-target row counts (`validate_bronze.py`).
4. **Pandas/NumPy Data Cleaning & Dimension/Fact CSV Generation**: Transforming the 6 CRM/ERP CSVs into `dim_customer.csv`, `dim_product.csv`, and `fact_sales.csv` (`transform.py`) with built-in Python assertions.
5. **Silver Key Validation & Local Data Quality Auditing**: Checking `silver.*` null/duplicate keys (`validate_silver.py`) and auditing raw + processed CSV quality and referential integrity (`check_data.py`).
6. **Gold Star Schema Construction & SQL Validation**: Building `gold.dim_customers`, `gold.dim_products`, `gold.dim_date`, and `gold.fact_sales` from `silver.*` (`build_gold.sql`), plus key/relationship validation (`gold_validation.sql`, `gold_relationship_validation.sql`).
7. **Pipeline Execution Logging**: Standardized `INFO`/`WARNING`/`ERROR` logging to `logs/pipeline.log` (`logging_config.py`, `check_data.py`).

#### B. Partially Implemented / Planned In-Scope Features
1. **Dockerized Airflow Orchestration**: `docker-compose.yaml` + `dags/ecommerce_pipeline_dag.py` (`check_raw_files_status` → `test_connection` → `load_bronze` → `validate_bronze` → `transform_data` → `validate_silver` → `check_local_data_quality`), currently missing `extract`, Silver SQL loading, `incremental_load.py`, and `build_gold.sql` tasks, and requiring Linux ODBC driver + non-interactive auth (`db_config.py`) to run end-to-end inside Docker.
2. **Incremental Bronze Loading (`incremental_load.py`)**: Standalone append-new-keys script; not yet integrated into Airflow or propagated to Silver/Gold.
3. **Power BI Report Visuals (`ECommerce_Gold_Model.pbix`)**: Semantic model relationships over the 4 Gold tables are configured; report page visuals (`Page 1`) are pending.
4. **DummyJSON API Integration (`products_api.csv`)**: Extracted and quality-checked, but excluded from `transform.py` and warehouse tables.

### Out-of-Scope Features
* **Customer-Facing E-Commerce Storefront**: Shopping cart, checkout, payment gateway, user registration, and order placement UIs are explicitly outside scope; this is an internal data engineering and analytics system.
* **Real-Time / Streaming Ingestion**: Kafka, Event Hubs, or sub-minute micro-batch streaming are excluded; the pipeline operates on daily batch schedules (`@daily`).
* **Slowly Changing Dimension Type 2 (SCD Type 2) History**: Historical price and customer attribute versioning are excluded from the current implementation (only current product/customer versions are stored).
* **Automated Machine Learning / Predictive Modeling**: Forecasting, churn prediction, or recommendation engines are outside scope.
* **Write-Back to Source CRM/ERP Systems**: The pipeline is strictly read-only toward external data sources.

---

### System Boundaries

```mermaid
flowchart LR
    subgraph EXT_IN ["External Sources (Outside System Boundary)"]
        GH["GitHub CRM/ERP CSVs"]
        API["DummyJSON REST API"]
    end

    subgraph SYS ["System Boundary: E-Commerce Data Integration & Analytics Pipeline"]
        EXT["Extraction\n(extract.ipynb)"]
        FS["Local Filesystem\n(data/raw, processed, logs)"]
        AF["Airflow + Docker\n(Orchestrator & Postgres Metadata)"]
        PY["Python ETL & DQ Scripts\n(load, validate, transform, check_data)"]
        DW["Azure SQL Data Warehouse\n(bronze -> silver -> gold)"]
        PB["Power BI Semantic Model\n(ECommerce_Gold_Model.pbix)"]
    end

    subgraph EXT_OUT ["External Consumers (Outside System Boundary)"]
        BA["Business Analysts / Decision Makers"]
        DE["Data Engineers / Admins"]
    end

    GH --> EXT
    API --> EXT
    EXT --> FS
    FS --> PY
    AF --> PY
    PY --> DW
    DW --> PB
    PB --> BA
    AF --> DE
    FS --> DE
```

#### Boundary Summary Table

| Boundary Interface | Direction | Mechanism | Notes |
| :--- | :--- | :--- | :--- |
| **GitHub Raw Repo → Extraction** | Inbound | HTTPS (`pd.read_csv(url)`) | Read-only batch CSV pull |
| **DummyJSON API → Extraction** | Inbound | HTTPS `GET` (`requests.get`) | Read-only JSON payload (`30` products) |
| **Pipeline → Azure SQL Cloud** | Internal / Cloud | `pyodbc` over TLS (`Encrypt=yes`) | Currently `ActiveDirectoryInteractive` (host) or env-var `db_config.py` (proposed container) |
| **Azure SQL Gold → Power BI** | Outbound (BI) | DirectQuery / Import semantic model | Read-only analytical consumption |
| **Airflow UI & `pipeline.log` → Team** | Outbound (Ops) | HTTP `:8080` + local file | Pipeline monitoring and troubleshooting |
