# `docs/dax_measures.md` — KPI Definitions, DAX Formulas & Dashboard Rules

## 1. Dashboard Modeling & Slicer Rules (For Layaly & Moaz)

* **Country Slicer Rule (D11 — Never Mix on One Page):**
  * **`FactSales[Country]`:** Use **only** on Sales overview pages (`Total Sales`, sales by country). *EIRE, Bermuda,* and *Hong Kong* exist exclusively on anonymous lines (`CustomerKey = -1`), so they appear in `FactSales[Country]` and **never** in `DimCustomer[Country]`.
  * **`DimCustomer[Country]` (First-Purchase Country):** Use **only** on Customer, Repeat-Rate, Cohort, and First-Purchase Category pages.
* **Sales Pairing Rule (D2):** Whenever a visual or page is sliced by a **customer, cohort, or first-purchase attribute**, display **`Total Sales`** (`3,302,897.96`) and **`Identified Customer Sales`** (`2,920,360.60` / `88.42%`) side by side so anonymous revenue (`CustomerKey = -1`, `382,537.36` / `11.58%`) is never misread as total store sales.
* **Why Purchase Days Are Counted Instead of Invoices:** **50 customers** placed a second valid invoice on their first purchase day (median **5 minutes** later; 47 within 1 hour). Counting purchase days prevents split same-day orders from inflating repeat rates (keeping 11 of those 50 customers properly classified as one-time buyers).

---

## 2. DAX Measures Reference Table

*(All formulas use exact column names from `docs/database_contract.md`. SQL `BIT` columns evaluate as `TRUE()` / `FALSE()` in Power BI.)*

### A. Store & Identified Revenue (D2)

| Measure Name | DAX Formula | Business Question | Notes & Reference Value |
| :--- | :--- | :--- | :--- |
| **`Total Sales`** | `SUM(FactSales[LineAmount])` | What is the total valid merchandise revenue across the entire store? | **3,302,897.96** across 165,479 valid lines. Includes `"Unknown"` (`CustomerKey = -1`, 37,037 lines / `382,537.36` / `11.58%`). Excludes cancelled, `<= 0` qty/price, and 15 non-merchandise codes. |
| **`Identified Customer Sales`** | `CALCULATE([Total Sales], FactSales[CustomerKey] <> -1)` | How much merchandise revenue comes from customers with a known Customer ID? | **2,920,360.60** across 128,442 lines. Must appear next to `Total Sales` on customer-sliced visuals (D2). |
| **`Unknown Customer Sales`** | `CALCULATE([Total Sales], FactSales[CustomerKey] = -1)` | How much revenue comes from transactions without a Customer ID? | **382,537.36** (`11.58%` of `Total Sales`). Useful for Sales Overview transparency. |
| **`Identified Share of Sales`** | `DIVIDE([Identified Customer Sales], [Total Sales], 0)` | What share of total store merchandise sales is linked to identified customers? | **88.42%** (D2). |

---

### B. Customer Counts & Repeat KPIs (D2, D5, D6, D12)

*(Note: `DimCustomer` holds 987 rows = 986 eligible customers + 1 `"Unknown"` row at `CustomerKey = -1`; the 14 sampled customers with no valid invoice were already pruned in ETL.)*

| Measure Name | DAX Formula | Business Question | Notes & Reference Value |
| :--- | :--- | :--- | :--- |
| **`Eligible Customers`** | `CALCULATE(COUNTROWS(DimCustomer), DimCustomer[CustomerKey] <> -1)` | How many sampled customers have at least one valid merchandise invoice? | **986** (out of 1,000 sampled customers; 14 had no valid invoice). |
| **`Lifetime Repeat Customers`** | `CALCULATE([Eligible Customers], DimCustomer[IsLifetimeRepeat] = TRUE())` | How many eligible customers bought on at least one calendar day after their first purchase day? | **701**. |
| **`Lifetime Repeat Rate`** | `DIVIDE([Lifetime Repeat Customers], [Eligible Customers], 0)` | What share of all eligible customers ever returned on a later day? | **71.10%** (`701 ÷ 986`). Descriptive KPI only—unfair across cohorts because earlier buyers had more time to return (D6). |
| **`Lifetime One-Time Customers`** | `[Eligible Customers] - [Lifetime Repeat Customers]` | How many eligible customers never purchased again after their first purchase day? | **285** (`986 - 701`). |
| **`Customers with Complete 90-Day Window`** | `CALCULATE([Eligible Customers], DimCustomer[HasComplete90DayWindow] = TRUE())` | How many eligible customers had at least 90 observed days before data ended (`2011-12-09`)? | **891**. Denominator for fair cohort comparison and ML sensitivity run (D6). |
| **`90-Day Repeat Customers`** | `CALCULATE([Customers with Complete 90-Day Window], DimCustomer[IsRepeat90Day] = TRUE())` | How many observed customers made a repeat purchase within 1 to 90 days of their first purchase? | **392**. (`IsRepeat90Day` is `NULL` when `HasComplete90DayWindow = FALSE`). |
| **`90-Day Repeat Rate`** | `DIVIDE([90-Day Repeat Customers], [Customers with Complete 90-Day Window], 0)` | What share of customers with a complete 90-day window repeated within 90 days? | **44.00%** (`392 ÷ 891`). Primary comparable retention KPI across cohorts (D6). |
| **`90-Day One-Time Customers`** | `[Customers with Complete 90-Day Window] - [90-Day Repeat Customers]` | How many customers with a complete 90-day window did not repeat within 90 days? | **499** (`891 - 392`). |
| **`90-Day Repeat Rate (Excl. Dec 2009)`** | `CALCULATE([90-Day Repeat Rate], DimCustomer[CohortMonthKey] <> 200912)` | What is the 90-day repeat rate after excluding the left-censored December 2009 cohort? | **40.86%** (`295 ÷ 722`). Dec 2009 alone is **57.40%** (`97 ÷ 169`). |

---

### C. Purchase Frequency & Average Order Value (Q1)

| Measure Name | DAX Formula | Business Question | Notes & Reference Value |
| :--- | :--- | :--- | :--- |
| **`Identified Purchase Days`** | `CALCULATE(SUM(DimCustomer[PurchaseDayCount]), DimCustomer[CustomerKey] <> -1)` | How many distinct customer-purchase days occurred across identified customers? | **5,361**. Uses precomputed `DimCustomer[PurchaseDayCount]`. Never uses raw invoice counts. |
| **`Average Order Value`** | `DIVIDE([Identified Customer Sales], [Identified Purchase Days], 0)` | What is the average revenue per identified customer purchase day? | **544.74** overall. Filter visual by `DimCustomer[IsRepeat90Day]` (`TRUE` vs `FALSE`) or `IsLifetimeRepeat` to compare Repeat vs. One-Time AOV (Q1). |
| **`Purchase Days per Customer`** | `DIVIDE([Identified Purchase Days], [Eligible Customers], 0)` | On average, on how many distinct calendar days does a customer purchase? | **5.44** overall. One-time buyers = `1.00`; lifetime repeat buyers = `7.24` (Q1). |
| **`Cross-Check Purchase Days (FactSales)`** | `CALCULATE(SUMX(VALUES(FactSales[CustomerKey]), CALCULATE(DISTINCTCOUNT(FactSales[DateKey]))), FactSales[CustomerKey] <> -1)` | Does counting distinct `DateKey` per customer directly on `FactSales` match `DimCustomer[PurchaseDayCount]`? | **5,361**. Required cross-check measure matches `Identified Purchase Days` 100%. |

---

### D. First-Purchase Basket & Category Attributes (Q3, D4, D10)

| Measure Name | DAX Formula | Business Question | Notes & Reference Value |
| :--- | :--- | :--- | :--- |
| **`Avg First Basket Value`** | `CALCULATE(AVERAGE(DimCustomer[FirstBasketValue]), DimCustomer[CustomerKey] <> -1)` | What is the average spend on a customer's first purchase day? | **456.91** overall. Show next to `DimCustomer[FirstPurchaseCategory]` and `Eligible Customers` (D4). |
| **`Avg First Basket Category Count`** | `CALCULATE(AVERAGE(DimCustomer[FirstBasketCategoryCount]), DimCustomer[CustomerKey] <> -1)` | How many distinct categories are purchased in a customer's first basket? | **6.81** overall. `908 of 986` (`92.09%`) first baskets contain multiple categories (D4). |
| **`Avg First Basket Top Category Share`** | `CALCULATE(AVERAGE(DimCustomer[FirstBasketTopCategoryShare]), DimCustomer[CustomerKey] <> -1)` | What share of first-basket revenue came from the assigned dominant category? | **45.78%** overall. Shows how strongly `FirstPurchaseCategory` represents the whole first basket (D4). |
| **`Avg Days to Second Purchase`** | `CALCULATE(AVERAGE(DimCustomer[DaysToSecondPurchase]), DimCustomer[CustomerKey] <> -1, DimCustomer[IsLifetimeRepeat] = TRUE())` | Among repeat buyers, how many days pass on average before their second purchase day? | Supporting metric (`DaysToSecondPurchase` is `NULL` for one-time buyers). |

---

### E. Monthly Cohort Retention Matrix (Q2, D9)

1. Created a disconnected helper table in Power BI (**Modeling -> New Table**):

```dax
CohortOffset = GENERATESERIES(0, 24, 1)
```

2. Added the retention measure using `DimCustomer[CohortMonthKey]`, `DimDate[MonthKey]`, and `DimDate[IsObserved]`:

```dax
Cohort Retention Rate = 
VAR CohortMK = SELECTEDVALUE(DimCustomer[CohortMonthKey])
VAR Offset = SELECTEDVALUE(CohortOffset[Value])
VAR TargetYear = INT(CohortMK / 100) + INT((MOD(CohortMK, 100) - 1 + Offset) / 12)
VAR TargetMonth = MOD(MOD(CohortMK, 100) - 1 + Offset, 12) + 1
VAR TargetMK = TargetYear * 100 + TargetMonth

VAR UnobservedDays =
    CALCULATE(
        COUNTROWS(DimDate),
        REMOVEFILTERS(DimDate),
        DimDate[MonthKey] = TargetMK,
        DimDate[IsObserved] = FALSE()
    )
VAR TargetMonthExists =
    CALCULATE(
        COUNTROWS(DimDate),
        REMOVEFILTERS(DimDate),
        DimDate[MonthKey] = TargetMK
    )

VAR CohortSize = [Eligible Customers]
VAR ActiveCustomers =
    CALCULATE(
        DISTINCTCOUNT(FactSales[CustomerKey]),
        REMOVEFILTERS(DimDate),
        DimDate[MonthKey] = TargetMK,
        FactSales[CustomerKey] <> -1
    )

RETURN
IF(
    ISBLANK(CohortMK) || ISBLANK(Offset),
    BLANK(),
    IF(
        TargetMonthExists = 0 || UnobservedDays > 0,
        "n/a",
        FORMAT(DIVIDE(ActiveCustomers, CohortSize, 0), "0.0%")
    )
)
```

---

## 3. Required Methodological Notes for Dashboard Pages (D1, D2, D3, D9, D10, D12)

* **D1 (Geographic Skew):** `93.88%` of rows (`908 of 986` eligible customers) are in the United Kingdom; EIRE and the Netherlands are under-represented. Country comparisons are reliable only for the UK.
* **D2 (Anonymous Sales):** `Total Store Sales = 3,302,897.96`; `Identified Customer Sales = 2,920,360.60 (88.42%)`; `Unknown Customer Sales = 382,537.36 (11.58%)`. Customer KPIs exclude the `"Unknown"` row and the 14 sampled customers with no valid invoice.
* **D3 (Duplicates Kept):** `1,821` exact duplicate copies among valid lines are retained and flagged (`DuplicateSeqNo`). Removing them shifts total sales by only `0.27%` (`8,969.44`), changes `0` customer repeat statuses, and alters the first-purchase category for `11 of 986` customers.
* **D9 & D12 (Left-Censored Dec 2009 Cohort):** The **December 2009 cohort (`200912`, 169 customers, `17.1%` of buyers)** is left-censored—many were existing customers before data collection began (median **9 invoices** vs. **2** in later cohorts; `66.2%` of their Dec 2009 cancellations had no prior purchase in the dataset). Flag Dec 2009 on the cohort matrix, and separate the **primary ML rate (`40.86%`, `n = 722`)** from the **all-customer rate (`44.00%`, `n = 891`)** on the ML page.
* **D10 & D4 (Category Mapping & Small Sample Sizes):** Product categories are used as derived (`1,027` products matched multiple keywords; `Other` = `5.99%` of lines; `Gift Vouchers` = `10` lines). Nine first-purchase categories have `< 30` customers (`Christmas & Seasonal` 25, `Home Comfort & Bedding` 25, `Stationery & Art Supplies` 20, `Garden & Outdoor` 13, `Craft & Sewing` 10, `Jewellery & Hair Accessories` 8, `Photo Frames` 6, `Clocks & Mirrors` 5, `Bath & Personal Care` 4)—always show `Eligible Customers` beside category repeat rates.

---

## 4. Validation Checklist (Verified With Zero Filters)

1. `Total Sales` = **3,302,897.96**
2. `Identified Customer Sales` = **2,920,360.60** (`Identified Share of Sales` = **88.42%**)
3. `Eligible Customers` = **986**
4. `Lifetime Repeat Customers` = **701** (`Lifetime Repeat Rate` = **71.10%**)
5. `Customers with Complete 90-Day Window` = **891** (`90-Day Repeat Customers` = **392**, `90-Day Repeat Rate` = **44.00%**)
6. `90-Day Repeat Rate (Excl. Dec 2009)` = **40.86%** (`295 ÷ 722`)
7. `Identified Purchase Days` = `Cross-Check Purchase Days (FactSales)` = **5,361**
8. `Cohort Retention Rate` at `MonthOffset = 1` (average across `200912`–`201110`) = **21.8%**, and `MonthOffset = 1` for `201111` displays **`"n/a"`**.