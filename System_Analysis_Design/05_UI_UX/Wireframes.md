# 4.1 Wireframes & Mockups

## 1. Existing Interfaces vs. Proposed Mockups

Because this project is a **Data Engineering & Analytics Pipeline** (not a customer-facing e-commerce storefront), its user interfaces serve **Data Engineers / Operators** and **Business Analysts**:

| Interface | Implementation Status | Actual Artifact | Role |
| :--- | :--- | :--- | :--- |
| **Apache Airflow 2.10.2 Web UI** | **`[Implemented]`** | `docker-compose.yaml` (`airflow-webserver` on `http://localhost:8080`) | Operational monitoring of `ecommerce_medallion_pipeline`: DAG Grid/Graph views, manual triggering, retry status, and container task logs. |
| **Power BI Desktop Semantic Model** | **`[Partially Implemented]`** | `ECommerce_Gold_Model.pbix` (`Fluent2-CY26SU11` theme) | Connects the 4 Gold tables (`dim_customers`, `dim_products`, `dim_date`, `fact_sales`); `Page 1` (`1920×1080`) currently has an empty visual canvas. |
| **Unified Pipeline & DQ Wireframes** | **`[Not Implemented / Proposed]`** | Designed in Section 3 below | Proposed operator monitoring screens and analytical Power BI dashboard layout built strictly around actual pipeline metrics and Gold schema fields. |

---

## 2. Role of Existing Apache Airflow Web Interface (`:8080`)

In the current Docker deployment, Apache Airflow's built-in UI already handles core orchestration observability without requiring custom frontend code:
* **DAGs View**: Displays `ecommerce_medallion_pipeline`, `@daily` schedule, owner (`ahmed_ashraf`), and last run outcome.
* **Graph / Grid View**: Visualizes the 7-task linear dependency chain (`check_raw_files_status` → `test_connection` → `load_bronze` → `validate_bronze` → `transform_data` → `validate_silver` → `check_local_data_quality`) and task states (`success`, `skipped` when raw CSVs are missing, `up_for_retry`, `failed`).
* **Logs Tab**: Surfaces stdout prints (`[PASS]`, `[FAIL]`, `[SKIP]`, `Saved dim_customer.csv | Shape: ...`) captured per task instance.

---

## 3. Proposed Wireframes & Mockups

> **Important Note on Proposed Mockups**: Section 3 mockups contain **illustrative sample UI layouts only** (`[Not Implemented / Proposed]`). In the current repository state, `data/raw/` is absent (so the Airflow DAG executes `[SKIP]` for DB/transform steps), and unattended Docker DB execution is blocked by `ActiveDirectoryInteractive`.

### 3.1 Wireframe 1: ETL Pipeline Overview Dashboard `[Not Implemented / Proposed]` *(Illustrative Mockup)*

Consolidates Airflow DAG state, Azure SQL Medallion row counts, and latest `pipeline.log` health into one operational landing screen.

```text
+---------------------------------------------------------------------------------------------------+
|  E-COMMERCE DATA PIPELINE MONITOR                              [Trigger DAG]   [Env: Docker/Dev]  |
+---------------------------------------------------------------------------------------------------+
|  +-----------------------+  +-----------------------+  +-----------------------+  +-------------+ |
|  | Last DAG Run          |  | Bronze Tables Loaded  |  | Gold Fact Sales Rows  |  | Quality     | |
|  | SUCCESS (@daily)      |  | 6 / 6 (97,294 rows)   |  | 60,398 rows           |  | PASS (0 err)| |
|  +-----------------------+  +-----------------------+  +-----------------------+  +-------------+ |
|                                                                                                   |
|  MEDALLION LAYER FLOW & ROW COUNTS                                                                |
|  +-------------------+      +-------------------+      +-------------------+      +-------------+ |
|  | 1. RAW (CSV/API)  | ---> | 2. BRONZE (SQL)   | ---> | 3. SILVER (SQL)   | ---> | 4. GOLD     | |
|  | 7 files staged    |      | crm_cust: 18,494  |      | Key checks: PASS  |      | cust:18,484 | |
|  | products_api: 30  |      | crm_sales: 60,398 |      | (Loader external) |      | prod:   295 | |
|  +-------------------+      +-------------------+      +-------------------+      +-------------+ |
|                                                                                                   |
|  RECENT PIPELINE RUN HISTORY                                                                      |
|  | Run ID                  | Trigger   | Raw Files | Duration | Status      | Alerts          |   |
|  | scheduled__2026-11-16   | @daily    | 6/6 Found | 4m 12s   | [SUCCESS]   | 19 null ord_dt  |   |
|  | manual__2026-11-16_01   | Manual    | Missing   | 0m 18s   | [SKIP_RAW]  | Local DQ only   |   |
+---------------------------------------------------------------------------------------------------+
```

---

### 3.2 Wireframe 2: Pipeline Execution Status (Task-Level Monitor) `[Not Implemented / Proposed]` *(Illustrative View Extending Airflow Graph)*

```text
+---------------------------------------------------------------------------------------------------+
|  DAG: ecommerce_medallion_pipeline   |   Run: scheduled__2026-11-16   |   Retries Allowed: 2       |
+---------------------------------------------------------------------------------------------------+
|                                                                                                   |
|  [1. check_raw_files] --> [2. test_connection] --> [3. load_bronze] --> [4. validate_bronze]      |
|     Status: SUCCESS          Status: SUCCESS         Status: SUCCESS      Status: SUCCESS         |
|     6/6 CSVs present         DB: ECommerceDW         Rows: 97,294         Parity: 100%            |
|                                                                                  |                |
|                                                                                  v                |
|  [7. check_local_dq]  <-- [6. validate_silver] <-- [5. transform_data]                            |
|     Status: SUCCESS          Status: SUCCESS         Status: SUCCESS                              |
|     PK/FK: PASSED            Null/Dup Keys: 0        dim_cust: 18,484 | dim_prd: 295              |
|                                                                                                   |
|  STANDALONE / MANUAL EXTENSIONS (OUTSIDE CURRENT DAG)                                             |
|  [ ] extract.ipynb (6 GitHub CSVs + dummyjson.com/products)    [ ] build_gold.sql (Star Schema)   |
|  [ ] incremental_load.py (data/incremental/*.csv)              [ ] gold_relationship_validation   |
+---------------------------------------------------------------------------------------------------+
```

---

### 3.3 Wireframe 3: Data Quality Monitoring Dashboard `[Not Implemented / Proposed]`

Visualizes metrics currently printed to stdout and `logs/pipeline.log` by `check_data.py`, `validate_bronze.py`, `validate_silver.py`, and `gold_relationship_validation.sql`.

```text
+---------------------------------------------------------------------------------------------------+
|  DATA QUALITY & INTEGRITY AUDIT                           [Run check_data.py]   [Filter: All]     |
+---------------------------------------------------------------------------------------------------+
|  PRIMARY KEY & REFERENTIAL INTEGRITY GATES                                                        |
|  [PASS] dim_customer.cst_id        (Nulls: 0 | Duplicates: 0)                                     |
|  [PASS] dim_product.product_key    (Nulls: 0 | Duplicates: 0)                                     |
|  [PASS] fact_sales -> customer     (Missing Refs: 0 | Null Refs: 0)                               |
|  [PASS] fact_sales -> product      (Missing Refs: 0 | Null Refs: 0)                               |
|  [PASS] gold.fact_sales -> dim_date (Order/Ship/Due missing keys: 0 after build_gold repair)      |
|                                                                                                   |
|  ANOMALIES & WARNINGS DETECTED (RAW VS. TRANSFORMED)                                              |
|  | Dataset               | Rows   | Missing Values | Rule / Action Applied                    |   |
|  | crm_cust_info.csv     | 18,494 | 4,608          | 4 null IDs dropped; 6 dupes removed      |   |
|  | erp_cust_az12.csv     | 18,484 | 1,472          | 16 future BDATE set to NaT; NAS stripped |   |
|  | crm_prd_info.csv      | 397    | 216            | 200 end_dt rebuilt; active only (295)    |   |
|  | crm_sales_details.csv | 60,398 | 15             | Sales/price recalculated; 19 null ord_dt |   |
|  | products_api.csv      | 30     | 15             | Extracted; excluded from Gold transform  |   |
+---------------------------------------------------------------------------------------------------+
```

---

### 3.4 Wireframe 4: Execution Logs Viewer `[Not Implemented / Proposed]` *(UI Wrapper over `logs/pipeline.log`)*

```text
+---------------------------------------------------------------------------------------------------+
|  PIPELINE EXECUTION LOGS (logs/pipeline.log)       Level: [ALL v]  Stage: [ALL v]  Search: [____] |
+---------------------------------------------------------------------------------------------------+
|  2026-11-16 19:10:45 | INFO    | ECOMMERCE DATA QUALITY PIPELINE STARTED                          |
|  2026-11-16 19:10:45 | WARNING | crm_cust_info.csv - Missing values: 4608                         |
|  2026-11-16 19:10:45 | INFO    | Customer Primary Key PASSED                                      |
|  2026-11-16 19:10:45 | INFO    | Customer Relationship PASSED                                     |
|  2026-11-16 19:17:36 | ERROR   | Bronze Validation - Failed | TCP Provider: Timeout error [258]   |
|  2026-11-16 19:18:53 | INFO    | Bronze Validation - crm_sales_details - Completed | Rows: 60398  |
|  2026-11-16 20:33:49 | INFO    | Silver Validation - Completed successfully | Rows: None          |
+---------------------------------------------------------------------------------------------------+
|  Showing 7 of 139 log lines                                                   [Download .log]     |
+---------------------------------------------------------------------------------------------------+
```

---

### 3.5 Wireframe 5: E-Commerce Data Analytics Dashboard (`ECommerce_Gold_Model.pbix` — `Page 1` Proposal) `[Not Implemented / Proposed]`

Designed specifically for the 4 tables inside `ECommerce_Gold_Model.pbix` (`gold.fact_sales`, `gold.dim_customers`, `gold.dim_products`, `gold.dim_date`), matching its `1920×1080` `Page 1` canvas and `Fluent2-CY26SU11` theme.

```text
+---------------------------------------------------------------------------------------------------+
|  E-COMMERCE SALES & CUSTOMER ANALYTICS (Power BI - Gold Model)   [Year: All v] [Country: All v]   |
+---------------------------------------------------------------------------------------------------+
|  +--------------------+  +--------------------+  +--------------------+  +--------------------+   |
|  | Total Sales Amount |  | Total Orders       |  | Total Units Sold   |  | Active Customers   |   |
|  | SUM(sales_amount)  |  | COUNTD(order_num)  |  | SUM(quantity)      |  | COUNTD(customer_key|   |
|  +--------------------+  +--------------------+  +--------------------+  +--------------------+   |
|                                                                                                   |
|  +-----------------------------------------------+  +-------------------------------------------+ |
|  | Sales Revenue Trend Over Time                 |  | Sales by Product Category & Subcategory   | |
|  | (Line Chart: dim_date.year/month vs           |  | (Clustered Bar: dim_products.category /   | |
|  |  SUM(fact_sales.sales_amount))                |  |  subcategory vs SUM(sales_amount))        | |
|  +-----------------------------------------------+  +-------------------------------------------+ |
|                                                                                                   |
|  +-----------------------------------------------+  +-------------------------------------------+ |
|  | Revenue by Customer Country                   |  | Top 10 Products & Product Line Mix        | |
|  | (Map / Horizontal Bar: dim_customers.country  |  | (Table / Donut: product_name,             | |
|  |  vs SUM(sales_amount) incl. Unknown)          |  |  product_line, cost, sales_amount)        | |
|  +-----------------------------------------------+  +-------------------------------------------+ |
+---------------------------------------------------------------------------------------------------+
```
