# Beyond the First Purchase

**Customer Retention, Repeat Purchase & Customer Behavior Analysis**

Power BI course team project. Domain: Retail & E-commerce. Dataset: **Online Retail II** (UCI Machine Learning Repository).

> **Start here.** Read this page, then [`docs/business_definitions.md`](docs/business_definitions.md), then your own file in [`tasks/`](tasks/).

## Objective

The project follows an online retailer's customers from their first purchase onwards and answers four questions:

1. How many customers buy again, and how do one-time and repeat customers differ?
2. How does retention develop month after month, and does it differ between cohorts (customers grouped by the month of their first purchase)?
3. Does the product category of a customer's first purchase relate to whether they buy again?
4. Can a repeat purchase within 90 days be predicted at the moment of the first purchase?

The answers come from one workflow: raw CSV, then **SSIS**, then **SQL Server** (star schema), then a **Power BI** dashboard with **DAX** measures, plus a **Machine Learning** model (Decision Tree) that predicts a repeat purchase within 90 days. Everything ends in a final PDF report.

Repeat purchasing is measured in two ways, both defined in [`docs/business_definitions.md`](docs/business_definitions.md): the **Lifetime Repeat Rate** (descriptive: 701 ÷ 986 = 71.10 %) and the **90-Day Repeat Rate** (comparable across cohorts, and the ML target: 392 ÷ 891 = 44.00 %). Purchases are counted by calendar day, not by invoice.

**ML training set (D12).** The primary model trains on the **722** customers whose first purchase is after December 2009 (40.86 % repeat): the December 2009 cohort is left-censored and a December first purchase is also seasonal. The run on all **891** customers (44.00 %) is the documented sensitivity comparison. The view `vw_ML_Dataset` returns all 891 rows; Khodier filters `CohortMonthKey <> 200912` in Python.

## Dataset

| File | What it is | Rows | State |
|---|---|---:|---|
| `online+retail+ii/online_retail_II.xlsx` | **Original dataset**, exactly as downloaded from [UCI](https://archive.ics.uci.edu/dataset/502). Two sheets (`Year 2009-2010`, `Year 2010-2011`), 8 columns, 01 Dec 2009 to 09 Dec 2011 | 1,067,371 | untouched, read-only. Kept for the submission, not analysed |
| `sample_output/Raw_InvoiceLines.csv` | **Uncleaned sample** built from the Excel file by `make_sample.py`: every row of 1,000 randomly selected customers, plus a proportional set of invoices that have no Customer ID. Seed 42, reproducible | 170,078 | done. **The only dataset the project analyses** (D1 confirmed). Input for SSIS |
| `sample_output/Product_Category.csv` | **Product Category Mapping**: one category per StockCode, derived from the product descriptions by `make_categories.py` (the raw data has no category column) | 4,537 | done. Input for SSIS, used exactly as it is (D10) |

Columns: `Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country`. The CSV adds `Source_Row_ID`.

How the two files were built and validated: [`sample_output/sampling_report.md`](sample_output/sampling_report.md) and [`sample_output/category_report.md`](sample_output/category_report.md). The facts everyone needs in short form: [`docs/business_definitions.md`](docs/business_definitions.md), section 2.

## Team

| Member | Role | Works in | Owns |
|---|---|---|---|
| **Fetyan** | Project lead, dataset preparation, SSIS / ETL | `sample_output/`, `ssis/` | the two input files, the category mapping, `docs/database_contract.md`, the SSIS project with its **two packages** (`01_Load_Staging.dtsx`, `02_Transform_Load_And_Finalize.dtsx`), `docs/etl_documentation.md`; keeps `REQUIREMENTS_CHECKLIST.md` current |
| **Moaz** | Business analysis, project documentation | `docs/` | `docs/business_definitions.md`, the final report |
| **Zain** | SQL Server, data modeling | `sql/` | the database, all SQL scripts (tables, audit table, stored procedure for customer attributes, `vw_ML_Dataset`), the backup, `docs/database_documentation.md` |
| **Khodier** | Machine Learning | `machine_learning/` | the notebook, `docs/ml_summary.md` |
| **Renad** | DAX, customer analytics, business insights | `docs/` | `docs/dax_measures.md`, `docs/insights_and_recommendations.md` |
| **Layali** | Power BI dashboard, visualization | `powerbi/` | the `.pbix`, `docs/dashboard_documentation.md` |

Each member has a task file in `tasks/`:
[`TODO_Fetyan.md`](tasks/TODO_Fetyan.md), [`TODO_Moaz.md`](tasks/TODO_Moaz.md), [`TODO_Zain.md`](tasks/TODO_Zain.md), [`TODO_Khodier.md`](tasks/TODO_Khodier.md), [`TODO_Renad.md`](tasks/TODO_Renad.md), [`TODO_Layali.md`](tasks/TODO_Layali.md).

## Folder structure

```
BI Project/
├── README.md                        ← this guide
├── REQUIREMENTS_CHECKLIST.md        ← every course requirement: where, who, status
├── PowerBI_Project_Description.md   ← the official course brief (read-only)
│
├── tasks/                           ← one TODO file per member
│   ├── TODO_Fetyan.md
│   ├── TODO_Moaz.md
│   ├── TODO_Zain.md
│   ├── TODO_Khodier.md
│   ├── TODO_Renad.md
│   └── TODO_Layali.md
│
├── online+retail+ii/                ← ORIGINAL dataset, as downloaded (read-only)
│   └── online_retail_II.xlsx
│
├── sample_output/                   ← dataset preparation (Fetyan), existing work
│   ├── Raw_InvoiceLines.csv         ← uncleaned sample, input for SSIS
│   ├── Product_Category.csv         ← StockCode → category mapping, input for SSIS
│   ├── make_sample.py               ← builds the sample from the Excel file
│   ├── make_categories.py           ← builds the category mapping from the sample
│   ├── sampling_report.md           ← how the sample was built and validated
│   └── category_report.md           ← how the categories were derived
│
├── ssis/                            ← Fetyan: SSIS project, two packages (01_Load_Staging.dtsx, 02_Transform_Load_And_Finalize.dtsx)
├── sql/                             ← Zain: database, table and validation scripts (.sql), backup
├── powerbi/                         ← Layali: the dashboard (.pbix)
├── machine_learning/                ← Khodier: the notebook (.ipynb)
│
└── docs/                            ← all written documentation; Moaz collects it
    ├── business_definitions.md      ← business questions, rules and decisions
    ├── database_contract.md         ← the database design, as Zain builds it
    ├── screenshots/                 ← every image used in the report
    └── report/                      ← report source and the final PDF
```

The four folders `ssis/`, `sql/`, `powerbi/` and `machine_learning/` are empty on purpose until their owner starts work.

Nothing that existed before this structure was set up (`PowerBI_Project_Description.md`, `online+retail+ii/`, `sample_output/`) was moved: the scripts in `sample_output/` find the Excel file and the CSV by their relative position.

**Files that will be added**

| File | Created by | Content |
|---|---|---|
| `ssis/`: SSIS project (`.dtproj`) and the two packages `01_Load_Staging.dtsx` and `02_Transform_Load_And_Finalize.dtsx` | Fetyan | the ETL: package 1 stages the CSVs; package 2 clears the star schema, loads the dimensions, `FactSales` and the audit table, runs the stored procedure, sets the version stamp |
| `sql/*.sql`, `sql/backup/*.bak` | Zain, with Fetyan on the stored procedure | database, staging tables and run log, star schema, audit table for rejected rows, version stamp, date rows (`SET DATEFIRST 1`), stored procedure for the customer attributes, `vw_ML_Dataset`, validation, backup |
| `powerbi/CustomerRetention_Dashboard.pbix` | Layali | the dashboard |
| `docs/database_contract.md` (done) | Fetyan | the database design Zain builds from: tables, columns, keys, reason codes, load order, and the values the ETL must reproduce |
| `machine_learning/repeat_purchase_model.ipynb` | Khodier | the model |
| `docs/etl_documentation.md` | Fetyan | every SSIS transformation: what, why, rows before and after |
| `docs/database_documentation.md` | Zain | tables, keys, relationships, design decisions |
| `docs/dax_measures.md` | Renad | every measure: name, formula, question it answers |
| `docs/insights_and_recommendations.md` | Renad | findings, meaning, recommendations, limitations |
| `docs/dashboard_documentation.md` | Layali | pages, visuals, slicers, what to notice |
| `docs/ml_summary.md` | Khodier | approach, results and what they mean for the business |
| `docs/screenshots/*.png` | everyone | all images used in the report |
| `docs/report/` | Moaz | report source and final PDF |

## Workflow

```
  online_retail_II.xlsx            original dataset from UCI (read-only)
          |
          | make_sample.py         preparation, already done
          v
  Raw_InvoiceLines.csv             uncleaned sample, 170,078 rows
  Product_Category.csv             category mapping, 4,537 StockCodes
          |
          | SSIS (Fetyan)          package 1: stage; package 2: clean, transform, load, finalize
          v
  SQL Server (Zain)                staging tables -> star schema, then customer attributes
          |
          +------------+------------+
          |                         |
          | Power BI (Layali,       | ML (Khodier)
          | Renad)                  | vw_ML_Dataset -> Decision Tree, 90-day repeat
          v                         v
  Dashboard + DAX measures     Model + evaluation
          |                         |
          +------------+------------+
                       |
                       | Renad
                       v
          Findings and recommendations
                       |
                       | Moaz, with everyone
                       v
          Final report (PDF)
```

| Phase | What happens | Who | Needs | Finished when |
|---|---|---|---|---|
| 1. Decisions | D1 to D9 and D10 to D12 approved on 2026-12-03 (D12 revised after the audit: primary ML model on 722 customers, sensitivity run on 891). No business rule is open | Fetyan, Moaz, the whole team | nothing | done, apart from the TA's answer on D5 |
| 2. Database | Database, staging tables, audit table, star schema | Zain | nothing: every rule is decided | scripts in `sql/`, tables created |
| 3. ETL | two SSIS packages: CSV to staging (package 1), then cleaning, star schema and customer attributes (package 2); `vw_ML_Dataset` | Fetyan (both packages), Zain (SQL scripts, stored procedure, view) | the staging tables (phase 2) for package 1; the TA's answer on D5 | data loaded, the reference checks in `docs/business_definitions.md` pass, `docs/etl_documentation.md` written |
| 4a. Dashboard | Measures, pages, slicers | Renad (measures), Layali (pages) | phase 3 | `.pbix`, `docs/dax_measures.md`, screenshots |
| 4b. ML | Dataset, Decision Tree, evaluation | Khodier | phase 3 | notebook, `docs/ml_summary.md` |
| 5. Insights | Findings and recommendations | Renad, with Khodier | 4a, 4b | `docs/insights_and_recommendations.md` |
| 6. Report | Collect, write, export PDF | Moaz, with everyone | all | PDF in `docs/report/` |
| 7. Submission | Assemble the six deliverables | Fetyan, with everyone | phase 6 | every row in `REQUIREMENTS_CHECKLIST.md` is Completed |

Phases 2 and 3 overlap: Fetyan fixed the database design in `docs/database_contract.md`, so Zain's staging script comes first and Fetyan builds the packages while Zain writes the other scripts. Phases 4a and 4b run in parallel. Moaz works from day one. Fetyan adds the dates.

## How the components connect

| From | To | What | Where |
|---|---|---|---|
| Moaz | everyone | the rules and the decisions | `docs/business_definitions.md` |
| Fetyan | Zain | the database design to build | `docs/database_contract.md` |
| Zain | Fetyan | staging tables first, then the star-schema tables | `sql/` |
| Fetyan | Zain | the loaded database and the package counts | database |
| Zain | Renad, Layali, Khodier | backup with a version stamp, table list, relationships | `sql/backup/` |
| Zain | Khodier | `vw_ML_Dataset` | `sql/` |
| Fetyan | everyone | "the data is loaded", with the row counts | |
| Renad | Layali | the measures | `docs/dax_measures.md` |
| Khodier | Layali, Renad | the model results | `docs/ml_summary.md`, charts |
| Renad | Moaz | KPIs, findings, recommendations | `docs/dax_measures.md`, `docs/insights_and_recommendations.md` |
| each member | Moaz | text and screenshots for their report section | `docs/` |
| Moaz | everyone | the final PDF | `docs/report/` |

## Conventions

1. **Raw data is read-only.** Nothing in `online+retail+ii/` and no file in `sample_output/` is edited by hand. Only Fetyan changes the category mapping, and only by changing a rule in `make_categories.py` and running it again.
2. **Cleaning happens in SSIS only**, not in Python and not in Power Query. The two Python scripts prepared the data. They are not the project ETL.
3. **Nothing is silently dropped.** Every excluded row goes to the audit table with a reason code, exact duplicates are flagged, and the staging tables keep all original rows.
4. **One definition for everyone.** `docs/business_definitions.md` is the only place where rules are defined. Build only what is marked *Decided* there.
5. **One owner per file.** Do not edit another member's file; ask the owner. Only Layali edits the `.pbix` and only Moaz edits the report.
6. **Documentation goes to `docs/`.** Each member writes the text for their report section in their own file there (see "Files that will be added").
7. **Tick your own TODO file** in `tasks/` when a task is done.
8. **File names**: English and without spaces. SQL scripts carry a number for the order they run in (`01_...`, `02_...`). Screenshots are named after what they show (`dashboard_1_overview.png`, `ml_feature_importance.png`). No `final_v2` copies.
9. **Record tool versions** in the next table. Everyone uses the same SQL Server version, so that backups restore on every computer.

## Tools and versions

Each owner fills in the version the team should use.

| Tool | Used by | Version |
|---|---|---|
| SQL Server and SSMS | Zain | |
| Visual Studio / SSDT with SSIS | Fetyan | |
| Power BI Desktop | Layali, Renad | |
| Python, Jupyter, pandas, scikit-learn, matplotlib, pyodbc | Khodier | Python 3.12.4, Jupyter 1.1.1, pandas 3.1.2, scikit-learn 1.9.1, matplotlib 3.11.2, pyodbc 5.5.0, ODBC Driver 17 for SQL Server |
| Editor for the report (for example Word) | Moaz | |

## Where to start

- **Status on 2026-12-03:** the dataset, the sample and the category mapping are done. The team approved decisions D1 to D9 and D10 to D12 (D12: primary ML model on the 722 customers after December 2009, sensitivity run on all 891); no business rule is open. Reference KPIs under the approved rules: Lifetime Repeat Rate 701 ÷ 986 = 71.10 %; 90-Day Repeat Rate 392 ÷ 891 = 44.00 %. Only the TA's confirmation for D5 is outstanding. The database, ETL, dashboard, ML model and report are not started.
- **Everyone:** read this page and `docs/business_definitions.md`, then open `tasks/TODO_<your name>.md`.
- **Before the package design is fixed:** Fetyan asks the TA about D5.
- **First technical step:** Zain creates the database, the two staging tables and `ETL_RunLog` from `docs/database_contract.md`. Fetyan sends him the contract, builds the SSIS project and starts package 1 (`01_Load_Staging.dtsx`) as soon as these tables exist; package 2 (`02_Transform_Load_And_Finalize.dtsx`) follows when the star-schema tables exist.
