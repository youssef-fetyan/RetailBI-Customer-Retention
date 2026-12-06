# `docs/insights_and_recommendations.md` — Customer Retention Findings & Recommendations

## 1. Executive Summary & Revenue Context (D2)

* **Total Store Sales** across the valid dataset equal **3,302,897.96**, of which **2,920,360.60 (`88.42%`)** is linked to **986 eligible identified customers** and **382,537.36 (`11.58%`)** belongs to anonymous transactions (`CustomerKey = -1`) *(Visual: `Overview` page — KPI Cards & Sales Breakdown)*.
* Across all **986 eligible customers**, **71.10% (`701`)** returned for at least one additional purchase day over their observed lifetime, while **44.00% (`392 of 891`)** of customers with a complete 90-day observation window repeated within 90 days *(Visual: `One-Time vs Repeat` page — KPI Cards)*.
* Excluding the left-censored **December 2009 cohort** (`169` customers, `57.40%` 90-day repeat rate) brings the comparable post-launch **90-day repeat rate to 40.86% (`295 of 722`)**, matching the primary Machine Learning target (D12).

---

## 2. Key Findings (Numbered & Tied to Visuals)

### Finding 1 — Repeat Buyers Drive Over Three-Quarters of Identified Revenue Through Frequency, Not Just Basket Size
* **Visual:** `One-Time vs Repeat` page — *90-Day & Lifetime Repeat vs. One-Time Customer Comparison*.
* **Numbers:**
  * **90-Day Window (`n = 891` observed customers):** The **392 early repeat buyers (`44.00%`)** generate **2,138,951.91** (`73.24%` of all identified sales), averaging **9.79 purchase days per customer** and **557.60 Average Order Value (AOV)**. In contrast, the **499 customers (`56.00%`)** who did not repeat within 90 days generate **723,429.06** (`24.77%` of identified sales), averaging **2.71 purchase days** and **534.29 AOV**.
  * **Lifetime Window (`n = 986` eligible customers):** The **701 lifetime repeat buyers (`71.10%`)** generate **2,800,169.65 (`95.88%` of identified sales)** across **5,076 purchase days** (`7.24` days per customer; **551.65 AOV**), whereas the **285 lifetime one-time buyers (`28.90%`)** account for just **120,190.95 (`4.12%`)** at **421.72 AOV**.
* **Takeaway:** Lifetime repeat buyers spend **30.8% more per purchase day** (`551.65` vs. `421.72`) and buy **7.24x as often**, making early conversion to a second order the primary revenue engine. Because 90-day non-repeaters still average `2.71` lifetime purchase days, a substantial segment returns *after* Day 90.

### Finding 2 — Sharp Month-1 Drop-Off Followed by Stabilizing Mid-Term Retention & Left-Censored Dec 2009 Spike (D9, D12)
* **Visual:** `Cohort Retention` page — *Monthly Cohort Retention Matrix (% Active Customers by Month Offset)* & `One-Time vs Repeat` page — *Repeat Rates by Cohort Month*.
* **Numbers:**
  * Across the 23 fully observed cohorts (`200912`–`201110`), active customer retention drops sharply from `100.0%` at Month 0 to a simple average of **21.8% in Month 1**, then stabilizes into a recurring core of roughly **15%–25%** in subsequent months (with Q4 seasonal spikes across earlier cohorts). Among lifetime repeat buyers, the average gap before a second purchase day is **105.9 days**.
  * **Left-Censored Anomaly (D9/D12):** The **December 2009 cohort (`200912`, 169 customers)** exhibits an artificially elevated **57.40% 90-day repeat rate** (`97 of 169`) and **88.17% lifetime repeat rate**, compared to **40.86% (`295 of 722`)** across all post-2009 cohorts (`201001`–`201109`).
  * **Seasonal Acquisition & Basket Shifts:** Customer acquisition peaks in **Q1/Q4** (`201003` = 75 customers, `201010` = 76, `200912` = 169) and dips in winter/mid-year (`201012` = 13, `201101` = 11). Notably, **September 2010 (`201009`)** records an unusually high average first basket of **1,525.35** (`n = 43`, `37.21%` 90-day repeat), while **May 2011 (`201105`)** averages **718.70** (`n = 22`, `45.45%` 90-day repeat).

### Finding 3 — Storage, Accessories, and Candles Lead Reliable Retention, While Kitchen & Baking Holds the Largest Volume Opportunity (D4, D10)
* **Visual:** `First Purchase Category` page — *Category Retention & Basket Profile*.
* **Numbers:**
  * **Reliable Leaders (`n >= 30` eligible customers):**
    1. **Storage & Organisation (`n = 39`):** Highest reliable 90-day repeat rate (**51.43%**) and lifetime repeat rate (**79.49%**), despite a lower entry basket (**277.40**).
    2. **Bags & Fashion Accessories (`n = 84`):** **49.37%** 90-day repeat rate (**70.24%** lifetime; **506.15** first basket).
    3. **Candles & Lighting (`n = 140`):** **49.23%** 90-day repeat rate (**71.43%** lifetime; **352.94** first basket).
    4. **Home Decor & Accessories (`n = 198`):** **45.25%** 90-day repeat rate (**71.72%** lifetime) and the highest first basket among major categories (**558.02**).
  * **Volume Anchor & One-Time Concentration:** **Kitchen & Baking** is the #1 customer acquisition gateway (**264 customers**, `26.8%` of all buyers; **536.64** first basket), but trails top categories at a **42.55% 90-day repeat rate** (`70.83%` lifetime)—meaning it also holds the largest absolute count of non-repeating buyers.
  * **Multi-Category Basket Structure:** Across all buyers, **908 of 986 (`92.09%`)** first baskets span multiple categories (averaging **6.81 categories** and **45.78% top-category revenue share**).
  * **Small-Sample Categories (`n < 30`, D10 Noise):** Nine categories have fewer than 30 customers. Raw extremes in *Bath & Personal Care* (`66.67%` 90-day, `n = 4`), *Jewellery & Hair Accessories* (`87.50%` lifetime, `n = 8`), and *Garden & Outdoor* (`7.69%` 90-day, `n = 13`) reflect small sample sizes rather than reliable category effects.

### Finding 4 — Revenue Is Heavily Concentrated in the UK and Monday–Friday Wholesale/Business Hours (D1, D11)
* **Visual:** `Overview` page — *Total Sales by Country* & Customer Country / Day-of-Week Analysis.
* **Numbers:**
  * **Geographic Concentration (D1):** The **United Kingdom** accounts for **908 of 986 eligible customers (`92.09%`)** and **2,665,688.21 (`91.28%` of identified sales)**, achieving a **44.14% 90-day repeat rate** and **71.70% lifetime repeat rate** (**534.10 AOV**). All other 24 customer countries combined represent only **78 customers** (`<= 16` per country, led by Germany at `n = 16` and France at `n = 10`).
  * **Weekday Dominance:** Store sales peak on **Friday (643,335.57)**, **Monday (632,252.65)**, **Thursday (624,878.81)**, and **Tuesday (598,335.58)**, drop roughly in half on **Sunday (262,884.07)**, and virtually halt on **Saturday (1,230.20)**—reflecting B2B/trade ordering schedules.

### Finding 5 — Day-1 Basket Economics Outweigh Product Category in ML Prediction, but Day-1 Data Alone Cannot Filter Out Buyers (Q4, D12)
* **Visual:** `Prediction` page & `docs/screenshots/ml_feature_importance.png`, `ml_decision_tree.png`, `ml_confusion_matrix.png` (`machine_learning/repeat_purchase_model.ipynb`).
* **Numbers:**
  * **Model Performance (`n = 722` primary vs. `n = 891` sensitivity):** On the primary clean cohort (`n = 722`, excluding `200912`, `40.86%` repeat rate), the pruned Decision Tree (`max_depth = 4`, `min_samples_leaf = 15`) achieves **58.62% test accuracy** (`68.80%` train; **58.02% ± 5.98 pp** 5-fold CV; **49.09% precision**, **45.76% recall**, **47.37% F1** on Repeat = 1), which does **not** beat the majority-class baseline (**59.14% overall / 59.31% test**). Including Dec 2009 (`n = 891`, `44.00%` repeat rate) drops single-split test accuracy by **6.67 pp** to **51.96%** (`57.58% ± 3.17 pp` 5-fold CV; recall drops by **19.18 pp** to `26.58%`), confirming D12's exclusion of `200912`.
  * **Top 7 First-Purchase Predictors (out of 48 encoded features; remaining 41 had `0.00%` importance):**
    1. **`AvgUnitPrice` (`27.01%`):** Separates low-unit-price wholesale/bulk orders from higher-priced retail items.
    2. **`FirstBasketQuantity` (`17.69%`):** Distinguishes moderate bulk orders (`208–581` units) from smaller or extreme one-off orders.
    3. **`FirstBasketValue` (`13.88%`):** Root split at **`<= £311.18`**—buyers spending over `£311.18` on Day 1 repeat at a notably higher rate.
    4. **`FirstBasketTopCategoryShare` (`13.72%`):** Revenue concentration in the dominant category.
    5. **`FirstPurchaseMonth` (`13.05%`):** Seasonal acquisition timing (early-year vs. mid/late-year cohorts).
    6. **`FirstPurchaseDayOfWeek` (`10.68%`):** Early-week (`Mon–Tue`) vs. later-week buying behavior among larger baskets.
    7. **`FirstBasketCategoryCount` (`3.96%`):** Multi-category basket breadth.
  * **Alignment with Dashboard Findings:** Individual `FirstPurchaseCategory` and `Country` dummy variables received **`0.00%` importance**, confirming Finding 3 and Finding 4: because `92.09%` of first baskets span multiple categories, 9 categories have `< 30` buyers, and `92.09%` of customers are in the UK, **basket value, unit economics, and timing** carry far stronger predictive signal than category labels alone.

---

## 3. What These Findings Mean for the Retailer

1. **The First 90 Days Determine Long-Term Customer Value:** Because the 44% of customers who repeat within 90 days generate **73.24%** of identified revenue and order nearly 10 times on average, converting even a modest share of the 56% non-repeaters before Day 90 unlocks disproportionate revenue growth.
2. **Day-1 Data Should Guide Tiered Onboarding—Not Campaign Exclusion:** Because the ML Decision Tree (`58.62%` test / `58.02%` CV accuracy) does not beat the majority-class baseline (`59.31%`), the retailer must **not** use a Day-1 score to exclude smaller buyers from retention campaigns. Instead, use Day-1 basket thresholds (`> £311.18` and `208–581` units) to fast-track wholesale/trade accounts into high-touch onboarding while keeping automated reminders active for everyone else.
3. **B2B/Trade Cadence & Multi-Category Discovery Govern Ordering:** Low average unit prices (`AvgUnitPrice` = top ML feature), `~545` average order values, `92.09%` multi-category Day-1 baskets, and Monday–Friday ordering concentration confirm a largely wholesale/reseller customer base.

---

## 4. Practical Recommendations (Tied to Findings)

| # | Recommendation | Target Segment / Action | Tied To |
| :--- | :--- | :--- | :--- |
| **R1** | **Launch an Automated 30–60–85 Day Replenishment Sequence for All Buyers** | Trigger targeted email/account reminders at **Day 30** (to capture the 21.8% Month-1 retention cliff), **Day 60**, and **Day 85** (before the 90-day window closes) across **all** first-time buyers—especially smaller baskets (`FirstBasketValue <= £311.18`), where Day-1 signals cannot separate repeaters from one-time buyers. | **Findings 1, 2 & 5** |
| **R2** | **Fast-Track High-Basket / Bulk Day-1 Buyers (`> £311.18`) into VIP Trade Onboarding** | Use the ML Decision Tree's root split (**`FirstBasketValue > £311.18`**, low `AvgUnitPrice`, and **`208–581` units**) to flag wholesale/trade accounts immediately on Day 1 for dedicated account-manager follow-up and bulk reorder catalogs. | **Finding 5** |
| **R3** | **Build Cross-Category Onboarding Bundles Around *Kitchen & Baking*** | Since *Kitchen & Baking* is the #1 acquisition gateway (**264 customers**, `26.8%` of buyers; **536.64** first basket) but trails at **42.55%** 90-day repeat—and ML confirms basket breadth/value matters more than category label alone—pair *Kitchen & Baking* buyers with multi-category replenishment bundles featuring top-retaining lines (*Storage & Organisation* `51.43%`, *Candles & Lighting* `49.23%`, *Home Decor* `45.25%`). | **Findings 3 & 5** |
| **R4** | **Promote Low-Barrier Entry Bundles in High-Retention Categories** | Use *Storage & Organisation* (**277.40** entry basket, **51.43%** 90-day repeat) and *Candles & Lighting* (**352.94** entry basket, **49.23%** 90-day repeat) as featured acquisition hooks to convert smaller prospects into high-frequency repeat accounts. | **Finding 3** |
| **R5** | **Schedule Campaigns & Restock Alerts Around Weekday Trade Hours** | Concentrate promotional sends and account-manager outreach on **Monday–Thursday** mornings to align with peak B2B ordering days (`Monday–Friday`) and the ML timing signals (`FirstPurchaseDayOfWeek` and `FirstPurchaseMonth`). | **Findings 4 & 5** |
| **R6** | **Enforce Account Login / Customer ID Capture at Checkout** | **11.58% of store revenue (`382,537.36`)** is currently unattributed (`CustomerKey = -1`). Introducing account-linked loyalty perks or streamlined B2B login at checkout will bring anonymous buyers into retention tracking and enrich future ML models with behavioral signals. | **Exec. Summary (D2) & Finding 5** |

---

## 5. Methodological Limitations & Caveats (D1–D12)

* **Left-Censored December 2009 Cohort (D9, D12):** Data starts on `2009-12-01`. Many of the **169 customers** in `200912` were pre-existing buyers (median `9` invoices vs. `2` in later cohorts; `66.2%` of their Dec 2009 cancellations had no prior purchase in the dataset). Including `200912` inflates the 90-day repeat rate from **40.86% (`n = 722`)** to **44.00% (`n = 891`)** and degrades ML single-split test accuracy by **6.67 pp** (`58.62%` vs. `51.96%`).
* **Right-Censored Late-2011 Cohorts (D6, D9):** Data ends on `2011-12-09`. Customers acquired after `2011-09-10` (`95` customers) lack a full 90-day window and are excluded from the 90-day denominator (`891` observed vs. `986` eligible); incomplete calendar months in the cohort matrix are marked `n/a`.
* **Limited Predictive Signal in Day-1 Invoice Attributes & Small ML Split Size:** With `722` primary rows (`145` test rows) and invoice-only features (no website visits, email engagement, marketing channel, or discount data), the pruned Decision Tree exhibits moderate overfitting (`68.80%` train vs. `58.62%` test; `58.02% ± 5.98 pp` 5-fold CV) and is used strictly for descriptive segmentation rather than automated exclusion.
* **Geographic Sample Skew (D1, D11):** The sample (`1,000` sampled customers; `986` eligible) is `93.88%` UK rows (`908 of 986` eligible customers), with EIRE and the Netherlands under-represented. Country findings outside the UK (`n <= 16` per country) are descriptive only.
* **Rule-Based Product Category Mapping & Small-`n` Categories (D4, D10):** Categories are assigned via keyword rules (`1,027` products matched multiple rules; `Other` = `5.99%` of lines; `Gift Vouchers` = `10` lines), and `908 of 986` first baskets span multiple categories. Nine first-purchase categories have `< 30` customers and are excluded from reliable category rankings.
* **Unidentified Transactions & Retained Duplicates (D2, D3):** `37,037` valid lines (`11.58%` of revenue) lack a Customer ID and are excluded from customer KPIs. `1,821` exact duplicate copies among valid lines are retained per D3 (removing them shifts sales by `0.27%` and changes the first-purchase category of `11 of 986` customers).