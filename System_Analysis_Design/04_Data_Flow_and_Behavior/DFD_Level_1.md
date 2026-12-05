# 3.1 Data Flow Diagram — Level 1 (Detailed DFD)

## 1. Purpose

The **Level 1 Data Flow Diagram** decomposes `Process 0` into its concrete internal processes, intermediate data stores, and data flows, accurately reflecting both the **local Pandas CSV workflow** and the **Azure SQL Medallion Warehouse workflow**.

---

## 2. DFD Level 1 Diagram

```mermaid
flowchart TB
    GH["GitHub CSV Repo"]
    API["DummyJSON REST API"]
    DE["Data Engineer"]
    BA["Business Analyst\n(Power BI)"]

    P1(("1.0\nExtract Raw Data\n[extract.ipynb]"))
    P2(("2.0\nIngest & Validate Bronze\n[load_bronze.py,\nvalidate_bronze.py,\nincremental_load.py]"))
    P3(("3.0\nBronze to Silver Load\n[Missing in Repo /\nvalidate_silver.py]"))
    P4(("4.0\nClean & Transform\n[transform.py]"))
    P5(("5.0\nBuild & Validate Gold\n[build_gold.sql,\ngold_validation.sql]"))
    P6(("6.0\nAudit Quality & Log\n[check_data.py,\nlogging_config.py]"))

    D1[("D1: data/raw/*.csv\n& data/incremental/*.csv")]
    D2[("D2: Azure SQL\nbronze.* Tables")]
    D3[("D3: Azure SQL\nsilver.* Tables")]
    D4[("D4: data/processed/*.csv\n(dim_customer, dim_product,\nfact_sales)")]
    D5[("D5: Azure SQL\ngold.* Star Schema")]
    D6[("D6: logs/pipeline.log\n& Airflow Metadata DB")]

    GH -->|"6 CSV Streams"| P1
    API -->|"JSON Products"| P1
    P1 -->|"7 Raw CSVs"| D1

    DE -->|"Incremental CSVs"| D1
    D1 -->|"Raw & Delta CSVs"| P2
    P2 -->|"Bulk & Delta Inserts"| D2
    P2 -->|"Row Count Logs"| D6

    D2 -.->|"External/Missing Load"| P3
    P3 -->|"Staged Tables & Key Checks"| D3
    P3 -->|"Validation Logs"| D6

    D1 -->|"6 CRM/ERP CSVs"| P4
    P4 -->|"Cleaned Star CSVs"| D4

    D3 -->|"Cleaned Staging Rows"| P5
    P5 -->|"Surrogate Keys & Facts"| D5

    D1 -->|"Raw Audit"| P6
    D4 -->|"PK/FK Audit"| P6
    P6 -->|"Quality Events"| D6
    D6 -->|"Logs & Status"| DE

    D5 -->|"Star Schema Dataset"| BA
```

---

## 3. Process & Data Store Dictionary

### Processes
| Process | Implementation Artifact(s) | Inputs | Outputs | Status |
| :--- | :--- | :--- | :--- | :--- |
| **1.0 Extract Raw Data** | `extract.ipynb` (`extract.zip`) | GitHub URLs, DummyJSON JSON | 7 CSVs in `D1` | `[Implemented]` *(Standalone Notebook)* |
| **2.0 Ingest & Validate Bronze** | `project/load_bronze.py`, `project/validate_bronze.py`, `incremental_load.py` | `D1` (`data/raw/`, `data/incremental/`) | Rows in `D2` (`bronze.*`), logs in `D6` | `[Partially Implemented]` *(Incremental standalone)* |
| **3.0 Bronze to Silver Load & Validation** | `project/validate_silver.py` *(Silver loader missing from repo)* | `D2` (`bronze.*`) | `D3` (`silver.*`), logs in `D6` | `[Partially Implemented]` *(Loader missing)* |
| **4.0 Clean & Transform** | `project/transform.py` (root copy hardcodes `D:\DEPI_project`) | `D1` (6 CRM/ERP CSVs) | 3 CSVs in `D4` (`data/processed/`) | `[Implemented]` |
| **5.0 Build & Validate Gold** | `build_gold.sql`, `gold_validation.sql`, `gold_relationship_validation.sql` | `D3` (`silver.*`) | 4 Star Schema tables in `D5` (`gold.*`) | `[Implemented]` *(Manual SQL)* |
| **6.0 Audit Quality & Log** | `project/check_data.py`, `logging_config.py` | `D1`, `D4` | Quality audit entries in `D6` | `[Implemented]` |

### Data Stores
* **`D1` (`data/raw/` & `data/incremental/`)**: Local CSV staging folders (git-ignored / created at runtime).
* **`D2` (`bronze.*`)**: 6 raw tables in Azure SQL `ECommerceDataWarehouse`.
* **`D3` (`silver.*`)**: 6 staged tables in Azure SQL `ECommerceDataWarehouse`.
* **`D4` (`data/processed/`)**: Local Pandas-cleaned `dim_customer.csv`, `dim_product.csv`, `fact_sales.csv`.
* **`D5` (`gold.*`)**: `gold.dim_customers`, `gold.dim_products`, `gold.dim_date`, `gold.fact_sales`.
* **`D6` (`logs/pipeline.log` / `project/logs/pipeline.log` & PostgreSQL `airflow`)**: Timestamped operational logs (`check_data.py` writes to `<script_dir>/logs/pipeline.log`, whereas `logging_config.py` writes to `./logs/pipeline.log`) and Airflow task state metadata.
