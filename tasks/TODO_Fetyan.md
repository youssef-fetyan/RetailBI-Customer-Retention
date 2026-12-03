# TODO: Fetyan

**Role:** Project lead, dataset preparation, SSIS / ETL developer
**Works in:** `sample_output/`, `ssis/`, `docs/etl_documentation.md`, `REQUIREMENTS_CHECKLIST.md`

## Main objective

Lead the team, and deliver clean and validated tables in SQL Server that are built from the raw CSV **with SSIS only**, so that the dashboard and the ML model can rely on them.

## How to use this file

Tick a box only when the result is in the workspace. A task marked **(D#)** waits for a decision in [`docs/business_definitions.md`](../docs/business_definitions.md), section 4.

## Already done, verified in the workspace on 2026-12-03

- [x] Original dataset obtained and verified: `online+retail+ii/online_retail_II.xlsx` is byte-identical to the UCI file (`sample_output/sampling_report.md`, section 1)
- [x] Customer-level sample built and validated: `sample_output/Raw_InvoiceLines.csv` (170,078 rows) with `make_sample.py`. Every check in `sampling_report.md`, section 7, passes
- [x] Product Category Mapping built: `sample_output/Product_Category.csv` (4,537 StockCodes, 19 categories) with `make_categories.py`. Explained in `category_report.md`
- [x] Project workspace organised: `README.md`, `tasks/`, `docs/business_definitions.md`, `REQUIREMENTS_CHECKLIST.md`
- [x] Decisions D1 to D9 and D10 to D12 approved by the team on 2026-12-03 and written down in `docs/business_definitions.md`
- [x] The database design is agreed and written down in [`docs/database_contract.md`](../docs/database_contract.md). Zain builds the scripts from it

## Tasks: lead the project

- [ ] Walk the team through the data in one short session: `sampling_report.md`, sections 4 to 6, and the category table in `category_report.md`. Everyone must know what the sample contains
- [ ] Tell the team the decisions taken on 2026-12-03 (D2 complete, D10 to D12) and that no business rule is open now. D12 was flipped after the audit: the primary ML model trains on the 722 customers after December 2009, and the run on all 891 is the sensitivity comparison. Tell them too that the ETL is two packages, not three
- [ ] Ask the TA whether running a T-SQL stored procedure from an Execute SQL Task inside the SSIS package is acceptable (D5), and tell the team the answer
- [ ] Collect the tool versions and enter them in the table in `README.md`
- [ ] Add the dates to the phase table in `README.md`. The brief gives no submission date
- [ ] Keep `REQUIREMENTS_CHECKLIST.md` up to date, and go through it with the team before submitting

## Tasks: dataset and mapping

- [ ] Use `Product_Category.csv` exactly as it is (D10: no corrections). If you find a wrong category, note it for the report's limitations instead of changing the file
- [ ] Tell Renad and Layali about the limits of the sample: the United Kingdom is 93.88 % of the rows, and EIRE and the Netherlands are under-represented (`sampling_report.md`, section 6)

## Tasks: SSIS

**Two packages, no more** (contract, section 11). Everything that handles rows lives in the data flow
of package 2, so no buffer is handed from one package to another. The only thing between the two
packages is the pair of staging tables.

| Package | File | Job |
|---|---|---|
| 1 | `01_Load_Staging.dtsx` | empty and load the two staging tables, log the run |
| 2 | `02_Transform_Load_And_Finalize.dtsx` | clear the star schema, load the dimensions, clean and load `FactSales` and the audit table, run the stored procedure, set the version, close the run log |

**Preparation**

- [ ] Install SSDT / Visual Studio with SSIS. Create the SSIS project inside `ssis/` (project deployment model), targeting the SQL Server version Zain uses
- [ ] Get the staging script from Zain (`sql/02_create_staging.sql`: the two staging tables **and `ETL_RunLog`**). Nothing can be loaded before it exists. Send Zain [`docs/database_contract.md`](../docs/database_contract.md) with the request: package 1 needs only that one file, and you build the packages while Zain writes the rest

**Package 1: `01_Load_Staging.dtsx`**

- [ ] Execute SQL Task first: insert a row into `ETL_RunLog` with `Status = 'Running'` (contract, section 8) and keep the `RunID` in a variable
- [ ] Execute SQL Task: `TRUNCATE TABLE dbo.stg_InvoiceLines; TRUNCATE TABLE dbo.stg_ProductCategory;`. Staging tables are referenced by no foreign key, so `TRUNCATE` is fine here. Every run is a full reload (contract, section 1)
- [ ] Flat File source for `Raw_InvoiceLines.csv`: UTF-8 (code page 65001), comma separator, `"` text qualifier, `{CR}{LF}` row delimiter, header row
- [ ] Read `Invoice`, `StockCode` and `Customer ID` as **text**, so codes such as `85123A` and blank customer IDs stay intact
- [ ] Load all rows unchanged into `stg_InvoiceLines`, `Source_Row_ID` included
- [ ] Load `Product_Category.csv` into `stg_ProductCategory` the same way
- [ ] Check: 170,078 rows and 4,537 rows staged. Update the `ETL_RunLog` row to `Succeeded` with the counts (`OnError`: `Failed`)

**Package 2: `02_Transform_Load_And_Finalize.dtsx` (D2, D3).** The steps run in this order:

- [ ] **1. Run log:** insert a row into `ETL_RunLog` with `Status = 'Running'` and read the new `RunID` into a variable. The audit rows need it, so this comes before everything else
- [ ] **2. Clear the star schema with `DELETE`, never `TRUNCATE`** (a table that a foreign key points to cannot be truncated). Exactly the statements of contract, section 1, in this order: `DELETE FROM dbo.FactSales;` then `DELETE FROM dbo.DimCustomer WHERE CustomerKey <> -1;` then the `IF NOT EXISTS` insert of the "Unknown" row (`CustomerKey = -1`, `Country = 'Unknown'`), then `DELETE FROM dbo.DimProduct; DBCC CHECKIDENT ('dbo.DimProduct', RESEED, 0);` then `DELETE FROM dbo.Audit_RejectedRows;`. Do not empty `DimDate`, `ETL_RunLog` or `ETL_CurrentVersion`
- [ ] **3. `DimProduct`:** load from `stg_ProductCategory` with `UPPER(TRIM(StockCode))`. Check: 4,537 rows
- [ ] **4. `DimCustomer`:** load one row per distinct known `CustomerID` of `stg_InvoiceLines` (convert to integer, blank = no customer): `CustomerKey = CustomerID`, key and ID only. The foreign key of `FactSales` needs these rows before the fact load
- [ ] **5. Data flow `stg_InvoiceLines` → `Audit_RejectedRows` and `FactSales`.** In this order:
  - [ ] First, a Derived Column: `StockCode = UPPER(TRIM(StockCode))`. This comes **before** the non-merchandise test and the `DimProduct` lookup: it catches the lower-case `m` (2 rows) and the 631 rows with lower-case letters. Keep the staged value for the audit table
  - [ ] Classify every row with a Conditional Split and the error output of the conversion, **first match wins**, in the order of contract, section 7: `1 CXL` (invoice starts with `C`), `2 CONVERT_ERROR` (conversion failed), `3 QTY_NONPOS`, `4 PRICE_NONPOS`, `5 NON_MERCH`, `6 NO_CATEGORY` (Lookup finds no product). Every excluded row goes to `Audit_RejectedRows` with exactly one reason code, `PackageName` and the `RunID`. Nothing is deleted and the staging tables stay untouched. `CONVERT_ERROR` and `NO_CATEGORY` must stay at 0 rows: if one appears, the package stops and you look at the rows
  - [ ] Convert the data types: `Quantity` to integer, `Price` to decimal, `InvoiceDate` to date-time, `Customer ID` to integer with blank as NULL
  - [ ] Do not drop exact duplicates (D3). Add `DuplicateSeqNo`: `ROW_NUMBER() OVER (PARTITION BY` the eight original columns as staged `ORDER BY CAST(Source_Row_ID AS INT))`. The cast is mandatory: `Source_Row_ID` is text in staging and a text sort puts `'10'` before `'9'` (contract, section 6). Compute it in the source query or in a script, not with a text sort
  - [ ] Add `LineAmount = Quantity x Price`. Keep the full `InvoiceDateTime`
  - [ ] Lookup `ProductKey` in `DimProduct` on the normalised StockCode. `CustomerKey = CustomerID`, or `-1` when it is blank. `DateKey` from `InvoiceDate`
  - [ ] Check: 165,479 rows reach `FactSales` (128,442 with a customer, 37,037 with `CustomerKey = -1`), 4,599 audit rows
- [ ] **6. Customers without a fact row:** an Execute SQL Task deletes the 14 identified customers that have no `FactSales` row (statement in contract, section 5). Check: `DimCustomer` has 987 rows
- [ ] **7. Customer attributes (D5):** an **Execute SQL Task** runs `usp_PopulateCustomerAttributes` (contract, section 9), which Zain writes. It calculates the customer-level attributes (first purchase day, cohort month, first purchase category and first basket features, second purchase day, the lifetime and the 90-day repeat flags) and updates `DimCustomer`. It reads `FactSales` with `CustomerKey <> -1` only, so the "Unknown" customer is never aggregated. The calculation itself is not repeated in the data flow
- [ ] **8. `ETL_CurrentVersion`:** write the one row (`VersionStamp`, `RunID`, `SetAt`) and tell the team the stamp (D8). Save the backup under the same stamp
- [ ] **9. Run log:** update the `ETL_RunLog` row of this run to `Succeeded` with the counts and `EndedAt`. An `OnError` event handler sets it to `Failed`
- [ ] Validate: staged rows = loaded rows + audit rows. Expected: 170,078 = 165,479 valid merchandise lines + 4,599 audit rows. All 165,479 reach `FactSales`; the 37,037 without a Customer ID go there under the "Unknown" customer (D2)
- [ ] Validate against the reference checks in `docs/business_definitions.md`, section 3: **986 eligible customers, 701 lifetime repeat (71.10 %), 891 with a complete 90-day window, 392 repeat within 90 days (44.00 %)**
- [ ] Write `docs/etl_documentation.md`: for every transformation what it does, why, which SSIS component, rows before and after, every reason code of the audit table with its row count, and how duplicates are flagged. It is the source for report section R4
- [ ] Run the whole project once from a clean database, end to end. Then run it a second time on the loaded database: the counts must be identical (this proves the safe `DELETE` reload)

**Hand over**

- [ ] Tell Renad, Layali and Khodier that the data is loaded. Send the table list and the row counts
- [ ] Put the CSV folder path in a project parameter, so that the packages also run on another computer
- [ ] Make sure the two `.dtsx` files open on Zain's computer

## Deliverables

| Deliverable | Where | Used by |
|---|---|---|
| Uncleaned sample and category mapping (done) | `sample_output/` | SSIS, report |
| SSIS project with the two packages `01_Load_Staging.dtsx` and `02_Transform_Load_And_Finalize.dtsx` | `ssis/` | Zain, submission S1 |
| Loaded and validated tables in SQL Server: `FactSales`, the audit table with every excluded row, `DimCustomer` with its attributes | the database | Renad, Layali, Khodier |
| ETL documentation | `docs/etl_documentation.md` | Moaz (report R4) |
| The database design, agreed with Zain | `docs/database_contract.md` | Zain, Moaz (report R5) |
| Current requirement status | `REQUIREMENTS_CHECKLIST.md` | the team |

## Dependencies

You wait for:

| What | From | For |
|---|---|---|
| Staging tables and `ETL_RunLog` (`02_create_staging.sql`), then the star-schema tables | Zain | package 1, then package 2 |
| The stored procedure for the customer attributes | Zain | package 2, step 7 (D5) |

Waiting on you:

| What | Who | For |
|---|---|---|
| The TA's answer on D5 | Zain, Renad, Layali, Khodier | the package design |
| Loaded data | Renad, Layali, Khodier | measures, dashboard, ML dataset |
| ETL documentation | Moaz | report section R4 |

## Coordinate with the team

- **Moaz:** every rule you apply in SSIS must be written in `docs/business_definitions.md` first, in the same words.
- **Zain:** column names and types, load order, key generation, the reason codes of the audit table and their order, the `DELETE` order of the full reload, `SET DATEFIRST 1` in the date script, and the stored procedure for the customer attributes (D5): you call it, Zain writes it with you.
- **Renad and Khodier:** show how cancellations, returns and customers without an ID are treated, so that DAX and the model use the same rule.
- **Layali:** the dashboard reads the SQL Server tables, never the CSV.

## Notes

- Cleaning belongs in **SSIS only**, not in Python and not in Power Query. The two scripts in `sample_output/` are preparation tools (sampling and category rules). They are not the project ETL and must not grow into one.
- Never edit the two CSVs or the Excel file by hand.
- The Excel file stores `Invoice` and `StockCode` partly as numbers. The CSV has them as text. Keep them as text.
- The project analyses the sample only (D1). The Excel file stays untouched, because the submission needs the original dataset files.
- Do not drop exact duplicates (D3): the sample has 1,831 extra copies in 1,733 groups among all staged rows, 1,821 of them among the valid merchandise lines. Dropping them would change sales by about 0.27 % and no customer's repeat status, so they are flagged instead.
- Repeat purchasing is counted in purchase days, not invoices: 50 customers have a second invoice on their first purchase day, a median of 5 minutes later. The customer attributes come from the stored procedure (D5); do not recalculate them in the data flow.
- The category mapping is used as it is (D10). Corrections are not planned: a wrong category goes into the report's limitations, not into the file.
