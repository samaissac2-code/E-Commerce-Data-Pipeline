# 1.1 Problem Statement

## 1. Business Context

E-commerce organizations generate operational data across disparate enterprise systems—most notably **Customer Relationship Management (CRM)** platforms, **Enterprise Resource Planning (ERP)** systems, and external **product catalog APIs**. When these datasets remain siloed in raw extracts, analysts cannot answer cross-functional questions such as revenue by product category, customer demographics by country, or order-to-ship fulfillment performance without performing repetitive, error-prone manual spreadsheet merges.

In the **E-Commerce Data Integration & Analytics Pipeline** project, raw operational records originate from two primary source systems (CRM and ERP CSV extracts) plus an external REST API (`DummyJSON`), and must be unified into a single, validated analytical Star Schema inside **Azure SQL Database (`ECommerceDataWarehouse`)** for downstream **Power BI** reporting (`ECommerce_Gold_Model.pbix`).

---

## 2. Specific Technical & Data Quality Problems Observed in Actual Source Data

Inspection of [project/transform.py](../../project/transform.py), [build_gold.sql](../../build_gold.sql), [check_data.py](../../check_data.py), [Readme Transofmation.pdf](../../Readme%20Transofmation.pdf), and [logs/pipeline.log](../../logs/pipeline.log) reveals concrete, verifiable data and engineering problems that this system is designed to resolve:

### 2.1 Fragmented Multi-Source Data & Key Mismatches
* **Disparate Customer Records**: Customer attributes are split across three files—`crm_cust_info.csv` (18,494 rows), `erp_cust_az12.csv` (18,484 rows), and `erp_loc_a101.csv` (18,484 rows)—with incompatible key formats. CRM stores `cst_key` as `AW00011000`, whereas ERP customer records prefix keys with `NAS` (`NASAW00011000`) and ERP location records embed hyphens (`AW-00011000`).
* **Composite Product Keys**: In `crm_prd_info.csv` (397 rows), `prd_key` combines category and product identifiers (e.g., `CO-PE-...`), while `erp_px_cat_g1v2.csv` (37 rows) uses underscore-delimited category IDs (`CO_PE`) and `crm_sales_details.csv` joins only on the substring from character 7 onward (`sls_prd_key`).
* **Unintegrated REST API Feed**: `extract.ipynb` retrieves 30 JSON product records (`22` attributes) from `https://dummyjson.com/products` into `products_api.csv`, but this feed is not yet integrated into the warehouse pipeline.

### 2.2 Severe Raw Data Quality Defects
Logged runs in [logs/pipeline.log](../../logs/pipeline.log) and transformation rules in [Readme Transofmation.pdf](../../Readme%20Transofmation.pdf) document high volumes of missing and malformed values in raw inputs:
* **Missing Values Across Raw Extracts**: `crm_cust_info.csv` contains `4,608` missing values; `erp_cust_az12.csv` contains `1,472`; `erp_loc_a101.csv` contains `332`; `crm_prd_info.csv` contains `216`; `crm_sales_details.csv` contains `15`; and `products_api.csv` contains `15`.
* **Invalid & Duplicate Identifiers**: `crm_cust_info.csv` contains `4` rows with `NULL` `cst_id` (unjoinable to sales) and `6` duplicate customer rows requiring temporal deduplication on `cst_create_date`.
* **Inconsistent Categorical & Whitespace Formatting**: Customer first and last names have leading/trailing whitespace; gender values mix `'MALE'`, `'M'`, `'FEMALE'`, `'F'`, and blanks across CRM and ERP; country codes mix `'USA'`, `'US'`, `'DE'`, and blanks; product lines use single-letter codes (`R`, `M`, `T`, `S`).
* **Corrupted Dates & Chronology Anomalies**: `erp_cust_az12.csv` contains `16` future birth dates (e.g., year 9999); `crm_prd_info.csv` contains `200` rows where `prd_end_dt` precedes `prd_start_dt`; `crm_sales_details.csv` stores dates as 8-digit integers (`20101229`) with `19` malformed/missing order dates (including orders `SO64339` and `SO65340` repaired explicitly in [build_gold.sql](../../build_gold.sql)).
* **Financial Calculation Inconsistencies**: Sales lines contain `NULL`, zero, or negative `sls_sales` / `sls_price` values, or `sls_sales` values that disagree with `sls_quantity * abs(sls_price)`.
* **Referential Gaps**: `7` pedal products (category `CO_PE`) lack a matching row in `erp_px_cat_g1v2.csv`, and `17` products lack source `prd_line` values.

### 2.3 Lack of Orchestration, Traceability & Single Source of Truth
* **Manual Reporting Bottlenecks**: Without an automated pipeline and Star Schema warehouse, analysts must repeatedly clean 60,398+ sales rows and dimension tables manually.
* **Operational & Deployment Challenges Observed**: Historical logs in [logs/pipeline.log](../../logs/pipeline.log) show Azure SQL TCP login timeouts (`[08001] Timeout error [258]`), failed re-runs when Bronze tables are already populated (`Table bronze.crm_cust_info is not empty`), hardcoded `Authentication=ActiveDirectoryInteractive` blocking unattended Docker execution, and path divergences between root Windows scripts (`D:\DEPI_project\...`) and containerized Airflow paths (`/opt/airflow/project`).

---

## 3. Problem Summary Matrix

| Problem ID | Category | Concrete Evidence in Project | Current Resolution Status |
| :--- | :--- | :--- | :--- |
| **PROB-01** | Heterogeneous CRM/ERP/API sources | `extract.ipynb` pulls 6 GitHub CSVs + DummyJSON REST API | `[Partially Implemented]` (CSV integrated; API pending) |
| **PROB-02** | Cross-system key format mismatches | `NAS` prefix & `-` stripping in `transform.py` | `[Implemented]` |
| **PROB-03** | Duplicate & null customer records | `4` null IDs, `6` duplicates removed in `transform.py` | `[Implemented]` |
| **PROB-04** | Corrupted dates & product overlaps | `16` future `BDATE`, `200` inverted `prd_end_dt`, `19` null order dates | `[Implemented]` (19 null `sls_order_dt` left empty in CSV; repaired per-order in `build_gold.sql`) |
| **PROB-05** | Inconsistent `sls_sales` / `sls_price` | Recalculated via `np.where` in `transform.py` | `[Implemented]` |
| **PROB-06** | Lack of automated end-to-end execution | Airflow DAG covers Bronze/Transform/Quality; omits Extract & Gold SQL | `[Partially Implemented]` |
| **PROB-07** | No historical SCD Type 2 tracking | `transform.py` & `build_gold.sql` retain latest product/customer snapshot only | `[Not Implemented / Proposed]` |
