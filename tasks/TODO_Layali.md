# TODO: Layali

**Role:** Power BI dashboard, visualization
**Works in:** `powerbi/`, `docs/dashboard_documentation.md`, `docs/screenshots/dashboard_*.png`

## Main objective

Build one interactive `.pbix` that answers the business questions with clear KPIs, visuals, filters and slicers, using Renad's measures and the tables from Zain and Fetyan.

## How to use this file

Tick a box only when the result is in the workspace. A task marked **(D#)** waits for a decision in [`docs/business_definitions.md`](../docs/business_definitions.md), section 4.

## Already done, verified in the workspace on 2026-12-03

Nothing of your work exists yet: the workspace has no `.pbix`. The pages below are a suggestion to start from.

## Tasks: preparation (start now)

- [ ] Read `README.md` and `docs/business_definitions.md`, section 1 (the business questions)
- [ ] Install Power BI Desktop. Write the version in the tools table in `README.md`. A `.pbix` saved with a newer version does not open in an older one, so tell the team which version you use
- [ ] Get from Zain: server name, database name, table list, relationships, and the backup to restore **(D8)**. Everyone uses the same SQL Server version, and every backup carries a version stamp
- [ ] Get from Renad: the KPI list and the page plan. A suggested starting point follows. You and Renad decide.

| Page | Answers | Content |
|---|---|---|
| 1 Overview | how the business is doing | KPI cards: Total Sales (Total Store Sales, 3,302,897.96), Identified Customer Sales (2,920,360.60, 88.42 %), Eligible Customers, Lifetime Repeat Rate (71.10 %), 90-Day Repeat Rate (44.00 %), with the denominator in each card's subtitle; sales by month |
| 2 One-time against repeat | Q1 | customers, sales and average order value by customer type, for the lifetime and the 90-day KPI |
| 3 Cohort retention | Q2 | matrix: calendar-month cohort against month since first purchase, retention in %; cells that are not fully observed show `n/a` (grey), never 0 % (D9) |
| 4 First purchase category | Q3 | both repeat rates, customers and sales per first purchase category (D4), next to first basket value, category count and top category share |
| 5 Prediction | Q4 | the model's main results (image) next to the matching dashboard view. The primary model uses the 722 customers after December 2009 (40.86 % repeat); the all-customer run (891, 44.00 %) is the sensitivity comparison (D12). Show the matching dashboard view with the cohort December 2009 filtered out |

## Tasks: connect and model

- [ ] Get data: SQL Server database, **Import** mode. Select the star-schema tables only, not the staging tables
- [ ] Check the relationships: fact table to each dimension, many-to-one, single direction
- [ ] Mark the date table as a date table. Set data types and formats (currency with two decimals, percent with one), hide key columns
- [ ] No cleaning in Power Query. If a value looks wrong, tell Fetyan. It is fixed in SSIS

## Tasks: build

- [ ] Add Renad's measures from `docs/dax_measures.md`, with the same names
- [ ] Build the pages. Every page has a title that states its message
- [ ] Cohort matrix (D9): cells that are not fully observed show `n/a` in grey, never 0 %. Mark the December 2009 cohort as possibly left-censored
- [ ] Slicers: year and month, cohort month, country, first purchase category, customer type (lifetime and 90-day). Filters where a slicer would take too much space. **Country needs two slicers on two kinds of page:** the sales pages use `FactSales[Country]`, the customer, cohort and category pages use `DimCustomer[Country]`. Never put both on one page (see the notes below)
- [ ] D2: on every visual that is sliced by a customer, cohort or first-purchase attribute, show **Total Store Sales (3,302,897.96)** and **Identified Customer Sales (2,920,360.60, 88.42 %)** together (two cards or a tooltip), so the identified part is never read as the whole store
- [ ] One look on all pages: the same colours, fonts, number formats and layout
- [ ] Save as `powerbi/CustomerRetention_Dashboard.pbix`. One file, no `final_v2` copies

## Tasks: test

- [ ] Every visual reacts to every slicer, and nothing turns blank unexpectedly
- [ ] The unfiltered numbers match the checks by Renad and Zain (Lifetime Repeat Rate 71.10 %, that is 701 of 986 eligible customers; 90-Day Repeat Rate 44.00 %, that is 392 of 891 customers with a complete 90-day window)
- [ ] Open the file on a second computer (Renad's or Fetyan's) and refresh it there

## Tasks: hand over

- [ ] Screenshots of every page to `docs/screenshots/`: `dashboard_1_overview.png` and so on (Snipping Tool or Win+Shift+S). Check that the text is readable
- [ ] `docs/dashboard_documentation.md`: per page its purpose, visuals, fields and measures used, slicers and filters, and what the viewer should notice. It is the source for report section R6
- [ ] Give the final `.pbix` and the screenshots to Moaz

## Deliverables

| Deliverable | Where | Used by |
|---|---|---|
| Dashboard | `powerbi/CustomerRetention_Dashboard.pbix` | submission S3 |
| Screenshots | `docs/screenshots/dashboard_*.png` | Moaz |
| Dashboard documentation | `docs/dashboard_documentation.md` | Moaz (report R6) |

## Dependencies

You wait for:

| What | From | For |
|---|---|---|
| Tables and the database | Zain | the connection |
| Loaded data | Fetyan | visuals with real numbers |
| KPI list, page plan, measures | Renad | every KPI |
| Model charts | Khodier | page 5 |

Waiting on you:

| What | Who | For |
|---|---|---|
| The page plan | Renad | which measure goes where |
| The working dashboard | Renad | the analysis |
| Screenshots | Moaz | report R6 |

## Coordinate with the team

- **Renad:** agree the page plan first, then the measure names. **Only one person edits the `.pbix` at a time.** You own the file. If Renad adds a measure, hand it over for that time.
- **Zain:** if the tables change after a new decision, update the model before taking screenshots.
- **Moaz:** the screenshots must come from the final version of the dashboard, taken after the last change.

## Notes

- The dashboard reads from SQL Server, never from the CSV files.
- Customer KPIs leave out the rows without Customer ID; `Total Sales` includes them (D2). Make that visible on the page (a note or a tooltip).
- Name every KPI card with its denominator: "Lifetime Repeat Rate 71.10 % (701 of 986 eligible customers)" and "90-Day Repeat Rate 44.00 % (392 of 891 customers with a complete window)".
- On another computer the refresh needs the same server and database names, or a local restore with the same names. You get the database by restoring Zain's backup (D8). Check the version stamp of the backup before you refresh, and use the same SQL Server version as Zain.
- **Country slicer rule.** `EIRE`, `Bermuda` and `Hong Kong` exist only on lines with `CustomerKey = -1`, so they appear in `FactSales[Country]` and not in `DimCustomer[Country]`. Sales pages slice by `FactSales[Country]`; Customer and Cohort pages (and every page with a repeat rate or a first purchase category) slice by `DimCustomer[Country]`, which is the country of the first purchase (D11). A customer slicer cannot show these three countries, and that is correct: they have no identified customer in the sample. The relationship is single direction, so a `FactSales[Country]` slicer does not filter `DimCustomer`.
- **Reporting notes (D1, D2, D3, D10, D12).** The sample is skewed toward the United Kingdom (93.88 % of the rows): say so on pages that compare countries (D1). Show Total Store Sales and Identified Customer Sales together (D2, 88.42 %). Duplicates are kept and flagged (D3). The category mapping is used as derived, and *Other* is 5.99 % of the sales lines (D10). On page 5, the primary model excludes the December 2009 cohort (722 customers, 40.86 %), the sensitivity run includes it (891, 44.00 %) (D12).
