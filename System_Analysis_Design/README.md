# System Analysis & Design Documentation — E-Commerce Data Integration & Analytics Pipeline

> **Document Purpose**: Academic System Analysis & Design (SAD) specification derived strictly from the inspected codebase, SQL warehouse scripts, Airflow/Docker configuration, execution logs, and Power BI semantic model in this repository (`./`).

---

## 1. Implementation Status Legend

Throughout this documentation, every feature, component, and requirement is explicitly tagged to distinguish verified repository behavior from planned extensions:

| Tag | Meaning |
| :--- | :--- |
| **`[Implemented]`** | Verified in executable Python, SQL, Jupyter, or Docker/Airflow configuration files in this repository. |
| **`[Partially Implemented]`** | Core code or configuration exists, but key integration, automation, error handling, or downstream consumption is incomplete. |
| **`[Not Implemented / Proposed]`** | Missing from the repository or documented solely as a recommended architectural/design target. |

---

## 2. Executive Project Summary

The **E-Commerce Data Integration & Analytics Pipeline** integrates multi-source CRM and ERP e-commerce datasets (plus a REST API product feed) through a **Medallion Architecture (`bronze` → `silver` → `gold`)** into an **Azure SQL Data Warehouse (`ECommerceDataWarehouse`)** arranged as an analytical **Star Schema** (`gold.fact_sales`, `gold.dim_customers`, `gold.dim_products`, `gold.dim_date`), orchestrated by **Apache Airflow 2.10.2** inside **Docker Compose**, and modeled for BI consumption in **Power BI Desktop** (`ECommerce_Gold_Model.pbix`).

### Repository Structure: Root Scripts vs. `project/` & Airflow Execution Scope
* **Root vs. `project/` Mirror**: Most Python and SQL files exist in both the repository root (`./`) and `./project/`. Specifically:
  * `project/` is the directory mounted into the Airflow containers (`/opt/airflow/project`).
  * `project/load_bronze.py` and `project/transform.py` use relative paths (`BASE_DIR` / `os.path.dirname(os.path.abspath(__file__))`), whereas root `load_bronze.py` and `transform.py` hardcode `D:\DEPI_project\data\raw` and `D:\DEPI_project\data\processed`.
  * `project/db_config.py` exists **only** in `project/` and is not yet imported by any script.
* **Scripts Actually Executed by the Airflow DAG (`dags/ecommerce_pipeline_dag.py`)**:
  * Only `project/test_connection.py`, `project/load_bronze.py`, `project/validate_bronze.py`, `project/transform.py`, `project/validate_silver.py`, and `project/check_data.py` are invoked (when all 6 `REQUIRED_RAW_FILES` exist in `/opt/airflow/project/data/raw`).
  * `extract.ipynb` (in `extract.zip`), `incremental_load.py`, `build_gold.sql`, `gold_validation.sql`, `gold_relationship_validation.sql`, `test_logging.py`, and root-level copies are **not** executed by the Airflow DAG.
* **Current End-to-End Execution Reality**: `data/raw/` is not committed in the repository (causing the DAG to `[SKIP]` database/transform tasks and run only `check_data.py`), and database scripts hardcode `Authentication=ActiveDirectoryInteractive`, which blocks unattended execution inside headless Docker containers until refactored to use `project/db_config.py` and Linux ODBC drivers.

### Actual Technology Stack Discovered vs. Proposal

| Layer | Proposal Expectation | Actual Implementation in Repository | Status |
| :--- | :--- | :--- | :--- |
| **Language** | Python 3 | Python 3.11 (Docker Airflow image) + Jupyter Notebook (`extract.ipynb`) | `[Implemented]` |
| **Data Processing** | Pandas | `pandas`, `numpy`, `requests` (`extract.ipynb`) | `[Implemented]` |
| **DB Connectivity** | SQLAlchemy | `pyodbc` + Microsoft ODBC Driver 17/18 (`SQLAlchemy` used internally by Airflow only) | `[Implemented]` |
| **Data Warehouse** | PostgreSQL or MySQL | **Azure SQL Database** (`depi-ecommerce-server-2026.database.windows.net` / `ECommerceDataWarehouse`) | `[Implemented]` |
| **Metadata DB** | — | **PostgreSQL 15** (`postgres:15` for Airflow metadata) | `[Implemented]` |
| **Orchestration** | Apache Airflow | **Apache Airflow 2.10.2** (`LocalExecutor`, DAG `ecommerce_medallion_pipeline`) | `[Partially Implemented]` |
| **Containerization** | Docker (optional) | **Docker Compose** (`postgres`, `airflow-init`, `airflow-webserver`, `airflow-scheduler`) | `[Partially Implemented]` |
| **BI / Analytics** | Analytical reporting | **Power BI Desktop** (`ECommerce_Gold_Model.pbix`, 4-table semantic model; empty report canvas) | `[Partially Implemented]` |
| **Version Control** | Git & GitHub | GitHub repository structure (`.gitignore` present; `.git` history omitted from local archive) | `[Partially Implemented]` |

---

## 3. Gap Analysis Summary (Verified Counts)

* **Technical Implementation (14 areas)**: **4** `[Implemented]`, **8** `[Partially Implemented]`, **2** `[Not Implemented / Proposed]` (Silver layer SQL/Python loader missing from repo; automated test suite missing).
* **SAD Deliverables (27 documents)**: **0** `[Implemented]` prior to this documentation suite, **7** `[Partially Implemented]` (raw anomalies PDF, SQL DDL, Star Schema keys/PBIX layout, Airflow UI/PBIX shell, API notebook, partial logs, Docker/Airflow config), **20** created from scratch (`27 / 27` completed in this folder).

---

## 4. Complete Deliverables Index

### Section 1: System Analysis (`01_System_Analysis/`)
| ID | Document | Description | Link |
| :--- | :--- | :--- | :--- |
| DOC-01 | Problem Statement | Business pain points and observed raw data anomalies | [Problem_Statement.md](01_System_Analysis/Problem_Statement.md) |
| DOC-02 | Objectives & Scope | Project objectives, expected benefits, In-Scope/Out-of-Scope, boundaries | [Objectives_and_Scope.md](01_System_Analysis/Objectives_and_Scope.md) |
| DOC-03 | Stakeholder Analysis | Stakeholders, roles, responsibilities, and RACI matrix | [Stakeholder_Analysis.md](01_System_Analysis/Stakeholder_Analysis.md) |
| DOC-04 | Use Case Diagram & Specs | System actors, Use Case diagram, and 9 detailed use case specifications | [Use_Case_Diagram.md](01_System_Analysis/Use_Case_Diagram.md) |
| DOC-05 | Functional Requirements | Numbered functional requirements (`FR-01`–`FR-22`) with traceability | [Functional_Requirements.md](01_System_Analysis/Functional_Requirements.md) |
| DOC-06 | Non-Functional Requirements | Performance, Reliability, Security, Scalability, Maintainability, Data Quality, Usability | [Non_Functional_Requirements.md](01_System_Analysis/Non_Functional_Requirements.md) |

### Section 2: Architecture (`02_Architecture/`)
| ID | Document | Description | Link |
| :--- | :--- | :--- | :--- |
| DOC-07 | Software Architecture | 8-layer Medallion architecture, style justification, integration architecture | [Software_Architecture.md](02_Architecture/Software_Architecture.md) |
| DOC-08 | Architecture Diagram | End-to-end layered system architecture diagram & walkthrough | [Architecture_Diagram.md](02_Architecture/Architecture_Diagram.md) |
| DOC-09 | Component Diagram | Python modules (root vs. `project/`), SQL scripts, Airflow DAG, DBs, and BI | [Component_Diagram.md](02_Architecture/Component_Diagram.md) |
| DOC-10 | Deployment Diagram | Docker containers, local host, Azure SQL cloud, external sources, Power BI | [Deployment_Diagram.md](02_Architecture/Deployment_Diagram.md) |

### Section 3: Database Design & Data Modeling (`03_Database_Design/`)
| ID | Document | Description | Link |
| :--- | :--- | :--- | :--- |
| DOC-11 | ER Diagram | Bronze/Silver source entities & Gold Star Schema ER diagrams | [ER_Diagram.md](03_Database_Design/ER_Diagram.md) |
| DOC-12 | Logical Schema | Table-by-table columns, types, keys, and constraints across all layers | [Logical_Schema.md](03_Database_Design/Logical_Schema.md) |
| DOC-13 | Physical Schema | Actual T-SQL DDL/ELT scripts, `IDENTITY` keys, and Azure SQL storage notes | [Physical_Schema.md](03_Database_Design/Physical_Schema.md) |
| DOC-14 | Normalization | 1NF/2NF/3NF analysis vs. analytical Star Schema denormalization | [Normalization.md](03_Database_Design/Normalization.md) |
| DOC-15 | Star Schema | `gold.fact_sales`, `dim_customers`, `dim_products`, role-playing `dim_date` | [Star_Schema.md](03_Database_Design/Star_Schema.md) |

### Section 4: Data Flow & System Behavior (`04_Data_Flow_and_Behavior/`)
| ID | Document | Description | Link |
| :--- | :--- | :--- | :--- |
| DOC-16 | DFD Level 0 | Context diagram showing external entities and overall ETL system | [DFD_Level_0.md](04_Data_Flow_and_Behavior/DFD_Level_0.md) |
| DOC-17 | DFD Level 1 | Detailed processes, data stores, and data flows across Medallion layers | [DFD_Level_1.md](04_Data_Flow_and_Behavior/DFD_Level_1.md) |
| DOC-18 | Sequence Diagrams | 5 sequence diagrams (ETL, Extract, Validate/Transform, Incremental, Logging) | [Sequence_Diagrams.md](04_Data_Flow_and_Behavior/Sequence_Diagrams.md) |
| DOC-19 | Activity Diagram | Complete ETL workflow with `[SKIP]` fallback, success, and failure paths | [Activity_Diagram.md](04_Data_Flow_and_Behavior/Activity_Diagram.md) |
| DOC-20 | State Diagram | Execution lifecycle states mapped to actual Airflow DAG & external stages | [State_Diagram.md](04_Data_Flow_and_Behavior/State_Diagram.md) |
| DOC-21 | Class Diagram | Actual procedural module map + proposed conceptual OOP Class Diagram | [Class_Diagram.md](04_Data_Flow_and_Behavior/Class_Diagram.md) |

### Section 5: UI/UX Design & Prototyping (`05_UI_UX/`)
| ID | Document | Description | Link |
| :--- | :--- | :--- | :--- |
| DOC-22 | Wireframes & Mockups | Existing Airflow/Power BI UIs vs. proposed monitoring & BI dashboard mockups | [Wireframes.md](05_UI_UX/Wireframes.md) |
| DOC-23 | UI/UX Guidelines | Color scheme, typography, layout, accessibility, and data viz standards | [UI_UX_Guidelines.md](05_UI_UX/UI_UX_Guidelines.md) |

### Section 6: Additional Deliverables (`06_Additional_Deliverables/`)
| ID | Document | Description | Link |
| :--- | :--- | :--- | :--- |
| DOC-24 | API Documentation | DummyJSON REST API & GitHub Raw CSV source specifications | [API_Documentation.md](06_Additional_Deliverables/API_Documentation.md) |
| DOC-25 | Testing & Validation | 7-category test strategy and 24 test cases grounded in `pipeline.log` evidence | [Testing_and_Validation.md](06_Additional_Deliverables/Testing_and_Validation.md) |
| DOC-26 | Deployment Strategy | Docker, Airflow, Azure SQL setup, dependency remediation, backup & scaling | [Deployment_Strategy.md](06_Additional_Deliverables/Deployment_Strategy.md) |
