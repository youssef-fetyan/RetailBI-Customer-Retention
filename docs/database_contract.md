# Database contract

The database design that Zain builds. Fetyan decided it with the team on 2026-12-03, so that the
SSIS packages can be built before the database scripts are finished.

| | |
|---|---|
| Decided by | Fetyan (with the team, 2026-12-03) |
| Written by | Fetyan |
| Built by | Zain: every file in `sql/`. Fetyan: the two SSIS packages `01_Load_Staging.dtsx` and `02_Transform_Load_And_Finalize.dtsx` (section 11) |
| Rules behind it | [`business_definitions.md`](business_definitions.md), sections 3 and 4 |

**How changes work.** Zain builds exactly what is written here. If something cannot be built as
described, or Zain sees a better way: tell Fetyan first. This file is changed first, then the
scripts. Nobody changes a table, a column or a name in the scripts alone.

## 1. Database and staging

| | |
|---|---|
| Database | `RetailBI` |
| Schemas | only `dbo`. Staging tables carry the prefix `stg_` |
| Load pattern | **full reload at every run, in exactly two SSIS packages** (section 11). Nothing is updated in place. Each package first empties the tables it fills, then loads them completely. Package 1 (`01_Load_Staging.dtsx`) empties and fills the two staging tables with `TRUNCATE`. Package 2 (`02_Transform_Load_And_Finalize.dtsx`) clears the star-schema tables with `DELETE` in reverse FK order (see below), then loads them. The data is small, so a run takes seconds, and every version stamp belongs to one complete load. Never emptied: `DimDate`, `ETL_RunLog` (it grows) and `ETL_CurrentVersion` (its row is updated). The values in the staging tables are never cleaned and never changed by hand |

**Why `DELETE` and not `TRUNCATE` on the star schema.** `TRUNCATE TABLE` fails on a table that a
foreign key points to, even when the referencing table is empty. `DimProduct` and `DimCustomer` are
referenced by `FactSales`. So the star-schema tables are cleared like this, in this order, as the
first Execute SQL Task of package 2 (after the `ETL_RunLog` row of the run exists, section 8):

```sql
-- 1. child first: FactSales references DimCustomer, DimProduct and DimDate
DELETE FROM dbo.FactSales;

-- 2. DimCustomer: keep the "Unknown" row (CustomerKey = -1), delete every real customer
DELETE FROM dbo.DimCustomer WHERE CustomerKey <> -1;
IF NOT EXISTS (SELECT 1 FROM dbo.DimCustomer WHERE CustomerKey = -1)
    INSERT INTO dbo.DimCustomer (CustomerKey, CustomerID, Country)
    VALUES (-1, NULL, N'Unknown');           -- safeguard: the row must always exist

-- 3. DimProduct: restart the identity so that ProductKey is reproducible
DELETE FROM dbo.DimProduct;
DBCC CHECKIDENT ('dbo.DimProduct', RESEED, 0);

-- 4. no foreign key, any position works; kept last
DELETE FROM dbo.Audit_RejectedRows;
```

Never `TRUNCATE` a star-schema table. `DimDate`, `ETL_RunLog` and `ETL_CurrentVersion` are not
cleared. `DBCC CHECKIDENT ... RESEED, 0` makes the next `ProductKey` 1 on a table that has held
rows. On a table that never held a row, it makes the first key 0. No check, no measure and no
script may depend on a specific `ProductKey` value: they count rows and join on the key.

**`stg_InvoiceLines`**, one row per row of `Raw_InvoiceLines.csv`. Every column `NVARCHAR(200) NULL`,
no constraints, no keys.

| Column | Note |
|---|---|
| `Source_Row_ID` | 1 to 170,078 |
| `Invoice`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `Price`, `Country` | as in the CSV |
| `CustomerID` | the CSV column `Customer ID`, without the space |

**`stg_ProductCategory`**, one row per row of `Product_Category.csv` (4,537). Every column
`NVARCHAR(200) NULL`: `StockCode`, `Description`, `Derived_Category`, `Matched_Keyword`.

## 2. What the data looks like (the types are built on this)

Checked in the CSV on 2026-12-03:

| Column | Longest value | Remark |
|---|---:|---|
| `Invoice` | 7 characters | starts with a digit (167,129 rows), with `C` for a cancelled invoice (2,948), or once with `A`: the adjustment invoice `A528059`, which is rejected |
| `StockCode` | 12 characters | **631 rows have lower-case letters** (for example `85123a`, and the manual-entry code `m`, 2 rows). Trimmed and upper-cased in SSIS, as the first step after reading (section 7, rule N1) |
| `Description` | 35 characters | |
| `InvoiceDate` | 19 characters | always `YYYY-MM-DD HH:MM:SS` |
| `Customer ID` | 5 characters | always a whole number, 12349 to 18281, or empty |
| `Country` | 20 characters | 29 countries |
| `Price` | 3 decimals at most | three lines have 3 decimals (0.001); all others 0 to 2 |
| `Quantity` | always a whole number | |

## 3. `DimDate`

One row per calendar day, **from 2009-01-01 to 2011-12-31** (1,095 rows). Filled by a script, not by SSIS.

| Column | Type | Content |
|---|---|---|
| `DateKey` | `INT`, primary key | `yyyyMMdd`, for example 20100315 |
| `FullDate` | `DATE` | the day |
| `Year` | `INT` | |
| `Quarter` | `INT` | 1 to 4 |
| `MonthKey` | `INT` | `yyyyMM`, for example 201003 |
| `MonthNumber` | `INT` | 1 to 12 |
| `MonthName` | `NVARCHAR(10)` | January to December |
| `DayOfMonth` | `INT` | 1 to 31 |
| `DayOfWeek` | `INT` | 1 = Monday to 7 = Sunday, **independent of the server's language and `DATEFIRST` setting** (see below) |
| `DayOfWeekName` | `NVARCHAR(10)` | Monday to Sunday |
| `IsWeekend` | `BIT` | 1 for Saturday and Sunday (`DayOfWeek` 6 and 7) |
| `IsObserved` | `BIT` | 1 from 2009-12-01 to 2011-12-09 (739 rows), else 0 |

**Locale rule for `04_populate_dimdate.sql`.** `DATEPART(WEEKDAY, ...)` and `DATENAME` depend on the
session's `DATEFIRST` and language, so the same script gives different numbers on different
computers. The script therefore starts with `SET DATEFIRST 1;` and `SET LANGUAGE us_english;`, so
that `DATEPART(WEEKDAY, d)` returns 1 = Monday ... 7 = Sunday. An equivalent that needs no session
setting is `DayOfWeek = DATEDIFF(DAY, '19000101', d) % 7 + 1` (1900-01-01 was a Monday); the names
then come from a `CASE`. Everything that needs a weekday reads `DimDate.DayOfWeek`: the stored
procedure and `vw_ML_Dataset` (`FirstPurchaseDayOfWeek`) never call `DATEPART(WEEKDAY, ...)`
themselves. Check: 2010-03-15 is a Monday (1), 2010-03-20 a Saturday (6), 2010-03-21 a Sunday (7).

`IsObserved` marks the days the sample covers. A calendar month is fully observed when all its rows
have `IsObserved = 1`. That is the rule behind the `n/a` cells of the cohort matrix (D9): December
2011 is never complete, so the last cohorts show `n/a` instead of a too low retention.

## 4. `DimProduct`

One row per StockCode: the 4,537 rows of `stg_ProductCategory`, loaded by package 2 with
`StockCode = UPPER(TRIM(StockCode))` (the mapping file is already clean, but the rule is the same
everywhere).

| Column | Type | Content |
|---|---|---|
| `ProductKey` | `INT IDENTITY`, primary key | |
| `StockCode` | `NVARCHAR(20)`, not null, unique | trimmed and upper-case |
| `Description` | `NVARCHAR(100)` | from the mapping file |
| `Category` | `NVARCHAR(50)` | from the mapping file, 19 categories |

The table also holds the non-merchandise codes and the gift vouchers. No fact row points to a
non-merchandise code. The mapping is used as it is (D10).

## 5. `DimCustomer`

One row per eligible customer (986) plus one row for sales without a Customer ID.

| Column | Type | Filled by | Content |
|---|---|---|---|
| `CustomerKey` | `INT`, primary key | package 2 | the customer's `CustomerID`. **-1** for the "Unknown" row |
| `CustomerID` | `INT`, null, unique | package 2 | `NULL` for the "Unknown" row |
| `Country` | `NVARCHAR(50)` | stored procedure | country of the first purchase (D11). **`'Unknown'` for the "Unknown" row**, set by `03_create_star_schema.sql` and by the `IF NOT EXISTS` safeguard of section 1, never by the procedure |
| `FirstPurchaseDate` | `DATE` | stored procedure | first purchase day |
| `FirstPurchaseDateTime` | `DATETIME` | stored procedure | the earliest invoice time on the first purchase day |
| `CohortMonthKey` | `INT` | stored procedure | `yyyyMM` of the first purchase month |
| `FirstPurchaseCategory` | `NVARCHAR(50)` | stored procedure | the dominant category of the first purchase day, with the tie-break of D4 |
| `FirstBasketValue` | `DECIMAL(18,2)` | stored procedure | sales amount of the first purchase day |
| `FirstBasketLineCount` | `INT` | stored procedure | lines on the first purchase day |
| `FirstBasketDistinctProducts` | `INT` | stored procedure | different StockCodes on the first purchase day |
| `FirstBasketQuantity` | `INT` | stored procedure | units on the first purchase day |
| `FirstBasketCategoryCount` | `INT` | stored procedure | different categories on the first purchase day |
| `FirstBasketTopCategoryShare` | `DECIMAL(9,4)` | stored procedure | amount of the dominant category ÷ `FirstBasketValue` |
| `SecondPurchaseDate` | `DATE`, null | stored procedure | the next purchase day after the first one, `NULL` for a one-time customer |
| `DaysToSecondPurchase` | `INT`, null | stored procedure | days from the first to the second purchase day |
| `LastPurchaseDate` | `DATE` | stored procedure | |
| `PurchaseDayCount` | `INT` | stored procedure | calendar days with a valid purchase |
| `DaysObserved` | `INT` | stored procedure | days from the first purchase day to the end of the data |
| `HasComplete90DayWindow` | `BIT` | stored procedure | 1 when `DaysObserved >= 90` |
| `IsLifetimeRepeat` | `BIT` | stored procedure | 1 when `PurchaseDayCount >= 2` |
| `IsRepeat90Day` | `BIT`, null | stored procedure | 1 when `DaysToSecondPurchase` is 1 to 90. **`NULL`** when the window is not complete, so that it is never read as 0 |

- The "Unknown" row (`CustomerKey = -1`) is inserted by `03_create_star_schema.sql` with
  `CustomerID = NULL` and **`Country = 'Unknown'`**; every other attribute stays `NULL`. Package 2
  never deletes it (section 1) and re-creates it if it is missing.
- **Package 2 loads one row per distinct known `CustomerID`** of `stg_InvoiceLines` (1,000 customers),
  with `CustomerKey = CustomerID`, before `FactSales`, so that the foreign key can be satisfied.
  After `FactSales` is loaded, an Execute SQL Task deletes the customers that have no fact row,
  and only then runs the stored procedure:
  `DELETE FROM dbo.DimCustomer WHERE CustomerKey <> -1 AND NOT EXISTS (SELECT 1 FROM dbo.FactSales f WHERE f.CustomerKey = dbo.DimCustomer.CustomerKey);`
  This removes the 14 identified customers without a valid purchase. The result is 986 + 1 rows,
  and the validity rules stay in one place, the data flow.
- The 14 identified customers without a valid purchase are not in the table (see above).
- All sums include the duplicate lines (D3).
- The end of the data is the latest `InvoiceDateTime` in `FactSales` (2011-12-09). The procedure
  reads it from there; it is not written as a constant.

## 6. `FactSales`

One row per valid merchandise line: **165,479 rows**.

| Column | Type | Content |
|---|---|---|
| `Source_Row_ID` | `INT`, primary key | the line's number in the staging table |
| `DateKey` | `INT`, not null, foreign key to `DimDate` | calendar day of the invoice |
| `CustomerKey` | `INT`, not null, foreign key to `DimCustomer` | `-1` for a line without a Customer ID. Equal to `CustomerID` otherwise |
| `ProductKey` | `INT`, not null, foreign key to `DimProduct` | |
| `InvoiceNo` | `NVARCHAR(20)` | the invoice number, kept for checks and for tracing a line |
| `InvoiceDateTime` | `DATETIME` | the full time stamp |
| `Quantity` | `INT` | |
| `UnitPrice` | `DECIMAL(18,3)` | three decimals, see section 2 |
| `LineAmount` | `DECIMAL(18,2)` | `Quantity x UnitPrice` |
| `DuplicateSeqNo` | `INT` | 1 for the first copy of a line, 2, 3, ... for the next identical ones. Identical means equal in the eight original columns, **as staged** (before the normalisation of `StockCode`; the count is the same either way). The first copy is the one with the lowest `Source_Row_ID`. See the rule below |
| `Country` | `NVARCHAR(50)` | the country on the invoice line. It keeps the country of the sales without a Customer ID, which `DimCustomer` cannot hold. **`EIRE`, `Bermuda` and `Hong Kong` exist only here**, on `CustomerKey = -1` rows (see the Power BI rule below) |

**Rule for `DuplicateSeqNo`.** `Source_Row_ID` is `NVARCHAR(200)` in staging, so a text sort puts
`'10'` before `'9'`. The sequence is therefore computed with an integer sort:

```sql
ROW_NUMBER() OVER (
    PARTITION BY Invoice, StockCode, Description, Quantity, InvoiceDate, Price, CustomerID, Country
    ORDER BY CAST(Source_Row_ID AS INT))          -- never ORDER BY the text column
```

**Power BI rule: which `Country` to slice by.** `DimCustomer.Country` is the country of the
customer's first purchase (D11) and the "Unknown" row holds `'Unknown'`. The fact column
`FactSales[Country]` is the country of the line. The two differ in one important way: `EIRE`,
`Bermuda` and `Hong Kong` appear only on `CustomerKey = -1` lines, so they exist in
`FactSales[Country]` and nowhere in `DimCustomer[Country]`. Sales pages (`Total Sales`, sales by
country) slice by `FactSales[Country]`. Customer, repeat-rate, cohort and category pages slice by
`DimCustomer[Country]`. Do not mix the two slicers on one page.

Indexes: the primary key on `Source_Row_ID`; a non-clustered index on each of `DateKey`,
`CustomerKey` and `ProductKey`.

Reference values: `Total Sales` (Total Store Sales) = 3,302,897.96, of which 2,920,360.60 (88.42 %)
belongs to identified customers (Identified Customer Sales) and 382,537.36 (11.58 %) to
`CustomerKey = -1`. Duplicate lines: 1,831 extra copies in 1,733 groups among all staged rows. Among
these rows, the valid merchandise lines, it is **1,821 in 1,723 groups**.

## 7. `Audit_RejectedRows`

One row per excluded line: **4,599 rows**. Nothing is deleted anywhere.

| Column | Type | Content |
|---|---|---|
| `Source_Row_ID` | `INT`, primary key | |
| `Invoice`, `StockCode`, `Description`, `Quantity`, `InvoiceDate`, `Price`, `CustomerID`, `Country` | `NVARCHAR(200)` | exactly as staged, so that a rejected line can be read without conversion |
| `ReasonCode` | `VARCHAR(20)` | see the table below |
| `PackageName` | `NVARCHAR(100)` | the package that rejected the line: `02_Transform_Load_And_Finalize` |
| `RunID` | `INT` | the run in `ETL_RunLog`: the `Running` row that package 2 inserts first (section 8) |
| `LoadedAt` | `DATETIME2` | |

**Normalise first (rule N1).** Before any rejection test that uses the code and before any lookup,
the data flow derives `StockCode = UPPER(TRIM(StockCode))`. Without it, the 631 rows with
lower-case letters are not recognised: tested on the sample, the 2 rows with the manual-entry code
`m` would pass the `NON_MERCH` test (`NON_MERCH` would show 697 instead of 699, and 165,481 rows
instead of 165,479 would go on to the lookup), and lower-case product codes would not find their
product. The audit table keeps the **staged** (un-normalised) value, as the table above says.

Every row gets exactly one reason code. The **first test that matches wins**, in this order:

| Order | `ReasonCode` | Meaning | Expected rows |
|---:|---|---|---:|
| 1 | `CXL` | the invoice number starts with `C` (a text test, needs no conversion) | 2,948 |
| 2 | `CONVERT_ERROR` | a value could not be converted (not a number, not a date). Conversion comes before the numeric tests, because `Quantity` and `Price` cannot be compared before they are numbers | 0 |
| 3 | `QTY_NONPOS` | `Quantity <= 0` | 556 |
| 4 | `PRICE_NONPOS` | `Price <= 0` | 396 |
| 5 | `NON_MERCH` | one of the 15 non-merchandise StockCodes, tested on the normalised code | 699 |
| 6 | `NO_CATEGORY` | the normalised StockCode is not found in `DimProduct` | 0 |

`CONVERT_ERROR` and `NO_CATEGORY` are safety nets: this sample should not produce them. If it
does, the package stops and Fetyan looks at the rows before anything is loaded. The four codes
that have rows (`CXL`, `QTY_NONPOS`, `PRICE_NONPOS`, `NON_MERCH`) keep the order of the row classes
in `business_definitions.md`, section 2.

## 8. `ETL_RunLog` and `ETL_CurrentVersion`

**`ETL_RunLog`**, one row per package run (two rows per full load, one for each package). It is
created by `02_create_staging.sql`, because package 1 already writes to it:

| Column | Type | Content |
|---|---|---|
| `RunID` | `INT IDENTITY`, primary key | |
| `PackageName` | `NVARCHAR(100)` | `01_Load_Staging` or `02_Transform_Load_And_Finalize` |
| `StartedAt`, `EndedAt` | `DATETIME2` | `EndedAt` is `NULL` while the row is `Running` |
| `RowsRead` | `INT` | rows that left the source |
| `RowsInserted` | `INT` | rows written to the destination |
| `RowsRejected` | `INT` | rows written to `Audit_RejectedRows` |
| `Status` | `NVARCHAR(20)` | `Running`, `Succeeded` or `Failed` |

Each package **inserts its row first**, with `Status = 'Running'` and `EndedAt = NULL`, and reads the
new `RunID` back into a package variable (`INSERT ... OUTPUT inserted.RunID`, or `SCOPE_IDENTITY()`).
Package 2 needs that `RunID` for every row it writes to `Audit_RejectedRows`, which is why the row
is inserted before the tables are cleared and before the data flow starts. At the end, an Execute
SQL Task updates the same row to `Succeeded` with the counts and `EndedAt`; an `OnError` event
handler updates it to `Failed`. A row that stays `Running` marks a run that was interrupted.

**`ETL_CurrentVersion`**, exactly one row:

| Column | Type | Content |
|---|---|---|
| `VersionStamp` | `NVARCHAR(50)` | for example `2026-12-10-run3`: the date and the run number |
| `RunID` | `INT` | the `RunID` of package 2 for the last successful load of `FactSales` |
| `SetAt` | `DATETIME2` | |

This is the version stamp of D8. It is updated near the end of package 2, after the stored
procedure has run and before the `ETL_RunLog` row of package 2 is set to `Succeeded`. Everyone checks
it after a restore and before working.

## 9. `usp_PopulateCustomerAttributes`

- No parameters. It fills every column of `DimCustomer` that is marked "stored procedure" in section 5.
- It only updates. It never inserts or deletes a customer, and it leaves the "Unknown" row alone.
- **`CustomerKey = -1` is excluded explicitly, twice.** Sales without a Customer ID must never be
  aggregated as if they were one customer, and must never reach `vw_ML_Dataset`:
  - every CTE that reads `FactSales` carries `WHERE CustomerKey <> -1` (purchase days, first
    purchase day, first basket, second purchase day, ...);
  - the `UPDATE dbo.DimCustomer` carries `WHERE CustomerKey <> -1` too.

  ```sql
  WITH PurchaseDays AS (
      SELECT CustomerKey, CAST(InvoiceDateTime AS DATE) AS PurchaseDate
      FROM dbo.FactSales
      WHERE CustomerKey <> -1                      -- mandatory
      GROUP BY CustomerKey, CAST(InvoiceDateTime AS DATE)
  )
  -- ... more CTEs, each starting from FactSales with the same filter ...
  UPDATE c SET ...
  FROM dbo.DimCustomer c
  JOIN CustomerAttributes a ON a.CustomerKey = c.CustomerKey
  WHERE c.CustomerKey <> -1;                       -- mandatory
  ```
- It reads only `FactSales`, `DimProduct` and `DimDate`. The weekday and the quarter of the first
  purchase come from `DimDate` (`DayOfWeek` is 1 = Monday ... 7 = Sunday, section 3).
- It follows the rules of `business_definitions.md`, section 3: purchase days, first purchase day,
  the tie-break of the first purchase category, the complete 90-day window.
- It gives the same result when it runs twice.
- It is called by an **Execute SQL Task** in package 2, after `FactSales` is loaded and after the
  customers without a fact row are removed (section 5) (D5).

## 10. `vw_ML_Dataset`

The only data interface of the ML model (D7). One row per customer with `HasComplete90DayWindow = 1`
and `CustomerKey <> -1` (the filter is written in the view as a second guard):
**891 rows, 392 of them with the target 1**. The view always returns all 891 rows. The primary
model trains on the **722** customers with `CohortMonthKey <> 200912` (295 with the target 1,
40.86 %); the run on all 891 (44.00 %) is the documented sensitivity comparison (D12). Khodier
applies the filter in Python.

| Column | Content |
|---|---|
| `CustomerKey` | an identifier, not a feature |
| `CohortMonthKey` | `yyyyMM` of the first purchase month. **A filter, not a feature** (D12): Khodier removes `200912` in Python |
| `Country` | |
| `FirstPurchaseMonth`, `FirstPurchaseQuarter`, `FirstPurchaseDayOfWeek`, `FirstPurchaseHour` | 1 to 12, 1 to 4, 1 (Monday) to 7, 0 to 23 |
| `FirstPurchaseCategory` | never empty: every customer in the view has a first purchase with a category |
| `FirstBasketValue`, `FirstBasketLineCount`, `FirstBasketDistinctProducts`, `FirstBasketQuantity`, `FirstBasketCategoryCount`, `FirstBasketTopCategoryShare` | |
| `AvgUnitPrice` | `FirstBasketValue / FirstBasketQuantity` |
| `Target90DayRepeat` | `BIT`: `IsRepeat90Day` |

**This list of columns is final.** All candidates are in the view; Khodier chooses the features and
justifies the choice, so nothing has to be agreed with Zain first. The view has no column from a
later purchase: no lifetime flag, no second purchase day, no number of purchase days.

## 11. Packages and load order

The ETL is **two SSIS packages**, both built by Fetyan. All row-level data stays inside one data
flow, so no buffer is handed from one package to another; the only thing between the two packages
is the staging tables.

| Package | File | What it does |
|---|---|---|
| 1 | `01_Load_Staging.dtsx` | inserts its `Running` row in `ETL_RunLog`; `TRUNCATE`s `stg_InvoiceLines` and `stg_ProductCategory`; loads `Raw_InvoiceLines.csv` (170,078 rows) and `Product_Category.csv` (4,537 rows) unchanged; sets its `ETL_RunLog` row to `Succeeded` with the counts |
| 2 | `02_Transform_Load_And_Finalize.dtsx` | the steps below |

Package 2, in this order (each step waits for the one before it):

1. Insert the `Running` row in `ETL_RunLog` and read `RunID` into a variable (section 8).
2. Clear the star schema safely with the `DELETE` statements of section 1 (reverse FK order; the "Unknown" row is kept or re-created).
3. Load `DimProduct` from `stg_ProductCategory` (`UPPER(TRIM(StockCode))`).
4. Load `DimCustomer`: one row per distinct known `CustomerID` of `stg_InvoiceLines` (key and ID only).
5. Data flow `stg_InvoiceLines` to `Audit_RejectedRows` and `FactSales`: normalise, convert, reject with the reason codes of section 7, `DuplicateSeqNo` and `LineAmount`, the `ProductKey` lookup, `CustomerKey = -1` for a line without a Customer ID.
6. Delete the customers without a fact row (section 5).
7. Execute `usp_PopulateCustomerAttributes` (section 9).
8. Update the one row of `ETL_CurrentVersion` (section 8).
9. Update the `ETL_RunLog` row of package 2 to `Succeeded`.

```
Package 1:  stg_InvoiceLines, stg_ProductCategory   (TRUNCATE + load, ETL_RunLog row)
Package 2:  ETL_RunLog 'Running' -> DELETE star schema -> DimProduct -> DimCustomer
            -> FactSales + Audit_RejectedRows (one data flow) -> prune DimCustomer
            -> usp_PopulateCustomerAttributes -> ETL_CurrentVersion -> ETL_RunLog 'Succeeded'
(DimDate is filled once by 04_populate_dimdate.sql, not by SSIS)
```

Suggested file names in `sql/`, in the order they are created:

| File | Creates |
|---|---|
| `01_create_database.sql` | the database `RetailBI` |
| `02_create_staging.sql` | the two staging tables and `ETL_RunLog`. **Fetyan's package 1 needs only this file** |
| `03_create_star_schema.sql` | `DimDate`, `DimProduct`, `DimCustomer` with the "Unknown" row (`CustomerKey = -1`, `CustomerID = NULL`, `Country = 'Unknown'`), `FactSales`, `Audit_RejectedRows`, `ETL_CurrentVersion`, keys and indexes |
| `04_populate_dimdate.sql` | the 1,095 rows of `DimDate`, starting with `SET DATEFIRST 1; SET LANGUAGE us_english;` (section 3) |
| `05_procedure_and_view.sql` | `usp_PopulateCustomerAttributes` and `vw_ML_Dataset` |
| `06_validation_queries.sql` | the checks of section 12 |

The "Unknown" row, as `03_create_star_schema.sql` creates it:

```sql
INSERT INTO dbo.DimCustomer (CustomerKey, CustomerID, Country)
VALUES (-1, NULL, N'Unknown');      -- every other column stays NULL
```

## 12. What must come out

The ETL and the database are correct when these values come out of SQL:

| Check | Expected value |
|---|---|
| `FactSales` rows | 165,479 (128,442 with a customer, 37,037 with `CustomerKey = -1`) |
| `Audit_RejectedRows` rows | 4,599 = 2,948 + 556 + 396 + 699, and none with `CONVERT_ERROR` or `NO_CATEGORY` |
| Staged = loaded + rejected | 170,078 = 165,479 + 4,599 |
| `DimProduct` rows | 4,537 |
| `DimCustomer` rows | 987 = 986 customers + the "Unknown" row, which has `Country = 'Unknown'` and every other attribute `NULL` |
| `Total Sales` | 3,302,897.96, of which 2,920,360.60 (88.42 %) for identified customers |
| Lifetime repeat customers | 701 (71.10 % of 986) |
| Customers with a complete 90-day window | 891 |
| Repeat within 90 days | 392 (44.00 % of 891) |
| First purchases with several categories | 908 of 986 |
| `vw_ML_Dataset` | 891 rows, 392 with `Target90DayRepeat = 1`, none with `CustomerKey = -1`; with `CohortMonthKey <> 200912`: 722 rows, 295 with the target (40.86 %) |
| `DimDate` | 1,095 rows, 739 with `IsObserved = 1`; `DayOfWeek` of 2010-03-15 is 1 (Monday) and of 2010-03-21 is 7 (Sunday), on any server language |
| Orphan fact rows | 0 |
| Run log | after a full run, one `Succeeded` row for each package of that run and no `Running` row left over |

## 13. Backup

One backup after every full ETL run, in `sql/backup/`. File name: `RetailBI_backup_<VersionStamp>.bak`.
Everyone restores it on the same SQL Server version and checks `ETL_CurrentVersion` afterwards (D8).
