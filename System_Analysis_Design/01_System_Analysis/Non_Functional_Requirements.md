# 1.7 Non-Functional Requirements

All non-functional requirements below distinguish **Observed Project Behavior/Configuration** from **Proposed Operational Targets** (academic/production benchmarks).

---

## 1. Performance

| NFR ID | Requirement | Observed Implementation Evidence | Proposed Target |
| :--- | :--- | :--- | :--- |
| **NFR-PERF-01** | **Bulk Database Load Throughput**: Minimize network round-trips when loading tens of thousands of rows into Azure SQL. | `load_bronze.py` and `incremental_load.py` enable `cursor.fast_executemany = True` with `pyodbc` parameterized batch inserts (`60,398` sales rows). | Load full initial dataset (`~97,294` raw rows across 6 tables) in **≤ 120 seconds** under normal Azure SQL connectivity. |
| **NFR-PERF-02** | **In-Memory Transformation Latency**: Execute Pandas cleaning and joins efficiently on batch files. | `transform.py` uses vectorized `pandas` and `numpy` (`np.where`, `.merge()`, `.groupby().shift()`) rather than row-by-row Python loops. | Complete `transform.py` execution for `60,398` fact rows in **≤ 15 seconds**. |
| **NFR-PERF-03** | **Analytical Query Efficiency**: Support sub-second slicing in Power BI over Gold tables. | `build_gold.sql` pre-joins CRM/ERP tables into a 4-table Star Schema with integer surrogate keys (`IDENTITY(1,1)`, `date_key INT`). | Power BI visual cross-filtering response **≤ 2 seconds** (add non-clustered indexes on `fact_sales` FK columns as proposed enhancement). |

---

## 2. Reliability & Fault Tolerance

| NFR ID | Requirement | Observed Implementation Evidence | Proposed Target |
| :--- | :--- | :--- | :--- |
| **NFR-REL-01** | **Transient Failure Recovery**: Automatically recover from transient network or DB connection glitches. | Airflow DAG sets `retries=2` and `retry_delay=timedelta(minutes=2)`; `pyodbc` sets `Connection Timeout=60` in `db_config.py`. | **≥ 99%** scheduled daily DAG completion rate after automatic retries. |
| **NFR-REL-02** | **Transactional Atomicity**: Prevent partial/corrupted table loads upon mid-batch failure. | `load_bronze.py`, `incremental_load.py`, and `gold_validation.sql` (`BEGIN TRANSACTION` / `COMMIT`) use `conn.commit()` and `conn.rollback()` on exceptions. | **100%** rollback on failed SQL/Python load steps; re-raise exceptions so Airflow detects task failure accurately. |
| **NFR-REL-03** | **Graceful Degradation on Missing Inputs**: Avoid false-alarm crashes during container initialization before raw files are staged. | `ecommerce_pipeline_dag.py` inspects `REQUIRED_RAW_FILES` and safely skips Bronze/Transform/Silver tasks when raw CSVs are missing. | Clear `[SKIP]` status visibility with optional warning alert in production. |

---

## 3. Security

| NFR ID | Requirement | Observed Implementation Evidence | Proposed Target |
| :--- | :--- | :--- | :--- |
| **NFR-SEC-01** | **Encrypted Database Transport**: Protect data in transit to Azure SQL cloud. | All ODBC connection strings enforce `Encrypt=yes;TrustServerCertificate=yes;` over TLS. | Enforce `TrustServerCertificate=no` with verified Azure CA certificates in production. |
| **NFR-SEC-02** | **Secret & Credential Management**: Avoid hardcoded credentials or servers in source code. | `[Partially Implemented]` `.gitignore` excludes `.env`, and `project/db_config.py` reads `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_AUTH` from environment variables. However, `load_bronze.py`, `validate_*.py`, `incremental_load.py`, and `test_connection.py` hardcode server/DB/UID and `Authentication=ActiveDirectoryInteractive` (which blocks unattended headless Docker execution). `docker-compose.yaml` uses default `airflow/airflow` dev credentials. | **0** hardcoded server/user/password strings in code; migrate all scripts to `project/db_config.py` + Service Principal (`ActiveDirectoryServicePrincipal`) or Key Vault secrets. |
| **NFR-SEC-03** | **Role-Based Access Control**: Separate administrative DB writes from read-only BI access. | Airflow admin role created in `docker-compose.yaml`; Azure SQL uses Entra ID (`za30612200107519@depi.eui.edu.eg`). | Grant Power BI service account `SELECT`-only access restricted to the `gold` schema. |

---

## 4. Scalability

| NFR ID | Requirement | Observed Implementation Evidence | Proposed Target |
| :--- | :--- | :--- | :--- |
| **NFR-SCA-01** | **Orchestration Concurrency**: Support parallel task execution where dependencies allow. | `docker-compose.yaml` configures `AIRFLOW__CORE__EXECUTOR=LocalExecutor` backed by PostgreSQL 15 (replacing single-threaded `SequentialExecutor`). | Support concurrent execution of independent source extractions and table validations; migrate to `CeleryExecutor` / `KubernetesExecutor` if volume exceeds 10M+ rows. |
| **NFR-SCA-02** | **Memory-Safe Incremental Processing**: Avoid loading entire historical tables into Pandas memory during delta checks. | `[Partially Implemented]` `incremental_load.py` currently runs `SELECT * FROM bronze.<table>` into `existing_df` in RAM. | Refactor delta comparison to SQL `MERGE` or staging-table `LEFT JOIN` to scale cleanly beyond `1M+` rows. |

---

## 5. Maintainability

| NFR ID | Requirement | Observed Implementation Evidence | Proposed Target |
| :--- | :--- | :--- | :--- |
| **NFR-MNT-01** | **Modular Separation of Concerns**: Separate extraction, loading, validation, transformation, logging, and DB configuration. | Separate single-purpose scripts exist (`load_bronze.py`, `validate_bronze.py`, `transform.py`, `validate_silver.py`, `check_data.py`, `logging_config.py`, `db_config.py`). However, root and `project/` contain duplicated/divergent copies, and connection strings are duplicated across 5 scripts. | Consolidate into a single package root, import `db_config.py` everywhere, and pin dependencies in `requirements.txt`. |
| **NFR-MNT-02** | **Observability & Auditability**: Maintain consistent structured logs across every pipeline stage. | `logging_config.py` defines uniform `%(asctime)s \| %(levelname)s \| %(message)s` formatting to `logs/pipeline.log`, though `transform.py` uses `print()` only. | Route **100%** of pipeline modules (including `transform.py` and `extract`) through `logging_config.py`. |

---

## 6. Data Quality

| NFR ID | Requirement | Observed Implementation Evidence | Proposed Target |
| :--- | :--- | :--- | :--- |
| **NFR-DQ-01** | **Completeness & Parity**: Ensure zero silent record loss from raw CSV to Bronze and Fact Sales. | `validate_bronze.py` verifies `source_rows == bronze_rows` (`18,494`, `397`, `60,398`, `18,484`, `18,484`, `37`); `transform.py` keeps `100%` of `60,398` sales rows. | **100%** row-count parity between extracted raw files and Bronze; **0** unexplained dropped sales rows. |
| **NFR-DQ-02** | **Uniqueness & Referential Integrity**: Guarantee valid Star Schema joins. | `transform.py` asserts unique `cst_id` and `product_key` and valid `sls_cust_id`/`sls_prd_key` membership; `check_data.py` & `gold_relationship_validation.sql` verify `0` missing customer/product/date keys. | **0** duplicate dimension PKs and **0** orphan fact keys (`customer_key`, `product_key`). |
| **NFR-DQ-03** | **Financial Accuracy**: Ensure consistent sales metrics. | `transform.py` recalculates `sls_sales = sls_quantity * abs(sls_price)` whenever missing, non-positive, or discrepant. | **100%** arithmetic consistency (`sales_amount == quantity × price`) in `gold.fact_sales`. |

---

## 7. Usability (Operational & BI)

| NFR ID | Requirement | Observed Implementation Evidence | Proposed Target |
| :--- | :--- | :--- | :--- |
| **NFR-USA-01** | **Operator Visibility**: Provide a web interface for triggering runs and diagnosing task failures without SSH/CLI. | Airflow Webserver UI exposed on `http://localhost:8080` (`docker-compose.yaml`) with Grid, Graph, and Task Log views. | Engineers can inspect run status and failing task logs in **≤ 3 clicks** from the Airflow DAG home screen. |
| **NFR-USA-02** | **Analyst Self-Service Clarity**: Use business-friendly column names and decoded categories in Gold & Power BI. | `build_gold.sql` renames `cst_firstname` → `first_name`, `sls_ord_num` → `order_number`, and `transform.py` expands `prd_line` (`R` → `Road`, etc.) and `CNTRY` (`US` → `United States`). | **100%** of Gold columns exposed to Power BI use clear English business names and documented units/meanings. |
