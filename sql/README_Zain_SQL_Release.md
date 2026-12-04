# Zain SQL release – RetailBI

This folder contains the six SQL scripts for the agreed RetailBI database contract.

## Files and execution order

| Order | File | Run when |
|---:|---|---|
| 1 | `01_create_database.sql` | First, in SSMS connected to the target SQL Server instance |
| 2 | `02_create_staging.sql` | Immediately after database creation; send this file to Fetyan so Package 1 can start |
| 3 | `03_create_star_schema.sql` | Before Package 2 |
| 4 | `04_populate_dimdate.sql` | Once, after the star-schema tables exist |
| 5 | `05_procedure_and_view.sql` | Before Package 2 calls the stored procedure |
| 6 | `06_validation_queries.sql` | After both SSIS packages finish a full load |

Run each file in SSMS as a complete script, preserving its `GO` batch separators.

## Important implementation notes

1. **Staging remains raw.** Both staging tables have only `NVARCHAR(200) NULL` columns. Do not clean or convert data in SQL staging.
2. **Package 1 dependency.** Fetyan needs only `01_create_database.sql` and `02_create_staging.sql` to begin Package 1.
3. **Star-schema reload.** Package 2 must use `DELETE` in the exact order in `docs/database_contract.md`; never `TRUNCATE` the warehouse tables.
4. **Unknown customer.** `DimCustomer` keeps `CustomerKey = -1`, `CustomerID = NULL`, `Country = 'Unknown'`; the stored procedure never updates it.
5. **Date dimension.** `DayOfWeek` is calculated with a date-difference formula and English names are generated with `CASE`, so the values do not depend on SQL Server language or `DATEFIRST`.
6. **Current version row.** `03_create_star_schema.sql` seeds one placeholder row in `ETL_CurrentVersion` (`VersionStamp = 'NOT_LOADED'`, `RunID = 0`). Package 2 must **UPDATE this existing row**, not insert a second row, after the stored procedure succeeds and before its run-log row is marked `Succeeded`.
7. **Stored procedure and view.** The procedure uses distinct purchase days, follows the first-category tie-break, and calculates the 90-day target. The view returns the full 891-row eligible ML population; Khodier applies `CohortMonthKey <> 200912` in Python.
8. **Validation.** `06_validation_queries.sql` prints diagnostic result sets, checks the reference figures, and raises an error if a required check fails.
9. **No data was changed.** The original CSVs, sample output, business definitions, database contract, and task files are unchanged in this release.

## SQL Server compatibility

The scripts are written for **SQL Server 2012 or later**. `05_procedure_and_view.sql` uses `DROP` followed by `CREATE` so it does not require the newer `CREATE OR ALTER` syntax. Confirm the actual SQL Server Database Engine version on Zain's machine and tell Fetyan; SSMS version alone is not the SQL Server version.

## Package 2 – current-version update

Use an Execute SQL Task after `usp_PopulateCustomerAttributes` succeeds and before updating `ETL_RunLog` to `Succeeded`. Parameterise the values in SSIS; the SQL shape is:

```sql
UPDATE dbo.ETL_CurrentVersion
SET VersionStamp = ?,
    RunID = ?,
    SetAt = SYSDATETIME();
```

The task must affect exactly one row. If `RowsAffected <> 1`, fail Package 2. Do not `INSERT` a new version row.

## What has not been verified yet

These scripts were reviewed against the supplied `docs/database_contract.md`, `docs/business_definitions.md`, and `tasks/TODO_Zain.md`. They have **not** been executed against a live SQL Server instance in this environment. Therefore, the first run on Zain's SQL Server and the post-ETL validation remain required before calling the database production-ready.
