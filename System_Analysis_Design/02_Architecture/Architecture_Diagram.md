# 1.8 Architecture Diagram

## 1. End-to-End Layered System Architecture

This diagram illustrates all 8 architectural layers of the **E-Commerce Data Integration & Analytics Pipeline**, explicitly distinguishing **Automated Airflow Tasks**, **Standalone/Manual Scripts**, and **Missing/Proposed Links**.

```mermaid
flowchart TB
    subgraph L1 ["1. Data Sources Layer"]
        SRC_CRM["CRM CSVs (GitHub)\ncust_info, prd_info, sales_details"]
        SRC_ERP["ERP CSVs (GitHub)\ncust_az12, loc_a101, px_cat_g1v2"]
        SRC_API["DummyJSON REST API\ndummyjson.com/products"]
        SRC_INC["Incremental CSV Drop\ndata/incremental/*.csv"]
    end

    subgraph L2 ["2. Extraction Layer (Standalone)"]
        EXT["extract.ipynb\n(pandas.read_csv + requests.get)"]
        RAW[("data/raw/*.csv\n7 Raw CSV Files")]
    end

    subgraph L6 ["6. Orchestration Layer (Docker Compose)"]
        AF_SCHED["Airflow Scheduler 2.10.2\n(@daily, LocalExecutor)"]
        AF_WEB["Airflow Webserver UI\n(Port 8080)"]
        PG[("PostgreSQL 15\nAirflow Metadata DB")]
    end

    subgraph L3_L4 ["3 & 4. Airflow-Mounted /project Scripts & Standalone Modules"]
        DAG_CHK["check_raw_files_status (6 CSVs)\n& project/test_connection.py"]
        LOAD_B["project/load_bronze.py\n(pyodbc fast_executemany)"]
        VAL_B["project/validate_bronze.py\n(Row Count Parity)"]
        TRANS["project/transform.py\n(Pandas & NumPy Cleaning)"]
        VAL_S["project/validate_silver.py\n(Null & Duplicate Key Check)"]
        CHK_DQ["project/check_data.py\n(Local PK/FK & Quality Audit)"]
        INC["incremental_load.py\n[Standalone - Not in DAG]"]
    end

    subgraph L5 ["5. Azure SQL Data Warehouse (ECommerceDataWarehouse)"]
        BRZ[("bronze.*\n6 Raw Tables")]
        SLV[("silver.*\n6 Staged Tables")]
        GLD_SQL["build_gold.sql & gold_validation.sql\n[Manual T-SQL ELT]"]
        GLD[("gold.* Star Schema\ndim_customers, dim_products,\ndim_date, fact_sales")]
        PROC[("data/processed/*.csv\ndim_customer, dim_product, fact_sales")]
    end

    subgraph L7 ["7. Logging & Monitoring"]
        LOG["logging_config.py\n-> logs/pipeline.log"]
    end

    subgraph L8 ["8. Analytics Layer"]
        PBI["Power BI Desktop\nECommerce_Gold_Model.pbix\n(Model Ready; Page 1 Pending)"]
    end

    SRC_CRM --> EXT
    SRC_ERP --> EXT
    SRC_API --> EXT
    EXT --> RAW

    AF_SCHED <--> PG
    AF_WEB <--> PG
    AF_SCHED --> DAG_CHK
    DAG_CHK --> LOAD_B --> VAL_B --> TRANS --> VAL_S --> CHK_DQ

    RAW --> LOAD_B
    RAW --> TRANS
    RAW --> CHK_DQ
    SRC_INC --> INC --> BRZ
    LOAD_B --> BRZ
    BRZ -.->|"Missing Loader in Repo"| SLV
    SLV --> GLD_SQL --> GLD
    TRANS --> PROC --> CHK_DQ

    LOAD_B --> LOG
    VAL_B --> LOG
    VAL_S --> LOG
    CHK_DQ --> LOG
    INC --> LOG

    GLD --> PBI
```

---

## 2. Important Components & Architectural Notes

1. **Dual Data Path Observation**:
   * **Python/CSV Path**: `transform.py` reads directly from `data/raw/*.csv` and writes cleaned star-schema CSVs to `data/processed/`, which `check_data.py` validates locally.
   * **Azure SQL Medallion Path**: `load_bronze.py` loads `data/raw/*.csv` into `bronze.*`, while `build_gold.sql` reads from `silver.*` to populate `gold.*`. A repository gap exists between `bronze.*` and `silver.*` (no Bronze-to-Silver SQL/Python loader script is stored in the repo).
2. **REST API (`products_api.csv`)**: Extracted by `extract.ipynb` into `data/raw/products_api.csv` and audited by `check_data.py`, but excluded from `load_bronze.py`, `transform.py`, and `gold.*`.
3. **Orchestration vs. Manual Steps**: Solid orchestration arrows inside the DAG cover `check_raw_files_status` through `check_local_data_quality` inside `/opt/airflow/project` (with `[SKIP]` fallback when the 6 `REQUIRED_RAW_FILES` are absent), whereas `extract.ipynb`, `incremental_load.py`, and `build_gold.sql` execute independently outside the current DAG. Moreover, `ActiveDirectoryInteractive` authentication prevents unattended Docker execution of DB tasks until refactored to `project/db_config.py`.
