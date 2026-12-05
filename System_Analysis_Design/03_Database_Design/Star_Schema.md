# 2.5 Star Schema

## 1. Star Schema Diagram (`gold` Schema)

The Star Schema below reflects the exact tables, columns, data types, and relationships defined in [build_gold.sql](../../build_gold.sql) and modeled in [ECommerce_Gold_Model.pbix](../../ECommerce_Gold_Model.pbix).

```mermaid
erDiagram
    dim_customers {
        INT customer_key PK
        INT customer_id
        NVARCHAR customer_number
        NVARCHAR first_name
        NVARCHAR last_name
        NVARCHAR country
        NVARCHAR marital_status
        NVARCHAR gender
        DATE birth_date
        DATE create_date
    }

    dim_products {
        INT product_key PK
        INT product_id
        NVARCHAR product_number
        NVARCHAR product_name
        NVARCHAR category_id
        NVARCHAR category
        NVARCHAR subcategory
        NVARCHAR maintenance
        INT cost
        NVARCHAR product_line
        DATE start_date
    }

    dim_date {
        INT date_key PK
        DATE full_date
        INT day_number
        NVARCHAR day_name
        INT month_number
        NVARCHAR month_name
        INT quarter_number
        INT year_number
    }

    fact_sales {
        NVARCHAR order_number
        INT product_key FK
        INT customer_key FK
        INT order_date_key FK
        INT shipping_date_key FK
        INT due_date_key FK
        INT sales_amount
        INT quantity
        INT price
    }

    dim_customers ||--o{ fact_sales : "customer_key"
    dim_products ||--o{ fact_sales : "product_key"
    dim_date ||--o{ fact_sales : "order_date_key"
    dim_date ||--o{ fact_sales : "shipping_date_key"
    dim_date ||--o{ fact_sales : "due_date_key"
```

---

## 2. Dimensional Model Components

### 2.1 Fact Table: `gold.fact_sales`
* **Grain**: **One row per sales order line item** (`60,398` rows verified in `fact_sales.csv` and `pipeline.log`).
* **Degenerate Dimension**: `order_number` (`NVARCHAR(50)` — e.g., `SO43697`) identifies the sales order without requiring a separate order header dimension.
* **Foreign Keys (Logical Relationships — Not Physically Enforced in SQL DDL)**:
  * Note: [build_gold.sql](../../build_gold.sql) declares physical `PRIMARY KEY` constraints on `gold.dim_customers`, `gold.dim_products`, and `gold.dim_date`, but does **not** declare SQL `FOREIGN KEY` constraints on `gold.fact_sales`. Referential integrity is verified via [gold_relationship_validation.sql](../../gold_relationship_validation.sql) and modeled in Power BI.
  * `product_key` → `gold.dim_products(product_key)`
  * `customer_key` → `gold.dim_customers(customer_key)`
  * `order_date_key` → `gold.dim_date(date_key)`
  * `shipping_date_key` → `gold.dim_date(date_key)`
  * `due_date_key` → `gold.dim_date(date_key)`
* **Measures**: `sales_amount` (additive revenue), `quantity` (additive unit count), `price` (unit price).

### 2.2 Dimension Tables
1. **`gold.dim_customers`** (`18,484` rows): Combines CRM customer identity/marital status with ERP birth date, gender fallback, and country. Surrogate PK: `customer_key IDENTITY(1,1)`.
2. **`gold.dim_products`** (`295` active product rows): Combines current CRM product versions (`rn = 1`) with ERP category/subcategory/maintenance attributes. Surrogate PK: `product_key IDENTITY(1,1)`.
3. **`gold.dim_date`**: Role-playing calendar dimension populated dynamically from the union of all non-null order, shipping, and due dates in `silver.crm_sales_details` (`date_key` formatted as `YYYYMMDD` integer, e.g., `20101229`).

---

## 3. Alignment Note: Azure SQL Gold vs. `transform.py` CSVs

* **Azure SQL (`build_gold.sql`)** uses surrogate integer keys (`customer_key`, `product_key`, `date_key`) and creates `gold.dim_date` explicitly.
* **Local CSVs (`transform.py`)** use natural/business keys (`cst_id`, `product_key` string code like `BB-7421`) and keep date columns (`sls_order_dt`, `sls_ship_dt`, `sls_due_dt`) inline inside `fact_sales.csv`, noting in [Readme Transofmation.pdf](../../Readme%20Transofmation.pdf) that `Dim Date` is generated from those columns in the warehouse layer.
