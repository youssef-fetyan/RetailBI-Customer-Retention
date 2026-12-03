# Requirements checklist

Every requirement of the official brief ([`PowerBI_Project_Description.md`](PowerBI_Project_Description.md)) with its place, its owner and its status.
Fetyan keeps the status current. The team goes through this file together before submitting.

- **Status:** `Not Started`, `In Progress` or `Completed`, as of 2026-12-03. `Completed` means the result exists in the workspace. A requirement whose design is decided but whose file is not yet built is `In Progress`.
- **Owner "A then B":** A writes the source text, B writes the report section.
- Requirement IDs use the section letters of the brief: A, B, C, PB (Power BI), E, R (report), S (submission), X (administration).
  Decision IDs D1 to D12 are a separate list: [`docs/business_definitions.md`](docs/business_definitions.md), section 4.

## A. Business problem and dataset (brief, section 3 A)

| ID | Requirement | Where it is fulfilled | Owner | Status | Missing / open |
|---|---|---|---|---|---|
| A1 | Clear and meaningful business problem in the assigned domain (Retail & E-commerce) | `README.md` (objective); `docs/business_definitions.md` section 1; report section R1 | Moaz | In Progress | The objective and the questions are defined. The problem statement for the report is not written |
| A2 | Suitable **uncleaned** structured dataset in Excel or CSV format | `online+retail+ii/online_retail_II.xlsx` (original); `sample_output/Raw_InvoiceLines.csv` (uncleaned sample) | Fetyan | Completed | None. Both files are preserved unchanged (SHA-256 checked on 2026-12-03) |
| A3 | Relevant columns and enough records for a meaningful analysis | Same files: 8 business columns; 170,078 rows in the sample, 1,067,371 in the original | Fetyan | Completed | None |
| A4 | A suitable target variable for a Classification or Regression task | Target: is the customer a fixed-window repeat customer, yes or no (a purchase day 1 to 90 days after the first purchase day). `docs/business_definitions.md`, section 3 | Khodier | In Progress | Design complete, implementation pending. The target and the window are decided (D6): 392 of 891 customers repeat within 90 days. D12: the primary model trains on the 722 customers after December 2009 (295 repeat, 40.86 %), the run on all 891 is the sensitivity comparison. The target column exists only when Zain builds `vw_ML_Dataset` and Khodier's notebook uses it |
| A5 | Several related files or tables to show data integration (optional: the brief says "may") | Invoice lines and category mapping joined in SSIS: `sample_output/Raw_InvoiceLines.csv` + `Product_Category.csv`, in `ssis/` | Fetyan | Not Started | Optional. The team plans to use it |
| A6 | Clearly mention the dataset source | `docs/business_definitions.md` section 2 (UCI link); report section R9 | Moaz | In Progress | The source is documented. The report is not started |

## B. ETL using SSIS (brief, section 3 B)

| ID | Requirement | Where it is fulfilled | Owner | Status | Missing / open |
|---|---|---|---|---|---|
| B1 | ETL implemented with **SSIS**, not Power Query | `ssis/`: SSIS project and packages (`.dtsx`) | Fetyan | Not Started | The TA's confirmation for D5 (a stored procedure called from the package) is outstanding |
| B2 | Extract from the original sources, clean and transform, load into SQL Server | `ssis/` (packages); destination tables from `sql/` | Fetyan | Not Started | Waits for Zain's staging tables. D1 to D12 are approved |
| B3 | Submit the SSIS package and explain the main transformations | `ssis/*.dtsx`; explanation in `docs/etl_documentation.md` | Fetyan | Not Started | None |

## C. SQL Server and data modeling (brief, section 3 C)

| ID | Requirement | Where it is fulfilled | Owner | Status | Missing / open |
|---|---|---|---|---|---|
| C1 | SQL Server as the destination database | `sql/` (create-database script); the database on Zain's computer | Zain | Not Started | None |
| C2 | Data organised in suitable tables with a clear data model | Table scripts in `sql/`; model described in `docs/database_documentation.md` | Zain | Not Started | The design is agreed in `docs/database_contract.md`; Zain writes the scripts from it |
| C3 | Fact and Dimension tables identified; relationships defined | Star schema in `sql/`: one fact table, dimension tables (product, customer, date), primary and foreign keys | Zain | Not Started | D2 and D5 are approved: one fact table of all valid merchandise lines (those without a Customer ID under an "Unknown" customer), an audit table for rejected rows, customer attributes filled by a stored procedure. The design is agreed in `docs/database_contract.md` |
| C4 | Star or snowflake schema where suitable | Star schema, in `sql/` | Zain | Not Started | None |

## PB. Power BI dashboard and DAX (brief, section 3 D)

| ID | Requirement | Where it is fulfilled | Owner | Status | Missing / open |
|---|---|---|---|---|---|
| PB1 | Connect Power BI to the prepared SQL Server data | `powerbi/` (`.pbix`, SQL Server connection) | Layali | Not Started | None |
| PB2 | Interactive dashboard that answers the business questions | `powerbi/` (`.pbix`) | Layali | Not Started | The pages depend on the questions in `docs/business_definitions.md` section 1 |
| PB3 | Meaningful visualizations, KPIs, filters and slicers | `powerbi/` (`.pbix`) | Layali | Not Started | None |
| PB4 | Relevant DAX measures for important business metrics | `docs/dax_measures.md`, and the measures inside the `.pbix` | Renad | Not Started | The KPIs are defined (D6: Lifetime Repeat Rate and 90-Day Repeat Rate). Waits for the tables (Zain) and the customer attributes (D5) |

## E. Basic machine learning (brief, section 3 E)

| ID | Requirement | Where it is fulfilled | Owner | Status | Missing / open |
|---|---|---|---|---|---|
| E1 | At least one basic ML model at the end of the project | `machine_learning/repeat_purchase_model.ipynb` | Khodier | Not Started | None |
| E2 | Classification or Regression, chosen to fit the problem | Classification with a Decision Tree (`docs/business_definitions.md` section 3) | Khodier | In Progress | Design complete, implementation pending. The choice is made: classification, Decision Tree. Nothing is trained until the notebook exists (E1) |
| E3 | Input features and target variable identified | Notebook; `docs/ml_summary.md`; view `vw_ML_Dataset` | Khodier | In Progress | Target decided (D6) and first-basket features decided (D4). Khodier finalises the feature list once the data is loaded |
| E4 | Data split into training and testing sets | Notebook | Khodier | Not Started | None |
| E5 | Model evaluated with suitable basic metrics | Notebook | Khodier | Not Started | None |
| E6 | Predictions presented and explained for the business | Notebook; `docs/ml_summary.md` | Khodier | Not Started | None |

## R. Final documentation (brief, section 4): one PDF report with these nine sections

| ID | Report section | Where it is fulfilled | Owner | Status | Missing / open |
|---|---|---|---|---|---|
| R1 | Project overview, assigned domain, selected business problem | `docs/report/` | Moaz | Not Started | None |
| R2 | Business problem definition and the questions the project answers | `docs/report/`; source: `docs/business_definitions.md` section 1 | Moaz | Not Started | None |
| R3 | Dataset description, source, main features and columns | `docs/report/`; source: `docs/business_definitions.md` section 2 and `sample_output/sampling_report.md`, `category_report.md` | Moaz | Not Started | None |
| R4 | ETL process: extraction, cleaning, transformations, integration, loading with SSIS | `docs/report/`; source: `docs/etl_documentation.md` and screenshots | Fetyan then Moaz | Not Started | None |
| R5 | Database design: tables, relationships, selected schema | `docs/report/`; source: `docs/database_documentation.md` and the schema diagram | Zain then Moaz | Not Started | None |
| R6 | Power BI dashboard screenshots, explanation of visuals and KPIs, main DAX measures | `docs/report/`; source: `docs/dashboard_documentation.md`, `docs/dax_measures.md`, `docs/screenshots/` | Layali and Renad then Moaz | Not Started | None |
| R7 | ML model: approach, reason for choosing it, implementation summary, predictions, evaluation results | `docs/report/`; source: `docs/ml_summary.md` and the charts | Khodier then Moaz | Not Started | None |
| R8 | Key findings, business insights, practical recommendations | `docs/report/`; source: `docs/insights_and_recommendations.md` | Renad then Moaz | Not Started | None |
| R9 | References and dataset sources | `docs/report/` | Moaz | Not Started | None |

## S. Final submission (brief, section 5): six deliverables

| ID | Deliverable | Where it is fulfilled | Owner | Status | Missing / open |
|---|---|---|---|---|---|
| S1 | SSIS package (`.dtsx`) | `ssis/` | Fetyan | Not Started | None |
| S2 | SQL Server database backup, **or** the SQL scripts that create and populate the database | `sql/` (scripts) and `sql/backup/` (backup) | Zain | Not Started | The brief asks for one of the two. The team plans to provide both |
| S3 | Power BI dashboard file (`.pbix`) | `powerbi/` | Layali | Not Started | None |
| S4 | ML notebook (`.ipynb`) or an equivalent implementation | `machine_learning/` | Khodier | Not Started | None |
| S5 | The original dataset files | `online+retail+ii/online_retail_II.xlsx`, together with the prepared inputs `sample_output/Raw_InvoiceLines.csv` and `Product_Category.csv` | Fetyan | Completed | None. The files exist unchanged; they only need to be included in the submission |
| S6 | Final project documentation as PDF | `docs/report/` | Moaz | Not Started | None |

## X. Administration and bonus (brief, sections 1 and 6)

| ID | Requirement | Where it is fulfilled | Owner | Status | Missing / open |
|---|---|---|---|---|---|
| X1 | Team of 5 to 6 students | Six members (`README.md`, section Team) | Fetyan | Completed | None |
| X2 | Registration of the team, deadline 20 November 2026 | Not part of the workspace | Fetyan | To confirm | Cannot be checked from the workspace. Fetyan confirms that the team is registered |
| X3 | Bonus (optional): original, creative and meaningful business problem | The angle "from the first purchase to the repeat purchase" is in `README.md` and is argued in report section R1 | Moaz | Not Started | Optional |

## Summary (2026-12-03)

| Status | Rows | Count |
|---|---|---:|
| Completed | A2, A3, S5, X1 | 4 |
| In Progress | A1, A4, A6, E2, E3 | 5 |
| Not Started | A5; B1 to B3; C1 to C4; PB1 to PB4; E1, E4 to E6; R1 to R9; S1 to S4, S6; X3 | 31 |
| To confirm | X2 | 1 |

**Every requirement has a place, an owner and a deliverable.** No row is without a folder or without a responsible member. What is missing is the work itself: 31 requirements are not started.

**Open issues** (details in [`docs/business_definitions.md`](docs/business_definitions.md), section 4):

- D1 to D9 and D10 to D12 are approved (2026-12-03; D12 revised after the audit: the primary ML model trains on 722 customers, the sensitivity run on 891). No business rule is open. Reference KPIs: Lifetime Repeat Rate 701 ÷ 986 = 71.10 %; 90-Day Repeat Rate 392 ÷ 891 = 44.00 %.
- The TA's confirmation for D5 (a T-SQL stored procedure inside the SSIS package) is outstanding. It affects row B1.
- The brief gives no submission date. Fetyan adds it to the phase table in `README.md`.

**Fixed rules, checked on 2026-12-03:**

- The original uncleaned dataset is preserved: `online_retail_II.xlsx` is byte-identical to the UCI file and is never edited.
- Cleaning stays in SSIS. The two Python scripts in `sample_output/` only prepared the sample and the category mapping; they are not the ETL. Power Query is not used.
- The existing preparation does not replace the SSIS transformations: B1, B2 and B3 are all Not Started.
- Repeat purchasing is counted in purchase days, not invoices (approved 2026-12-03). The ML target is a repeat within 90 days (D6).
- No row is silently discarded: excluded rows go to the audit table with reason codes, and the staging tables keep every original row (D2).
- The category mapping is used as it is (D10). Any change to the source data, the sample or the mapping is a new decision of the whole team.
