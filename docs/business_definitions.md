# Business definitions and open decisions

This is the **only place** where the project's business rules are defined.
SSIS, SQL Server, Power BI (DAX) and the ML model must all use the same rules, so read this
before you calculate anything, and never redefine a rule inside your own tool.

| | |
|---|---|
| Maintained by | Moaz |
| Approved by | Fetyan (project lead) |
| Everyone else | follows it, and reports a problem or a change request here |

A rule may be built only when its status is **Decided**. Anything marked **Open** is settled in a
team meeting first; Moaz then writes the answer into this file and Fetyan tells the team.

**State on 2026-12-03.** The team approved D1 to D9 and, later the same day, D10 to D12. The rules
are in section 3, the decisions in section 4. No business rule is open. One confirmation is still
outstanding: the TA's answer on D5. **D12 was revised later on 2026-12-03, after the audit:** the
primary ML model trains on the 722 customers after December 2009, and the run on all 891 customers
is the sensitivity comparison. D1, D2, D3 and D10 stay as decided; section 4 adds reporting notes for
them.

## 1. Business questions

Status: *draft, taken from the project objective. Moaz confirms and refines it with the team.*

1. **Repeat purchase (Q1):** What share of customers buy again within 90 days, and how many buy
   again at all? How do one-time and repeat customers differ in number of orders, sales and
   average order value?
2. **Cohort retention (Q2):** How does retention develop month after month after the first
   purchase, and does it differ between cohorts (calendar months of first purchase)?
3. **First purchase category (Q3):** Is the dominant category of a customer's first purchase
   related to whether they buy again? Which first-purchase categories bring customers who return?
4. **Prediction (Q4):** Which first-purchase characteristics predict a repeat purchase within
   90 days? *(ML model)*
5. **Action:** What can the retailer do to turn more one-time customers into repeat customers?

## 2. Dataset facts

Full details are in [`sample_output/sampling_report.md`](../sample_output/sampling_report.md)
(how the sample was built and validated) and
[`sample_output/category_report.md`](../sample_output/category_report.md) (how the categories
were derived). The numbers below were re-checked on 2026-12-03.

| | |
|---|---|
| Source | UCI Machine Learning Repository, *Online Retail II*: <https://archive.ics.uci.edu/dataset/502> |
| Original file | `online+retail+ii/online_retail_II.xlsx`: byte-identical to the UCI download. **Never modify it.** It is kept for the submission and is not analysed |
| Original content | 2 sheets (`Year 2009-2010`, `Year 2010-2011`), 1,067,371 rows, 01 Dec 2009 to 09 Dec 2011. The sheets overlap: 1,088 invoices (1 to 9 Dec 2010) are in both |
| Columns | `Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country`. The CSV adds `Source_Row_ID` (1 to 170,078) |
| Working file | `sample_output/Raw_InvoiceLines.csv`, **uncleaned** sample: 170,078 rows = every row of 1,000 randomly selected customers (131,719 rows) + 1,472 invoices without Customer ID (38,359 rows). 8,640 invoices. Seed 42, reproducible. **It is the only dataset the project analyses (D1)** |
| Category mapping | `sample_output/Product_Category.csv`: 4,537 rows, one per StockCode, columns `StockCode, Description, Derived_Category, Matched_Keyword`. 19 categories: 16 product categories plus *Non-Merchandise*, *Gift Vouchers* and *Other* |

**What the data contains that the cleaning must deal with** (sample; raw figures from
`sampling_report.md` section 5, re-checked on 2026-12-03):

| Content | Rows | Treatment (decided) |
|---|---:|---|
| No Customer ID | 38,359 | never used in customer-level analysis. Their valid merchandise lines count in `FactSales` and in sales KPIs, under an "Unknown" customer (D2) |
| Cancellation invoices (Invoice starts with `C`) | 2,948 | cancelled. Sent to the audit table with a reason code |
| Negative quantity without a `C` prefix | 556 | rejected (Quantity <= 0). Sent to the audit table with a reason code |
| Price 0 or below | 952 | rejected (Price <= 0) when the quantity is positive: 396 rows. The remaining 556 are already in one of the two classes above |
| Adjustment row | 1 | Invoice `A528059`, StockCode `B`, price -38,925.87, no Customer ID. Sent to the audit table: it is non-merchandise and its price is negative |
| Exact duplicate lines (extra copies: identical in the eight original columns) | 1,831 | kept and flagged, never deleted (D3). 1,821 of them are among the valid merchandise lines |
| Non-merchandise StockCodes (postage, manual entries, adjustments, fees, ...) | 15 codes | valid lines, but not product purchases. Sent to the audit table with their own reason code |
| Description blank / with spaces around it / with lower-case letters | 695 / 33,984 / 970 | trimmed in SSIS |
| StockCode not of the form "5 digits + optional letters" | 932 | trimmed and upper-cased in SSIS, then matched with the mapping. 631 of the rows have lower-case letters, among them the manual-entry code `m` (2 rows). The normalisation `UPPER(TRIM(StockCode))` comes **first**, before the non-merchandise test and the product lookup; otherwise the `m` rows would not be recognised as non-merchandise |
| Identified customers with no valid invoice | 14 | not eligible. 986 of the 1,000 sampled customers are eligible |
| Second invoice on the first purchase day | 50 customers | a median of 5 minutes after the first invoice. Handled by counting purchase days, not invoices |

**Row classes under the approved rules.** Every row falls in exactly one class, in this order:

| Class, in rule order | Rows | Goes to |
|---|---:|---|
| Cancelled (Invoice starts with `C`) | 2,948 | audit table |
| Quantity <= 0 | 556 | audit table |
| Price <= 0 | 396 | audit table |
| Non-merchandise, valid line | 699 | audit table, with its own reason code |
| Valid merchandise line (gift vouchers included) | 165,479 | FactSales. The 37,037 lines without a Customer ID go there under the "Unknown" customer (D2) |
| **Total** | **170,078** | the staging tables keep all rows unchanged |

The audit table gives each rejected row exactly one `ReasonCode`, and the **first matching test wins**, in this order: `CXL`, `CONVERT_ERROR`, `QTY_NONPOS`, `PRICE_NONPOS`, `NON_MERCH`, `NO_CATEGORY` (`docs/database_contract.md`, section 7). `CONVERT_ERROR` (a value that cannot be converted) and `NO_CATEGORY` (a StockCode without a category) are safety nets with 0 expected rows in this sample, so the table above has no row for them.

## 3. Rules

Every rule in this table is **Decided** by the team on 2026-12-03.

| Rule | Definition | Decision | Used in |
|---|---|---|---|
| Cancelled invoice | An invoice whose number starts with `C`. Its lines are excluded | D2 | all |
| Valid line | A line of a non-cancelled invoice with Quantity > 0 and Price > 0 | D2 | all |
| Rejected line | Every line that is not a valid line: cancelled, Quantity <= 0, or Price <= 0. Rejected lines are never deleted. They go to the audit table with a reason code | D2 | ETL, report |
| Valid merchandise line | A valid line whose StockCode is not one of the 15 non-merchandise codes. Gift vouchers are merchandise | D2 | all |
| Non-merchandise line | A valid line with a non-merchandise StockCode (postage, manual entries, adjustments, fees, ...). It is not a product purchase and does not count in sales or customer behaviour | D2 | ETL, SQL, DAX |
| Valid invoice | An invoice with at least one valid merchandise line | D2 | all |
| Eligible customer | An identified customer with at least one valid invoice: 986 of the 1,000 sampled customers | D2 | all |
| Sales KPIs and customer KPIs | Sales KPIs include every valid merchandise line, also the 37,037 lines without a Customer ID (11.58 % of merchandise value), which are stored under an "Unknown" customer. Customer KPIs count eligible customers only. Every sales KPI says what it includes | D2 | DAX, report |
| Country of a customer | The country of the first purchase | D11 | SQL, DAX, ML features |
| Category mapping | `Product_Category.csv` is used as derived and is not corrected. A wrong category is reported as a limitation | D10 | ETL, report |
| Purchase day | A calendar day on which the customer has at least one valid invoice | Purchase event | all |
| First purchase | All valid merchandise lines on the customer's earliest purchase day | Purchase event | ETL, DAX, ML features |
| Lifetime repeat customer | An eligible customer with a purchase day later than the first purchase day | Purchase event | DAX, SQL checks |
| One-time customer | An eligible customer with no later purchase day | Purchase event | DAX |
| Complete 90-day window | At least 90 calendar days lie between the first purchase day and the end of the data (9 Dec 2011): 891 of the 986 eligible customers | D6 | SQL, ML |
| Fixed-window repeat customer | An eligible customer with a complete 90-day window whose next purchase day is 1 to 90 days after the first purchase day | D6 | DAX, SQL checks, ML target |
| Exact duplicates | Exact duplicate lines stay in the data and are flagged with a sequence number. They are never deleted | D3 | ETL |
| First purchase category | The category with the highest sales amount (Quantity x Price) in the first purchase. Ties: higher quantity, then more lines, then alphabetical category name | D4 | ETL, DAX, ML features |
| First basket features | First Basket Value, Category Count and Top Category Share are calculated for the first purchase and kept next to the first purchase category | D4 | ETL, DAX, ML features |
| Cohort | The calendar month of the first purchase day | D9 | ETL, DAX |
| Monthly retention | The share of a cohort with a valid purchase in calendar month k after its first purchase. Cells that are not fully observed are shown as `n/a`, never as 0 % | D9 | DAX |
| ML model | Classification with a Decision Tree. Target: is the customer a fixed-window repeat customer (yes / no). The **primary model** trains on the 722 customers whose first purchase is after December 2009; the run on all 891 customers is the sensitivity comparison | D6, D12 | ML |
| ML prediction point | The model predicts at the moment of the **first purchase**. Features may only use information from the first purchase day, nothing from later purchases | Team | ML |

The first purchase category does **not** fully represent a customer's first basket: 908 of the 986
first purchases (92.09 %) contain several categories. Always read it together with the first basket
features.

### The two repeat KPIs

| KPI | Formula | Reference figure | Use |
|---|---|---|---|
| Lifetime Repeat Rate | Lifetime repeat customers ÷ eligible customers | 701 ÷ 986 = **71.10 %** | Descriptive only. Customers with a longer history had more time to repeat, so the rate is not comparable between cohorts |
| 90-Day Repeat Rate | Fixed-window repeat customers ÷ eligible customers with a complete 90-day window | 392 ÷ 891 = **44.00 %** | The comparable KPI across cohorts, and the ML target |

- The two KPIs have **different denominators**: 986 eligible customers against 891 with a complete
  90-day window. Always name the KPI together with its denominator.
- ML dataset reference. The view `vw_ML_Dataset` returns **891** customers: 392 repeat (44.00 %) and 499 non-repeat (56.00 %). The **primary model** trains on the **722** customers with `CohortMonthKey <> 200912`: 295 repeat (**40.86 %**) and 427 non-repeat (59.14 %). The run on all 891 is the sensitivity comparison (D12). The 169 customers of the December 2009 cohort have 97 repeaters (57.4 %).

### Why purchases are counted by day, not by invoice

50 customers have a second valid invoice on their first purchase day, a median of 5 minutes after
the first one (47 of the 50 within one hour). Counting invoices would make all of them repeat
customers. Counting purchase days makes 11 of them one-time customers. The team uses purchase
days as an operational definition supported by this evidence. It is not proof that every same-day
invoice is a split order.

### Reference checks for the ETL

These values were computed from the sample with the approved rules. The ETL is correct when SQL
and DAX reproduce them.

| Check | Expected value |
|---|---|
| Staged rows | 170,078 and 4,537 |
| Valid merchandise lines (gift vouchers included) | 165,479, of which 128,442 have a Customer ID |
| Total Sales (all valid merchandise lines, D2) | 3,302,897.96, of which 2,920,360.60 for identified customers |
| Rows for the audit table | 4,599: 2,948 cancelled, 556 Quantity <= 0, 396 Price <= 0, 699 non-merchandise |
| Exact duplicate extra copies (flagged, not removed) | 1,831 in 1,733 groups among all staged rows; 1,821 in 1,723 groups among the valid merchandise lines |
| Eligible customers | 986 |
| Lifetime repeat customers | 701 |
| Customers with a complete 90-day window | 891 |
| Fixed-window repeat customers | 392 |
| First purchases with several categories | 908 of 986 |
| ML dataset, primary model (the 891 without the December 2009 cohort, D12) | 722 customers, 295 repeat (40.86 %) |
| Monthly retention in month 1 (simple average of the 23 cohort rates, for the cohorts December 2009 to October 2011 whose month 1 is fully observed) | 21.8 % |

Reference counts per first purchase category (approved tie-break): Kitchen & Baking 264, Home
Decor & Accessories 198, Candles & Lighting 140, Bags & Fashion Accessories 84, Cards, Gift Wrap &
Party 61, Other 52, Storage & Organisation 39, Toys, Kids & Baby 32, Christmas & Seasonal 25, Home
Comfort & Bedding 25, Stationery & Art Supplies 20, Garden & Outdoor 13, Craft & Sewing 10,
Jewellery & Hair Accessories 8, Photo Frames 6, Clocks & Mirrors 5, Bath & Personal Care 4.
Nine of the seventeen categories have fewer than 30 customers.

### Superseded figures

Two earlier figures are replaced and must no longer be used:

- **71.60 %** in `sampling_report.md`, section 6. It divides by all 1,000 identified customers,
  counts invoices, and includes postage. The report is not changed: it documents how the sample
  was validated.
- **72.25 %**, the interim reference of the earlier working rule (716 of 991).

## 4. Decisions

### Approved by the team on 2026-12-03

| ID | Decision | What to respect | Status |
|---|---|---|---|
| **D1** | Use the prepared sample only: `Raw_InvoiceLines.csv` and `Product_Category.csv`. The full Excel file is not analysed | The Excel file is kept unchanged, because the submission needs the original dataset files | Confirmed |
| **D2** | Valid purchase and eligible customer, as defined in section 3. The valid merchandise lines without a Customer ID count in `FactSales` and in sales KPIs, under an "Unknown" customer; customer KPIs never include them | Postage, manual entries, adjustments, fees and other non-merchandise lines never count as product purchases. No row is silently discarded: excluded rows go to the audit table with reason codes, and the staging tables keep every original row. Every sales KPI says that it includes unidentified customers | Decided |
| **Purchase event** | Repeat purchasing is measured in purchase days, not invoices | See "Why purchases are counted by day" in section 3. The first purchase covers the whole first purchase day | Decided |
| **D3** | Keep exact duplicate rows and flag duplicate groups with a sequence number | Dropping the extra copies would change merchandise sales by about 0.27 % (8,969.44 of 3,302,897.96) and no customer's repeat status. Deleting them is not planned | Decided |
| **D4** | First purchase category: the dominant category by sales amount of the first purchase day. Tie-break: higher quantity, then more lines, then alphabetical name | Keep First Basket Value, Category Count and Top Category Share next to it. Do not present the dominant category as the whole first basket | Decided |
| **D5** | Hybrid ETL. The SSIS Data Flow does the row-level cleaning, normalisation, lookups, conditional splits and loading. After FactSales is loaded, an Execute SQL Task runs a stored procedure that calculates the customer-level attributes and updates `DimCustomer` | The team confirms with the TA that running a T-SQL stored procedure inside the SSIS package is acceptable | Decided; TA confirmation outstanding |
| **D6** | A fixed 90-day window for the comparable KPI and the ML target. The Lifetime Repeat Rate stays as a separate descriptive KPI | Both KPIs use purchase days and have their own denominator. The ML dataset has 891 customers | Decided |
| **D7** | The SQL Server view `vw_ML_Dataset` is the ML data interface. Khodier reads it with `pyodbc` | A CSV export is a documented fallback only | Decided |
| **D8** | The database reaches the team by SQL Server backup and restore | Everyone uses the same SQL Server version: a backup cannot be restored on an older version. Every backup carries a version stamp, so nobody works on an old copy | Decided |
| **D9** | Calendar-month cohorts based on the month of the first purchase. Monthly retention as defined in section 3. Cells that are not fully observed are shown as `n/a` | The December 2009 cohort may be **left-censored**: 169 customers (17.1 %) first appear in the first month, with a median of 9 invoices against 2 in later cohorts. The **157 cancellation lines** dated December 2009 with a Customer ID (lines, not invoices: 72 invoices; 89 of the lines belong to customers of this cohort, the rest to customers whose first valid purchase is later) include **104 lines (66.2 %)** that cancel a product the customer has no earlier valid purchase of inside the data (103 when a purchase at the very same minute counts as earlier). Say so wherever the cohort is shown | Decided |
| **D10** | The category mapping `Product_Category.csv` is used as derived and is not corrected | 1,027 products match the keywords of two or more categories, and *Other* holds 5.99 % of the sales lines. A wrong category goes into the report's limitations, not into the file. Nothing is corrected after the ETL runs, so that the reference figures stay valid | Decided |
| **D11** | A customer's country is the country of the first purchase | It differs from the most frequent country for 2 of the 986 customers | Decided |
| **D12** | **The primary ML model trains on the 722 customers after the December 2009 cohort. The run on all 891 customers is the documented sensitivity comparison.** `vw_ML_Dataset` keeps returning all 891 rows; Khodier filters `CohortMonthKey <> 200912` in Python | The December 2009 cohort is **left-censored**: some of its 169 customers bought before the data starts, and a first purchase in December is also a seasonal one, which would bias the model toward an artificial December effect. Without the cohort the repeat rate is 40.86 % (295 of 722); with all customers it is 44.00 % (392 of 891). Both results are reported. If they differ by more than 5 points, the team looks at the decision again | Decided; **revised 2026-12-03** (earlier version: keep the cohort in the primary model) |

### Reporting notes for the decisions that stay as decided (D1, D2, D3, D10)

These four decisions are **not changed**. What changes is that every report, dashboard page and
measure note states their limits. The same numbers are used everywhere.

| Decision | What to show or say | Numbers |
|---|---|---|
| **D1** Sample only | Geographic representation is skewed. Country statements are safe only for large groups. `EIRE`, `Bermuda` and `Hong Kong` have sales only without a Customer ID (`CustomerKey = -1`), so they appear in `FactSales[Country]` but not in `DimCustomer[Country]`. Sales pages slice by `FactSales[Country]`; customer, cohort and category pages slice by `DimCustomer[Country]` | United Kingdom 93.88 % of the rows; 908 of 986 customers in the United Kingdom |
| **D2** Unknown customer in sales KPIs | Whenever a result is sliced by a customer, cohort or first-purchase attribute, show **both** Total Store Sales and Identified Customer Sales, so the identified part is never read as the whole store | Total Store Sales **3,302,897.96**; Identified Customer Sales **2,920,360.60 (88.42 %)**; no Customer ID 382,537.36 (11.58 %) |
| **D3** Duplicates kept | Name the sensitivity in the report | Dropping the 1,821 extra copies among the valid merchandise lines would change sales by 0.27 % (8,969.44), no repeat status, and the first purchase category of **11 of 986 customers** |
| **D10** Category mapping as derived | Name the multi-keyword priority and the size of *Other* in the report | 1,027 products match the keywords of two or more categories, and the keyword priority decides the category; *Other* is **5.99 %** of the sales lines |

### Still open

Nothing. Every business rule is decided. The only open point is not a business rule: the TA's
confirmation for D5.

Any change to the source data, the sample or the category mapping is a new decision of the whole
team. It is written here first, and the reference figures are computed again.

When a rule changes: change it in section 3, add the decision with its date to the table above, and
tell Fetyan the same day. ETL, DAX and the model may need to be redone.
