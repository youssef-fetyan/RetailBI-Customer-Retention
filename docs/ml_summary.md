# Machine Learning Summary — 90-Day Repeat Purchase Prediction

**Owner:** Khodier (Machine Learning)  
**Notebook:** [`machine_learning/repeat_purchase_model.ipynb`](../machine_learning/repeat_purchase_model.ipynb)  
**Charts:** `docs/screenshots/ml_confusion_matrix.png`, `docs/screenshots/ml_feature_importance.png`, `docs/screenshots/ml_decision_tree.png`  
**Used by:** Moaz (Report Section R7), Layali (Dashboard Page 5), Renad (Insights & Recommendations)

---

## 1. Objective & Approach

This analysis answers **Business Question 4 (Q4)**: *Can a repeat purchase within 90 days be predicted at the moment of a customer's first purchase, without using any information from later purchases?*

- **Data source (D7, D8):** The notebook connects directly to SQL Server (`RetailBI`) via `pyodbc`, verifies the database version stamp in `dbo.ETL_CurrentVersion`, and reads `dbo.vw_ML_Dataset`. No data cleaning is performed in Python; all cleaning, normalization, and attribute calculations happen in SSIS and SQL Server.
- **Target definition (D6):** A binary flag (`Target90DayRepeat`) equal to **1** if an eligible customer with a complete 90-day observation window makes a subsequent valid purchase day **1 to 90 calendar days** after their first purchase day, and **0** otherwise. Purchases are counted by distinct calendar day, not by invoice.
- **Population & D12 cohort rule:**
  - `dbo.vw_ML_Dataset` returns all **891** eligible customers with a complete 90-day window (392 repeat = **44.00 %**, 499 non-repeat = **56.00 %**). The 95 eligible customers whose first purchase occurred less than 90 days before the data end date (9 Dec 2011) and the 14 identified customers with no valid invoice are excluded upstream.
  - Per **D12**, the **primary model** filters `CohortMonthKey <> 200912` in Python and trains on **722 customers** (**295 repeat = 40.86 %**, **427 non-repeat = 59.14 %**). The 169 customers of the December 2009 cohort (57.40 % repeat) are excluded from the primary run because that cohort is left-censored (many customers likely bought before the dataset begins) and seasonally skewed.
  - The full **891-customer** dataset is run with the exact same pipeline as the documented **sensitivity comparison**.

---

## 2. Why a Decision Tree

A **Decision Tree classifier** (`DecisionTreeClassifier`) was chosen because:
1. **Business interpretability:** Every split produces an explicit, auditable rule (e.g., `FirstBasketValue <= £311.18`) that marketing and commercial teams can inspect directly in the tree diagram.
2. **Non-linear interactions:** Decision trees capture threshold effects (such as wholesale-sized first baskets vs. small retail baskets) without requiring feature scaling or linear assumptions.
3. **Controlled complexity:** Setting `max_depth = 4` and `min_samples_leaf = 15` keeps the tree compact enough to visualize and prevents carving out tiny, noisy leaves on a 577-row training set.

---

## 3. Features, Preprocessing & Leakage Control

Only attributes known on the customer's **first purchase day** are used:

- **Core first-basket features (D4):** `FirstBasketValue`, `FirstBasketCategoryCount`, `FirstBasketTopCategoryShare`, `FirstPurchaseCategory`.
- **Additional first-day basket & price features:** `FirstBasketLineCount`, `FirstBasketDistinctProducts`, `FirstBasketQuantity`, `AvgUnitPrice` (`FirstBasketValue / FirstBasketQuantity`).
- **Timing & geography features:** `FirstPurchaseMonth`, `FirstPurchaseDayOfWeek` (1 = Monday to 7 = Sunday), `FirstPurchaseHour`, `Country` (country of first purchase, D11).

**Excluded columns:**
- `CustomerKey` (identifier) and `CohortMonthKey` (D12 filter column, not a feature).
- `FirstPurchaseQuarter` (redundant deterministic grouping of `FirstPurchaseMonth`).
- **Leakage guard:** An explicit assertion in the notebook verifies that zero post-purchase or lifetime columns (`IsLifetimeRepeat`, `PurchaseDayCount`, `TotalLifetimeSales`, `LastPurchaseDate`, `SecondPurchaseDate`, `DaysToSecondPurchase`, `DaysObserved`, `HasComplete90DayWindow`) appear in the selected features or the encoded feature matrix.

**Preprocessing:** Verified **0 missing values** across all 891 rows (no imputation needed). `FirstPurchaseCategory` (17 categories) and `Country` (21 countries in primary; 22 in full) were one-hot encoded, yielding **48 encoded features** in the primary model.

---

## 4. Model Setup & Primary Results (n = 722)

- **Split:** Stratified 80 / 20 train-test split (`577` train / `145` test) with `random_state = 42`.
- **Hyperparameters:** `DecisionTreeClassifier(max_depth=4, min_samples_leaf=15, random_state=42)`.
- **Majority-class baseline:** Always predicting Non-Repeat (`0`) yields **59.14 %** accuracy overall (427 / 722) and **59.31 %** on the 145-row test set (86 / 145), with 0 % recall for repeat buyers.

| Metric | Primary Model (n = 722, excl. Dec 2009) |
|---|---:|
| Majority-Class Baseline (Overall / Test) | 59.14 % / 59.31 % |
| Train Accuracy | 68.80 % |
| **Test Accuracy** | **58.62 %** (−0.69 pp vs. test baseline) |
| Overfitting Gap (Train − Test) | 10.18 pp |
| 5-Fold Stratified CV Accuracy | 58.02 % ± 5.98 pp |
| Precision (Repeat = 1) | 49.09 % |
| Recall (Repeat = 1) | 45.76 % |
| F1-Score (Repeat = 1) | 47.37 % |

**Confusion matrix on test set (n = 145):** 58 True Negatives, 28 False Positives, 32 False Negatives, 27 True Positives (`docs/screenshots/ml_confusion_matrix.png`).

### Feature Importance (Primary Model)

Only 7 of the 48 encoded features received non-zero importance (`docs/screenshots/ml_feature_importance.png`):

| Rank | Feature | Importance (%) | Interpretation |
|---:|---|---:|---|
| 1 | `AvgUnitPrice` | 27.01 % | Separates low-unit-price bulk/wholesale orders from higher-priced retail items |
| 2 | `FirstBasketQuantity` | 17.69 % | Distinguishes moderate bulk orders (208–581 units) from smaller or extreme one-off orders |
| 3 | `FirstBasketValue` | 13.88 % | **Root split (`<= £311.18`)** — customers spending over £311.18 on day 1 repeat at a notably higher rate |
| 4 | `FirstBasketTopCategoryShare` | 13.72 % | Concentration of first-day spend in the dominant category |
| 5 | `FirstPurchaseMonth` | 13.05 % | Seasonal acquisition timing (early-year vs. mid/late-year cohorts) |
| 6 | `FirstPurchaseDayOfWeek` | 10.68 % | Weekday (Mon–Tue) vs. later-week purchasing behavior among higher-value baskets |
| 7 | `FirstBasketCategoryCount` | 3.96 % | Basket breadth across product categories |

Notably, **none of the individual `FirstPurchaseCategory` or `Country` dummy variables** were selected by the pruned tree (0.00 % importance). This is consistent with the underlying data structure: 92.09 % of first purchases span multiple categories, 9 of 17 categories have fewer than 30 customers, and ~93 % of customers are in the United Kingdom.

---

## 5. Sensitivity Comparison: Primary (722) vs. Full View (891) — D12

The exact same model configuration, split ratio (80 / 20 stratified), and `random_state = 42` were run on all **891 customers** (including the 169 December 2009 customers):

| Metric | Primary (n = 722) | Sensitivity (n = 891) | Difference (Primary − Sens.) |
|---|---:|---:|---:|
| Repeat Rate (Target = 1) | 40.86 % (295) | 44.00 % (392) | −3.14 pp |
| Overall Majority Baseline | 59.14 % | 56.00 % | +3.14 pp |
| Test Majority Baseline | 59.31 % | 55.87 % | +3.44 pp |
| Train Accuracy | 68.80 % | 64.61 % | +4.19 pp |
| **Test Accuracy** | **58.62 %** | **51.96 %** | **+6.67 pp** |
| **5-Fold CV Accuracy** | **58.02 % ± 5.98 pp** | **57.58 % ± 3.17 pp** | **+0.44 pp** |
| Precision (Repeat = 1) | 49.09 % | 42.86 % | +6.23 pp |
| Recall (Repeat = 1) | 45.76 % | 26.58 % | +19.18 pp |
| F1-Score (Repeat = 1) | 47.37 % | 32.81 % | +14.56 pp |

> **D12 Team Notification (> 5 pp threshold):** Single-split test accuracy differs by **6.67 percentage points** between the primary run (58.62 %) and the sensitivity run (51.96 %), exceeding the team's 5-point flag threshold (and Recall drops by 19.18 pp). However, **5-fold cross-validation accuracy differs by only 0.44 pp** (58.02 % vs. 57.58 %). This confirms two important findings: (1) adding the left-censored December 2009 cohort shifts the tree splits and degrades single-split test generalization, validating D12's choice of the 722-customer primary set; and (2) on a small test set (145–179 rows), single-split accuracy carries substantial sampling variance.

---

## 6. What the Results Mean for the Business

1. **First-day transaction data alone is not enough for accurate automated targeting:** Because the Decision Tree does **not** beat the majority-class accuracy baseline (58.62 % vs. 59.31 % test baseline; 58.02 % 5-fold CV), the retailer should **not** use a day-1 score to exclude customers from retention campaigns.
2. **Basket size and unit economics are the clearest early signals:** Customers whose first-day basket exceeds **£311.18** (particularly with moderate-to-high quantities of 208–581 units) behave like repeat trade/wholesale buyers. These customers should be flagged immediately for high-touch onboarding or account management.
3. **Broad lifecycle follow-ups remain essential:** For smaller first-time buyers (`FirstBasketValue <= £311.18`), day-1 purchase features cannot reliably separate future repeaters from one-time buyers. Automated 30-day and 60-day post-purchase engagement (e.g., replenishment reminders or second-order incentives) should cover this group broadly rather than relying on day-1 filtering.
4. **Coordinate with Dashboard Insights (Renad):** Because `FirstPurchaseCategory` had 0 % importance in the pruned tree, any category-level repeat-rate differences seen on the Power BI dashboard should be interpreted alongside basket size (`FirstBasketValue`) and sample counts (since 9 of 17 categories have fewer than 30 customers).

---

## 7. Limitations

- **Small sample size & split sensitivity:** With 722 primary rows (145 test rows), metrics vary noticeably across random splits (±5.98 pp in 5-fold CV). The model was intentionally not tuned to chase a higher test score.
- **Moderate overfitting:** Even with `max_depth = 4` and `min_samples_leaf = 15`, train accuracy (68.80 %) exceeds test accuracy (58.62 %) by 10.18 pp, reflecting limited signal-to-noise ratio in day-1 attributes.
- **Missing behavioral & customer-profile signals:** The dataset contains only invoice lines—no marketing channel, discount/coupon usage, customer type (B2B vs. B2C), website visits, or email engagement, which typically drive much stronger retention prediction.
- **Upstream dataset constraints:**
  - **D12 (Left-censoring):** December 2009 customers were excluded from the primary model; including them degrades single-split test performance by 6.67 pp.
  - **D1 (Geographic skew):** ~93 % of customers are in the United Kingdom, so country-level patterns cannot generalize reliably.
  - **D10 (Category mapping):** `Product_Category.csv` uses keyword priority (1,027 multi-keyword products; 5.99 % of sales lines in *Other*).
  - **D3 (Duplicates kept):** Exact duplicate lines were retained per project rule (no customer's repeat status changes if removed).
