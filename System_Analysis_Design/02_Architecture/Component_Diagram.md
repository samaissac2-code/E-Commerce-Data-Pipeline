# 5.3 Component Diagram

## 1. System Component & Dependency Diagram

This diagram depicts the actual software modules, SQL scripts, configuration files, databases, and BI artifacts in the repository (`./` root and `./project/`), along with their runtime dependencies.

```mermaid
flowchart LR
    subgraph ORCH ["Orchestration Component"]
        DAG["dags/ecommerce_pipeline_dag.py\n(ecommerce_medallion_pipeline)"]
    end

    subgraph PY ["Python ETL & Quality Modules (/project)"]
        TC["test_connection.py"]
        LB["load_bronze.py"]
        VB["validate_bronze.py"]
        TR["transform.py"]
        VS["validate_silver.py"]
        CD["check_data.py"]
        IL["incremental_load.py\n[Standalone]"]
        LC["logging_config.py"]
        DBC["db_config.py\n[Unused Helper]"]
        TL["test_logging.py\n[Smoke Test]"]
    end

    subgraph EXT ["Extraction & Docs"]
        NB["extract.zip / extract.ipynb"]
    end

    subgraph SQL ["Azure SQL Scripts"]
        CS["create_schema (1).sql"]
        TB["table_bronze (1).sql"]
        TS["table_silver (1).sql"]
        BG["build_gold.sql"]
        GV["gold_validation.sql"]
        GRV["gold_relationship_validation.sql"]
    end

    subgraph DATA ["Storage & Logs"]
        FS_RAW[("data/raw/ & data/incremental/")]
        FS_PROC[("data/processed/")]
        LOGF[("logs/pipeline.log")]
        AZ[("Azure SQL:\nECommerceDataWarehouse")]
        PBI["ECommerce_Gold_Model.pbix"]
    end

    DAG -->|"runpy"| TC
    DAG -->|"runpy"| LB
    DAG -->|"runpy"| VB
    DAG -->|"runpy"| TR
    DAG -->|"runpy"| VS
    DAG -->|"runpy"| CD

    LB --> LC
    VB --> LC
    VS --> LC
    IL --> LC
    TL --> LC

    NB -->|"writes CSVs"| FS_RAW
    FS_RAW --> LB
    FS_RAW --> VB
    FS_RAW --> TR
    FS_RAW --> CD
    FS_RAW --> IL

    TR -->|"writes CSVs"| FS_PROC
    FS_PROC --> CD

    TC -->|"pyodbc"| AZ
    LB -->|"pyodbc"| AZ
    VB -->|"pyodbc"| AZ
    VS -->|"pyodbc"| AZ
    IL -->|"pyodbc"| AZ

    CS --> AZ
    TB --> AZ
    TS --> AZ
    BG --> AZ
    GV --> AZ
    GRV --> AZ

    LC --> LOGF
    CD --> LOGF
    AZ -->|"gold schema"| PBI

    DBC -.->|"intended for"| LB
```

---

## 2. Component Inventory & Interfaces

| Component | Type | Libraries / Interfaces | Key Responsibilities | Current Issues / Gaps |
| :--- | :--- | :--- | :--- | :--- |
| `dags/ecommerce_pipeline_dag.py` | Airflow DAG | `airflow.decorators`, `runpy`, `pathlib` | Orchestrates 7 tasks daily targeting `/opt/airflow/project`; skips DB/transform tasks if 6 `REQUIRED_RAW_FILES` are absent. | Does not invoke `extract.ipynb`, `incremental_load.py`, `build_gold.sql`, or root-level script copies. |
| `extract.ipynb` (in `extract.zip`) | Jupyter Notebook | `pandas`, `requests`, `os` | Downloads 6 GitHub CSVs and DummyJSON `/products` API into `data/raw/`. | Manual execution; no HTTP timeout/retry handling. |
| `load_bronze.py` (root & `project/`) | Python Script | `pandas`, `pyodbc`, `logging_config` | Inserts 6 raw CSVs into `bronze.*` via `fast_executemany` if table is empty. | Root version hardcodes `D:\DEPI_project\data\raw`; `project/` version fixes path (`BASE_DIR`); catches exceptions without re-raising; hardcodes `ActiveDirectoryInteractive`. |
| `validate_bronze.py` (root & `project/`) | Python Script | `pandas`, `pyodbc`, `logging_config` | Compares CSV row counts vs. `bronze.*` row counts. | Hardcodes `ActiveDirectoryInteractive` Azure SQL connection; swallows exception instead of failing Airflow task. |
| `transform.py` (root & `project/`) | Python Script | `pandas`, `numpy`, `os` | Cleans CRM/ERP CSVs, asserts PK/FK integrity, outputs `dim_customer.csv`, `dim_product.csv`, `fact_sales.csv`. | Does not log to `logging_config.py`; root version hardcodes `D:\DEPI_project\data\processed`; `project/` version uses relative `data/processed`. |
| `validate_silver.py` (root & `project/`) | Python Script | `pyodbc`, `logging_config` | Queries `silver.*` for NULL keys and duplicate composite keys. | Prints `[WARNING]` on issues without raising an error; hardcodes `ActiveDirectoryInteractive`. |
| `check_data.py` (root & `project/`) | Python Script | `pandas`, `logging`, `pathlib` | Audits 7 raw CSVs and 3 processed CSVs (counts, nulls, duplicates, PKs, FKs). | Configures its own `logging.basicConfig(..., force=True)` writing to `<script_dir>/logs/pipeline.log` instead of importing `logging_config.py`. |
| `incremental_load.py` (root & `project/`) | Python Script | `pandas`, `pyodbc`, `pathlib`, `logging_config` | Loads delta CSVs from `data/incremental/`, diffs composite keys against `bronze.*`, appends new rows. | Standalone only (not in DAG); loads full existing table into memory; hardcodes `ActiveDirectoryInteractive`. |
| `project/db_config.py` (`project/` only) | Helper Module | `os` | Builds ODBC connection string from env vars (`DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_AUTH`). | Defined in `project/` only; **not imported** by any script yet. |
| `logging_config.py` | Helper Module | `logging`, `os` | Exposes `logger`, `log_start`, `log_success`, `log_error` writing to `logs/pipeline.log`. | Shared by DB scripts and `test_logging.py`. |
| SQL Scripts (`create_schema`, `table_*`, `build_gold`, `gold_*`) | T-SQL Scripts | Azure SQL T-SQL Engine | Provisions schemas/tables, builds Star Schema (`gold.*`), repairs dates, validates FKs/PKs. | Executed manually; no Bronze → Silver SQL load script in repo. |
| `ECommerce_Gold_Model.pbix` | Power BI Model | Power BI / Tabular Model | Connects to `gold.*` tables (`dim_customers`, `dim_products`, `dim_date`, `fact_sales`). | Report page (`Page 1`) has no visuals built yet. |
