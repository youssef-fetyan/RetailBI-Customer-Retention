# TODO: Renad

**Role:** DAX, customer analytics, business insights
**Works in:** `docs/dax_measures.md`, `docs/insights_and_recommendations.md`

## Main objective

Define the KPIs, write the DAX measures that calculate them correctly, read the customer behaviour they show, and turn it into findings and recommendations that improve retention.

## How to use this file

Tick a box only when the result is in the workspace. A task marked **(D#)** waits for a decision in [`docs/business_definitions.md`](../docs/business_definitions.md), section 4.

## Already done, verified in the workspace on 2026-12-03

Nothing of your work exists yet: there are no measures and no analysis. The reference KPIs are fixed (D2, D6): **Lifetime Repeat Rate 701 ÷ 986 = 71.10 %** and **90-Day Repeat Rate 392 ÷ 891 = 44.00 %**. The two KPIs have different denominators. `sample_output/sampling_report.md`, section 6, shows 71.60 %: a sampling-validation figure with another rule. It is not a project KPI.

## Tasks: preparation (start now)

- [ ] Read `README.md`, `docs/business_definitions.md` (the rules, D2, D4, D5) and the category table in `sample_output/category_report.md`
- [ ] Write the KPI list: name, formula in words, the business question it answers. Get it agreed with Moaz, Fetyan and Layali
- [ ] Create `docs/dax_measures.md` with one row per measure: name, DAX formula, question it answers, notes
- [ ] Get the table list and the relationships from Zain, and restore the backup **(D8)**. Everyone uses the same SQL Server version, and every backup carries a version stamp

## Tasks: DAX measures

Needed at least (add what the questions need). The customer KPIs read the attributes that the stored procedure stores in `DimCustomer` (D5), so that DAX, SQL and ML agree by construction:

- [ ] `Total Sales` (Total Store Sales) = sum of `LineAmount` = **3,302,897.96**. It includes the sales without a Customer ID (37,037 lines, 11.58 % of merchandise value), stored under the "Unknown" customer (D2). Say so in the measure's note; customer KPIs leave that customer out
- [ ] `Identified Customer Sales` = sum of `LineAmount` where `CustomerKey <> -1` = **2,920,360.60**, and `Identified Share of Sales` = Identified Customer Sales ÷ Total Sales = **88.42 %** (D2). Whenever a visual is sliced by a customer, cohort or first-purchase attribute, both sales measures are shown next to each other, so that nobody reads the identified part as the whole store
- [ ] `Eligible Customers` = 986 (customers with at least one valid invoice)
- [ ] `Lifetime Repeat Customers` = 701, and `Lifetime Repeat Rate` = Lifetime Repeat Customers ÷ Eligible Customers = **71.10 %**. Descriptive KPI
- [ ] `Customers with Complete 90-Day Window` = 891, `90-Day Repeat Customers` = 392, and `90-Day Repeat Rate` = 90-Day Repeat Customers ÷ Customers with Complete 90-Day Window = **44.00 %**. This is the comparable KPI and the ML target
- [ ] `One-time Customers` for each KPI: eligible customers with no later purchase day (lifetime), or with no repeat within 90 days (90-day)
- [ ] `Purchase Days`, and `Average Order Value` = sales ÷ purchase days
- [ ] Sales and average order value for one-time against repeat customers, for both KPIs
- [ ] Cohort retention (D9): calendar-month cohorts. For each cohort month and each later month, the share of the cohort's customers with a valid purchase in that month. Cells that are not fully observed show `n/a`. `DimDate.IsObserved` (`docs/database_contract.md`, section 3) tells you which months are complete: a month is complete when all its days have `IsObserved = 1`
- [ ] First purchase category (D4): customers and both repeat rates per category, using the first purchase category stored in `DimCustomer`. Show first basket value, category count and top category share next to it
- [ ] One cross-check measure computed from `FactSales` alone: count distinct purchase days per customer, never invoice numbers
- [ ] Check: with no filter, `Eligible Customers` shows **986**, `Lifetime Repeat Rate` **71.10 %** and `90-Day Repeat Rate` **44.00 %**. If they do not, find out why before building more
- [ ] Give `docs/dax_measures.md` to Layali and agree on the measure names. Layali puts the measures into the `.pbix`. Never edit that file at the same time

## Tasks: analysis (needs the working dashboard)

- [ ] One-time against repeat: how many, what share of sales, purchase days per customer, average order value. Use the 90-day KPI for comparisons between cohorts, and the lifetime KPI as description
- [ ] Cohort retention (D9): how retention develops month after month, and which cohorts keep more customers. Mark the December 2009 cohort as possibly left-censored: some of its 169 customers may have bought before the data starts
- [ ] First purchase category (D4): which categories have a higher 90-day repeat rate, and where the most one-time customers are. Remember that 908 of the 986 first purchases contain several categories, and that nine categories have fewer than 30 customers
- [ ] Further cuts the data supports: country, month of first purchase, day of week
- [ ] Write down every finding with its number and the visual it comes from

## Tasks: insights and recommendations

- [ ] Write `docs/insights_and_recommendations.md`:
  - key findings, numbered, each with its number and its visual
  - what the findings mean for the retailer
  - practical recommendations, each tied to a finding
  - the limits of the analysis
- [ ] Bring in Khodier's result: which first-purchase characteristics matter in the model
- [ ] Go through the findings and recommendations with Fetyan and Moaz

## Deliverables

| Deliverable | Where | Used by |
|---|---|---|
| KPI list and DAX measures | `docs/dax_measures.md` | Layali; Moaz (report R6) |
| Findings and recommendations | `docs/insights_and_recommendations.md` | Moaz (report R8) |

## Dependencies

You wait for:

| What | From | For |
|---|---|---|
| Tables and relationships | Zain | measures |
| Loaded data | Fetyan | analysis |
| Customer attributes in `DimCustomer` (D5) | Zain, Fetyan | repeat KPIs, cohort, category analysis |
| Measures inside the dashboard | Layali | analysis |
| Model results | Khodier | recommendations |

Waiting on you:

| What | Who | For |
|---|---|---|
| KPI list and measure names | Layali | the page plan |
| `docs/dax_measures.md` | Layali | building the dashboard |
| Findings | Moaz | report R8 |

## Coordinate with the team

- **Layali:** agree first which KPI goes on which page, then the measure names. Only one person edits the `.pbix` at a time.
- **Zain:** your two repeat rates must equal the SQL validation result: 71.10 % (lifetime) and 44.00 % (90-day).
- **Khodier:** the 90-Day Repeat Rate on the dashboard (44.00 %, 891 customers) is the share of the target in the notebook's sensitivity run on all 891 customers. The **primary model** trains on the 722 customers after December 2009 (D12): its share of the target is 40.86 %, which the dashboard shows when the cohort December 2009 is filtered out. Compare the feature importance with what the dashboard shows.
- **Moaz:** the KPI definitions in the report must match `docs/dax_measures.md`.

## Notes: read before interpreting

- The sample has **1,000 customers**, 986 of them eligible (D2). The United Kingdom is 93.88 % of the rows, and EIRE and the Netherlands are under-represented (`sampling_report.md`, section 6). Statements about countries are only safe for large groups: 908 of the 986 customers are in the United Kingdom.
- The 38,359 rows without Customer ID never appear in customer KPIs. `Total Sales` includes their valid merchandise lines, under the "Unknown" customer (D2). Say on the dashboard what each KPI includes.
- The data ends on 9 Dec 2011. Customers whose first purchase is in late 2011 had little time for a second one. That is why the 90-Day Repeat Rate counts only the 891 customers with a complete 90-day window, and why cohort cells that are not fully observed show `n/a` (D6, D9).
- The December 2009 cohort may be **left-censored**: some of its 169 customers probably bought before the data starts. Flag it wherever the cohort is shown (D9).
- Category sizes differ a lot (*Gift Vouchers*: 10 sales lines; *Other*: 5.99 % of sales lines). Nine first-purchase categories have fewer than 30 customers. A repeat rate built on a handful of customers is noise, so show the customer count next to it. The mapping is used as derived and not corrected (D10): say so where a category result looks doubtful.
- The first purchase category is the dominant category of a basket that usually holds several: 908 of the 986 first purchases do. Read it together with first basket value, category count and top category share (D4).
- 14 identified customers have no valid invoice. They are **not eligible** and not counted in any customer KPI (D2).
- **Country: which column to slice by.** `EIRE`, `Bermuda` and `Hong Kong` exist only on lines with `CustomerKey = -1`, so they are in `FactSales[Country]` and not in `DimCustomer[Country]` (the country of a customer's first purchase, D11). Sales measures (`Total Sales`, sales by country) are cut by `FactSales[Country]`. Customer, repeat-rate, cohort and category measures are cut by `DimCustomer[Country]`. Never mix the two on one page. Write the rule in `docs/dax_measures.md`.
- **Reporting notes for the decisions that stay as decided (D1, D2, D3, D10).** D2: show Total Store Sales (3,302,897.96) and Identified Customer Sales (2,920,360.60, 88.42 %) together whenever you slice by customer or cohort. D1: the sample is geographically skewed (United Kingdom 93.88 % of the rows). D3: duplicates are kept; dropping them would move sales by 0.27 % and change the first purchase category of 11 of 986 customers. D10: the mapping is used as derived; 1,027 products match several categories and *Other* is 5.99 % of the sales lines. Say which one applies next to a result that depends on it.
- **D12:** the cohort December 2009 is also left-censored for the cohort matrix. The ML primary model leaves it out (722 customers, 40.86 %); the all-customer figure is 44.00 %. Keep both numbers apart on the page that shows the model.
