# 6.1 API Documentation

## 1. Overview of External Endpoints Used in the Project

Inspection of `extract.ipynb` (inside [extract.zip](../../extract.zip)) confirms that the project interacts with **one external JSON REST API** (`DummyJSON Products API`) and **six remote raw CSV HTTP endpoints** hosted on GitHub.

---

## 2. REST API Specification: DummyJSON Products API

### 2.1 Endpoint Metadata
| Field | Value Found in Code (`extract.ipynb` Cell 3) |
| :--- | :--- |
| **API Purpose** | Retrieve supplementary e-commerce product catalog metadata in JSON format (`products_api.csv`) for future product enrichment. |
| **Base Endpoint** | `https://dummyjson.com/products` |
| **HTTP Method** | `GET` |
| **Client Library** | Python `requests` (`requests.get(api_url)`) + `pandas.DataFrame(data["products"])` |
| **Query Parameters Sent** | None (default pagination returns the first `30` products; `limit`/`skip` parameters are supported by DummyJSON but not passed in `extract.ipynb`). |
| **Authentication** | None (public unauthenticated endpoint). |
| **Output Artifact** | `data/raw/products_api.csv` (`Shape: (30, 22)` verified in `extract.ipynb` output and `logs/pipeline.log`). |
| **Downstream Status** | `[Partially Implemented]` — Audited by `check_data.py` (`15` missing values, `0` duplicates logged on `2026-11-16`), but **not yet loaded into Azure SQL `bronze` or `transform.py`**. |

### 2.2 Request Example (Actual Implementation)

```python
import pandas as pd
import requests

api_url = "https://dummyjson.com/products"
response = requests.get(api_url)
data = response.json()

products_df = pd.DataFrame(data["products"])
products_df.to_csv("data/raw/products_api.csv", index=False)
```

### 2.3 Response Structure

The API returns a JSON object containing a top-level `products` array alongside pagination keys (`total`, `skip`, `limit`). Converting `data["products"]` with `pd.DataFrame(...)` produces **30 rows × 22 columns**, including product identifiers, titles, descriptions, category, price, discount percentage, rating, stock, tags, brand, SKU, weight, dimensions, warranty/shipping info, availability status, reviews, return policy, minimum order quantity, meta, images, and thumbnail.

```json
{
  "products": [
    {
      "id": 1,
      "title": "...",
      "description": "...",
      "category": "...",
      "price": 9.99,
      "discountPercentage": 7.17,
      "rating": 4.94,
      "stock": 5,
      "tags": ["..."],
      "brand": "...",
      "sku": "...",
      "weight": 2,
      "dimensions": {"width": 23.17, "height": 14.43, "depth": 28.01},
      "warrantyInformation": "...",
      "shippingInformation": "...",
      "availabilityStatus": "...",
      "reviews": [{}],
      "returnPolicy": "...",
      "minimumOrderQuantity": 24,
      "meta": {},
      "images": ["..."],
      "thumbnail": "..."
    }
  ],
  "total": 194,
  "skip": 0,
  "limit": 30
}
```

### 2.4 Error Handling Assessment
* **Actual Implementation**: **None**. `extract.ipynb` calls `requests.get(api_url)` and `response.json()` directly without `timeout`, `response.raise_for_status()`, `try/except requests.RequestException`, or key-existence checks (`"products" in data`).
* **Proposed Hardening**:
  1. Add `timeout=30` and `response.raise_for_status()`.
  2. Implement exponential backoff retries for HTTP `429` / `5xx` errors and `requests.Timeout`.
  3. Pass `?limit=0` (if full catalog is desired) or paginate via `skip` & `limit`, and flatten nested JSON fields (`dimensions`, `meta`, `reviews`) before SQL ingestion.

---

## 3. Remote HTTP CSV Endpoints (`extract.ipynb` Cell 2)

Although not REST JSON APIs, `extract.ipynb` pulls the 6 core CRM/ERP datasets over HTTPS `GET` via `pandas.read_csv(url)`:

| Target Local File | Source URL (`raw.githubusercontent.com/DataWithBaraa/sql-data-warehouse-project/refs/heads/main/01_datasets/...`) | Observed Shape |
| :--- | :--- | :--- |
| `data/raw/crm_cust_info.csv` | `.../source_crm/cust_info.csv` | `(18494, 7)` |
| `data/raw/crm_prd_info.csv` | `.../source_crm/prd_info.csv` | `(397, 7)` |
| `data/raw/crm_sales_details.csv` | `.../source_crm/sales_details.csv` | `(60398, 9)` |
| `data/raw/erp_cust_az12.csv` | `.../source_erp/CUST_AZ12.csv` | `(18484, 3)` |
| `data/raw/erp_loc_a101.csv` | `.../source_erp/LOC_A101.csv` | `(18484, 2)` |
| `data/raw/erp_px_cat_g1v2.csv` | `.../source_erp/PX_CAT_G1V2.csv` | `(37, 4)` |
