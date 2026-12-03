# TODO: Zain

**Role:** SQL Server, data modeling
**Works in:** `sql/`, `docs/database_documentation.md`, `docs/screenshots/sql_schema_diagram.png`

## Main objective

Provide the database that everything else depends on: staging tables for the raw CSV, a star schema with fact and dimension tables, keys and relationships, and a backup everyone can use.

## How to use this file

Tick a box only when the result is in the workspace. A task marked **(D#)** waits for a decision in [`docs/business_definitions.md`](../docs/business_definitions.md), section 4.

## Already done, verified in the workspace on 2026-12-03

Nothing of your work exists yet: the workspace has no SQL files. The two input files you design for are ready: `sample_output/Raw_InvoiceLines.csv` (170,078 rows) and `sample_output/Product_Category.csv` (4,537 rows).

## Tasks: setup

- [ ] Install or confirm SQL Server and SSMS on your computer. Write the exact version in the tools table in `README.md` and tell Fetyan: the SSIS project must target it
- [ ] `sql/01_create_database.sql`: create the database `RetailBI` (contract, section 1)

## Tasks: staging tables and run log (do these first: Fetyan's package 1 waits only for this script)

- [ ] `sql/02_create_staging.sql`: `stg_InvoiceLines` and `stg_ProductCategory`, exactly as in contract, section 1. Every column `NVARCHAR(200)`, no constraints, no keys. Nothing is cleaned here. The script also creates `ETL_RunLog` (contract, section 8, with `Status` = `Running`, `Succeeded` or `Failed`), because package 1 already writes its run to it
- [ ] Send the script to Fetyan and create the three tables on your SQL Server

## Tasks: star schema

- [ ] Read [`docs/database_contract.md`](../docs/database_contract.md). It is the agreed design and you build exactly what it says. If something does not work as written, agree the change with Fetyan first: the contract changes before the scripts

The tables, as fixed in the contract (columns, types and definitions are there):

| Table | One row per | Rows | Filled by |
|---|---|---|---|
| `stg_InvoiceLines`, `stg_ProductCategory` | row of a CSV file | 170,078 and 4,537 | package 1 |
| `DimDate` | calendar day, 2009-01-01 to 2011-12-31, with `IsObserved` | 1,095 | `sql/04_populate_dimdate.sql` |
| `DimProduct` | StockCode | 4,537 | package 2 (`DELETE` and reseed at every run) |
| `DimCustomer` | eligible customer, plus the "Unknown" row (`CustomerKey = -1`, `Country = 'Unknown'`) | 987 | package 2 (key and ID), then the stored procedure. The "Unknown" row is never deleted |
| `FactSales` | valid merchandise line | 165,479 | package 2 |
| `Audit_RejectedRows` | excluded line, with exactly one reason code | 4,599 | package 2 |
| `ETL_RunLog`, `ETL_CurrentVersion` | package run; one row with the version stamp | | package 1 and package 2 (package 2 inserts its `Running` row first and closes it last) |

Keep the invoice number and the full time stamp in the fact table: the cross-check measure counts distinct purchase days, never invoice numbers. `FactSales` also holds the 37,037 valid merchandise lines without a Customer ID: they get the "Unknown" customer (D2). `DimCustomer.Country` is the country of the first purchase (D11)

- [ ] `sql/03_create_star_schema.sql`: the tables with primary and foreign keys, the indexes, and the "Unknown" row of `DimCustomer`: `CustomerKey = -1`, `CustomerID = NULL`, **`Country = 'Unknown'`**, every other column `NULL` (contract, sections 5 and 11). The package reload clears these tables with `DELETE` (never `TRUNCATE`: foreign keys point to them), so make sure the foreign keys exist exactly as in the contract
- [ ] `sql/04_populate_dimdate.sql`: the rows of `DimDate`, 2009-01-01 to 2011-12-31, with `IsObserved` (contract, section 3). Start the script with `SET DATEFIRST 1; SET LANGUAGE us_english;` (or compute `DayOfWeek` as `DATEDIFF(DAY, '19000101', d) % 7 + 1`), so that `DayOfWeek` is 1 = Monday ... 7 = Sunday on every computer. Check: 2010-03-15 = 1, 2010-03-21 = 7
- [ ] Create everything on your SQL Server. Fetyan loads into it

## Tasks: integrity and validation

- [ ] After the first full load, run a query for orphan fact rows. It must return none
- [ ] `sql/06_validation_queries.sql`: every check of the contract, section 12. It must reproduce the reference checks in `docs/business_definitions.md`, section 3: **986 eligible, 701 lifetime repeat (71.10 %), 891 with a complete 90-day window, 392 repeat within 90 days (44.00 %)**
- [ ] Compare your numbers with Fetyan's package counts and with Renad's DAX. Same numbers, or a written reason why not

## Tasks: customer attributes and ML view (D5, D7): `sql/05_procedure_and_view.sql`

- [ ] `usp_PopulateCustomerAttributes` calculates the customer-level attributes and updates `DimCustomer` after `FactSales` is loaded (D5). Fetyan calls it from an Execute SQL Task. It follows contract, section 9, and the rules in `docs/business_definitions.md`, section 3: purchase days, first purchase day, the tie-break of the first purchase category, the complete 90-day window. **Put `WHERE CustomerKey <> -1` in every CTE that reads `FactSales` and in the `UPDATE dbo.DimCustomer`**: the "Unknown" customer must never be aggregated as a customer. Read the weekday from `DimDate.DayOfWeek`
- [ ] `vw_ML_Dataset` (D7): one row per customer with a complete 90-day window and `CustomerKey <> -1` (891 rows), with exactly the columns of contract, section 10, **which is final**, and the 90-day repeat flag as target. The view includes `CohortMonthKey` and returns all 891 rows: Khodier filters `CohortMonthKey <> 200912` in Python for the primary model (722 rows, D12). Keep lifetime columns out of the view (lifetime repeat flag, second purchase day, number of purchase days): they would leak the answer
- [ ] Check that `SELECT * FROM vw_ML_Dataset` gives 891 rows, 392 of them with the target = 1, and none with `CustomerKey = -1`. With `CohortMonthKey <> 200912` it gives 722 rows, 295 with the target = 1

## Tasks: hand over

- [ ] **(D8)** Save a backup into `sql/backup/` after every full ETL run and tell the team when a new one is ready. Everyone restores it on the same SQL Server version. The version stamp is the row of `ETL_CurrentVersion` (contract, section 8): name each backup file after it
- [ ] Give Renad and Layali the server name, the database name, the table list and the relationships
- [ ] Tell Khodier that `vw_ML_Dataset` is ready (D7). The column list is contract, section 10; it does not change

## Tasks: documentation and submission

- [ ] `docs/database_documentation.md`: for every table its purpose and columns; primary and foreign keys; relationships; the reason codes of the audit table; the stored procedure and `vw_ML_Dataset`; design decisions and assumptions. It is the source for report section R5
- [ ] Schema diagram (SSMS database diagram or a drawing) saved as `docs/screenshots/sql_schema_diagram.png`
- [ ] Final backup of the loaded database in `sql/backup/`, with its version stamp. Submission S2 wants the backup **or** the scripts. Having both is safest: the scripts include the stored procedure and the view

## Deliverables

| Deliverable | Where | Used by |
|---|---|---|
| SQL scripts: database, staging, star schema with audit table and run log, date rows, stored procedure `usp_PopulateCustomerAttributes`, `vw_ML_Dataset`, validation | `sql/` | Fetyan, Khodier, submission S2 |
| The database on your SQL Server, loaded by Fetyan's packages | your computer | Renad, Layali, Khodier |
| Backup with a version stamp, one after every full ETL run | `sql/backup/` | Renad, Layali, Khodier, submission S2 |
| Database documentation and schema diagram | `docs/` | Moaz (report R5) |

## Dependencies

You wait for:

| What | From | For |
|---|---|---|
| The TA's answer on D5 | Fetyan | how the package calls the procedure |
| The loaded data | Fetyan | validation, backup |

Waiting on you:

| What | Who | For |
|---|---|---|
| `sql/02_create_staging.sql`, before everything else | Fetyan | the first package |
| Star-schema tables | Fetyan, Renad, Layali | load, measures, dashboard |
| Backup with its version stamp | Renad, Layali, Khodier | their work on real data |

## Coordinate with the team

- **Fetyan:** build from the contract. Send `sql/02_create_staging.sql` first, then the star schema while Fetyan builds the packages. Every change goes through Fetyan and into the contract first
- **Renad:** D5 is decided. Say which `DimCustomer` columns hold the first purchase day, the cohort month, the first purchase category, the first basket features and the two repeat flags. Renad's measures read them.
- **Khodier:** the target comes from `vw_ML_Dataset` and is the same 90-day repeat flag that the dashboard shows. The column list is final (contract, section 10): there is nothing to agree before you build the view, and Khodier does not wait for a feature list from you.

## Notes

- `Customer ID` is text in the CSV and empty on 38,359 rows. The 37,037 valid merchandise lines without a Customer ID go into `FactSales` under an "Unknown" row of `DimCustomer` (D2). Customer KPIs leave that row out.
- Every excluded row (cancelled, Quantity <= 0, Price <= 0, non-merchandise) goes to the audit table with a reason code. Expected: 4,599 audit rows against 165,479 valid merchandise lines (D2).
- Repeat purchasing is counted in purchase days, not invoices (decision "Purchase event", section 4 of `docs/business_definitions.md`). The stored procedure must work with calendar days.
- A backup cannot be restored on an older SQL Server version. Tell the team your exact version and stamp every backup (D8).
- The sample runs from 2009-12-01 09:28 to 2011-12-09 12:49.
- Make the schema diagram before the end, not after: the report needs it.
