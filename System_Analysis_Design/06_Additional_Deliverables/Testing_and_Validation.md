# 6.2 Testing & Validation Plan

## 1. Testing Scope & Honest Evidence Policy

This test plan covers all seven requested testing levels across the **E-Commerce Data Integration & Analytics Pipeline**. In strict compliance with academic verification standards:
* **No automated test suite (`pytest`/`unittest`) currently exists** in the repository.
* **Observed results (`Passed` or `Failed (Historical)`)** are reported **only** where concrete execution logs exist in [logs/pipeline.log](../../logs/pipeline.log) or cell outputs in `extract.ipynb` ([extract.zip](../../extract.zip)).
* All unexecuted or missing test cases are explicitly marked **`Not Executed`**.

---

## 2. Testing Strategy by Level

1. **Unit Testing `[Not Implemented / Proposed]`**: Proposed `pytest` tests for `transform.py` cleaning functions (gender mapping, country standardization, date parsing, `sls_sales`/`sls_price` recalculation), `db_config.py`, and `incremental_load.py` key diffing.
2. **Integration Testing `[Partially Implemented]`**: Verifies connectivity between Python (`pyodbc`), local CSV storage, Azure SQL (`test_connection.py`), and Airflow task execution (`ecommerce_pipeline_dag.py`).
3. **Data Validation Testing `[Implemented]`**: Performed by `check_data.py`, `validate_bronze.py`, and `transform.py` assertions (`pipeline.log` evidence from `2026-11-16`).
4. **Database Testing `[Partially Implemented]`**: Schema/DDL verification, `validate_silver.py`, and Gold Star Schema SQL integrity checks (`gold_validation.sql`, `gold_relationship_validation.sql`).
5. **Pipeline End-to-End Testing `[Not Implemented / Proposed]`**: Verifies full Airflow DAG execution inside Docker Compose with live raw CSVs and non-interactive Azure SQL connectivity (`project/db_config.py`).
6. **Error Handling Testing `[Partially Implemented]`**: Verifies rollback, logging on DB timeouts/duplicate loads, and Airflow `[SKIP]` fallback.
7. **User Acceptance Testing (UAT) `[Not Implemented / Proposed]`**: Business Analyst sign-off on `ECommerce_Gold_Model.pbix` KPIs and Gold SQL numbers.

---

## 3. Comprehensive Test Case Matrix

| Test ID | Category | Description | Input / Precondition | Expected Result | Actual Result (Observed Evidence) | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Extraction | Extract 6 GitHub CRM/ERP CSVs via `extract.ipynb` | Internet access; Cell 2 executed | 6 CSVs saved in `data/raw/` with exact shapes | `extract.ipynb` output: `(18494,7)`, `(397,7)`, `(60398,9)`, `(18484,3)`, `(18484,2)`, `(37,4)` saved | **Passed** |
| **TC-02** | Extraction / API | Fetch DummyJSON `/products` API in `extract.ipynb` | `https://dummyjson.com/products` reachable | `products_api.csv` saved (`30×22`) | `extract.ipynb` output: `Saved products_api.csv \| Shape: (30, 22)` | **Passed** |
| **TC-03** | Integration | Test Azure SQL connectivity (`test_connection.py`) | Valid Entra ID auth & network | Prints `ECommerceDataWarehouse` & 6 Bronze table names | No dedicated log line for `test_connection.py` in `pipeline.log` | **Not Executed** |
| **TC-04** | Database / Load | Initial Bronze load (`load_bronze.py`) on non-empty table | `bronze.crm_cust_info` already populated | Raises exception `"Table bronze.crm_cust_info is not empty."`, rolls back, logs `ERROR` | `pipeline.log` (`2026-11-16 18:01:19`): `ERROR \| Bronze Loading - Failed \| Error: Table bronze.crm_cust_info is not empty.` | **Passed (Expected Guard Triggered)** |
| **TC-05** | Error Handling | Bronze load behavior during Azure SQL TCP timeout | Network/auth delay (`> login timeout`) | Logs `ERROR` (`08001` timeout) and rolls back cleanly | `pipeline.log` (`2026-11-16 17:59:38`): Logged `TCP Provider: Timeout error [258]` | **Passed (Observed)** |
| **TC-06** | Data Validation | Bronze row-count parity (`validate_bronze.py`) | 6 raw CSVs + populated `bronze.*` tables | CSV counts equal `bronze.*` counts for all 6 tables | `pipeline.log` (`2026-11-16 19:18:53–54`): All 6 tables matched (`18494`, `397`, `60398`, `18484`, `18484`, `37`); `All Tables - Completed successfully` | **Passed** |
| **TC-07** | Data Validation | Raw CSV audit via `check_data.py` | 7 files in `data/raw/` | All expected row counts pass; missing values logged as `WARNING` | `pipeline.log` (`2026-11-16 19:10:45`): All 6 expected CSV counts `PASSED`; `products_api.csv` `(30, 22)` audited | **Passed** |
| **TC-08** | Data Validation | Processed Gold CSV audit & PK/FK integrity (`check_data.py`) | `dim_customer.csv`, `dim_product.csv`, `fact_sales.csv` in `data/processed/` | `dim_customer` (`18,484`), `dim_product` (`295`), `fact_sales` (`60,398`); PK & FK checks `PASSED` | `pipeline.log` (`2026-11-16 19:10:45`): Customer PK `PASSED`, Product PK `PASSED`, Customer Relationship `PASSED`, Product Relationship `PASSED` | **Passed** |
| **TC-09** | Error Handling | `check_data.py` behavior when raw folder/files missing | Empty or absent `data/raw/` | Logs `File not found` errors without crashing | `pipeline.log` (`2026-11-16 19:06:07` & `19:09:05`): Logged 7 `File not found` lines and completed gracefully | **Passed** |
| **TC-10** | Database | Silver key validation (`validate_silver.py`) | 6 populated `silver.*` tables | `0` NULL keys and `0` duplicate key combinations | `pipeline.log` (`2026-11-16 20:29:47` & `20:33:49`): `Silver Validation - Completed successfully` | **Passed** |
| **TC-11** | Unit (Proposed) | Customer deduplication & prefix cleaning (`transform.py`) | Mock CRM/ERP DataFrames with `NAS`, `-`, future `BDATE` | Keeps latest `cst_create_date`, strips prefixes, sets future `BDATE` to `NaT` | No unit test suite exists | **Not Executed** |
| **TC-12** | Unit (Proposed) | Product version filtering & key split (`transform.py`) | Mock `crm_prd_info` with overlapping dates | Splits `cat_code` & `product_key`, retains active (`prd_end_dt IS NULL`) | No unit test suite exists | **Not Executed** |
| **TC-13** | Unit (Proposed) | Sales amount/price repair (`transform.py`) | Mock sales rows with `0`/negative/`NaN` sales or price | Recalculates `sls_sales = qty * abs(price)` and `sls_price = sales / qty` | No unit test suite exists | **Not Executed** |
| **TC-14** | Pipeline / Incr | Incremental load new vs. duplicate keys (`incremental_load.py`) | Delta CSV in `data/incremental/` with 5 new + 5 existing keys | Inserts only 5 new rows; skips existing keys | No execution evidence in `pipeline.log` | **Not Executed** |
| **TC-15** | Error Handling | Incremental load rejects null/duplicate keys or schema mismatch | Malformed CSV in `data/incremental/` | Raises `ValueError` and rolls back transaction | No execution evidence in `pipeline.log` | **Not Executed** |
| **TC-16** | Database | Gold Star Schema build (`build_gold.sql`) | Populated `silver.*` tables | Creates & loads `dim_customers`, `dim_products`, `dim_date`, `fact_sales`; `0` missing keys | No SQL execution log stored in repository | **Not Executed** |
| **TC-17** | Database | Gold key & date relationship validation (`gold_relationship_validation.sql`) | Populated `gold.*` tables | `missing_customers = 0`, `missing_products = 0`, `missing_*_dates = 0`, `total_rows == unique_keys` | No SQL execution log stored in repository | **Not Executed** |
| **TC-18** | Pipeline / DAG | Airflow fallback when raw files are absent | Empty `/opt/airflow/project/data/raw` | Tasks 2–6 print `[SKIP]`; Task 7 runs `check_data.py` | No Docker Airflow run log in workspace | **Not Executed** |
| **TC-19** | Pipeline / DAG | Full Dockerized Airflow DAG run (`ecommerce_medallion_pipeline`) | 6 `REQUIRED_RAW_FILES` in `project/data/raw` + Linux ODBC driver + non-interactive DB auth | All 7 tasks in `project/` reach `success` state | Blocked in stock `docker-compose.yaml` (no `data/raw/`, missing Linux ODBC Driver, and hardcoded `ActiveDirectoryInteractive` auth) | **Not Executed** |
| **TC-20** | Error Handling | Airflow automatic retry on task exception | Simulated transient failure | Task enters `up_for_retry` up to `2` times (`2m` delay) | Not tested in Airflow | **Not Executed** |
| **TC-21** | Integration | `project/db_config.py` environment-variable connection | `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_AUTH` set | Returns valid ODBC 18 string | `db_config.py` is currently unreferenced by ETL scripts | **Not Executed** |
| **TC-22** | API / Error | DummyJSON API failure handling (timeout / HTTP 500) | Unreachable or `500` API response | Graceful timeout + logged error | `extract.ipynb` lacks timeout/status error handling | **Not Executed** |
| **TC-23** | Logging | Logging output formatting (`logging_config.py`) | `test_logging.py` executed | Writes `Silver Loading - Started` & `Completed successfully \| Rows: 18484` | `pipeline.log` (`2026-11-16 17:55:13`): Both lines recorded verbatim | **Passed** |
| **TC-24** | UAT | Power BI executive report validation (`ECommerce_Gold_Model.pbix`) | Connected Gold warehouse + Business Analyst review | Visual KPIs reconcile with `SELECT SUM(sales_amount) FROM gold.fact_sales` | `Page 1` in `.pbix` currently contains no visuals | **Not Executed** |
