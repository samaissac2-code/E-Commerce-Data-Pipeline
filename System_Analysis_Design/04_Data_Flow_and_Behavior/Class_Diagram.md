# 3.5 Class Diagram (Actual Procedural Modules vs. Conceptual OOP Design)

## 1. Inspection Findings: Actual Implementation Style

Inspection of every `.py` file in the repository root (`./`) and `./project/` confirms that **the current codebase is implemented procedurally using top-level scripts and module-level functions—not Object-Oriented Programming (OOP) classes**.

Specifically:
* `load_bronze.py`, `validate_bronze.py`, `validate_silver.py`, `transform.py`, `test_connection.py`, and `test_logging.py` execute imperative top-level statements on import/run (which is why `dags/ecommerce_pipeline_dag.py` invokes the `project/` copies via `runpy.run_path(..., run_name="__main__")`). Root copies of `load_bronze.py` and `transform.py` differ from `project/` by hardcoding `D:\DEPI_project\data\...` paths instead of using relative `BASE_DIR` paths.
* `logging_config.py`, `project/db_config.py`, `incremental_load.py`, and `check_data.py` define reusable module-level functions (`log_start`, `get_connection_string`, `load_incremental_table`, `check_file`, etc.) without custom classes.

To maintain strict accuracy while fulfilling the UML Class Diagram deliverable, Section 2 models the **Actual Procedural Module Structure**, and Section 3 presents a **Proposed Conceptual OOP Class Diagram** clearly separated from the current implementation.

---

## 2. Actual Procedural Module Structure `[Implemented]`

```mermaid
classDiagram
    class ecommerce_pipeline_dag {
        <<Airflow DAG Module>>
        +Path PROJECT_DIR
        +Path RAW_DIR
        +list REQUIRED_RAW_FILES
        +dict default_args
        +run_script(filename) void
        +check_raw_files_status() dict
        +test_connection(raw_status) void
        +load_bronze(raw_status) void
        +validate_bronze(raw_status) void
        +transform_data(raw_status) void
        +validate_silver(raw_status) void
        +check_local_data_quality() void
    }

    class logging_config {
        <<Helper Module>>
        +Logger logger
        +log_start(stage) void
        +log_success(stage, rows) void
        +log_error(stage, error) void
    }

    class db_config {
        <<Unused Helper in project/>>
        +get_connection_string() str
    }

    class load_bronze {
        <<Procedural Script>>
        +str server
        +str database
        +dict tables
        +execute_bulk_insert() void
    }

    class validate_bronze {
        <<Procedural Script>>
        +dict tables
        +verify_row_counts() void
    }

    class transform {
        <<Procedural Script>>
        +str OUTPUT_DIR
        +clean_customers() DataFrame
        +clean_products() DataFrame
        +clean_sales() DataFrame
        +run_assertions() void
    }

    class validate_silver {
        <<Procedural Script>>
        +dict tables
        +check_nulls_and_duplicates() void
    }

    class incremental_load {
        <<Procedural Script>>
        +Path DATA_DIR
        +dict TABLES
        +load_incremental_table(cursor, conn, table_name, file_name, keys) void
        +main() void
    }

    class check_data {
        <<Procedural Script>>
        +dict raw_files
        +check_file(file_path, expected_rows) DataFrame
        +check_raw_data() void
        +check_gold_data() tuple
        +check_primary_keys(customer, product) void
        +check_referential_integrity(customer, product, sales) void
        +main() void
    }

    ecommerce_pipeline_dag ..> load_bronze : invokes via runpy
    ecommerce_pipeline_dag ..> validate_bronze : invokes via runpy
    ecommerce_pipeline_dag ..> transform : invokes via runpy
    ecommerce_pipeline_dag ..> validate_silver : invokes via runpy
    ecommerce_pipeline_dag ..> check_data : invokes via runpy
    load_bronze --> logging_config : imports
    validate_bronze --> logging_config : imports
    validate_silver --> logging_config : imports
    incremental_load --> logging_config : imports
    db_config ..> load_bronze : intended target (unused)
```

---

## 3. Proposed Conceptual OOP Class Diagram `[Not Implemented / Proposed]` *(Refactoring Target)*

If the team refactors the procedural scripts into an object-oriented Python package, the logical domain aligns with the following class hierarchy:

```mermaid
classDiagram
    class PipelineConfig {
        +Path raw_dir
        +Path processed_dir
        +Path incremental_dir
        +get_db_connection_string() str
    }

    class PipelineLogger {
        -Logger logger
        +log_start(stage: str) void
        +log_success(stage: str, rows: int) void
        +log_error(stage: str, error: Exception) void
    }

    class AzureSQLClient {
        -str connection_string
        -Connection conn
        +connect() Connection
        +fetch_count(schema: str, table: str) int
        +bulk_insert(schema: str, table: str, df: DataFrame) int
        +close() void
    }

    class BaseExtractor {
        <<abstract>>
        +extract()* DataFrame
    }

    class GitHubCSVExtractor {
        +dict urls
        +extract() dict
    }

    class DummyJSONExtractor {
        +str api_url
        +int timeout_seconds
        +extract() DataFrame
    }

    class BronzeLoader {
        -AzureSQLClient db
        -PipelineLogger logger
        +load_initial(table: str, df: DataFrame) int
        +load_incremental(table: str, df: DataFrame, keys: list) int
    }

    class DataTransformer {
        +transform_customers(crm, erp_cust, erp_loc) DataFrame
        +transform_products(crm_prd, erp_cat) DataFrame
        +transform_sales(sales) DataFrame
        +assert_integrity(cust, prod, sales) void
    }

    class DataQualityValidator {
        -AzureSQLClient db
        -PipelineLogger logger
        +validate_bronze_counts(raw_dir: Path) bool
        +validate_silver_keys() bool
        +validate_local_gold_csvs(processed_dir: Path) bool
    }

    BaseExtractor <|-- GitHubCSVExtractor
    BaseExtractor <|-- DummyJSONExtractor
    BronzeLoader --> AzureSQLClient : uses
    BronzeLoader --> PipelineLogger : logs to
    BronzeLoader --> PipelineConfig : reads paths
    DataQualityValidator --> AzureSQLClient : queries
    DataQualityValidator --> PipelineLogger : logs to
    DataTransformer --> PipelineConfig : reads/writes CSVs
```
