# Sampling report: Online Retail II, customer-level sample

**Overall result: PASS** (every check is listed in section 7). All numbers were computed by `make_sample.py` from the files on disk.

"Full data" means both sheets after removing the duplicated copies of the invoices that are in both sheets (section 3). "Sample" means the rows of `Raw_InvoiceLines.csv`, read back from that file.

## 1. Input file inspection

- File: `C:\Users\user\Desktop\uni\BI Project\online+retail+ii\online_retail_II.xlsx` (45,622,278 bytes)
- SHA-256: `bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980`
- Sheets: `Year 2009-2010` (525,461 rows), `Year 2010-2011` (541,910 rows); header row in both: `Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country`.

| Sheet | Rows | Distinct invoices | Date range | Rows with blank Customer ID | Rows with blank Description |
|---|---:|---:|---|---:|---:|
| `Year 2009-2010` | 525,461 | 28,816 | 2009-12-01 07:45:00 to 2010-12-09 20:01:00 | 107,927 (20.54%) | 2,928 |
| `Year 2010-2011` | 541,910 | 25,900 | 2010-12-01 08:26:00 to 2011-12-09 12:50:00 | 135,080 (24.93%) | 1,454 |

- Rows in both sheets together: 1,067,371 (UCI states 1,067,371 instances).
- The SHA-256 is identical to the file UCI serves (https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip, downloaded 2026-12-03): this is the untouched original.
- **Differences from the expected file:**
  - location: the file is in `online+retail+ii`, not directly in the project folder as described

How Excel stores the cells (this is why codes must be forced to text):

| Sheet | Invoice cells stored as numbers | StockCode cells stored as numbers | Description cells stored as numbers | Customer ID cells stored as numbers |
|---|---:|---:|---:|---:|
| `Year 2009-2010` | 515,252 | 445,349 | 3 | 417,534 |
| `Year 2010-2011` | 532,619 | 487,036 | 1 | 406,830 |

Invoice numbers without a prefix and StockCodes made of digits only are stored as numbers; invoices with a prefix (`C...`, `A...`) and codes with letters (`85123A`, `POST`) are stored as text. 4 Description cells are numbers too. All of them are written as text.

## 2. How the values were read and written (no cleaning)

`pd.read_excel(..., dtype=object, engine="openpyxl", keep_default_na=False)`: every cell keeps the type Excel stored it with. `keep_default_na=False` stops pandas from turning cells whose text is `NA`, `NULL`, `None` etc. into blanks; only empty cells are blank.

| Column | Stored in Excel as | Written to the CSV as |
|---|---|---|
| Invoice, StockCode | number (`489434`) or text (`C536379`, `85123A`) | text: a number becomes its digits, no `.0` is added; text is copied unchanged |
| Description | text (a few cells are numbers) | unchanged: no trimming, no case change |
| Quantity | whole number | digits, `-` sign kept |
| InvoiceDate | date and time | `yyyy-MM-dd HH:mm:ss` |
| Price | number | the same number in its shortest exact form (`2.55`; a whole number is written `18`, not `18.0`) |
| Customer ID | whole number, or empty | digits, or an empty field |
| Country | text | unchanged |
| empty cell | empty | empty field |

Nothing else was done to the values: no filtering, no type fixes in the values, no new columns.

## 3. Overlap between the two sheets

- `Year 2009-2010` runs from 2009-12-01 07:45:00 to 2010-12-09 20:01:00; `Year 2010-2011` runs from 2010-12-01 08:26:00 to 2011-12-09 12:50:00. The periods overlap.
- Invoices in `Year 2009-2010`: 28,816; in `Year 2010-2011`: 25,900; present in BOTH: **1,088** (22,523 rows in the first sheet, 22,523 in the second).
- These invoices are dated 2010-12-01 08:26:00 to 2010-12-09 20:01:00 in the first sheet and 2010-12-01 08:26:00 to 2010-12-09 20:01:00 in the second.
- Invoices of `Year 2009-2010` dated on or after the first date of `Year 2010-2011`: 1,088 (all of them are in both sheets). Invoices of `Year 2010-2011` dated on or before the last date of `Year 2009-2010`: 1,088 (all of them are in both sheets).
- Copies compared line by line (all eight columns) per invoice: **1,088 of 1,088 invoices have identical copies**, 0 mismatch. For 1,081 of them the line order is the same too.
- Kept: the copy in `Year 2009-2010`. Dropped: the 22,523 rows that `Year 2010-2011` holds for these invoices (they are the copies verified above).
- No other duplicates were removed. Rows that are an exact repeat of another row of the same invoice stay in place (6,865 such extra rows in `Year 2009-2010`, 5,268 in `Year 2010-2011`, counted before de-overlapping).
- Full data after this step: **1,044,848 rows**, 53,628 invoices, 5,942 identified customers, 2009-12-01 07:45:00 to 2011-12-09 12:50:00.

## 4. How the sample was built

1. **Customers.** Population: every distinct non-blank Customer ID in the full data (5,942), sorted as text. `random.Random(42).sample(..., 1000)` drew **1,000 customers** (16.83% of them). No filtering, no stratifying.
2. **Every row of each selected customer:** 131,719 rows, including cancellations, returns and zero-price rows (content table in section 7).
3. **Invoices without Customer ID.** In the full data, 235,287 of 1,044,848 rows have no Customer ID = 22.52%. To get the same share next to the 131,719 customer rows, p / (1 - p) x 131,719 = **38,282.19** no-Customer-ID rows are needed. All 8,752 complete invoices without a Customer ID were shuffled with `random.Random(42).shuffle` and taken in that order until their rows reached this number: **1,472 invoices, 38,359 rows**. Every one of these invoices has the same chance of being drawn. Invoices with a Customer ID on some rows and none on others are not in this pool; there are 0 of them.
4. Share of no-Customer-ID rows in the sample: 38,359 / 170,078 = **22.55%** (full data: 22.52%; difference +0.03 pp).
5. Result: **170,078 rows** = 131,719 customer rows + 38,359 rows from no-Customer-ID invoices. That is 16.28% of the full rows, 16.11% of its invoices and 16.83% of its customers.

## 5. Output file `Raw_InvoiceLines.csv`

- Columns: `Source_Row_ID, Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country`.
- `Source_Row_ID` runs from 1 to 170,078. Rows keep the order of the source (sheet `Year 2009-2010` in Excel row order, then the remaining rows of `Year 2010-2011`).
- Encoding UTF-8 with BOM, line ends CRLF. A field is quoted only when it contains a comma, a double quote or a line break. Blank cells are empty fields.
- Leading and trailing spaces inside Description values are kept and are not quoted.
- SHA-256 of the CSV: `01e9c879e73286400d30c8866a5dad8642fe709853f7cb32e1f13e09634d5d93` (the same on every run with the same input file).

Content a cleaning step would normally change, kept on purpose (share of rows in brackets):

| Content | Full data | Sample |
|---|---:|---:|
| Customer ID blank | 235,287 (22.52%) | 38,359 (22.55%) |
| Invoice starts with "C" (cancellation) | 19,165 (1.83%) | 2,948 (1.73%) |
| Invoice starts with "A" (adjustment) | 6 (0.00%) | 1 (0.00%) |
| Quantity below 0 | 22,557 (2.16%) | 3,504 (2.06%) |
| Price 0 or below | 6,029 (0.58%) | 952 (0.56%) |
| Description blank | 4,275 (0.41%) | 695 (0.41%) |
| Description with leading/trailing whitespace | 208,682 (19.97%) | 33,984 (19.98%) |
| Description containing lower-case letters | 5,866 (0.56%) | 970 (0.57%) |
| StockCode not of the form 5 digits + optional letters | 5,993 (0.57%) | 932 (0.55%) |

## 6. Validation: full data vs sample

Flag rule: a percentage that differs by 3 percentage points or more, or an average/median that differs by 10% or more, gets **FLAG**. A country share is also flagged when the sample share is less than half or more than double the full share. Flags are reported, not corrected: the sample was not adjusted to make any number match.

| Metric | Full data | Sample | Difference (sample - full) | Flag |
|---|---:|---:|---:|---|
| Rows | 1,044,848 | 170,078 | 16.28% of full | |
| Invoices (distinct) | 53,628 | 8,640 | 16.11% of full | |
| Identified customers (distinct non-blank Customer ID) | 5,942 | 1,000 | 16.83% of full | |
| Date range | 2009-12-01 07:45:00 to 2011-12-09 12:50:00 | 2009-12-01 09:28:00 to 2011-12-09 12:49:00 | sample starts 1 h 43 min later, ends 0 h 01 min earlier | |
| Lines per invoice: average | 19.48 | 19.68 | +1.04% |  |
| Lines per invoice: median | 9.00 | 9.00 | +0.00% |  |
| Repeat purchase rate | 71.61% | 71.60% | -0.01 pp |  |
| % rows missing Customer ID | 22.52% | 22.55% | +0.03 pp |  |
| % cancellation rows (Invoice starts with C) | 1.83% | 1.73% | -0.10 pp |  |
| % rows with Price <= 0 | 0.58% | 0.56% | -0.02 pp |  |

Definitions: lines per invoice = rows per distinct Invoice. Cancellation row = Invoice starts with `C`. Repeat purchase rate = identified customers with more than 1 distinct invoice among their non-cancelled rows with Quantity > 0 and Price > 0, divided by all identified customers (full data: 4,255 of 5,942; sample: 716 of 1,000). With 1000 customers drawn at random, a customer-level rate can differ from the full data by about +/-2.8 percentage points just by chance (95% range).

Top 5 countries by share of rows in the full data, and the share of the same country in the sample:

| # | Country | Full data | Sample | Difference | Sample / full | Customers in full data / selected | Flag |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | United Kingdom | 91.88% | 93.88% | +2.01 pp | 1.02x | 5,410 / 919 |  |
| 2 | EIRE | 1.69% | 0.14% | -1.55 pp | 0.09x | 5 / 0 | **FLAG** |
| 3 | Germany | 1.66% | 1.19% | -0.47 pp | 0.71x | 107 / 16 |  |
| 4 | France | 1.35% | 1.40% | +0.06 pp | 1.04x | 95 / 11 |  |
| 5 | Netherlands | 0.49% | 0.06% | -0.44 pp | 0.11x | 23 / 3 | **FLAG** |

Top 5 countries in the sample itself: United Kingdom 93.88%, France 1.40%, Germany 1.19%, Portugal 0.68%, Spain 0.63%.

Why row shares can differ although customers were drawn at random: rows per customer are very skewed. The 10 largest customers alone have 62,285 rows (7.69% of all identified rows); 2 of these 10 are in the sample. Row-level statistics of the sample (countries, lines) therefore depend on which large customers were drawn.

**Large differences between full data and sample:**
- Share of rows, country EIRE: full data 1.69%, sample 0.14% (-1.55 pp; the sample has 0.09x the share of the full data; 0 of 5 customers selected)
- Share of rows, country Netherlands: full data 0.49%, sample 0.06% (-0.44 pp; the sample has 0.11x the share of the full data; 3 of 23 customers selected)

## 7. Integrity checks and PASS/FAIL

| Check | Result |
|---|---|
| Every selected customer has the same row count in the sample as in the de-overlapped full data (1,000 customers compared) | **PASS** |
| Every chosen no-Customer-ID invoice is complete in the sample (1,472 invoices compared) | **PASS** |
| The sample holds only rows of the full data, at most with the multiplicity the full data has | **PASS** |
| The identified customers in the sample are exactly the 1000 selected ones | **PASS** |
| CSV read back: header, `Source_Row_ID` 1..170,078 and every field identical to the text that was written | **PASS** |
| CSV starts with the UTF-8 BOM | **PASS** |
| Input Excel file unchanged (same SHA-256 before and after) | **PASS** |
| Cancellations, returns and zero-price rows of the selections are all in the sample (table below) | **PASS** |

Rows kept for the selected customers and for the chosen invoices (full data vs sample):

| Content | Selected customers: full data | Selected customers: sample | Chosen invoices: full data | Chosen invoices: sample | Result |
|---|---:|---:|---:|---:|---|
| rows | 131,719 | 131,719 | 38,359 | 38,359 | PASS |
| cancellation rows (Invoice starts with C) | 2,864 | 2,864 | 84 | 84 | PASS |
| rows with Quantity below 0 | 2,864 | 2,864 | 640 | 640 | PASS |
| rows with Price 0 or below | 14 | 14 | 938 | 938 | PASS |
| rows with blank Description | 0 | 0 | 695 | 695 | PASS |

**PASS**: all checks above passed.

## 8. Reproducing the sample

```
python make_sample.py                # default input and output
python make_sample.py --no-cache    # read the Excel again instead of the temp cache
```

- Python 3.14.2, pandas 3.0.0, openpyxl 3.1.5.
- Data source of this run: the temp cache `C:\Users\user\AppData\Local\Temp\make_sample_cache_bcbe73b35f5b7bab_v1.pkl`, created by an earlier run from an Excel file with the same SHA-256.
- Random draws: two separate generators, both `random.Random(42)`: `sample(customers sorted as text, 1000)` and `shuffle(invoices without Customer ID sorted as text)`.
- The selection depends on nothing but the input file and the seed; running the script again gives byte-identical outputs.

