# 1.6 Functional Requirements

Each functional requirement is assigned a unique identifier (`FR-01`–`FR-22`), priority level, implementation status, and direct traceability to actual project artifacts.

---

## 1. Data Extraction Requirements

| ID | Requirement Description | Priority | Status | Source Traceability |
| :--- | :--- | :--- | :--- | :--- |
| **FR-01** | The system shall extract six raw CRM and ERP datasets (`crm_cust_info.csv`, `crm_prd_info.csv`, `crm_sales_details.csv`, `erp_cust_az12.csv`, `erp_loc_a101.csv`, `erp_px_cat_g1v2.csv`) from remote CSV URLs into `data/raw/`. | Must Have | `[Implemented]` *(Standalone Notebook)* | `extract.ipynb` (in `extract.zip`) |
| **FR-02** | The system shall fetch product catalog JSON data from the DummyJSON REST API (`https://dummyjson.com/products`) and persist it as `data/raw/products_api.csv`. | Should Have | `[Implemented]` *(Standalone Notebook)* | `extract.ipynb` (in `extract.zip`) |
| **FR-03** | The system shall integrate `products_api.csv` into downstream transformation and warehouse tables. | Could Have | `[Not Implemented / Proposed]` | `Readme Transofmation.pdf` (notes API file unused) |

---

## 2. Raw Ingestion (Bronze Layer) & Incremental Loading Requirements

| ID | Requirement Description | Priority | Status | Source Traceability |
| :--- | :--- | :--- | :--- | :--- |
| **FR-04** | The system shall connect to Azure SQL Database (`ECommerceDataWarehouse`) via ODBC (`pyodbc`) and verify target `bronze.*` table availability. | Must Have | `[Implemented]` | `test_connection.py`, `load_bronze.py`, `project/db_config.py` |
| **FR-05** | The system shall bulk-load all 6 raw CSV files into corresponding `bronze.*` tables (`fast_executemany=True`) while enforcing an empty-table guard to prevent duplicate full loads. | Must Have | `[Implemented]` | `load_bronze.py`, `table_bronze (1).sql` |
| **FR-06** | The system shall support incremental ingestion from `data/incremental/*.csv` by validating key columns (`non-null`, `unique`), verifying exact column alignment against `INFORMATION_SCHEMA.COLUMNS`, and inserting only records whose composite keys do not already exist in `bronze.*`. | Should Have | `[Partially Implemented]` *(Standalone; Bronze insert-only)* | `incremental_load.py` |

---

## 3. Data Validation & Data Quality Requirements

| ID | Requirement Description | Priority | Status | Source Traceability |
| :--- | :--- | :--- | :--- | :--- |
| **FR-07** | The system shall verify row-count parity between every raw CSV file and its corresponding Azure SQL `bronze.*` table. | Must Have | `[Implemented]` | `validate_bronze.py` |
| **FR-08** | The system shall validate `silver.*` tables in Azure SQL for `NULL` primary/candidate keys and duplicate key combinations across all 6 tables. | Must Have | `[Implemented]` *(Does not halt DAG on warning)* | `validate_silver.py` |
| **FR-09** | The system shall audit local raw CSVs (expected row counts, missing values, duplicates) and processed Gold CSVs (`dim_customer.csv`, `dim_product.csv`, `fact_sales.csv`) for primary key uniqueness and referential integrity. | Must Have | `[Implemented]` | `check_data.py` |
| **FR-10** | The system shall validate Gold Star Schema tables for row counts, non-null `customer_key` and `product_key` foreign keys, valid `dim_date` joins (`order`, `shipping`, `due`), and dimension surrogate key uniqueness. | Must Have | `[Implemented]` *(Manual SQL scripts)* | `gold_validation.sql`, `gold_relationship_validation.sql`, `build_gold.sql` |

---

## 4. Data Cleaning & Transformation Requirements

| ID | Requirement Description | Priority | Status | Source Traceability |
| :--- | :--- | :--- | :--- | :--- |
| **FR-11** | The system shall clean customer data by dropping rows with null `cst_id`, trimming whitespace on names, deduplicating by latest `cst_create_date`, standardizing ERP prefixes (`NAS`, `-`), normalizing gender (`M`/`F`/`U`) and country names (`USA`/`US`→`United States`, `DE`→`Germany`), nullifying future birth dates, and joining CRM + ERP customer/location datasets. | Must Have | `[Implemented]` | `transform.py` (`dim_customer.csv`) |
| **FR-12** | The system shall clean product data by filling null `prd_cost` with `0`, mapping `prd_line` codes (`R`, `M`, `T`, `S`), splitting `prd_key` into `cat_code` and `product_key`, reconstructing `prd_end_dt` (`next_start - 1 day`), filtering to active/current product versions (`prd_end_dt IS NULL`), and joining `erp_px_cat_g1v2`. | Must Have | `[Implemented]` | `transform.py` (`dim_product.csv`) |
| **FR-13** | The system shall clean sales transactions by parsing integer `YYYYMMDD` dates into dates, recalculating invalid/mismatched `sls_sales` (`sls_quantity * abs(sls_price)`) and missing/non-positive `sls_price` (`sls_sales / sls_quantity`), and preserving all `60,398` sales rows. | Must Have | `[Implemented]` | `transform.py` (`fact_sales.csv`) |
| **FR-14** | The system shall populate Azure SQL `silver.*` tables from `bronze.*` using automated SQL or Python transformations. | Must Have | `[Not Implemented / Proposed]` *(Missing from repo)* | `table_silver (1).sql` exists; loader absent |
| **FR-15** | The system shall construct and populate the Azure SQL Gold Star Schema (`gold.dim_customers`, `gold.dim_products`, `gold.dim_date`, `gold.fact_sales`) with `IDENTITY(1,1)` surrogate keys, repaired order dates (`SO64339`, `SO65340`, `OUTER APPLY`), and derived calendar attributes. | Must Have | `[Implemented]` *(Manual T-SQL)* | `build_gold.sql` |
| **FR-16** | The system shall preserve historical dimension attribute changes using Slowly Changing Dimension Type 2 (SCD Type 2). | Could Have | `[Not Implemented / Proposed]` | `Readme Transofmation.pdf` (explicitly states history not kept) |

---

## 5. Orchestration, Logging & Analytics Requirements

| ID | Requirement Description | Priority | Status | Source Traceability |
| :--- | :--- | :--- | :--- | :--- |
| **FR-17** | The system shall orchestrate ETL tasks on a daily schedule (`@daily`, `catchup=False`) using Apache Airflow, checking the 6 `REQUIRED_RAW_FILES` in `/opt/airflow/project/data/raw` and gracefully executing `[SKIP]` fallback when raw CSVs are absent. | Must Have | `[Partially Implemented]` *(Executes 6 `project/` scripts; omits extract, Silver load, incremental, Gold SQL)* | `dags/ecommerce_pipeline_dag.py` |
| **FR-18** | The system shall retry failed Airflow tasks automatically up to 2 times with a 2-minute delay. | Should Have | `[Implemented]` | `dags/ecommerce_pipeline_dag.py` |
| **FR-19** | The system shall write timestamped execution lifecycle events (`Started`, `Completed successfully`, `Failed`) and row counts to `logs/pipeline.log`. | Must Have | `[Partially Implemented]` *(Not used in `transform.py`)* | `logging_config.py`, `check_data.py` |
| **FR-20** | Database connection scripts shall retrieve credentials and drivers from environment variables (`db_config.py`) rather than hardcoded values. | Must Have | `[Partially Implemented]` *(`db_config.py` exists but is unused)* | `project/db_config.py` |
| **FR-21** | The system shall expose the Gold Star Schema (`dim_customers`, `dim_products`, `dim_date`, `fact_sales`) to Power BI Desktop for analytical visualization. | Must Have | `[Partially Implemented]` *(Model loaded; `Page 1` empty)* | `ECommerce_Gold_Model.pbix` |
| **FR-22** | The system shall provide automated unit and integration tests executed prior to deployment. | Should Have | `[Not Implemented / Proposed]` | `test_connection.py`, `test_logging.py` (smoke scripts only) |
