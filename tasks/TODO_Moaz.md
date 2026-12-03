# TODO: Moaz

**Role:** Business analysis, project documentation
**Works in:** `docs/`, especially `docs/business_definitions.md` and `docs/report/`

## Main objective

Make the whole team use the same business definitions, and turn the work of six members into one clear final report that contains every section the brief asks for.

## How to use this file

Tick a box only when the result is in the workspace. Decisions D1 to D12 are listed in [`docs/business_definitions.md`](../docs/business_definitions.md), section 4.

## Already done, verified in the workspace on 2026-12-03

- [x] The official requirements are listed with owner and status in `REQUIREMENTS_CHECKLIST.md`
- [x] `docs/business_definitions.md` exists with the agreed rules, the dataset facts and the decisions D1 to D12. It was created during the project setup and updated after the approval. **You own this file from now on**
- [x] D1 to D9 approved by the team on 2026-12-03 and written into `docs/business_definitions.md`; D10 to D12 followed the same day. The reference KPIs under the approved rules: 986 eligible customers; Lifetime Repeat Rate 701 ÷ 986 = 71.10 %; 90-Day Repeat Rate 392 ÷ 891 = 44.00 %

## Tasks: questions and definitions (start now, nothing blocks this)

- [ ] Read: `PowerBI_Project_Description.md`, `README.md`, `docs/business_definitions.md`, `sample_output/sampling_report.md` (sections 1 to 6), and the category table in `category_report.md`
- [ ] Confirm or refine the five business questions in `docs/business_definitions.md`, section 1, with Fetyan. They decide what the dashboard and the model must answer
- [ ] Write the rules in section 3 in plain words, each with a small example. For instance: a customer whose only purchase day carries one invoice of three lines is a one-time customer, and so is a customer with two invoices on the same day
- [ ] Explain in the report why purchases are counted by day: 50 customers have a second invoice on their first purchase day, a median of 5 minutes later. Present it as an operational definition supported by this evidence, not as proof that every same-day invoice is a split order
- [ ] Explain in the report, where it matters: sales KPIs include the sales without a Customer ID (D2), the category mapping is used as derived (D10), and the **primary ML model trains on the 722 customers after the December 2009 cohort (40.86 % repeat), with the run on all 891 customers (44.00 %) as the documented sensitivity comparison (D12)**. The view `vw_ML_Dataset` keeps all 891 rows; Khodier filters `CohortMonthKey <> 200912` in Python
- [ ] **Sensitivity section in the final report (R3 and R8; decisions D1, D2, D3 and D10 stay as decided, only their limits are written down).** Each point gets its number:
  - **D1, geographic representation:** only the sample is analysed. The United Kingdom is 93.88 % of the rows, EIRE and the Netherlands are under-represented (`sampling_report.md`, section 6), and `EIRE`, `Bermuda` and `Hong Kong` exist only on sales without a Customer ID. Country statements are safe only for large groups (908 of the 986 customers are in the United Kingdom)
  - **D2, two sales totals:** whenever a result is cut by a customer or cohort attribute, show both **Total Store Sales 3,302,897.96** and **Identified Customer Sales 2,920,360.60 (88.42 % of the total)**. The remaining 11.58 % (37,037 lines) has no Customer ID and belongs to no customer, cohort or category
  - **D3, duplicates kept:** dropping the 1,821 extra copies among the valid merchandise lines would move sales by 0.27 % (8,969.44), change no customer's repeat status, and change the first purchase category of **11 of 986 customers**
  - **D10, category mapping as derived:** 1,027 products match the keywords of several categories, and the priority between keywords decides which one they get. *Other* holds 5.99 % of the sales lines. A wrong category is a limitation, not a correction
  - **D12, December 2009 cohort:** primary model on 722 customers (40.86 %), sensitivity run on 891 (44.00 %). Report both and the difference (3.14 points of repeat rate)
- [ ] Record every decision in section 4 as soon as it is taken: the result, the date, who was present

## Tasks: collect the material for the report (from now on)

Each member writes the text for their section in their own file. You do not write their content. You check that it arrives, that it is complete and that it fits together.

| Report section | Source file | Written by |
|---|---|---|
| R3 Dataset | `docs/business_definitions.md` section 2; `sample_output/sampling_report.md`, `category_report.md` | you |
| R4 ETL | `docs/etl_documentation.md` | Fetyan |
| R5 Database design | `docs/database_documentation.md` | Zain |
| R6 DAX measures | `docs/dax_measures.md` | Renad |
| R6 Dashboard | `docs/dashboard_documentation.md`, `docs/screenshots/` | Layali |
| R7 Machine Learning | `docs/ml_summary.md` | Khodier |
| R8 Findings and recommendations | `docs/insights_and_recommendations.md` | Renad |

- [ ] Ask each member for the file above as soon as their work is done. Read it and ask back what is unclear
- [ ] Check that every image in `docs/screenshots/` is readable and has a file name that says what it shows

## Tasks: the report (`docs/report/`)

- [ ] Create the report file in `docs/report/` (suggested name: `Beyond_the_First_Purchase_Report`). It has these nine sections, in this order (brief, section 4):
  1. Project overview, assigned domain, selected business problem
  2. Business problem definition and the questions the project answers
  3. Dataset description, source, main features and columns
  4. ETL process: extraction, cleaning, transformations, integration, loading with SSIS
  5. Database design: tables, relationships, selected schema
  6. Power BI dashboard: screenshots, explanation of visuals and KPIs, main DAX measures
  7. Machine Learning: approach, reason for choosing it, implementation summary, predictions, evaluation results
  8. Key findings, business insights, practical recommendations
  9. References and dataset sources
- [ ] Write sections 1 to 3 now, nothing waits for them. Say clearly which data was analysed: the sample only (D1), and how it was built. Explain both repeat KPIs with their denominators (Lifetime: 701 of 986; 90-day: 392 of 891) and why purchases are counted by day
- [ ] Write sections 4 to 7 as the material arrives
- [ ] Write section 8 from `docs/insights_and_recommendations.md`. Every finding names its number and the visual it comes from
- [ ] Write section 9: the UCI link, the tools and their versions (table in `README.md`)
- [ ] Read the whole report once for consistency: the same terms, the same numbers, the figures numbered
- [ ] Export the PDF to `docs/report/`
- [ ] Check the report rows R1 to R9 in `REQUIREMENTS_CHECKLIST.md`

## Deliverables

| Deliverable | Where | Used by |
|---|---|---|
| `docs/business_definitions.md`, complete, with no open decision that work depends on | `docs/` | the team |
| Final report as PDF, sections 1 to 9 | `docs/report/` | submission S6 |
| References and dataset source | report section 9 | |

## Dependencies

You wait for:

| What | From | For |
|---|---|---|
| The TA's answer on D5 | Fetyan | report section R4 |
| The section texts | each member | report sections 4 to 8 |
| Tool versions | each member | section 9 |

Waiting on you:

| What | Who | For |
|---|---|---|
| Rules written down as *Decided* | Fetyan, Zain, Renad, Khodier | they build only what is decided |
| The report file with the nine headings | the team | everyone knows what to deliver |
| The final PDF | Fetyan | submission S6 |

## Coordinate with the team

- **Fetyan:** Fetyan approves every rule. You write it down.
- **Renad:** the KPI definitions in the report must match `docs/dax_measures.md`.
- **Khodier:** the ML section must say what the target is and how leakage was avoided.
- **Layali:** the screenshots must come from the final version of the dashboard.

## Notes

- The brief is the source for what the report must contain: `PowerBI_Project_Description.md`, section 4.
- If a definition changes after work has started, write the change in section 4 and tell Fetyan the same day. ETL, DAX and the model may need to be redone.
- Be honest about limits in the report: the sample has 1,000 customers (986 eligible), the country mix is skewed (D1), the model uses one train/test split, the December 2009 cohort may include existing customers (left-censoring, D9), and the first purchase category never represents the whole first basket (D4). The category mapping is used as derived (D10), duplicates are kept (D3), and the ML model is trained without the December 2009 cohort (722 customers, primary) and run again with it (891 customers, sensitivity) (D12).
