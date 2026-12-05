# 5.2 Deployment Diagram & 5.1 Technology Stack

## 1. Deployment Diagram

The system spans three physical/logical environments: the **Local Windows Development Host** (holding source files, Power BI Desktop, and Docker Desktop), the **Docker Compose Container Network** (running PostgreSQL 15 and Apache Airflow 2.10.2), and **External Cloud Endpoints** (Azure SQL Database, GitHub, and DummyJSON).

```mermaid
flowchart TB
    subgraph HOST ["Local Windows Host (Repository Root ./)"]
        LOCAL_PY["Standalone Scripts & Notebook\nextract.ipynb, incremental_load.py,\nroot Python & SQL scripts"]
        VOL_DAGS["./dags"]
        VOL_PROJ["./project"]
        VOL_LOGS["./logs"]
        PBI_APP["Power BI Desktop\nECommerce_Gold_Model.pbix"]
    end

    subgraph DOCKER ["Docker Compose Environment (docker-compose.yaml)"]
        PG_CONT["Container: postgres:15\nPort: 5432\nDB: airflow / User: airflow"]
        AF_INIT["Container: airflow-init\napache/airflow:2.10.2-python3.11\n(airflow db migrate & create Admin)"]
        AF_WEB["Container: airflow-webserver\napache/airflow:2.10.2-python3.11\nPort: 8080 (HTTP Web UI)"]
        AF_SCHED["Container: airflow-scheduler\napache/airflow:2.10.2-python3.11\nLocalExecutor + pandas, numpy, pyodbc"]
    end

    subgraph CLOUD ["External & Cloud Services"]
        AZURE_SQL["Azure SQL Database (Cloud)\ndepi-ecommerce-server-2026.database.windows.net\nDB: ECommerceDataWarehouse\nSchemas: bronze, silver, gold"]
        GITHUB["GitHub Raw Content\nraw.githubusercontent.com"]
        DUMMY["DummyJSON REST API\ndummyjson.com/products"]
    end

    VOL_DAGS -.->|"bind mount /opt/airflow/dags"| AF_WEB
    VOL_DAGS -.->|"bind mount /opt/airflow/dags"| AF_SCHED
    VOL_PROJ -.->|"bind mount /opt/airflow/project"| AF_WEB
    VOL_PROJ -.->|"bind mount /opt/airflow/project"| AF_SCHED
    VOL_LOGS -.->|"bind mount /opt/airflow/logs"| AF_WEB
    VOL_LOGS -.->|"bind mount /opt/airflow/logs"| AF_SCHED

    AF_INIT -->|"migrates schema"| PG_CONT
    AF_WEB <-->|"TCP 5432 (psycopg2)"| PG_CONT
    AF_SCHED <-->|"TCP 5432 (psycopg2)"| PG_CONT

    LOCAL_PY -->|"HTTPS"| GITHUB
    LOCAL_PY -->|"HTTPS GET"| DUMMY
    LOCAL_PY -->|"ODBC / TLS (ActiveDirectoryInteractive)"| AZURE_SQL
    AF_SCHED -.->|"ODBC / TLS (Requires Driver & Service Principal)"| AZURE_SQL
    PBI_APP -->|"SQL Connector (gold.*)"| AZURE_SQL
```

---

## 2. Deployment Topology Explanation

* **Docker Services ([docker-compose.yaml](../../docker-compose.yaml))**:
  * `postgres` (`postgres:15`): Exposes port `5432` with `pg_isready` healthcheck (`5s` interval, `5` retries) and persists Airflow metadata.
  * `airflow-init`: Runs once after `postgres` is healthy to execute `airflow db migrate` and create Admin user `airflow` (`Ahmed Ashraf`).
  * `airflow-webserver`: Exposes Airflow Web UI on `http://localhost:8080` with `1` worker, `300s` timeouts, and `/health` check.
  * `airflow-scheduler`: Executes `ecommerce_medallion_pipeline` using `LocalExecutor`, installing `_PIP_ADDITIONAL_REQUIREMENTS=pandas numpy pyodbc` at container startup.
* **Bind Mounts**: `./dags`, `./project`, and `./logs` are mounted into `/opt/airflow/{dags,project,logs}` across all three Airflow containers so code edits and `pipeline.log` persist on the host.
* **Known Container Runtime Gap**: The stock `apache/airflow:2.10.2-python3.11` Debian image does not include Microsoft's proprietary `ODBC Driver 17/18 for SQL Server`, and `ActiveDirectoryInteractive` triggers an interactive browser MFA prompt impossible inside headless Linux containers—so unattended Docker DB tasks are blocked until scripts import `project/db_config.py` (`ActiveDirectoryServicePrincipal` or SQL auth) and the container image includes `msodbcsql18` (see [Deployment_Strategy.md](../06_Additional_Deliverables/Deployment_Strategy.md)).

---

## 3. Section 5.1 Complete Technology Stack

| Category | Technology / Tool | Version / Configuration Found | Role in System |
| :--- | :--- | :--- | :--- |
| **Programming Language** | Python | `3.11` (Airflow container); `3.14.2` (notebook metadata) | ETL scripting, validation, logging, DAG definition |
| **Data Processing** | Pandas, NumPy, `requests` | Installed via `_PIP_ADDITIONAL_REQUIREMENTS` (`extract.ipynb` uses `requests`) | CSV/JSON ingestion, cleaning, deduplication, joins, aggregations |
| **Database (Data Warehouse)** | Azure SQL Database (T-SQL) | `depi-ecommerce-server-2026.database.windows.net` / `ECommerceDataWarehouse` | Medallion schemas (`bronze`, `silver`, `gold`) and Star Schema |
| **Database (Orchestrator Metadata)** | PostgreSQL | `postgres:15` (Docker Hub image) | Apache Airflow metadata store |
| **Database Connectivity** | `pyodbc` + MS ODBC Driver | `ODBC Driver 17 for SQL Server` (scripts); `18` default (`db_config.py`) | Python-to-Azure SQL connectivity with `fast_executemany` |
| **Workflow Orchestration** | Apache Airflow | `2.10.2` (`LocalExecutor`, TaskFlow API `@dag`/`@task`) | Daily pipeline scheduling, retries, DAG graph & log UI |
| **Containerization** | Docker & Docker Compose | `docker-compose.yaml` (4 services) | Reproducible multi-container Airflow + Postgres deployment |
| **Business Intelligence** | Microsoft Power BI Desktop | `ECommerce_Gold_Model.pbix` (`Fluent2-CY26SU11` theme) | Gold Star Schema semantic model and reporting layer |
| **Version Control** | Git & GitHub | `.gitignore` present (`E-Commerce-Data-Pipeline-main` archive) | Source tracking & team collaboration |
| **Monitoring & Logging** | Python `logging` + Airflow UI | `logging_config.py` → `logs/pipeline.log`; Airflow `:8080` | Execution audit trail, row counts, errors, and task status |
