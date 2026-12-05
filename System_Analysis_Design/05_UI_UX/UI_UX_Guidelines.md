# 4.2 UI/UX Guidelines

These guidelines govern both **Data Engineering Observability Interfaces** (Apache Airflow Web UI / proposed monitoring views) and **Business Intelligence Dashboards** (`ECommerce_Gold_Model.pbix`, configured with Power BI's `Fluent2-CY26SU11` theme on a `1920×1080` 16:9 canvas).

---

## 1. Color Scheme

Use a restrained, high-contrast operational and analytical palette aligned with Power BI Fluent 2 and Apache Airflow status semantics:

| Role | Hex Code | Usage |
| :--- | :--- | :--- |
| **Primary Brand / Action** | `#0078D4` (Fluent Blue) | Primary navigation accents, active slicers, main KPI series |
| **Secondary Neutral Accent** | `#2B88D8` / `#005A9E` | Secondary chart series, hover states |
| **Canvas Background** | `#F3F2F1` (Light Gray) | Dashboard canvas backdrop separating white cards |
| **Card Surface** | `#FFFFFF` (White) | Visual containers, KPI cards, log/table panels |
| **Primary Text** | `#252423` (Charcoal) | Titles, KPI values, table headers |
| **Muted / Metadata Text** | `#605E5C` (Slate Gray) | Axis labels, timestamps, filter captions |
| **Success / `[PASS]`** | `#107C10` (Forest Green) | Airflow `success`, `check_data.py` `PASSED` gates |
| **Warning / `[SKIP]`** | `#D83B01` / `#FFB900` | `validate_silver.py` warnings, missing-value alerts, `[SKIP]` tasks |
| **Error / `[FAIL]`** | `#A4262C` (Crimson Red) | Airflow `failed` tasks, `ERROR` entries in `pipeline.log` |

---

## 2. Typography

* **Analytical Dashboards (Power BI `Fluent2-CY26SU11`)**:
  * **Font Family**: `Segoe UI` (system UI standard) / `DIN` for large KPI figures.
  * **Page Title**: `20–24 pt` SemiBold (`#252423`).
  * **Visual / Card Header**: `12–14 pt` SemiBold.
  * **KPI Big Number**: `28–36 pt` Bold with tabular numerals (`18,484`, `60,398`).
  * **Axis & Table Body**: `10–11 pt` Regular (`#605E5C` / `#252423`).
* **Operational Logs & Monitoring Views**:
  * **Monospace Font**: `Consolas`, `Cascadia Code`, or `Courier New` (`12–13 px`) for `logs/pipeline.log` timestamps, SQL scripts, and CSV key values (`AW00011000`, `SO64339`).

---

## 3. Layout & Grid Structure

* **16:9 Responsive Canvas (`1920×1080`)**: Matches `Page 1` dimensions configured in `ECommerce_Gold_Model.pbix`.
* **12-Column Grid with Consistent Gutters (`16 px`–`24 px`)**:
  * **Top Header Band**: Title, refresh timestamp (last Gold load), and global slicers (`year_number`, `country`, `category`).
  * **KPI Summary Row**: 4 equal-width cards across the top (`Sales Amount`, `Orders`, `Quantity`, `Customers` — or `Pipeline Run`, `Bronze Parity`, `Fact Rows`, `DQ Status`).
  * **Analytical Body (2×2 Grid)**: Primary trend & category comparisons on the left/upper quadrants; detailed drill-down tables at the bottom.
* **Information Hierarchy (F-Pattern)**: Place highest-priority summary metrics at top-left, trends top-right/middle, and granular record tables last.

---

## 4. Dashboard Design Principles

1. **Five-Second Comprehension**: Operators must immediately distinguish `PASS` vs. `FAIL`, and analysts must grasp revenue trends without scrolling.
2. **Explicit Handling of `Unknown` & Null Values**: Because `dim_customers` has `337` `"Unknown"` countries and `15` `"Unknown"` genders, and `fact_sales.csv` has `19` null order dates (repaired in `build_gold.sql`), dashboards should surface data-completeness indicators rather than silently hiding `"Unknown"` categories.
3. **Interactive Cross-Filtering**: Enable Power BI cross-filtering (already set to `defaultDrillFilterOtherVisuals: true` in `report.json`) so clicking a `category` or `country` filters all charts consistently.
4. **Actionable Tooltips**: Use enhanced tooltips (`useEnhancedTooltips: true` in `report.json`) showing exact order count, average unit price, and YoY variance.

---

## 5. Accessibility Standards (WCAG 2.1 Level AA)

* **Color Contrast**: Maintain ≥ **4.5:1** contrast for normal text and ≥ **3:1** for large KPI numbers and chart elements.
* **Never Rely on Color Alone**: Pair status colors with explicit text badges and icons (`[PASS]`, `[WARNING]`, `[FAIL]`, `[SKIP]`) as already practiced in `validate_bronze.py`, `validate_silver.py`, and `ecommerce_pipeline_dag.py`.
* **Keyboard Navigation & Screen Readers**: Configure logical tab order across Power BI slicers/visuals and provide concise alt-text descriptions for every chart.

---

## 6. Data Visualization Principles

| Analytical Question | Recommended Chart Type | Gold Schema Mapping |
| :--- | :--- | :--- |
| Total Revenue / Units / Orders | **KPI Card** | `SUM(fact_sales[sales_amount])`, `SUM(quantity)`, `DISTINCTCOUNT(order_number)` |
| Sales Performance Over Time | **Line / Area Chart** | X: `dim_date[year_number]` / `month_name`; Y: `SUM(sales_amount)` via `order_date_key` |
| Category & Country Comparisons | **Horizontal Bar Chart** | Y: `dim_products[category]` or `dim_customers[country]`; X: `SUM(sales_amount)` |
| Product Line Share (`R`, `M`, `T`, `S`) | **Donut Chart (≤ 5 slices)** or **Bar Chart** | Legend: `dim_products[product_line]`; Values: `SUM(sales_amount)` |
| Order-to-Ship Fulfillment Lag | **Histogram / KPI Metric** | `DATEDIFF` between `order_date_key` and `shipping_date_key` |
| Detailed Product / Order Audit | **Paginated Matrix / Table** | `order_number`, `product_name`, `quantity`, `price`, `sales_amount` |
