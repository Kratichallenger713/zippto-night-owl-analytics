# Zippto Night Owl — Dataset Inventory & Data Dictionary

## 1. Dataset Inventory

| File | Format | Records / Size | Grain / Key | Information Contained |
| :--- | :--- | :--- | :--- | :--- |
| `orders.csv` | CSV | 340,249 raw rows (15 columns) | `order_id` (contains duplicates & `-R` refund rows) | 16 weeks of order events (Aug 3 – Nov 22, 2026), timestamps (`app` IST / `legacy_pos` UTC), status (`DELIVERED`, `REFUNDED`, `CANCELLED`), GMV, discounts, delivery fees, promo codes, SLA minutes, and test-order flag |
| `customers.csv` | CSV | 42,000 rows (3 columns) | `customer_id` | Customer dimension with home city and signup date |
| `stores.csv` | CSV | 28 rows (3 columns) | `store_id` | Dark store dimension across 4 cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`), including `night_enabled` flag (16 True, 12 False) |
| `riders.csv` | CSV | 240 rows (2 columns) | `rider_id` | Rider dimension mapping each rider to a city |
| `experiment_assignment.csv` | CSV | 42,000 rows (3 columns) | `customer_id` | Free-delivery experiment assignment (`free_delivery`: 21,098; `control`: 20,902) and assignment date |
| `cost_rider_by_hour.csv` | CSV | 24 rows (2 columns) | `hour` (0–23) | Rider payout cost per order by hour of day (`₹58` for 00–03, `₹42` for 04–05 & 22–23, `₹34` for 06–21) |
| `cost_sheet.json` | JSON | 4 keys | Config object | Unit economics parameters: gross margin rate (`22%`), packaging cost (`₹7/order`), night store fixed cost (`₹2,300/store/night`), and net revenue formula |

---

## 2. Data Dictionary

### 2.1 `orders.csv`
| Column name | Data type | Description | Example |
| :--- | :--- | :--- | :--- |
| `order_id` | String | Order identifier (`O...-R` suffix denotes a linked refund row) | `O0172603` |
| `customer_id` | String | Customer identifier (links to `customers.csv` and `experiment_assignment.csv`) | `C006892` |
| `store_id` | String | Store identifier (links to `stores.csv`) | `SHYD06` |
| `rider_id` | String | Rider identifier (links to `riders.csv`) | `RHYD041` |
| `city` | String | Order city (raw data contains 13 case/spelling/whitespace variants for 4 cities) | `Hyderabad` |
| `created_at` | String (Datetime) | Order placement timestamp (`YYYY-MM-DD HH:MM:SS` IST for `app`; `ISO-8601 ...Z` UTC for `legacy_pos`) | `2026-10-08 15:50:59` |
| `source_system` | String | Originating order system (`app` = IST, `legacy_pos` = UTC) | `app` |
| `status` | String | Order lifecycle status (`DELIVERED`, `REFUNDED`, `CANCELLED`) | `DELIVERED` |
| `gmv` | Numeric (Float) | Gross merchandise value in INR (negative for `REFUNDED` rows) | `446.53` |
| `discount` | Numeric (Float) | Promotional discount amount in INR | `66.98` |
| `delivery_fee` | Numeric (Float) | Delivery fee charged to the customer in INR | `15.0` |
| `promo_code` | String (Nullable) | Promo code applied to the order (`NULL` when none used) | `SAVE15` |
| `promised_minutes` | Integer | Promised delivery SLA in minutes | `10` |
| `delivered_minutes` | Numeric (Float, Nullable) | Actual delivery duration in minutes (`NULL` for non-delivered rows) | `12.0` |
| `is_test` | Boolean | Flag indicating internal/QA test orders (`True` / `False`) | `False` |

---

### 2.2 `customers.csv`
| Column name | Data type | Description | Example |
| :--- | :--- | :--- | :--- |
| `customer_id` | String | Unique customer identifier | `C000000` |
| `city` | String | Customer's registered city | `Bengaluru` |
| `signup_date` | Date (`YYYY-MM-DD`) | Date the customer registered on Zippto | `2026-04-28` |

---

### 2.3 `stores.csv`
| Column name | Data type | Description | Example |
| :--- | :--- | :--- | :--- |
| `store_id` | String | Unique dark store identifier | `SBEN00` |
| `city` | String | City where the store operates | `Bengaluru` |
| `night_enabled` | Boolean | Whether the store operates during the 00:00–04:00 IST night window | `True` |

---

### 2.4 `riders.csv`
| Column name | Data type | Description | Example |
| :--- | :--- | :--- | :--- |
| `rider_id` | String | Unique delivery rider identifier | `RBEN000` |
| `city` | String | City where the rider operates | `Bengaluru` |

---

### 2.5 `experiment_assignment.csv`
| Column name | Data type | Description | Example |
| :--- | :--- | :--- | :--- |
| `customer_id` | String | Unique customer identifier (1-to-1 with `customers.csv`) | `C000000` |
| `experiment_group` | String | Assigned experiment arm (`free_delivery` or `control`) | `control` |
| `assigned_at` | Date (`YYYY-MM-DD`) | Date the customer was assigned to the experiment | `2026-09-28` |

---

### 2.6 `cost_rider_by_hour.csv`
| Column name | Data type | Description | Example |
| :--- | :--- | :--- | :--- |
| `hour` | Integer | Hour of day in IST (0 to 23) | `0` |
| `rider_cost_per_order` | Numeric (Float) | Rider payout cost per order in INR for that hour | `58.0` |

---

### 2.7 `cost_sheet.json`
| Column name | Data type | Description | Example |
| :--- | :--- | :--- | :--- |
| `gross_margin_on_goods` | Numeric (Float) | Gross margin multiplier applied to `(GMV - discount)` | `0.22` |
| `packaging_cost_per_order` | Numeric (Float) | Packaging cost per delivered order in INR | `7.0` |
| `night_store_cost_per_store_per_night_inr` | Numeric (Float) | Fixed operating cost per night-enabled store per night (00:00–04:00 IST) since launch, in INR | `2300.0` |
| `notes` | String | Formula definition for net revenue and night store cost allocation | `Net revenue = 22% of (GMV - discount) + delivery fee...` |
