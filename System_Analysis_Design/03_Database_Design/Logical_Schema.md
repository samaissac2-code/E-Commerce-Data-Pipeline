# 2.2 Logical Database Schema

This document details every table across the Azure SQL schemas (`bronze`, `silver`, `gold`) and compares them with the intermediate CSVs produced locally by [project/transform.py](../../project/transform.py).

---

## 1. Bronze Schema (`bronze.*`) — Raw Landing Tables

Defined in [table_bronze (1).sql](../../table_bronze%20%281%29.sql). No physical PK/FK/NOT NULL constraints are declared to allow raw ingestion without rejection.

### 1.1 `bronze.crm_cust_info` (18,494 expected raw rows)
| Column | Data Type | Candidate Key / Nullable | Description |
| :--- | :--- | :--- | :--- |
| `cst_id` | `INT` | Candidate PK (`incremental_load.py`), Nullable | Raw CRM numeric customer ID |
| `cst_key` | `NVARCHAR(50)` | Business Key, Nullable | Alphanumeric key (e.g., `AW00011000`) |
| `cst_firstname` | `NVARCHAR(50)` | Nullable | Customer first name (untrimmed in raw) |
| `cst_lastname` | `NVARCHAR(50)` | Nullable | Customer last name (untrimmed in raw) |
| `cst_marital_status` | `NVARCHAR(50)` | Nullable | Marital status code (`M`, `S`) |
| `cst_gndr` | `NVARCHAR(50)` | Nullable | Gender code (contains nulls) |
| `cst_create_date` | `DATE` | Nullable | Customer record creation date |

### 1.2 `bronze.crm_prd_info` (397 expected raw rows)
| Column | Data Type | Candidate Key / Nullable | Description |
| :--- | :--- | :--- | :--- |
| `prd_id` | `INT` | Candidate PK, Nullable | Product version ID |
| `prd_key` | `NVARCHAR(50)` | Composite Key, Nullable | Encoded category + product number (e.g., `CO-BB-BB-7421`) |
| `prd_nm` | `NVARCHAR(50)` | Nullable | Product name |
| `prd_cost` | `INT` | Nullable | Product unit cost |
| `prd_line` | `NVARCHAR(50)` | Nullable | Product line code (`R`, `M`, `T`, `S`) |
| `prd_start_dt` | `DATETIME` | Nullable | Version effective start timestamp |
| `prd_end_dt` | `DATETIME` | Nullable | Version effective end timestamp |

### 1.3 `bronze.crm_sales_details` (60,398 expected raw rows)
| Column | Data Type | Candidate Key / Nullable | Description |
| :--- | :--- | :--- | :--- |
| `sls_ord_num` | `NVARCHAR(50)` | Composite PK Part 1, Nullable | Sales order number (e.g., `SO43697`) |
| `sls_prd_key` | `NVARCHAR(50)` | Composite PK Part 2 / FK, Nullable | Product key suffix matching `prd_key[7:]` |
| `sls_cust_id` | `INT` | Logical FK, Nullable | Customer ID matching `cst_id` |
| `sls_order_dt` | `INT` | Nullable | Order date stored as integer `YYYYMMDD` |
| `sls_ship_dt` | `INT` | Nullable | Shipping date stored as integer `YYYYMMDD` |
| `sls_due_dt` | `INT` | Nullable | Due date stored as integer `YYYYMMDD` |
| `sls_sales` | `INT` | Nullable | Line sales total |
| `sls_quantity` | `INT` | Nullable | Units ordered |
| `sls_price` | `INT` | Nullable | Unit price |

### 1.4 `bronze.erp_loc_a101` (18,484 expected raw rows)
| Column | Data Type | Candidate Key / Nullable | Description |
| :--- | :--- | :--- | :--- |
| `cid` | `NVARCHAR(50)` | Candidate PK, Nullable | Customer ID with hyphen (e.g., `AW-00011000`) |
| `cntry` | `NVARCHAR(50)` | Nullable | Country code/name |

### 1.5 `bronze.erp_cust_az12` (18,484 expected raw rows)
| Column | Data Type | Candidate Key / Nullable | Description |
| :--- | :--- | :--- | :--- |
| `cid` | `NVARCHAR(50)` | Candidate PK, Nullable | Customer ID with `NAS` prefix |
| `bdate` | `DATE` | Nullable | Customer birth date |
| `gen` | `NVARCHAR(50)` | Nullable | Gender string (`Male`, `M`, `Female`, `F`) |

### 1.6 `bronze.erp_px_cat_g1v2` (37 expected raw rows)
| Column | Data Type | Candidate Key / Nullable | Description |
| :--- | :--- | :--- | :--- |
| `id` | `NVARCHAR(50)` | Candidate PK, Nullable | Category ID (e.g., `CO_BB`) |
| `cat` | `NVARCHAR(50)` | Nullable | High-level category |
| `subcat` | `NVARCHAR(50)` | Nullable | Subcategory |
| `maintenance` | `NVARCHAR(50)` | Nullable | Maintenance flag (`Yes`/`No`) |

---

## 2. Silver Schema (`silver.*`) — Cleansed Staging Tables

Defined in [table_silver (1).sql](../../table_silver%20%281%29.sql). Physically mirrors the exact 6 table names and column types of `bronze.*`. Logical uniqueness and non-null key constraints are audited by [validate_silver.py](../../validate_silver.py) on:
* `silver.crm_cust_info` (`[cst_id]`)
* `silver.crm_prd_info` (`[prd_id]`)
* `silver.crm_sales_details` (`[sls_ord_num]`, `[sls_prd_key]`)
* `silver.erp_cust_az12` (`[cid]`)
* `silver.erp_loc_a101` (`[cid]`)
* `silver.erp_px_cat_g1v2` (`[id]`)

---

## 3. Gold Schema (`gold.*`) — Analytical Star Schema

Defined in [build_gold.sql](../../build_gold.sql).

### 3.1 `gold.dim_customers`
| Column | Data Type | Key / Constraints | Source Mapping |
| :--- | :--- | :--- | :--- |
| `customer_key` | `INT` | **PK**, `IDENTITY(1,1)`, `NOT NULL` | Generated surrogate key |
| `customer_id` | `INT` | Business ID, Nullable | `silver.crm_cust_info.cst_id` |
| `customer_number` | `NVARCHAR(50)` | Business Key, Nullable | `silver.crm_cust_info.cst_key` |
| `first_name` | `NVARCHAR(100)` | Nullable | `silver.crm_cust_info.cst_firstname` |
| `last_name` | `NVARCHAR(100)` | Nullable | `silver.crm_cust_info.cst_lastname` |
| `country` | `NVARCHAR(100)` | Nullable | `silver.erp_loc_a101.cntry` |
| `marital_status` | `NVARCHAR(20)` | Nullable | `silver.crm_cust_info.cst_marital_status` |
| `gender` | `NVARCHAR(20)` | Derived (`M`, `F`, `Unknown`) | Coalesced `cst_gndr` / `ca.gen` |
| `birth_date` | `DATE` | Nullable | `silver.erp_cust_az12.bdate` |
| `create_date` | `DATE` | Nullable | `silver.crm_cust_info.cst_create_date` |

### 3.2 `gold.dim_products`
| Column | Data Type | Key / Constraints | Source Mapping |
| :--- | :--- | :--- | :--- |
| `product_key` | `INT` | **PK**, `IDENTITY(1,1)`, `NOT NULL` | Generated surrogate key |
| `product_id` | `INT` | Business ID, Nullable | `silver.crm_prd_info.prd_id` |
| `product_number` | `NVARCHAR(50)` | Business Key, Nullable | `SUBSTRING(prd_key, 7, LEN(prd_key))` |
| `product_name` | `NVARCHAR(200)` | Nullable | `silver.crm_prd_info.prd_nm` |
| `category_id` | `NVARCHAR(50)` | Derived, Nullable | `LEFT(prd_key,2) + '_' + SUBSTRING(prd_key,4,2)` |
| `category` | `NVARCHAR(100)` | Nullable | `silver.erp_px_cat_g1v2.cat` |
| `subcategory` | `NVARCHAR(100)` | Nullable | `silver.erp_px_cat_g1v2.subcat` |
| `maintenance` | `NVARCHAR(50)` | Nullable | `silver.erp_px_cat_g1v2.maintenance` |
| `cost` | `INT` | Nullable | `silver.crm_prd_info.prd_cost` |
| `product_line` | `NVARCHAR(50)` | Nullable | `silver.crm_prd_info.prd_line` |
| `start_date` | `DATE` | Nullable | `CONVERT(DATE, prd_start_dt)` |

### 3.3 `gold.dim_date`
| Column | Data Type | Key / Constraints | Description |
| :--- | :--- | :--- | :--- |
| `date_key` | `INT` | **PK**, `NOT NULL` | Integer smart key `YYYYMMDD` |
| `full_date` | `DATE` | Nullable | Calendar date |
| `day_number` | `INT` | Nullable | Day of month (`1`–`31`) |
| `day_name` | `NVARCHAR(20)` | Nullable | Weekday name |
| `month_number` | `INT` | Nullable | Month number (`1`–`12`) |
| `month_name` | `NVARCHAR(20)` | Nullable | Month name |
| `quarter_number` | `INT` | Nullable | Calendar quarter (`1`–`4`) |
| `year_number` | `INT` | Nullable | Calendar year |

### 3.4 `gold.fact_sales`
| Column | Data Type | Key / Constraints | Source / Relationship |
| :--- | :--- | :--- | :--- |
| `order_number` | `NVARCHAR(50)` | Degenerate Dimension, Nullable | `silver.crm_sales_details.sls_ord_num` |
| `product_key` | `INT` | **Logical FK** → `gold.dim_products(product_key)` | Joined via `sls_prd_key = product_number` |
| `customer_key` | `INT` | **Logical FK** → `gold.dim_customers(customer_key)` | Joined via `sls_cust_id = customer_id` |
| `order_date_key` | `INT` | **Logical FK** → `gold.dim_date(date_key)` | Repaired `corrected_order_date` (`YYYYMMDD`) |
| `shipping_date_key` | `INT` | **Logical FK** → `gold.dim_date(date_key)` | `sls_ship_dt` (`YYYYMMDD`) |
| `due_date_key` | `INT` | **Logical FK** → `gold.dim_date(date_key)` | `sls_due_dt` (`YYYYMMDD`) |
| `sales_amount` | `INT` | Additive Measure | `silver.crm_sales_details.sls_sales` |
| `quantity` | `INT` | Additive Measure | `silver.crm_sales_details.sls_quantity` |
| `price` | `INT` | Non-additive Unit Price | `silver.crm_sales_details.sls_price` |

---

## 4. Processed Local CSV Schemas (`transform.py` Outputs)

For completeness, [project/transform.py](../../project/transform.py) produces three CSVs ([dim_customer.csv](../../dim_customer.csv), [dim_product.csv](../../dim_product.csv), [fact_sales.csv](../../fact_sales.csv)) that retain raw CRM/ERP column naming (`cst_id`, `product_key`, `sls_ord_num`, `sls_order_dt` as `YYYY-MM-DD`, etc.) and do not generate `dim_date.csv` or `IDENTITY` surrogate keys.
