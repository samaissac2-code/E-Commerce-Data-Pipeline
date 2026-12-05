# 2.3 Physical Database Schema

## 1. Database Engine & Storage Overview

* **Analytical Data Warehouse**: **Azure SQL Database** (`ECommerceDataWarehouse` hosted on `depi-ecommerce-server-2026.database.windows.net`), using T-SQL syntax (`CREATE SCHEMA`, `OBJECT_ID`, `IDENTITY(1,1)`, `NVARCHAR`, `TRY_CONVERT`, `OUTER APPLY`).
* **Airflow Metadata Database**: **PostgreSQL 15** (`postgres:15` Docker service, database `airflow`, user `airflow`), managed internally by Apache Airflow via `airflow db migrate` (`SQLAlchemy` + `psycopg2`).

---

## 2. Actual Physical T-SQL Scripts

### 2.1 Schema Creation ([create_schema (1).sql](../../create_schema%20%281%29.sql))

```sql
CREATE SCHEMA bronze;
CREATE SCHEMA silver;
CREATE SCHEMA gold;
```

### 2.2 Bronze Physical DDL ([table_bronze (1).sql](../../table_bronze%20%281%29.sql))

```sql
CREATE TABLE bronze.crm_cust_info (
    cst_id              INT,
    cst_key             NVARCHAR(50),
    cst_firstname       NVARCHAR(50),
    cst_lastname        NVARCHAR(50),
    cst_marital_status  NVARCHAR(50),
    cst_gndr            NVARCHAR(50),
    cst_create_date     DATE
);

CREATE TABLE bronze.crm_prd_info (
    prd_id       INT,
    prd_key      NVARCHAR(50),
    prd_nm       NVARCHAR(50),
    prd_cost     INT,
    prd_line     NVARCHAR(50),
    prd_start_dt DATETIME,
    prd_end_dt   DATETIME
);

CREATE TABLE bronze.crm_sales_details (
    sls_ord_num  NVARCHAR(50),
    sls_prd_key  NVARCHAR(50),
    sls_cust_id  INT,
    sls_order_dt INT,
    sls_ship_dt  INT,
    sls_due_dt   INT,
    sls_sales    INT,
    sls_quantity INT,
    sls_price    INT
);

CREATE TABLE bronze.erp_loc_a101 (
    cid    NVARCHAR(50),
    cntry  NVARCHAR(50)
);

CREATE TABLE bronze.erp_cust_az12 (
    cid    NVARCHAR(50),
    bdate  DATE,
    gen    NVARCHAR(50)
);

CREATE TABLE bronze.erp_px_cat_g1v2 (
    id           NVARCHAR(50),
    cat          NVARCHAR(50),
    subcat       NVARCHAR(50),
    maintenance  NVARCHAR(50)
);
```

### 2.3 Silver Physical DDL ([table_silver (1).sql](../../table_silver%20%281%29.sql))

`table_silver (1).sql` defines the exact same column structures and data types under the `silver` schema (`silver.crm_cust_info`, `silver.crm_prd_info`, `silver.crm_sales_details`, `silver.erp_loc_a101`, `silver.erp_cust_az12`, `silver.erp_px_cat_g1v2`).

### 2.4 Gold Physical DDL ([build_gold.sql](../../build_gold.sql))

```sql
IF OBJECT_ID('gold.dim_customers', 'U') IS NULL
BEGIN
    CREATE TABLE gold.dim_customers
    (
        customer_key INT IDENTITY(1,1) PRIMARY KEY,
        customer_id INT,
        customer_number NVARCHAR(50),
        first_name NVARCHAR(100),
        last_name NVARCHAR(100),
        country NVARCHAR(100),
        marital_status NVARCHAR(20),
        gender NVARCHAR(20),
        birth_date DATE,
        create_date DATE
    );
END;

IF OBJECT_ID('gold.dim_products', 'U') IS NULL
BEGIN
    CREATE TABLE gold.dim_products
    (
        product_key INT IDENTITY(1,1) PRIMARY KEY,
        product_id INT,
        product_number NVARCHAR(50),
        product_name NVARCHAR(200),
        category_id NVARCHAR(50),
        category NVARCHAR(100),
        subcategory NVARCHAR(100),
        maintenance NVARCHAR(50),
        cost INT,
        product_line NVARCHAR(50),
        start_date DATE
    );
END;

IF OBJECT_ID('gold.dim_date', 'U') IS NULL
BEGIN
    CREATE TABLE gold.dim_date
    (
        date_key INT PRIMARY KEY,
        full_date DATE,
        day_number INT,
        day_name NVARCHAR(20),
        month_number INT,
        month_name NVARCHAR(20),
        quarter_number INT,
        year_number INT
    );
END;

IF OBJECT_ID('gold.fact_sales', 'U') IS NULL
BEGIN
    CREATE TABLE gold.fact_sales
    (
        order_number NVARCHAR(50),
        product_key INT,
        customer_key INT,
        order_date_key INT,
        shipping_date_key INT,
        due_date_key INT,
        sales_amount INT,
        quantity INT,
        price INT
    );
END;
```

---

## 3. Physical Design Observations & Recommendations

1. **Clustered Primary Keys vs. Heap Tables**:
   * `gold.dim_customers`, `gold.dim_products`, and `gold.dim_date` create clustered `PRIMARY KEY` indexes automatically in Azure SQL.
   * `bronze.*`, `silver.*`, and `gold.fact_sales` are currently **heap tables** (no primary key, foreign key, or non-clustered indexes).
2. **Gold Data Repair Logic in `build_gold.sql` & `gold_validation.sql`**:
   * `build_gold.sql` repairs missing/corrupted order dates for `SO64339` (`2013-08-16`) and `SO65340` (`2013-08-29`), and uses an `OUTER APPLY` lookup on `sls_ord_num` to backfill valid order dates across multi-line orders.
   * [gold_validation.sql](../../gold_validation.sql) includes a transactional `UPDATE` (`BEGIN TRANSACTION ... COMMIT TRANSACTION`) to repair `gold.fact_sales.product_key` mappings against `silver.crm_sales_details` and `gold.dim_products`.
3. **Proposed Physical Optimizations (Not Yet Implemented)**:
   * Add non-clustered indexes on `gold.fact_sales (order_date_key, customer_key, product_key)` or a Clustered Columnstore Index for large-scale aggregation queries.
   * Add explicit `FOREIGN KEY` constraints (`WITH CHECK`) on `gold.fact_sales` once `gold_relationship_validation.sql` confirms zero orphan keys.
