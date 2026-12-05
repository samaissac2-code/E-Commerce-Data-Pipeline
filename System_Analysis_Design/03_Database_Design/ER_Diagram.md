# 2.1 Entity Relationship (ER) Diagram

## 1. Overview

The database in **Azure SQL (`ECommerceDataWarehouse`)** is organized into three schemas:
1. **`bronze` and `silver` schemas**: Six operational source-aligned tables mirroring the CRM and ERP datasets (`table_bronze (1).sql` and `table_silver (1).sql`). Neither layer defines physical `PRIMARY KEY` or `FOREIGN KEY` constraints in SQL DDL, though logical candidate keys are enforced by `validate_silver.py` and `incremental_load.py`.
2. **`gold` schema**: Four analytical Star Schema tables (`build_gold.sql`) with `PRIMARY KEY` constraints on the three dimension tables (`gold.dim_customers`, `gold.dim_products`, `gold.dim_date`) and logical foreign key columns on `gold.fact_sales`.

---

## 2. Bronze / Silver Source-Aligned ER Diagram

```mermaid
erDiagram
    CRM_CUST_INFO {
        INT cst_id "Logical PK (cleaned)"
        NVARCHAR cst_key "Business Key (AW000...)"
        NVARCHAR cst_firstname
        NVARCHAR cst_lastname
        NVARCHAR cst_marital_status
        NVARCHAR cst_gndr
        DATE cst_create_date
    }

    ERP_CUST_AZ12 {
        NVARCHAR cid "Logical FK -> cst_key (after removing NAS)"
        DATE bdate
        NVARCHAR gen
    }

    ERP_LOC_A101 {
        NVARCHAR cid "Logical FK -> cst_key (after removing -)"
        NVARCHAR cntry
    }

    CRM_PRD_INFO {
        INT prd_id "Logical PK"
        NVARCHAR prd_key "Composite Cat + Product Key"
        NVARCHAR prd_nm
        INT prd_cost
        NVARCHAR prd_line
        DATETIME prd_start_dt
        DATETIME prd_end_dt
    }

    ERP_PX_CAT_G1V2 {
        NVARCHAR id "Logical PK (Cat Code e.g. CO_BB)"
        NVARCHAR cat
        NVARCHAR subcat
        NVARCHAR maintenance
    }

    CRM_SALES_DETAILS {
        NVARCHAR sls_ord_num "Composite Key Part 1"
        NVARCHAR sls_prd_key "Composite Key Part 2 / FK -> prd_key"
        INT sls_cust_id "Logical FK -> cst_id"
        INT sls_order_dt
        INT sls_ship_dt
        INT sls_due_dt
        INT sls_sales
        INT sls_quantity
        INT sls_price
    }

    CRM_CUST_INFO ||--o| ERP_CUST_AZ12 : "cst_key = cid (logical)"
    CRM_CUST_INFO ||--o| ERP_LOC_A101 : "cst_key = cid (logical)"
    CRM_CUST_INFO ||--o{ CRM_SALES_DETAILS : "cst_id = sls_cust_id"
    CRM_PRD_INFO ||--o{ CRM_SALES_DETAILS : "prd_key[7:] = sls_prd_key"
    ERP_PX_CAT_G1V2 ||--o{ CRM_PRD_INFO : "id = prd_key[1:5]"
```

---

## 3. Gold Analytical Data Warehouse ER Diagram (`gold.*`)

```mermaid
erDiagram
    GOLD_DIM_CUSTOMERS {
        INT customer_key PK "IDENTITY(1,1)"
        INT customer_id "Source cst_id"
        NVARCHAR customer_number "Source cst_key"
        NVARCHAR first_name
        NVARCHAR last_name
        NVARCHAR country
        NVARCHAR marital_status
        NVARCHAR gender
        DATE birth_date
        DATE create_date
    }

    GOLD_DIM_PRODUCTS {
        INT product_key PK "IDENTITY(1,1)"
        INT product_id "Source prd_id"
        NVARCHAR product_number "Source prd_key[7:]"
        NVARCHAR product_name
        NVARCHAR category_id
        NVARCHAR category
        NVARCHAR subcategory
        NVARCHAR maintenance
        INT cost
        NVARCHAR product_line
        DATE start_date
    }

    GOLD_DIM_DATE {
        INT date_key PK "YYYYMMDD"
        DATE full_date
        INT day_number
        NVARCHAR day_name
        INT month_number
        NVARCHAR month_name
        INT quarter_number
        INT year_number
    }

    GOLD_FACT_SALES {
        NVARCHAR order_number "Degenerate Order ID"
        INT product_key FK "Logical FK -> dim_products"
        INT customer_key FK "Logical FK -> dim_customers"
        INT order_date_key FK "Logical FK -> dim_date"
        INT shipping_date_key FK "Logical FK -> dim_date"
        INT due_date_key FK "Logical FK -> dim_date"
        INT sales_amount
        INT quantity
        INT price
    }

    GOLD_DIM_CUSTOMERS ||--o{ GOLD_FACT_SALES : "places (1:N)"
    GOLD_DIM_PRODUCTS ||--o{ GOLD_FACT_SALES : "sold in (1:N)"
    GOLD_DIM_DATE ||--o{ GOLD_FACT_SALES : "order_date_key (1:N)"
    GOLD_DIM_DATE ||--o{ GOLD_FACT_SALES : "shipping_date_key (1:N)"
    GOLD_DIM_DATE ||--o{ GOLD_FACT_SALES : "due_date_key (1:N)"
```

---

## 4. Cardinalities & Constraint Notes

* **One-to-Many (`1:N`) Relationships**:
  * One `gold.dim_customers` row maps to zero or many `gold.fact_sales` rows (`customer_key`).
  * One `gold.dim_products` row maps to zero or many `gold.fact_sales` rows (`product_key`).
  * One `gold.dim_date` row maps to zero or many `gold.fact_sales` rows across **three role-playing date keys** (`order_date_key`, `shipping_date_key`, `due_date_key`).
* **Physical vs. Logical Constraints**: In [build_gold.sql](../../build_gold.sql), `PRIMARY KEY` constraints exist physically on `gold.dim_customers`, `gold.dim_products`, and `gold.dim_date`, whereas foreign key relationships in `gold.fact_sales` are **logical** (enforced during ELT joins and verified by [gold_relationship_validation.sql](../../gold_relationship_validation.sql) and Power BI model relationships rather than SQL `FOREIGN KEY` constraints).
