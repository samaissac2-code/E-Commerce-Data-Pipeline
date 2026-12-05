# 3.2 Sequence Diagrams

This document presents the five required sequence diagrams derived strictly from the actual components and control flow in the repository.

---

## 1. Complete ETL Pipeline Execution

Represents the intended orchestration control flow across standalone extraction (`extract.ipynb`), the Airflow DAG (`ecommerce_medallion_pipeline` targeting `/opt/airflow/project`), and manual Gold SQL build (`build_gold.sql`). Note: in the current repository state, `data/raw/` is absent (triggering the `else` skip branch in the DAG), and unattended Docker execution of `pyodbc` tasks requires replacing `ActiveDirectoryInteractive` with `project/db_config.py` + Linux ODBC drivers.

```mermaid
sequenceDiagram
    actor DE as Data Engineer
    participant NB as extract.ipynb
    participant AF as Airflow Scheduler (DAG)
    participant FS as Project Filesystem (data/)
    participant PY as Python ETL Scripts
    participant AZ as Azure SQL (bronze/silver/gold)
    participant LOG as logs/pipeline.log

    Note over DE,NB: Standalone Pre-DAG Step
    DE->>NB: Execute notebook cells
    NB->>FS: Write 7 CSVs to data/raw/

    Note over AF,LOG: Orchestrated DAG: ecommerce_medallion_pipeline (@daily, /opt/airflow/project)
    AF->>FS: check_raw_files_status() checks 6 REQUIRED_RAW_FILES in project/data/raw
    alt Any raw CSV missing (Current Repo State)
        AF->>PY: Skip test_connection..validate_silver ([SKIP])
        AF->>PY: Run check_local_data_quality() -> project/check_data.py
    else All 6 raw CSVs present (Requires Non-Interactive DB Auth in Docker)
        AF->>PY: project/test_connection.py
        PY->>AZ: pyodbc.connect() + SELECT DB_NAME()
        AZ-->>PY: Connection OK + Bronze table list

        AF->>PY: project/load_bronze.py
        PY->>AZ: SELECT COUNT(*) + fast_executemany INSERT into bronze.*
        PY->>LOG: log_success("Bronze Loading", rows)

        AF->>PY: project/validate_bronze.py
        PY->>AZ: Compare CSV len(df) vs SELECT COUNT(*) FROM bronze.*
        PY->>LOG: log_success("Bronze Validation - All Tables")

        AF->>PY: project/transform.py
        PY->>FS: Read project/data/raw/*.csv, write project/data/processed/*.csv + assertions

        AF->>PY: project/validate_silver.py
        PY->>AZ: Query NULL & duplicate keys on silver.*
        PY->>LOG: log_success("Silver Validation")

        AF->>PY: project/check_data.py
        PY->>FS: Validate raw CSVs + processed PKs/FKs
        PY->>LOG: Log audit verdicts to project/logs/pipeline.log
    end

    Note over DE,AZ: Standalone Post-DAG SQL Step
    DE->>AZ: Execute build_gold.sql & gold_relationship_validation.sql
    AZ-->>DE: Gold Star Schema populated & verified
```

---

## 2. Data Extraction (`extract.ipynb`)

```mermaid
sequenceDiagram
    actor DE as Data Engineer
    participant NB as extract.ipynb
    participant GH as GitHub Raw CSVs
    participant API as DummyJSON REST API
    participant FS as data/raw/

    DE->>NB: Run Cell 1 (os.makedirs)
    NB->>FS: Create data/raw/ if missing

    DE->>NB: Run Cell 2 (CSV loop)
    loop For each of 6 CRM & ERP URLs
        NB->>GH: pandas.read_csv(url)
        GH-->>NB: CSV DataFrame
        NB->>FS: df.to_csv("data/raw/{name}.csv", index=False)
    end

    DE->>NB: Run Cell 3 (API fetch)
    NB->>API: requests.get("https://dummyjson.com/products")
    API-->>NB: HTTP 200 JSON {"products": [...]} (30 items, 22 fields)
    NB->>NB: pd.DataFrame(data["products"])
    NB->>FS: products_df.to_csv("data/raw/products_api.csv", index=False)
```

---

## 3. Data Validation and Transformation (`transform.py` & `check_data.py`)

```mermaid
sequenceDiagram
    participant AF as Airflow / Data Engineer
    participant TR as transform.py
    participant RAW as data/raw/*.csv
    participant PROC as data/processed/*.csv
    participant CHK as check_data.py
    participant LOG as logs/pipeline.log

    AF->>TR: Execute transform.py
    TR->>RAW: Read crm_cust_info, erp_cust_az12, erp_loc_a101
    TR->>TR: Drop null cst_id, deduplicate, strip NAS/-, map gender & country
    TR->>PROC: Save dim_customer.csv (18,484 rows)

    TR->>RAW: Read crm_prd_info, erp_px_cat_g1v2
    TR->>TR: Fill cost=0, map prd_line, split prd_key, fix end_dt, keep active
    TR->>PROC: Save dim_product.csv (295 rows)

    TR->>RAW: Read crm_sales_details
    TR->>TR: Parse YYYYMMDD dates, recalculate sls_sales & sls_price
    TR->>PROC: Save fact_sales.csv (60,398 rows)

    TR->>TR: Assert unique cst_id, unique product_key, valid FKs, non-null sales/price
    TR-->>AF: Exit 0 (or AssertionError on failure)

    AF->>CHK: Execute check_data.py
    CHK->>RAW: Check 7 raw CSVs (row count, nulls, duplicates)
    CHK->>PROC: Check 3 Gold CSVs (PK uniqueness & FK integrity)
    CHK->>LOG: Write detailed INFO/WARNING/ERROR audit lines
```

---

## 4. Incremental Data Loading (`incremental_load.py`)

```mermaid
sequenceDiagram
    actor DE as Data Engineer
    participant INC as incremental_load.py
    participant DIR as data/incremental/
    participant AZ as Azure SQL (bronze.*)
    participant LOG as logs/pipeline.log

    DE->>INC: Run python incremental_load.py
    INC->>DIR: Check DATA_DIR.glob("*.csv")
    alt No CSV files found
        INC-->>DE: Exit cleanly ("Nothing to load")
    else Incremental CSVs present
        INC->>LOG: log_start("Incremental Loading Pipeline")
        INC->>AZ: pyodbc.connect(CONNECTION_STRING)
        loop For each of 6 TABLES (file_name, keys)
            INC->>DIR: Read CSV into DataFrame (df)
            INC->>INC: Validate keys present, non-null, and unique
            INC->>AZ: Query INFORMATION_SCHEMA.COLUMNS for bronze.{table}
            INC->>INC: Verify set(df.columns) == db_columns
            INC->>AZ: SELECT * FROM bronze.{table}
            INC->>INC: Filter new_df where composite key not in existing_df
            alt new_df is empty
                INC->>LOG: log_success(stage, 0)
            else New rows found
                INC->>AZ: fast_executemany INSERT INTO bronze.{table}
                INC->>AZ: conn.commit()
                INC->>LOG: log_success(stage, len(rows))
            end
        end
        INC->>LOG: log_success("Incremental Loading Pipeline")
    end
```

---

## 5. Logging and Error Handling (`logging_config.py` & Airflow)

```mermaid
sequenceDiagram
    participant AF as Airflow Scheduler (retries=2)
    participant SCR as DB Script (load_bronze / validate_* / incremental_load)
    participant LC as logging_config.py
    participant AZ as Azure SQL (pyodbc)
    participant LOG as logs/pipeline.log

    AF->>SCR: Invoke task via runpy.run_path()
    SCR->>LC: log_start(stage)
    LC->>LOG: Write "YYYY-MM-DD HH:MM:SS | INFO | {stage} - Started"

    SCR->>AZ: pyodbc.connect() / execute SQL
    alt Database Error or Timeout (e.g. Error 258 / Non-empty Table)
        AZ-->>SCR: Raise pyodbc.Error / Exception
        SCR->>AZ: if conn: conn.rollback()
        SCR->>LC: log_error(stage, error)
        LC->>LOG: Write "YYYY-MM-DD HH:MM:SS | ERROR | {stage} - Failed | Error: ..."
        Note over SCR,AF: Current scripts catch & print exceptions instead of re-raising; uncaught errors trigger retries=2.
    else Execution Succeeds
        AZ-->>SCR: Commit / Query Results
        SCR->>LC: log_success(stage, rows)
        LC->>LOG: Write "YYYY-MM-DD HH:MM:SS | INFO | {stage} - Completed successfully | Rows: ..."
    end
    SCR->>AZ: finally: close cursor & conn
```
