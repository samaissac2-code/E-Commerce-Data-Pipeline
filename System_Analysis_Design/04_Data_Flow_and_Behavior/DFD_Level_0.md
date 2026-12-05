# 3.1 Data Flow Diagram — Level 0 (Context Diagram)

## 1. Purpose

The **Level 0 Data Flow Diagram (Context Diagram)** establishes the system boundary of the **E-Commerce Data Integration & Analytics Pipeline** (`Process 0`) and shows all external entities that supply raw data, trigger/monitor execution, or consume curated analytical outputs.

---

## 2. DFD Level 0 Diagram

```mermaid
flowchart LR
    EXT_GH["External Entity:\nGitHub CRM & ERP Repository\n(DataWithBaraa CSVs)"]
    EXT_API["External Entity:\nDummyJSON REST API\n(dummyjson.com/products)"]
    EXT_DE["External Entity:\nData Engineer / Admin"]
    EXT_BA["External Entity:\nBusiness Analyst"]

    P0(("0\nE-Commerce Data\nIntegration & Analytics\nPipeline"))

    EXT_GH -->|"6 CRM & ERP Raw CSV Datasets\n(Customers, Products, Sales, Locations, Categories)"| P0
    EXT_API -->|"JSON Product Catalog Payload\n(30 Products, 22 Attributes)"| P0
    EXT_DE -->|"Incremental CSV Drops, Manual Trigger,\nAirflow Schedule & DB Credentials"| P0
    P0 -->|"Execution Status, Airflow UI Views,\nQuality Reports & pipeline.log"| EXT_DE
    P0 -->|"Gold Star Schema Tables\n(dim_customers, dim_products, dim_date, fact_sales)"| EXT_BA
```

---

## 3. Context Elements Summary

| Element | Kind | Description in Actual Project |
| :--- | :--- | :--- |
| **Process 0** | System Process | Complete pipeline spanning `extract.ipynb`, `dags/ecommerce_pipeline_dag.py`, Python ETL/DQ scripts, Azure SQL (`ECommerceDataWarehouse`), and Power BI semantic model. |
| **GitHub CRM & ERP Repository** | External Entity | Supplies 6 static raw CSV extracts (`crm_cust_info.csv`, `crm_prd_info.csv`, `crm_sales_details.csv`, `erp_cust_az12.csv`, `erp_loc_a101.csv`, `erp_px_cat_g1v2.csv`). |
| **DummyJSON REST API** | External Entity | Supplies live HTTP JSON response from `https://dummyjson.com/products` (`products_api.csv`). |
| **Data Engineer / Admin** | External Entity | Supplies incremental CSVs (`data/incremental/`), triggers/monitors Airflow DAG (`http://localhost:8080`), runs standalone scripts (`extract.ipynb`, `build_gold.sql`), and inspects `logs/pipeline.log`. |
| **Business Analyst** | External Entity | Queries curated Gold Star Schema tables via `ECommerce_Gold_Model.pbix`. |
