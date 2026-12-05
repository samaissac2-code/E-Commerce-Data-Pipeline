# 2.4 Normalization & Analytical Modeling Rationale

## 1. Normalization State of Operational Source Data (`bronze` & `silver`)

The raw CRM and ERP datasets ingested into `bronze.*` and `silver.*` originate from normalized transactional structures (roughly **2NF/3NF** across separate CRM and ERP tables), but exhibit structural normalization anomalies:

1. **First Normal Form (1NF) Violations in Raw Sources**:
   * **Composite/Multi-Valued Attribute**: `crm_prd_info.prd_key` encodes two distinct facts inside one string—a 5-character category prefix (`CO-BB`) and the actual product number (`BB-7421`). Both `transform.py` (`cat_code`, `product_key`) and `build_gold.sql` (`category_id`, `product_number`) split this into atomic attributes to satisfy 1NF.
   * **Unstandardized Formatting & Dates**: Whitespace padding in `cst_firstname`/`cst_lastname` and integer-encoded dates (`sls_order_dt INT`) require parsing into atomic `DATE` values.
2. **Cross-System Fragmentation (3NF Split Across Silos)**:
   * Customer attributes are distributed across three normalized tables (`crm_cust_info`, `erp_cust_az12`, `erp_loc_a101`) using slightly different key formats (`AW00011000`, `NASAW00011000`, `AW-00011000`).
   * Product attributes are split between `crm_prd_info` and the category lookup table `erp_px_cat_g1v2`.

---

## 2. Why Gold Uses a Denormalized Star Schema Instead of 3NF

In the **Gold Layer** ([build_gold.sql](../../build_gold.sql)), the pipeline intentionally **denormalizes** the 6 normalized source tables into a **4-table Star Schema**:

### 2.1 Concrete Denormalization Applied in This Project
* **`gold.dim_customers`**: Merges `silver.crm_cust_info`, `silver.erp_cust_az12`, and `silver.erp_loc_a101` into one wide dimension table (eliminating 2 joins per analytical query).
* **`gold.dim_products`**: Merges `silver.crm_prd_info` with `silver.erp_px_cat_g1v2` (`category`, `subcategory`, `maintenance`) instead of snowflaking a separate `dim_category` table.
* **`gold.dim_date`**: Pre-computes calendar hierarchies (`day_number`, `day_name`, `month_number`, `month_name`, `quarter_number`, `year_number`) from all unique order, shipping, and due dates, avoiding runtime `DATEPART()`/`DATENAME()` computation during BI slicing.

### 2.2 Technical & Business Justification for Star Schema
| Criterion | 3NF Normalized Schema (OLTP) | Gold Star Schema (OLAP / Power BI) |
| :--- | :--- | :--- |
| **Query Join Depth** | Requires 5–6 multi-table joins across CRM & ERP tables (plus string substring parsing) for every sales report. | Requires **1-hop joins** from `gold.fact_sales` directly to `dim_customers`, `dim_products`, or `dim_date`. |
| **BI Tool Compatibility** | Complex snowflake/string joins degrade Power BI DAX performance and user comprehension. | Matches Power BI's native Tabular engine (`ECommerce_Gold_Model.pbix`), enabling clean star-join filtering. |
| **Surrogate Key Isolation** | Relies on heterogeneous natural keys (`cst_id`, `AW000...`, `NAS...`, composite `prd_key`). | Uses compact integer surrogate keys (`customer_key`, `product_key`, `date_key`), isolating analytics from source key changes. |
| **Update Anomaly Risk** | Low (writes happen per entity). | Acceptable in Gold because Gold is **read-only for analysts** and refreshed via controlled batch ETL (`build_gold.sql`), not concurrent OLTP transactions. |

### 2.3 Trade-offs & Controlled Limitations
* Because `gold.dim_products` flattens `category`/`subcategory` and retains only the latest product version (`WHERE p.rn = 1` in `build_gold.sql`, `prd_end_dt.isna()` in `transform.py`), storage duplication is minimal (`295` product rows) while query speed and DAX simplicity are maximized.
* Historical price/attribute tracking (SCD Type 2) is deliberately deferred as a future enhancement.
