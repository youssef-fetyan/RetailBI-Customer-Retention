#!/usr/bin/env python3
"""
make_sample.py
==============

Build a CUSTOMER-LEVEL sample of the UCI "Online Retail II" Excel file.

Steps
-----
1. Read both sheets with pandas + openpyxl (dtype=object) and turn Invoice, StockCode and
   Description into text without changing their content (no ".0", no trimming; blanks stay
   blank). The Excel file is only ever opened for reading.
   The loaded data is cached in the system temp folder, keyed by the SHA-256 of the Excel
   file, so the slow Excel read happens once.
2. Check the overlap between the two sheets (early December 2010). For every invoice that is
   in both sheets, the two copies are compared line by line and one copy is kept. No other
   duplicates are removed.
3. Pick TARGET_CUSTOMERS distinct non-blank Customer IDs at random (seed 42), without
   filtering or stratifying.
4. Include EVERY row of each selected customer (cancellations, returns, zero prices).
5. Add randomly chosen COMPLETE invoices that have no Customer ID (seed 42) until their share
   of rows is close to the share in the full data.
6. Write the data UNCLEANED to Raw_InvoiceLines.csv and the numbers to sampling_report.md.

Usage
-----
    python make_sample.py                          # default input/output (see parse_args)
    python make_sample.py --input FILE.xlsx --out DIR
    python make_sample.py --no-cache               # read the Excel again, ignore the temp cache
"""

import argparse
import csv
import gc
import hashlib
import pickle
import random
import re
import statistics
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import openpyxl
import pandas as pd

# --------------------------------------------------------------------------- settings
TARGET_CUSTOMERS = 1000
SEED = 42
SHEETS = ['Year 2009-2010', 'Year 2010-2011']
COLUMNS = ['Invoice', 'StockCode', 'Description', 'Quantity', 'InvoiceDate', 'Price',
           'Customer ID', 'Country']
OUTPUT_COLUMNS = ['Source_Row_ID'] + COLUMNS
CSV_NAME = 'Raw_InvoiceLines.csv'
REPORT_NAME = 'sampling_report.md'
DATE_FORMAT = '%Y-%m-%d %H:%M:%S'
CACHE_VERSION = 1

# Thresholds used ONLY for the "Flag" column of the report (sample minus full data).
FLAG_SHARE_PP = 3.0        # percentage points
FLAG_AVERAGE_REL = 0.10    # relative difference

# Reference values of the original UCI file (https://archive.ics.uci.edu/dataset/502).
UCI_SHA256 = 'bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980'
UCI_ROWS = 1_067_371
UCI_CHECKED_ON = '2026-12-03'
UCI_URL = 'https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip'

STANDARD_CODE = re.compile(r'\d{5}[A-Za-z]*$')


# --------------------------------------------------------------------------- loading
def file_sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def load_sheets(xlsx, use_cache=True):
    """Return ({sheet name: DataFrame with dtype=object}, cache path or None).

    The Excel file is read with pandas/openpyxl only once. The result is cached in the system
    temp folder under a name derived from the file's SHA-256, so a changed Excel file is never
    served from an old cache.
    """
    digest = file_sha256(xlsx)
    cache_path = Path(tempfile.gettempdir()) / f'make_sample_cache_{digest[:16]}_v{CACHE_VERSION}.pkl'
    if use_cache and cache_path.exists():
        try:
            with open(cache_path, 'rb') as f:
                cached = pickle.load(f)
        except Exception:            # unreadable cache: fall through and read the Excel again
            cached = {}
        if cached.get('version') == CACHE_VERSION and cached.get('source_sha256') == digest:
            frames = {name: pd.DataFrame(rows, columns=cached['columns'], dtype=object)
                      for name, rows in cached['sheets'].items()}
            return frames, cache_path

    print('Reading the Excel file with pandas/openpyxl (slow; done only once) ...', flush=True)
    # dtype=object          -> every cell keeps the type Excel stored it with (int, float, str, date)
    # keep_default_na=False -> text such as "NA" or "NULL" stays text; only empty cells are ""
    frames = pd.read_excel(xlsx, sheet_name=None, dtype=object, engine='openpyxl',
                           keep_default_na=False)
    first = next(iter(frames.values()))
    payload = {
        'version': CACHE_VERSION,
        'source_sha256': digest,
        'columns': list(first.columns),
        'sheets': {name: [tuple(r) for r in df.itertuples(index=False, name=None)]
                   for name, df in frames.items()},
    }
    tmp_path = cache_path.with_name(cache_path.name + '.tmp')
    with open(tmp_path, 'wb') as f:
        pickle.dump(payload, f, protocol=pickle.HIGHEST_PROTOCOL)
    tmp_path.replace(cache_path)
    return frames, None


# --------------------------------------------------------------------------- text form
_memo = {}


def to_text(value):
    """Text form of one cell value. The content itself is never changed.

    ''        -> ''            blank stays blank
    str       -> unchanged     no trimming, no case change
    int       -> str(int)      489434 -> '489434'   (no '.0' added)
    float     -> shortest decimal that is exactly the same number (2.55 -> '2.55', 18.0 -> '18')
    datetime  -> 'yyyy-MM-dd HH:mm:ss'
    """
    if isinstance(value, str):
        return value
    text = _memo.get(value)
    if text is not None:
        return text
    if isinstance(value, bool) or not isinstance(value, (int, float, datetime)):
        raise TypeError(f'unexpected cell type {type(value).__name__}: {value!r}')
    if isinstance(value, datetime):
        if value.microsecond:
            raise ValueError(f'InvoiceDate {value!r} is more precise than whole seconds')
        text = value.strftime(DATE_FORMAT)
    elif isinstance(value, int):
        text = str(value)
    else:
        if value != value:
            raise ValueError('unexpected NaN cell')
        text = str(int(value)) if value == int(value) and abs(value) < 1e15 else repr(value)
    _memo[value] = text
    return text


def to_text_frame(raw, sheet_name):
    """The eight columns as text, plus provenance columns used only inside this script."""
    text = {col: [to_text(v) for v in raw[col].tolist()] for col in COLUMNS}
    frame = pd.DataFrame(text, dtype=object)
    frame['_sheet'] = sheet_name
    frame['_excel_row'] = raw.index.to_numpy() + 2     # row 1 holds the header
    return frame


# --------------------------------------------------------------------------- overlap
def group_lines(frame):
    """{invoice: [row tuple, ...]} in sheet order."""
    groups = {}
    for row in frame[COLUMNS].itertuples(index=False, name=None):
        groups.setdefault(row[0], []).append(row)
    return groups


def check_overlap(first, second):
    """Compare the two sheets' copies of every invoice present in both sheets."""
    lines_1, lines_2 = group_lines(first), group_lines(second)
    both = sorted(set(lines_1) & set(lines_2))
    mismatches, same_order = [], 0
    for invoice in both:
        a, b = lines_1[invoice], lines_2[invoice]
        ca, cb = Counter(a), Counter(b)
        if ca == cb:
            same_order += a == b
        else:
            mismatches.append({
                'invoice': invoice,
                'rows_first': len(a),
                'rows_second': len(b),
                'only_first': sorted((ca - cb).elements()),
                'only_second': sorted((cb - ca).elements()),
            })
    dates_1 = [r[4] for i in both for r in lines_1[i]]
    dates_2 = [r[4] for i in both for r in lines_2[i]]
    second_start = second['InvoiceDate'].min()
    first_end = first['InvoiceDate'].max()
    late_in_first = set(first.loc[first['InvoiceDate'] >= second_start, 'Invoice'])
    early_in_second = set(second.loc[second['InvoiceDate'] <= first_end, 'Invoice'])
    return {
        'invoices_first': len(lines_1),
        'invoices_second': len(lines_2),
        'both': both,
        'rows_first': sum(len(lines_1[i]) for i in both),
        'rows_second': sum(len(lines_2[i]) for i in both),
        'same_order': same_order,
        'mismatches': mismatches,
        'date_min_1': min(dates_1) if dates_1 else '',
        'date_max_1': max(dates_1) if dates_1 else '',
        'date_min_2': min(dates_2) if dates_2 else '',
        'date_max_2': max(dates_2) if dates_2 else '',
        'second_start': second_start,
        'first_end': first_end,
        'late_in_first': len(late_in_first),
        'late_all_in_both': late_in_first <= set(both),
        'early_in_second': len(early_in_second),
        'early_all_in_both': early_in_second <= set(both),
    }


# --------------------------------------------------------------------------- sampling
def choose_sample(full):
    """Select customers and no-Customer-ID invoices. Returns (selected, chosen, info)."""
    identified = full['Customer ID'] != ''
    customers = sorted(full.loc[identified, 'Customer ID'].unique())
    if len(customers) < TARGET_CUSTOMERS:
        raise SystemExit(f'only {len(customers)} customers available, {TARGET_CUSTOMERS} needed')
    selected = random.Random(SEED).sample(customers, TARGET_CUSTOMERS)

    customer_mask = full['Customer ID'].isin(selected)
    customer_rows = int(customer_mask.sum())

    no_id = ~identified
    by_invoice = full.assign(_identified=identified).groupby('Invoice')['_identified'].agg(['any', 'all'])
    blank_invoices = sorted(by_invoice.index[~by_invoice['any']])
    mixed_invoices = sorted(by_invoice.index[by_invoice['any'] & ~by_invoice['all']])

    # rows needed so that blank rows / all sample rows equals the share in the full data
    share_full = float(no_id.mean())
    need = customer_rows * share_full / (1.0 - share_full)
    sizes = full.loc[no_id, 'Invoice'].value_counts()
    order = list(blank_invoices)
    random.Random(SEED).shuffle(order)
    chosen, rows_so_far = [], 0
    for invoice in order:
        if rows_so_far >= need:
            break
        chosen.append(invoice)
        rows_so_far += int(sizes[invoice])

    info = {
        'customers_total': len(customers),
        'customer_rows': customer_rows,
        'blank_rows_full': int(no_id.sum()),
        'share_full': share_full,
        'need': need,
        'blank_invoices_total': len(blank_invoices),
        'mixed_invoices': mixed_invoices,
        'blank_rows_sample': rows_so_far,
    }
    return selected, chosen, info


# --------------------------------------------------------------------------- CSV
def write_csv(path, rows):
    """UTF-8 with BOM, CRLF line ends, minimal quoting (comma, quote or line break in a field)."""
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL, lineterminator='\r\n')
        writer.writerow(OUTPUT_COLUMNS)
        for source_row_id, row in enumerate(rows, start=1):
            writer.writerow([str(source_row_id), *row])


def read_csv_rows(path):
    with open(path, 'r', encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


# --------------------------------------------------------------------------- metrics
def metrics(frame):
    """Validation metrics for a text frame (the eight columns as text)."""
    invoice, cust = frame['Invoice'], frame['Customer ID']
    price = frame['Price'].astype(float)
    qty = frame['Quantity'].astype(float)
    is_cancel = invoice.str.startswith('C')
    identified = cust != ''
    lines_per_invoice = list(Counter(invoice).values())
    customers = sorted(frame.loc[identified, 'Customer ID'].unique())

    # repeat purchase: only non-cancelled rows with Quantity > 0 and Price > 0 count
    valid = frame[identified & ~is_cancel & (price > 0) & (qty > 0)]
    invoices_per_customer = valid.groupby('Customer ID')['Invoice'].nunique()
    repeat = int((invoices_per_customer.reindex(customers).fillna(0) > 1).sum())

    n = len(frame)
    countries = Counter(frame['Country'])
    ranked = sorted(countries.items(), key=lambda kv: (-kv[1], kv[0]))
    return {
        'rows': n,
        'invoices': len(lines_per_invoice),
        'customers': len(customers),
        'date_min': frame['InvoiceDate'].min(),
        'date_max': frame['InvoiceDate'].max(),
        'lines_mean': statistics.mean(lines_per_invoice),
        'lines_median': statistics.median(lines_per_invoice),
        'pct_no_id': 100.0 * int((~identified).sum()) / n,
        'pct_cancel': 100.0 * int(is_cancel.sum()) / n,
        'pct_price_le0': 100.0 * int((price <= 0).sum()) / n,
        'repeat': repeat,
        'repeat_rate': 100.0 * repeat / len(customers),
        'country_shares': {c: 100.0 * k / n for c, k in ranked},
        'top_countries': [(c, 100.0 * k / n) for c, k in ranked[:5]],
    }


def uncleaned_counts(frame):
    """Rows carrying content that a cleaning step would normally change. Nothing is changed here."""
    price = frame['Price'].astype(float)
    qty = frame['Quantity'].astype(float)
    desc = frame['Description'].tolist()
    return {
        'Customer ID blank': int((frame['Customer ID'] == '').sum()),
        'Invoice starts with "C" (cancellation)': int(frame['Invoice'].str.startswith('C').sum()),
        'Invoice starts with "A" (adjustment)': int(frame['Invoice'].str.startswith('A').sum()),
        'Quantity below 0': int((qty < 0).sum()),
        'Price 0 or below': int((price <= 0).sum()),
        'Description blank': sum(x == '' for x in desc),
        'Description with leading/trailing whitespace': sum(x != x.strip() for x in desc),
        'Description containing lower-case letters': sum(any(ch.islower() for ch in x) for x in desc),
        'StockCode not of the form 5 digits + optional letters': sum(
            STANDARD_CODE.match(x) is None for x in frame['StockCode']),
    }


def content_counts(frame):
    """Rows of each kind in a text frame (used to prove that nothing of a selection is missing)."""
    return {
        'rows': len(frame),
        'cancellation rows (Invoice starts with C)': int(frame['Invoice'].str.startswith('C').sum()),
        'rows with Quantity below 0': int((frame['Quantity'].astype(float) < 0).sum()),
        'rows with Price 0 or below': int((frame['Price'].astype(float) <= 0).sum()),
        'rows with blank Description': int((frame['Description'] == '').sum()),
    }


# --------------------------------------------------------------------------- formatting
def n(x):
    return f'{x:,}'


def num(x):
    return f'{x:,.2f}'


def pct(x):
    return f'{x:.2f}%'


def pp(x):
    x = 0.0 if abs(x) < 0.005 else x          # avoid "-0.00 pp"
    return f'{x:+.2f} pp'


def flag_share(diff):
    return '**FLAG**' if abs(diff) >= FLAG_SHARE_PP else ''


def flag_average(full, sample):
    return '**FLAG**' if abs(sample / full - 1.0) >= FLAG_AVERAGE_REL else ''


def gap_text(later, earlier):
    """Time between two 'yyyy-MM-dd HH:mm:ss' strings, as 'H h MM min'."""
    delta = datetime.strptime(later, DATE_FORMAT) - datetime.strptime(earlier, DATE_FORMAT)
    minutes = delta.days * 1440 + delta.seconds // 60
    return f'{minutes // 60} h {minutes % 60:02d} min'


def flag_country(full_share, sample_share):
    """Country rule: 3 percentage points, or the sample share is below half / above double."""
    return '**FLAG**' if (abs(sample_share - full_share) >= FLAG_SHARE_PP
                          or sample_share <= 0.5 * full_share
                          or sample_share >= 2.0 * full_share) else ''


# --------------------------------------------------------------------------- main
def parse_args():
    here = Path(__file__).resolve().parent
    default_input = here.parent / 'online+retail+ii' / 'online_retail_II.xlsx'
    if not default_input.exists():
        default_input = here.parent / 'online_retail_II.xlsx'
    parser = argparse.ArgumentParser(description='Customer-level sample of Online Retail II.')
    parser.add_argument('--input', default=str(default_input), help='path to online_retail_II.xlsx')
    parser.add_argument('--out', default=str(here),
                        help='output folder (default: the folder of this script)')
    parser.add_argument('--no-cache', action='store_true',
                        help='ignore the temp cache and read the Excel file again')
    return parser.parse_args()


def main():
    args = parse_args()
    started = time.time()
    xlsx = Path(args.input).resolve()
    out_dir = Path(args.out).resolve()
    if not xlsx.is_file():
        sys.exit(f'Input file not found: {xlsx}')
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path, report_path = out_dir / CSV_NAME, out_dir / REPORT_NAME
    sha_before = file_sha256(xlsx)

    # ---- 1. load both sheets
    raw, cache_path = load_sheets(xlsx, use_cache=not args.no_cache)
    print('Loaded ' + ', '.join(f'{k}: {len(v):,} rows' for k, v in raw.items())
          + (' (from temp cache)' if cache_path else ' (from Excel)'), flush=True)
    if list(raw) != SHEETS:
        sys.exit(f'Sheets differ from the expected {SHEETS}: found {list(raw)}')
    for name in SHEETS:
        if list(raw[name].columns) != COLUMNS:
            sys.exit(f'Columns of sheet {name!r} differ from the expected {COLUMNS}: '
                     f'{list(raw[name].columns)}')

    numeric_cells = {name: {col: sum(isinstance(v, (int, float)) and not isinstance(v, bool)
                                      for v in raw[name][col].tolist())
                            for col in ('Invoice', 'StockCode', 'Description', 'Customer ID')}
                     for name in SHEETS}
    text = {name: to_text_frame(raw[name], name) for name in SHEETS}
    del raw
    gc.collect()

    text_summary = {}
    for name in SHEETS:
        t = text[name]
        blank_id = int((t['Customer ID'] == '').sum())
        text_summary[name] = {
            'rows': len(t),
            'invoices': t['Invoice'].nunique(),
            'date_min': t['InvoiceDate'].min(),
            'date_max': t['InvoiceDate'].max(),
            'blank_id': blank_id,
            'pct_blank_id': 100.0 * blank_id / len(t),
            'blank_desc': int((t['Description'] == '').sum()),
        }

    # ---- 2. overlap between the sheets
    first, second = SHEETS
    overlap = check_overlap(text[first], text[second])
    print(f'Overlap: {len(overlap["both"]):,} invoices in both sheets, '
          f'{len(overlap["mismatches"]):,} mismatches', flush=True)
    # keep the copy in the first sheet; drop the second sheet's copy of the same invoices
    both = set(overlap['both'])
    full = pd.concat([text[first], text[second][~text[second]['Invoice'].isin(both)]],
                     ignore_index=True)
    # exact duplicate rows inside one sheet (left in place; counted for the report only)
    counter_1 = Counter(text[first][COLUMNS].itertuples(index=False, name=None))
    counter_2 = Counter(text[second][COLUMNS].itertuples(index=False, name=None))
    del text
    gc.collect()

    # ---- 3-5. sample customers and no-Customer-ID invoices
    selected, chosen, info = choose_sample(full)
    identified = full['Customer ID'] != ''
    # context for the country comparison in the report
    country_customers = full[identified].groupby('Country')['Customer ID'].nunique()
    country_selected = full[full['Customer ID'].isin(selected)].groupby('Country')['Customer ID'].nunique()
    rows_per_customer = full.loc[identified, 'Customer ID'].value_counts()
    top10 = rows_per_customer.head(10)
    keep = full['Customer ID'].isin(selected) | full['Invoice'].isin(set(chosen))
    sample_rows = [tuple(r) for r in full.loc[keep, COLUMNS].itertuples(index=False, name=None)]

    # ---- write the CSV
    write_csv(csv_path, sample_rows)
    print(f'Wrote {csv_path.name}: {len(sample_rows):,} rows', flush=True)

    # ---- 6. validation on the file that was actually written
    header, csv_rows = read_csv_rows(csv_path)
    sample_df = pd.DataFrame([r[1:] for r in csv_rows], columns=COLUMNS, dtype=object)
    full_m, sample_m = metrics(full[COLUMNS]), metrics(sample_df)

    # every selected customer: row count in the sample must equal the row count in the full data
    expected_counts = full.loc[full['Customer ID'].isin(selected), 'Customer ID'].value_counts()
    got_counts = sample_df['Customer ID'].value_counts()
    customer_mismatches = [(c, int(expected_counts.get(c, 0)), int(got_counts.get(c, 0)))
                           for c in selected
                           if int(got_counts.get(c, 0)) != int(expected_counts.get(c, 0))]

    # every chosen no-Customer-ID invoice must be complete
    expected_inv = full.loc[full['Invoice'].isin(set(chosen)), 'Invoice'].value_counts()
    got_inv = sample_df.loc[sample_df['Customer ID'] == '', 'Invoice'].value_counts()
    invoice_mismatches = [(i, int(expected_inv.get(i, 0)), int(got_inv.get(i, 0)))
                          for i in chosen
                          if int(got_inv.get(i, 0)) != int(expected_inv.get(i, 0))]

    # the sample may only contain rows of the full data, at most with the multiplicity it has there
    # (the full data is sheet 1 plus sheet 2 minus the dropped copies of the invoices in `both`)
    sample_counter = Counter(sample_rows)
    subset_ok = all(counter_1[r] + (0 if r[0] in both else counter_2[r]) >= k
                    for r, k in sample_counter.items())
    # rows that are an exact repeat of another row of the same invoice (info for the report only)
    dup_first = sum(k - 1 for k in counter_1.values())
    dup_second = sum(k - 1 for k in counter_2.values())
    del counter_1, counter_2, sample_counter
    gc.collect()

    header_ok = header == OUTPUT_COLUMNS
    ids_ok = [r[0] for r in csv_rows] == [str(i) for i in range(1, len(sample_rows) + 1)]
    roundtrip_ok = [tuple(r[1:]) for r in csv_rows] == sample_rows
    customers_ok = set(sample_df.loc[sample_df['Customer ID'] != '', 'Customer ID']) == set(selected)
    customers_pass = not customer_mismatches and len(selected) == TARGET_CUSTOMERS
    invoices_pass = not invoice_mismatches
    sha_after = file_sha256(xlsx)
    unchanged_ok = sha_after == sha_before
    bom_ok = csv_path.read_bytes()[:3] == b'\xef\xbb\xbf'
    all_pass = all([header_ok, ids_ok, roundtrip_ok, customers_ok, customers_pass,
                    invoices_pass, subset_ok, unchanged_ok, bom_ok])

    # content kept for the selected customers and for the chosen invoices: full data vs sample
    sel_full = content_counts(full[full['Customer ID'].isin(selected)])
    sel_sample = content_counts(sample_df[sample_df['Customer ID'] != ''])
    inv_full = content_counts(full[full['Invoice'].isin(set(chosen))])
    inv_sample = content_counts(sample_df[sample_df['Customer ID'] == ''])
    content_rows = [[label, n(sel_full[label]), n(sel_sample[label]), n(inv_full[label]),
                     n(inv_sample[label]),
                     'PASS' if sel_full[label] == sel_sample[label]
                     and inv_full[label] == inv_sample[label] else 'FAIL']
                    for label in sel_full]
    content_ok = all(r[-1] == 'PASS' for r in content_rows)
    all_pass = all_pass and content_ok

    uncleaned_full, uncleaned_sample = uncleaned_counts(full[COLUMNS]), uncleaned_counts(sample_df)

    # location of the input relative to the project folder (the folder that holds sample_output)
    try:
        rel = xlsx.parent.relative_to(out_dir.parent)
        location = '.' if str(rel) == '.' else str(rel)
    except ValueError:
        location = str(xlsx.parent)

    report = {
        'xlsx': xlsx, 'location': location, 'size': xlsx.stat().st_size, 'sha': sha_before,
        'numeric_cells': numeric_cells, 'text_summary': text_summary, 'overlap': overlap,
        'dup_first': dup_first, 'dup_second': dup_second,
        'selected': selected, 'chosen': chosen, 'info': info, 'sample_rows': sample_rows,
        'full_m': full_m, 'sample_m': sample_m, 'csv_sha': file_sha256(csv_path),
        'customer_mismatches': customer_mismatches, 'invoice_mismatches': invoice_mismatches,
        'subset_ok': subset_ok, 'header_ok': header_ok, 'ids_ok': ids_ok,
        'roundtrip_ok': roundtrip_ok, 'customers_ok': customers_ok,
        'customers_pass': customers_pass, 'invoices_pass': invoices_pass,
        'unchanged_ok': unchanged_ok, 'bom_ok': bom_ok, 'all_pass': all_pass,
        'content_rows': content_rows, 'content_ok': content_ok,
        'uncleaned_full': uncleaned_full, 'uncleaned_sample': uncleaned_sample,
        'cache_path': cache_path,
        'country_customers': country_customers, 'country_selected': country_selected,
        'top10_rows': int(top10.sum()), 'top10_selected': int(top10.index.isin(selected).sum()),
        'rows_identified': int(identified.sum()),
    }
    write_report(report_path, report)
    print(f'Customer row-count check: {"PASS" if customers_pass else "FAIL"}; '
          f'overall: {"PASS" if all_pass else "FAIL"}; wrote {report_path.name} '
          f'({time.time() - started:,.0f} s)', flush=True)
    return 0 if all_pass else 1


# --------------------------------------------------------------------------- report
def write_report(path, R):
    full_m, sample_m = R['full_m'], R['sample_m']
    ov, info, rows = R['overlap'], R['info'], R['sample_rows']
    first, second = SHEETS
    L = []
    add = L.append

    add('# Sampling report: Online Retail II, customer-level sample')
    add('')
    add(f'**Overall result: {"PASS" if R["all_pass"] else "FAIL"}** (every check is listed in '
        'section 7). All numbers were computed by `make_sample.py` from the files on disk.')
    add('')
    add('"Full data" means both sheets after removing the duplicated copies of the invoices that '
        'are in both sheets (section 3). "Sample" means the rows of `Raw_InvoiceLines.csv`, read '
        'back from that file.')
    add('')

    # ------------------------------------------------------------ 1
    add('## 1. Input file inspection')
    add('')
    add(f'- File: `{R["xlsx"]}` ({R["size"]:,} bytes)')
    add(f'- SHA-256: `{R["sha"]}`')
    ts = R['text_summary']
    sheets_text = ', '.join('`%s` (%s rows)' % (s, n(ts[s]['rows'])) for s in SHEETS)
    add(f'- Sheets: {sheets_text}; header row in both: `{", ".join(COLUMNS)}`.')
    add('')
    add('| Sheet | Rows | Distinct invoices | Date range | Rows with blank Customer ID | '
        'Rows with blank Description |')
    add('|---|---:|---:|---|---:|---:|')
    for s in SHEETS:
        t = ts[s]
        add(f'| `{s}` | {n(t["rows"])} | {n(t["invoices"])} | {t["date_min"]} to {t["date_max"]} | '
            f'{n(t["blank_id"])} ({pct(t["pct_blank_id"])}) | {n(t["blank_desc"])} |')
    total_raw = sum(ts[s]['rows'] for s in SHEETS)
    add('')

    differences = []
    if total_raw != UCI_ROWS:
        differences.append(f'row count {n(total_raw)} is not the {n(UCI_ROWS)} stated by UCI')
    if R['sha'] != UCI_SHA256:
        differences.append(f'the bytes are not identical to the UCI download checked on {UCI_CHECKED_ON}')
    if R['location'] != '.':
        differences.append(f'location: the file is in `{R["location"]}`, not directly in the project '
                           'folder as described')
    add(f'- Rows in both sheets together: {n(total_raw)} (UCI states {n(UCI_ROWS)} instances).')
    if R['sha'] == UCI_SHA256:
        add(f'- The SHA-256 is identical to the file UCI serves ({UCI_URL}, downloaded '
            f'{UCI_CHECKED_ON}): this is the untouched original.')
    if differences:
        add('- **Differences from the expected file:**')
        for d in differences:
            add(f'  - {d}')
    else:
        add('- The file matches the expectation in every checked respect: location, sheet names, '
            'columns, row count and bytes.')
    add('')
    add('How Excel stores the cells (this is why codes must be forced to text):')
    add('')
    add('| Sheet | Invoice cells stored as numbers | StockCode cells stored as numbers | '
        'Description cells stored as numbers | Customer ID cells stored as numbers |')
    add('|---|---:|---:|---:|---:|')
    for s in SHEETS:
        nc = R['numeric_cells'][s]
        add(f'| `{s}` | {n(nc["Invoice"])} | {n(nc["StockCode"])} | {n(nc["Description"])} | '
            f'{n(nc["Customer ID"])} |')
    total_num_desc = sum(R['numeric_cells'][s]['Description'] for s in SHEETS)
    add('')
    add('Invoice numbers without a prefix and StockCodes made of digits only are stored as numbers; '
        'invoices with a prefix (`C...`, `A...`) and codes with letters (`85123A`, `POST`) are stored '
        f'as text. {n(total_num_desc)} Description cells are numbers too. All of them are written '
        'as text.')
    add('')

    # ------------------------------------------------------------ 2
    add('## 2. How the values were read and written (no cleaning)')
    add('')
    add('`pd.read_excel(..., dtype=object, engine="openpyxl", keep_default_na=False)`: every cell '
        'keeps the type Excel stored it with. `keep_default_na=False` stops pandas from turning '
        'cells whose text is `NA`, `NULL`, `None` etc. into blanks; only empty cells are blank.')
    add('')
    add('| Column | Stored in Excel as | Written to the CSV as |')
    add('|---|---|---|')
    add('| Invoice, StockCode | number (`489434`) or text (`C536379`, `85123A`) | text: a number '
        'becomes its digits, no `.0` is added; text is copied unchanged |')
    add('| Description | text (a few cells are numbers) | unchanged: no trimming, no case change |')
    add('| Quantity | whole number | digits, `-` sign kept |')
    add('| InvoiceDate | date and time | `yyyy-MM-dd HH:mm:ss` |')
    add('| Price | number | the same number in its shortest exact form (`2.55`; a whole number is '
        'written `18`, not `18.0`) |')
    add('| Customer ID | whole number, or empty | digits, or an empty field |')
    add('| Country | text | unchanged |')
    add('| empty cell | empty | empty field |')
    add('')
    add('Nothing else was done to the values: no filtering, no type fixes in the values, no new '
        'columns.')
    add('')

    # ------------------------------------------------------------ 3
    add('## 3. Overlap between the two sheets')
    add('')
    add(f'- `{first}` runs from {ts[first]["date_min"]} to {ov["first_end"]}; `{second}` runs from '
        f'{ov["second_start"]} to {ts[second]["date_max"]}. The periods overlap.')
    add(f'- Invoices in `{first}`: {n(ov["invoices_first"])}; in `{second}`: '
        f'{n(ov["invoices_second"])}; present in BOTH: **{n(len(ov["both"]))}** '
        f'({n(ov["rows_first"])} rows in the first sheet, {n(ov["rows_second"])} in the second).')
    add(f'- These invoices are dated {ov["date_min_1"]} to {ov["date_max_1"]} in the first sheet '
        f'and {ov["date_min_2"]} to {ov["date_max_2"]} in the second.')
    add(f'- Invoices of `{first}` dated on or after the first date of `{second}`: '
        f'{n(ov["late_in_first"])} '
        f'({"all" if ov["late_all_in_both"] else "NOT all"} of them are in both sheets). Invoices '
        f'of `{second}` dated on or before the last date of `{first}`: {n(ov["early_in_second"])} '
        f'({"all" if ov["early_all_in_both"] else "NOT all"} of them are in both sheets).')
    mism = ov['mismatches']
    add(f'- Copies compared line by line (all eight columns) per invoice: '
        f'**{n(len(ov["both"]) - len(mism))} of {n(len(ov["both"]))} invoices have identical '
        f'copies**, {n(len(mism))} mismatch. For {n(ov["same_order"])} of them the line order is '
        'the same too.')
    if mism:
        add(f'- **Mismatches ({len(mism)}):**')
        for m in mism[:50]:
            add(f'  - Invoice `{m["invoice"]}`: {n(m["rows_first"])} rows in `{first}`, '
                f'{n(m["rows_second"])} rows in `{second}`; {len(m["only_first"])} line(s) only in '
                f'the first sheet, {len(m["only_second"])} only in the second.')
            for r in m['only_first'][:3]:
                add(f'    - only in `{first}`: `{" | ".join(r)}`')
            for r in m['only_second'][:3]:
                add(f'    - only in `{second}`: `{" | ".join(r)}`')
        if len(mism) > 50:
            add(f'  - ... {len(mism) - 50} more not listed.')
    add(f'- Kept: the copy in `{first}`. Dropped: the {n(ov["rows_second"])} rows that `{second}` '
        'holds for these invoices (they are the copies verified above).')
    add(f'- No other duplicates were removed. Rows that are an exact repeat of another row of the '
        f'same invoice stay in place ({n(R["dup_first"])} such extra rows in `{first}`, '
        f'{n(R["dup_second"])} in `{second}`, counted before de-overlapping).')
    add(f'- Full data after this step: **{n(full_m["rows"])} rows**, {n(full_m["invoices"])} invoices, '
        f'{n(full_m["customers"])} identified customers, {full_m["date_min"]} to {full_m["date_max"]}.')
    add('')

    # ------------------------------------------------------------ 4
    add('## 4. How the sample was built')
    add('')
    share_full_pct = 100.0 * info['share_full']
    share_sample_pct = 100.0 * info['blank_rows_sample'] / len(rows)
    add(f'1. **Customers.** Population: every distinct non-blank Customer ID in the full data '
        f'({n(info["customers_total"])}), sorted as text. `random.Random({SEED}).sample(..., '
        f'{TARGET_CUSTOMERS})` drew **{n(len(R["selected"]))} customers** '
        f'({100 * TARGET_CUSTOMERS / info["customers_total"]:.2f}% of them). No filtering, '
        'no stratifying.')
    add(f'2. **Every row of each selected customer:** {n(info["customer_rows"])} rows, including '
        'cancellations, returns and zero-price rows (content table in section 7).')
    add(f'3. **Invoices without Customer ID.** In the full data, {n(info["blank_rows_full"])} of '
        f'{n(full_m["rows"])} rows have no Customer ID = {pct(share_full_pct)}. To get the same '
        f'share next to the {n(info["customer_rows"])} customer rows, p / (1 - p) x '
        f'{n(info["customer_rows"])} = **{num(info["need"])}** no-Customer-ID rows are needed. '
        f'All {n(info["blank_invoices_total"])} complete invoices without a Customer ID were '
        f'shuffled with `random.Random({SEED}).shuffle` and taken in that order until their rows '
        f'reached this number: **{n(len(R["chosen"]))} invoices, {n(info["blank_rows_sample"])} '
        'rows**. Every one of these invoices has the same chance of being drawn. Invoices with a '
        'Customer ID on some rows and none on others are not in this pool; there are '
        f'{n(len(info["mixed_invoices"]))} of them.')
    add(f'4. Share of no-Customer-ID rows in the sample: {n(info["blank_rows_sample"])} / '
        f'{n(len(rows))} = **{pct(share_sample_pct)}** (full data: {pct(share_full_pct)}; '
        f'difference {pp(share_sample_pct - share_full_pct)}).')
    add(f'5. Result: **{n(len(rows))} rows** = {n(info["customer_rows"])} customer rows + '
        f'{n(info["blank_rows_sample"])} rows from no-Customer-ID invoices. That is '
        f'{100 * len(rows) / full_m["rows"]:.2f}% of the full rows, '
        f'{100 * sample_m["invoices"] / full_m["invoices"]:.2f}% of its invoices and '
        f'{100 * TARGET_CUSTOMERS / info["customers_total"]:.2f}% of its customers.')
    add('')

    # ------------------------------------------------------------ 5
    add(f'## 5. Output file `{CSV_NAME}`')
    add('')
    add(f'- Columns: `{", ".join(OUTPUT_COLUMNS)}`.')
    add(f'- `Source_Row_ID` runs from 1 to {n(len(rows))}. Rows keep the order of the source '
        f'(sheet `{first}` in Excel row order, then the remaining rows of `{second}`).')
    add('- Encoding UTF-8 with BOM, line ends CRLF. A field is quoted only when it contains a '
        'comma, a double quote or a line break. Blank cells are empty fields.')
    add('- Leading and trailing spaces inside Description values are kept and are not quoted.')
    add(f'- SHA-256 of the CSV: `{R["csv_sha"]}` (the same on every run with the same input file).')
    add('')
    add('Content a cleaning step would normally change, kept on purpose (share of rows in brackets):')
    add('')
    add('| Content | Full data | Sample |')
    add('|---|---:|---:|')
    for key, v in R['uncleaned_full'].items():
        s = R['uncleaned_sample'][key]
        add(f'| {key} | {n(v)} ({pct(100 * v / full_m["rows"])}) | '
            f'{n(s)} ({pct(100 * s / sample_m["rows"])}) |')
    add('')

    # ------------------------------------------------------------ 6
    add('## 6. Validation: full data vs sample')
    add('')
    add(f'Flag rule: a percentage that differs by {FLAG_SHARE_PP:g} percentage points or more, or '
        f'an average/median that differs by {FLAG_AVERAGE_REL:.0%} or more, gets **FLAG**. A '
        'country share is also flagged when the sample share is less than half or more than double '
        'the full share. Flags are reported, not corrected: the sample was not adjusted to make '
        'any number match.')
    add('')
    flagged = []

    def note(label, full_text, sample_text, diff_text):
        flagged.append(f'{label}: full data {full_text}, sample {sample_text} ({diff_text})')

    add('| Metric | Full data | Sample | Difference (sample - full) | Flag |')
    add('|---|---:|---:|---:|---|')
    add(f'| Rows | {n(full_m["rows"])} | {n(sample_m["rows"])} | '
        f'{100 * sample_m["rows"] / full_m["rows"]:.2f}% of full | |')
    add(f'| Invoices (distinct) | {n(full_m["invoices"])} | {n(sample_m["invoices"])} | '
        f'{100 * sample_m["invoices"] / full_m["invoices"]:.2f}% of full | |')
    add(f'| Identified customers (distinct non-blank Customer ID) | {n(full_m["customers"])} | '
        f'{n(sample_m["customers"])} | '
        f'{100 * sample_m["customers"] / full_m["customers"]:.2f}% of full | |')
    gap = (f'sample starts {gap_text(sample_m["date_min"], full_m["date_min"])} later, ends '
           f'{gap_text(full_m["date_max"], sample_m["date_max"])} earlier')
    add(f'| Date range | {full_m["date_min"]} to {full_m["date_max"]} | {sample_m["date_min"]} to '
        f'{sample_m["date_max"]} | {gap} | |')
    for label, key in (('Lines per invoice: average', 'lines_mean'),
                       ('Lines per invoice: median', 'lines_median')):
        rel_diff = sample_m[key] / full_m[key] - 1.0
        add(f'| {label} | {num(full_m[key])} | {num(sample_m[key])} | {100 * rel_diff:+.2f}% | '
            f'{flag_average(full_m[key], sample_m[key])} |')
        if flag_average(full_m[key], sample_m[key]):
            note(label, num(full_m[key]), num(sample_m[key]), f'{100 * rel_diff:+.2f}%')
    for label, key in (('Repeat purchase rate', 'repeat_rate'),
                       ('% rows missing Customer ID', 'pct_no_id'),
                       ('% cancellation rows (Invoice starts with C)', 'pct_cancel'),
                       ('% rows with Price <= 0', 'pct_price_le0')):
        diff = sample_m[key] - full_m[key]
        add(f'| {label} | {pct(full_m[key])} | {pct(sample_m[key])} | {pp(diff)} | '
            f'{flag_share(diff)} |')
        if flag_share(diff):
            note(label, pct(full_m[key]), pct(sample_m[key]), pp(diff))
    add('')
    p = full_m['repeat_rate'] / 100.0
    margin = 1.96 * (p * (1.0 - p) / TARGET_CUSTOMERS) ** 0.5 * 100.0
    add(f'Definitions: lines per invoice = rows per distinct Invoice. Cancellation row = Invoice '
        'starts with `C`. Repeat purchase rate = identified customers with more than 1 distinct '
        'invoice among their non-cancelled rows with Quantity > 0 and Price > 0, divided by all '
        f'identified customers (full data: {n(full_m["repeat"])} of {n(full_m["customers"])}; '
        f'sample: {n(sample_m["repeat"])} of {n(sample_m["customers"])}). With {TARGET_CUSTOMERS} '
        'customers drawn at random, a customer-level rate can differ from the full data by about '
        f'+/-{margin:.1f} percentage points just by chance (95% range).')
    add('')
    add('Top 5 countries by share of rows in the full data, and the share of the same country in '
        'the sample:')
    add('')
    add('| # | Country | Full data | Sample | Difference | Sample / full | Customers in full '
        'data / selected | Flag |')
    add('|---:|---|---:|---:|---:|---:|---:|---|')
    cc_full, cc_sel = R['country_customers'], R['country_selected']
    for i, (country, share) in enumerate(full_m['top_countries'], 1):
        s = sample_m['country_shares'].get(country, 0.0)
        diff, fl = s - share, flag_country(share, s)
        add(f'| {i} | {country} | {pct(share)} | {pct(s)} | {pp(diff)} | {s / share:.2f}x | '
            f'{n(int(cc_full.get(country, 0)))} / {n(int(cc_sel.get(country, 0)))} | {fl} |')
        if fl:
            note(f'Share of rows, country {country}', pct(share), pct(s),
                 f'{pp(diff)}; the sample has {s / share:.2f}x the share of the full data; '
                 f'{int(cc_sel.get(country, 0))} of {int(cc_full.get(country, 0))} customers selected')
    add('')
    add('Top 5 countries in the sample itself: '
        + ', '.join(f'{c} {pct(s)}' for c, s in sample_m['top_countries']) + '.')
    add('')
    add(f'Why row shares can differ although customers were drawn at random: rows per customer are '
        f'very skewed. The 10 largest customers alone have {n(R["top10_rows"])} rows '
        f'({pct(100 * R["top10_rows"] / R["rows_identified"])} of all identified rows); '
        f'{R["top10_selected"]} of these 10 are in the sample. Row-level statistics of the sample '
        '(countries, lines) therefore depend on which large customers were drawn.')
    add('')
    if flagged:
        add('**Large differences between full data and sample:**')
        for item in flagged:
            add(f'- {item}')
    else:
        add('**No difference reaches the flag rule.**')
    add('')

    # ------------------------------------------------------------ 7
    add('## 7. Integrity checks and PASS/FAIL')
    add('')
    say = lambda ok: 'PASS' if ok else 'FAIL'  # noqa: E731
    add('| Check | Result |')
    add('|---|---|')
    add(f'| Every selected customer has the same row count in the sample as in the de-overlapped '
        f'full data ({n(len(R["selected"]))} customers compared) | **{say(R["customers_pass"])}** |')
    if R['customer_mismatches']:
        add('| Customers with different row counts (Customer ID: full data vs sample) | '
            + '; '.join(f'`{a}`: {n(b)} vs {n(c)}' for a, b, c in R['customer_mismatches'][:50])
            + ' |')
    add(f'| Every chosen no-Customer-ID invoice is complete in the sample '
        f'({n(len(R["chosen"]))} invoices compared) | **{say(R["invoices_pass"])}** |')
    if R['invoice_mismatches']:
        add('| Invoices that are not complete (Invoice: full data vs sample) | '
            + '; '.join(f'`{a}`: {n(b)} vs {n(c)}' for a, b, c in R['invoice_mismatches'][:50])
            + ' |')
    add(f'| The sample holds only rows of the full data, at most with the multiplicity the full '
        f'data has | **{say(R["subset_ok"])}** |')
    add(f'| The identified customers in the sample are exactly the {TARGET_CUSTOMERS} selected '
        f'ones | **{say(R["customers_ok"])}** |')
    add(f'| CSV read back: header, `Source_Row_ID` 1..{n(len(rows))} and every field identical to '
        f'the text that was written | **{say(R["header_ok"] and R["ids_ok"] and R["roundtrip_ok"])}** |')
    add(f'| CSV starts with the UTF-8 BOM | **{say(R["bom_ok"])}** |')
    add(f'| Input Excel file unchanged (same SHA-256 before and after) | '
        f'**{say(R["unchanged_ok"])}** |')
    add(f'| Cancellations, returns and zero-price rows of the selections are all in the sample '
        f'(table below) | **{say(R["content_ok"])}** |')
    add('')
    add('Rows kept for the selected customers and for the chosen invoices (full data vs sample):')
    add('')
    add('| Content | Selected customers: full data | Selected customers: sample | Chosen invoices: '
        'full data | Chosen invoices: sample | Result |')
    add('|---|---:|---:|---:|---:|---|')
    for r in R['content_rows']:
        add('| ' + ' | '.join(r) + ' |')
    add('')
    add(f'**{"PASS" if R["all_pass"] else "FAIL"}**: '
        + ('all checks above passed.' if R['all_pass']
           else 'at least one check above failed. Do not use the sample until this is resolved.'))
    add('')

    # ------------------------------------------------------------ 8
    add('## 8. Reproducing the sample')
    add('')
    add('```')
    add('python make_sample.py                # default input and output')
    add('python make_sample.py --no-cache    # read the Excel again instead of the temp cache')
    add('```')
    add('')
    add(f'- Python {sys.version.split()[0]}, pandas {pd.__version__}, openpyxl '
        f'{openpyxl.__version__}.')
    if R['cache_path'] is None:
        source = 'the Excel file (read in this run)'
    else:
        source = f'the temp cache `{R["cache_path"]}`, created by an earlier run from an Excel '
        source += 'file with the same SHA-256'
    add(f'- Data source of this run: {source}.')
    add('- Random draws: two separate generators, both `random.Random(42)`: '
        f'`sample(customers sorted as text, {TARGET_CUSTOMERS})` and '
        '`shuffle(invoices without Customer ID sorted as text)`.')
    add('- The selection depends on nothing but the input file and the seed; running the script '
        'again gives byte-identical outputs.')
    add('')
    path.write_text('\n'.join(L) + '\n', encoding='utf-8')


if __name__ == '__main__':
    sys.exit(main())
