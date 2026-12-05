# 6.3 Deployment Strategy

## 1. Environment Overview

The project supports two operational modes:
1. **Local Host Development / Manual Execution (Windows)**: Runs `extract.ipynb`, standalone Python scripts (`incremental_load.py`, root `load_bronze.py` / `transform.py` which hardcode `D:\DEPI_project\data\...`, or `project/` relative-path scripts), Azure SQL scripts via SSMS/Azure Data Studio (`ActiveDirectoryInteractive` MFA), and Power BI Desktop (`ECommerce_Gold_Model.pbix`).
2. **Containerized Orchestration (Docker Compose + Apache Airflow)**: Runs `postgres:15`, `airflow-init`, `airflow-webserver`, and `airflow-scheduler` (`apache/airflow:2.10.2-python3.11`) mounting `./dags`, `./project`, and `./logs`, executing **only** the 6 `project/` scripts referenced by `ecommerce_pipeline_dag.py` (`test_connection.py`, `load_bronze.py`, `validate_bronze.py`, `transform.py`, `validate_silver.py`, `check_data.py`).

---

## 2. Software & Dependency Requirements

### Actual Dependencies Observed
* **Host / Notebook**: Python 3.11+, `pandas`, `numpy`, `pyodbc`, `requests`, Jupyter (`extract.ipynb`), Microsoft ODBC Driver 17 (or 18) for SQL Server, Power BI Desktop.
* **Docker Airflow Container** ([docker-compose.yaml](../../docker-compose.yaml)):
  * Base image: `apache/airflow:2.10.2-python3.11`
  * Pip additions: `_PIP_ADDITIONAL_REQUIREMENTS=pandas numpy pyodbc`
  * Metadata DB: `postgres:15`

### Proposed `requirements.txt` (Missing from Repository)
Create a pinned `requirements.txt` and `Dockerfile` extending `apache/airflow:2.10.2-python3.11` to install Microsoft's Linux `msodbcsql18` + `unixodbc-dev` system libraries (required for `pyodbc` to connect to Azure SQL from Linux containers).

---

## 3. Database Configuration

### 3.1 Azure SQL Data Warehouse (`ECommerceDataWarehouse`)
1. Execute [create_schema (1).sql](../../create_schema%20%281%29.sql) to create `bronze`, `silver`, and `gold`.
2. Execute [table_bronze (1).sql](../../table_bronze%20%281%29.sql) and [table_silver (1).sql](../../table_silver%20%281%29.sql).
3. Configure Azure SQL Firewall rules to allow developer IPs and Docker host egress IP.
4. **Authentication Remediation (Critical for Unattended Docker Execution)**:
   * Current scripts (`load_bronze.py`, `validate_bronze.py`, `validate_silver.py`, `incremental_load.py`, `test_connection.py` in both root and `project/`) hardcode `Authentication=ActiveDirectoryInteractive`, which opens an interactive browser MFA prompt and **cannot run unattended inside headless Docker containers**.
   * Refactor all scripts to import `get_connection_string()` from [project/db_config.py](../../project/db_config.py) and supply `.env` variables (`DB_DRIVER`, `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_AUTH=ActiveDirectoryServicePrincipal` or SQL auth).

### 3.2 PostgreSQL 15 (Airflow Metadata)
Configured automatically via `docker-compose.yaml`:
* `POSTGRES_USER=airflow`, `POSTGRES_PASSWORD=airflow`, `POSTGRES_DB=airflow`, port `5432`.
* `airflow-init` runs `airflow db migrate` once `postgres` passes `pg_isready`. *(For production, replace default credentials with `.env` secrets and add a named Docker volume for PostgreSQL data persistence.)*

---

## 4. Airflow & Docker Configuration

* **Executor**: `AIRFLOW__CORE__EXECUTOR=LocalExecutor`
* **DAG Loading**: `./dags:/opt/airflow/dags`, `./project:/opt/airflow/project`, `./logs:/opt/airflow/logs`
* **Examples Disabled**: `AIRFLOW__CORE__LOAD_EXAMPLES=False`
* **Webserver**: Port `8080`, `WORKERS=1`, `WEB_SERVER_WORKER_TIMEOUT=300`, healthcheck on `/health`.
* **DAG Schedule**: `ecommerce_medallion_pipeline` runs `@daily` (`start_date=2026-11-01`, `catchup=False`, `retries=2`, `retry_delay=2m`).

---

## 5. Step-by-Step Execution Process

1. **Extract Raw Data**: Run `extract.ipynb` (inside `extract.zip`) and ensure the 6 `REQUIRED_RAW_FILES` (`crm_cust_info.csv`, `crm_prd_info.csv`, `crm_sales_details.csv`, `erp_cust_az12.csv`, `erp_loc_a101.csv`, `erp_px_cat_g1v2.csv`, plus optional `products_api.csv`) reside in `project/data/raw/` (currently absent from the repository; if missing, the DAG skips DB/transform tasks via `[SKIP]`).
2. **Start Docker Stack**:
   ```bash
   docker compose up -d
   ```
3. **Access Airflow UI**: Navigate to `http://localhost:8080`, log in (`airflow` / `airflow`), unpause `ecommerce_medallion_pipeline`, and trigger or await `@daily` execution. *(Requires completing ODBC + `db_config.py` remediation in Section 3.1 for DB tasks to run inside Docker.)*
4. **Verify Logs**: Monitor task logs in Airflow UI, [logs/pipeline.log](../../logs/pipeline.log), and `project/logs/pipeline.log` (written by `project/check_data.py`).
5. **Silver & Gold Warehouse Steps (Currently Manual)**:
   * Run the external Bronze → Silver population process *(not present in repo)*.
   * Execute [build_gold.sql](../../build_gold.sql), [gold_validation.sql](../../gold_validation.sql), and [gold_relationship_validation.sql](../../gold_relationship_validation.sql) against Azure SQL.
   * For incremental drops, place delta CSVs in `data/incremental/` and run `python incremental_load.py`.
6. **Refresh Power BI**: Open [ECommerce_Gold_Model.pbix](../../ECommerce_Gold_Model.pbix) and refresh against `gold.*`.

---

## 6. Backup and Recovery

| Asset | Current State | Recommended Backup & Recovery Strategy |
| :--- | :--- | :--- |
| **Azure SQL (`ECommerceDataWarehouse`)** | Cloud-managed Azure SQL database | Enable Azure SQL Automated Backups (Point-in-Time Restore 7–35 days) and Long-Term Retention (LTR) snapshots; Bronze layer allows full replay into Silver/Gold. |
| **Airflow Metadata (`postgres:15`)** | Ephemeral container storage in `docker-compose.yaml` | Mount a persistent Docker named volume (`pgdata:/var/lib/postgresql/data`) and schedule `pg_dump` backups. |
| **Source Code & Documentation** | Local workspace + GitHub archive | Maintain versioned Git commits on GitHub (`.env` excluded via `.gitignore`); unify root and `project/` directories into a single canonical tree. |
| **Raw & Processed CSVs** | Local `data/raw` & `data/processed` | Archive dated raw snapshots (`data/archive/YYYY-MM-DD/`) before overwriting for auditability. |

---

## 7. Scaling Considerations

1. **Airflow Executor Scaling**: `LocalExecutor` suits single-node academic/SMB workloads. For multi-node concurrency, migrate to `CeleryExecutor` (Redis + workers) or `KubernetesExecutor`.
2. **Incremental Loading Refactor**: Replace `SELECT * FROM bronze.<table>` full-table RAM fetches in `incremental_load.py` with SQL staging tables + `MERGE` statements so memory remains `O(delta)` rather than `O(history)`.
3. **Database Indexing & Partitioning**: Add non-clustered / Columnstore indexes on `gold.fact_sales` and partition by `order_date_key` if transaction volume scales into millions of rows.
4. **Full Pipeline Automation**: Convert `extract.ipynb` into `extract.py`, add the Bronze → Silver loader and `build_gold.sql` execution (`SQLExecuteQueryOperator` / `pyodbc` task) directly into `ecommerce_pipeline_dag.py`.
