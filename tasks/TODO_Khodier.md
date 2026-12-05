# TODO: Khodier

**Role:** Machine Learning
**Works in:** `machine_learning/`, `docs/ml_summary.md`, `docs/screenshots/ml_*.png`

## Main objective

Build a Decision Tree that predicts, at the moment of a customer's **first purchase**, whether the customer will buy again **within 90 days**, without using any information from later purchases. Explain what the result means for the business.

## How to use this file

Tick a box only when the result is in the workspace. A task marked **(D#)** waits for a decision in [`docs/business_definitions.md`](../docs/business_definitions.md), section 4.

## Already done, verified in the workspace on 2026-12-03

Nothing of your work exists yet: the workspace has no notebook. Three things are fixed in `docs/business_definitions.md`, section 3: the model (classification, Decision Tree), the target (repeat within 90 days of the first purchase day, D6) and the reference figures. The view `vw_ML_Dataset` has 891 customers with a complete 90-day window (392 repeat = 44.00 %). **The primary model trains on the 722 customers after the December 2009 cohort (295 repeat = 40.86 %, 427 non-repeat = 59.14 %; D12).** The run on all 891 (44.00 % / 56.00 %) is the documented sensitivity comparison.

## Tasks: preparation (start now)

- [x] Read `README.md`, `docs/business_definitions.md` (the rules, D6, D7) and `sample_output/sampling_report.md` (sections 5 and 6)
- [x] Install Python, Jupyter, pandas, scikit-learn and matplotlib. Write the versions in the tools table in `README.md`
- [x] Install `pyodbc` and the ODBC driver for SQL Server, in the version Zain names (D7)
- [x] Read the data from the view `vw_ML_Dataset` in SQL Server (D7). A CSV export is a documented fallback only
- [ ] Restore Zain's backup on your computer (D8), and check its version stamp before you work *(local `RetailBI` validated with `06_validation_queries.sql`; re-run against Zain's final `.bak` once shared)*
- [ ] Draft the feature list (below) and show it to Fetyan and Renad before the data arrives *(feature list finalized in `repeat_purchase_model.ipynb` and `docs/ml_summary.md`; share with Fetyan and Renad)*

## Tasks: ML dataset (after the ETL is loaded)

- [x] Start from the view `vw_ML_Dataset` in SQL Server (D7), not from the raw CSV. Cleaning is done in SSIS. If something is wrong there, tell Zain or Fetyan instead of fixing it in Python
- [x] One row per customer with a complete 90-day window (D6): the view returns 891 rows, and the view is final (contract, section 10). The 95 eligible customers whose first purchase is less than 90 days before the end of the data are not in it
- [x] **Primary dataset (D12):** filter `CohortMonthKey <> 200912` in Python, so that the model trains on **722 rows** (295 with 1, 40.86 %). The December 2009 cohort is left-censored: some of its 169 customers bought before the data starts, and a first purchase in December is also a seasonal one. `CohortMonthKey` is the filter column and is **not a feature**. Keep the full 891-row frame for the sensitivity run
- [x] Target, the 90-day repeat flag: 1 if the customer has a purchase day 1 to 90 days after the first purchase day, else 0. Expected: 891 rows: 392 with 1 (44.00 %) and 499 with 0 (56.00 %). Primary 722 rows: 295 with 1 (40.86 %) and 427 with 0 (59.14 %)
- [x] Features: only from the first purchase day and what is known at that moment. Decided in D4: First Basket Value, Category Count, Top Category Share and the first purchase category. Candidates to add, choose and justify: first purchase month, quarter, day of week, hour; country; number of lines; number of distinct products; total quantity; average unit price
- [x] Write a leakage check in the notebook. Keep a list of columns that must not be features: the lifetime repeat flag, the number of purchase days, total sales over time, last purchase date, second purchase date, days between purchases, days observed, anything from purchases after the first purchase day. Assert that none of them is in the feature list
- [x] Preprocessing: assert that the features have no missing values (the view has none: every customer in it has a first purchase and a category, so no imputation is needed), and one-hot encode category and country
- [x] Fallback only (D7): if `pyodbc` does not work on your computer, export the view to CSV with a documented SQL query and keep it in `machine_learning/data/` (create the folder when you need it) *(not needed — `pyodbc` live SQL Server connection succeeded; fallback path supported in code)*

## Tasks: model

- [x] Split into training and test set, stratified by the target, with a fixed `random_state` (for example 80 / 20)
- [x] Train a `DecisionTreeClassifier` with a small `max_depth` (3 to 5): accurate enough, and the tree can be drawn and explained
- [x] Baseline: always predict the majority class. Its accuracy is the share of non-repeat customers: **59.14 % (427 of 722) for the primary dataset**, 56.00 % (499 of 891) for the sensitivity run. The model has to beat the baseline of its own dataset to be useful
- [x] Evaluate on the test set: accuracy, precision, recall, F1, confusion matrix. Compare train and test accuracy to see overfitting
- [x] Feature importance: table and chart. Interpret it
- [x] Sensitivity run (D12): train the same model once more on **all 891 customers**, including the 169 of the December 2009 cohort, with the same split logic and `random_state`. Compare both results (primary 722 against full 891) and put the comparison into `docs/ml_summary.md`. The repeat rates differ by 3.14 points (40.86 % against 44.00 %); if the results differ by more than 5 points, tell the team before using either *(difference is 6.67 pp on single split, 0.44 pp on 5-fold CV — flagged in `docs/ml_summary.md`)*

## Tasks: explain and hand over

- [x] `machine_learning/repeat_purchase_model.ipynb`: runs from top to bottom without errors. A markdown cell explains each step
- [x] Charts to `docs/screenshots/`: `ml_confusion_matrix.png`, `ml_feature_importance.png`, `ml_decision_tree.png`
- [x] `docs/ml_summary.md` for Moaz (one to two pages): approach, why a Decision Tree, target, features, split, results, what the predictions mean for the business, limitations
- [ ] Compare notes with Renad: do the important features match the repeat rates on the dashboard?

## Deliverables

| Deliverable | Where | Used by |
|---|---|---|
| Notebook | `machine_learning/repeat_purchase_model.ipynb` | submission S4 |
| ML summary | `docs/ml_summary.md` | Moaz (report R7) |
| Charts | `docs/screenshots/ml_*.png` | Moaz, Layali |

## Dependencies

You wait for:

| What | From | For |
|---|---|---|
| Loaded, cleaned tables | Fetyan, Zain | ML dataset |
| The view `vw_ML_Dataset` with the first-purchase-day features and the 90-day target (D7) | Zain | the dataset |
| The backup with its version stamp (D8) | Zain | a current database on your computer |

Waiting on you:

| What | Who | For |
|---|---|---|
| ML summary and charts | Moaz | report R7 |
| Which features matter | Renad | recommendations |
| Model charts | Layali | dashboard page 5 |

## Coordinate with the team

- **Moaz:** the definition of the target in `docs/business_definitions.md` must be the one the notebook uses, in the same words.
- **Zain:** the columns of `vw_ML_Dataset` (D7) are final: the first-purchase-day features, `CohortMonthKey` as filter and the 90-day repeat flag as target. They are listed in `docs/database_contract.md`, section 10. Nothing is left to agree: you choose your features from that list.
- **Renad:** the share of the target = 1 in the notebook must equal the 90-Day Repeat Rate on the dashboard for the same customers: 44.00 % for all 891 (sensitivity run), 40.86 % for the 722 after December 2009 (primary model; the dashboard shows it with the cohort December 2009 filtered out).

## Notes

- Small dataset, 722 rows (891 in the sensitivity run): the results change with the split. Say so under limitations. Do not tune until the numbers look good.
- The classes are moderately balanced: 40.86 % repeat and 59.14 % non-repeat in the primary dataset (44.00 % and 56.00 % with all 891). Still report accuracy, precision, recall and the confusion matrix, and compare with the 59.14 % baseline.
- 14 identified customers have no valid invoice, so they are not eligible and have no first purchase to predict from (D2). 95 eligible customers have no complete 90-day window and are not in the ML dataset either (D6).
- How the ML dataset treats the December 2009 cohort is **decided (D12, flipped after the audit)**: the **primary model trains on the 722 customers after December 2009** (40.86 % repeat), because the cohort is left-censored and its first purchases are December purchases. The **full 891-customer run (44.00 %) is the sensitivity comparison**. The view keeps all 891 rows; you filter `CohortMonthKey <> 200912` in Python. State the limitation in both runs. If the two results differ by more than 5 points, tell the team before using either
