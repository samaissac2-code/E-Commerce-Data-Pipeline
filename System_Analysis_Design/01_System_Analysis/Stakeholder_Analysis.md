# 1.4 Stakeholder Analysis

## 1. Overview

Because the **E-Commerce Data Integration & Analytics Pipeline** is an academic data engineering and business intelligence system rather than a consumer-facing web application, stakeholders center on pipeline engineering, warehouse administration, orchestration operations, and analytical reporting.

---

## 2. Stakeholder Identification & Responsibilities

| Stakeholder Group | Project Evidence / Context | Primary Responsibilities | Key Concerns & Success Criteria |
| :--- | :--- | :--- | :--- |
| **Data Engineers** | Primary authors of `extract.ipynb`, `load_bronze.py`, `transform.py`, `incremental_load.py`, `check_data.py`, `build_gold.sql`, and `ecommerce_pipeline_dag.py` (`owner: ahmed_ashraf`). | • Design and maintain extraction, cleansing, and transformation scripts.<br>• Build and validate Bronze, Silver, and Gold schemas.<br>• Author Airflow DAGs and data quality assertions.<br>• Resolve data anomalies (e.g., malformed dates, key mismatches). | • Clean, reproducible transformations (`0` PK/FK errors).<br>• Clear logging (`logs/pipeline.log`) and idempotent re-runs.<br>• Elimination of hardcoded paths/credentials. |
| **Project Team (Academic Team / Developers)** | Collaborative contributors evidenced by root vs. `project/` code synchronization, `project/db_config.py`, `Readme Transofmation.pdf`, and `ECommerce_Gold_Model.pbix`. | • Coordinate ETL, SQL warehouse, Airflow orchestration, and BI modeling workstreams.<br>• Maintain consistent schemas and documentation (`System_Analysis_Design/`).<br>• Present and validate end-to-end academic deliverables. | • Consistent integration between Python CSV outputs and SQL Gold tables.<br>• Alignment between proposal requirements and final deliverable. |
| **System / Database Administrators** | Evidenced by Azure SQL server configuration (`depi-ecommerce-server-2026.database.windows.net`, `za30612200107519@depi.eui.edu.eg`), `db_config.py` (Service Principal option), and `docker-compose.yaml`. | • Provision and secure Azure SQL Database (`ECommerceDataWarehouse`) and firewall/Entra ID access.<br>• Manage Docker Compose services (`postgres:15`, `airflow-webserver`, `airflow-scheduler`).<br>• Install ODBC drivers and manage environment secrets (`.env`). | • Secure non-interactive authentication (`ActiveDirectoryServicePrincipal` or SQL auth) instead of interactive user logins.<br>• Container stability, database availability, and timeout resilience. |
| **Business Analysts / End-Users** | Consumers of `gold.*` Star Schema tables and `ECommerce_Gold_Model.pbix` (`Page 1`). | • Define analytical KPIs (sales revenue, quantity, pricing, customer geography, product category mix).<br>• Build and interpret Power BI dashboards connected to Gold tables.<br>• Validate business rules (e.g., `sales = quantity × price`, handling of `19` null order dates). | • Single source of truth with no duplicate sales or orphan keys.<br>• Accurate historical dates (`dim_date`) and readable product/country attributes.<br>• Timely daily data refreshes. |

---

## 3. RACI Matrix

**Legend**: **R** = Responsible, **A** = Accountable, **C** = Consulted, **I** = Informed

| Pipeline Activity | Data Engineers | Project Team | System / DB Admins | Business Analysts |
| :--- | :---: | :---: | :---: | :---: |
| Raw Data Extraction (`extract.ipynb`) | **R** | **A** | **I** | **I** |
| Azure SQL Schema & Security Setup | **C** | **I** | **R / A** | **I** |
| Bronze Loading & Validation | **R** | **A** | **C** | **I** |
| Data Cleaning & Transformation (`transform.py`) | **R** | **A** | **I** | **C** |
| Gold Star Schema Build & Validation | **R** | **A** | **C** | **C** |
| Docker & Airflow Deployment (`docker-compose.yaml`) | **R** | **A** | **R** | **I** |
| Monitoring Execution Logs (`pipeline.log` / Airflow UI) | **R** | **I** | **C** | **I** |
| Analytical Reporting (`ECommerce_Gold_Model.pbix`) | **C** | **A** | **I** | **R** |
