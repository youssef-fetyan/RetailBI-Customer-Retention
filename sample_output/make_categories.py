#!/usr/bin/env python3
"""
make_categories.py
===================

Derive one product category per StockCode from its Description (the raw data has no
category column).

Input  : Raw_InvoiceLines.csv   (opened read-only, never modified)
Output : Product_Category.csv   one row per StockCode with the columns
                                 StockCode, Description, Derived_Category, Matched_Keyword
         category_report.md     products and sales lines per category, % in "Other",
                                 15 random examples (seed 42) per category

Rules
-----
1. StockCode is trimmed and upper-cased; raw spellings that differ only by case or by
   spaces share one row.
2. Description is the code's most frequent non-empty description among its rows with
   Price > 0 (a tie goes to the alphabetically first). A code without such a row gets an
   empty description.
3. The category is the first rule that matches:
     a. code in NON_MERCHANDISE_CODES  -> Non-Merchandise
        code starting with GIFT        -> Gift Vouchers
     b. PHRASE_RULES, in order
     c. WORD_RULES, in order
     d. nothing matches                -> Other
   Words and phrases only match as whole words: a word is a run of letters, so POT can
   never match SPOTTY and RING can never match COLOURING. Plurals are listed explicitly.

Usage
-----
    python make_categories.py                        # default paths (next to this script)
    python make_categories.py --input FILE --out DIR
"""

import argparse
import csv
import hashlib
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

SEED = 42
EXAMPLES_PER_CATEGORY = 15
INPUT_NAME = 'Raw_InvoiceLines.csv'
OUTPUT_NAME = 'Product_Category.csv'
REPORT_NAME = 'category_report.md'
OUTPUT_COLUMNS = ['StockCode', 'Description', 'Derived_Category', 'Matched_Keyword']

OTHER = 'Other'
NON_MERCHANDISE = 'Non-Merchandise'
GIFT_VOUCHERS = 'Gift Vouchers'

CHRISTMAS = 'Christmas & Seasonal'
GARDEN = 'Garden & Outdoor'
CRAFT = 'Craft & Sewing'
BAGS = 'Bags & Fashion Accessories'
TOYS = 'Toys, Kids & Baby'
PARTY = 'Cards, Gift Wrap & Party'
STATIONERY = 'Stationery & Art Supplies'
KITCHEN = 'Kitchen & Baking'
LIGHTING = 'Candles & Lighting'
FRAMES = 'Photo Frames'
CLOCKS = 'Clocks & Mirrors'
COMFORT = 'Home Comfort & Bedding'
BATH = 'Bath & Personal Care'
JEWELLERY = 'Jewellery & Hair Accessories'
STORAGE = 'Storage & Organisation'
DECOR = 'Home Decor & Accessories'

# Stock codes that are not products: postage, manual entries, carriage, discount, samples,
# bad-debt adjustment, bank and Amazon fees, stock adjustments, commission, match pads,
# a test item.
NON_MERCHANDISE_CODES = {
    'POST', 'DOT', 'M', 'C2', 'C3', 'D', 'S', 'B', 'BANK CHARGES', 'AMAZONFEE',
    'ADJUST', 'ADJUST2', 'CRUK', 'PADS', 'TEST001',
}
GIFT_VOUCHER_CODE_PREFIX = 'GIFT'

# Phrases and unambiguous single words. Checked before WORD_RULES because they have to
# override the general words (e.g. "PAPER CUP CAKE CASE" is baking, not party ware).
PHRASE_RULES = [
    # must stay first: a flannel is never kitchenware or party ware, whatever else the
    # description says ("FAIRY CAKE FLANNEL", "PARTY TIME DESIGN FLANNEL")
    (BATH, ['FLANNEL', 'FLANNELS']),
    (GARDEN, ['HERB MARKER', 'SEED ENVELOPES', 'HAMMOCK']),
    (COMFORT, ['HOT WATER BOTTLE', 'HAND WARMER', 'FELTCRAFT CUSHION']),
    (CRAFT, ['IRON ON', 'PIN CUSHION', 'CARD KIT', 'PURSE KIT', 'HANDBAG KIT',
             'TAPE MEASURE', 'MEASURING TAPE']),
    (LIGHTING, ['CANDLE', 'CANDLES', 'CANDLEHOLDER', 'CANDLEPOT', 'BURNER']),
    (BATH, ['FIRST AID', 'SOAP DISH']),
    # KIT CARDS keeps "3D KIT CARDS FOR KIDS" here instead of in the greeting cards
    (TOYS, ['PADDED MOBILE', 'SOFT MOBILE', 'SOFT TOY', 'SWIRLY MARBLES', 'CARD GAME',
            'PLAYING CARDS', 'SNAP CARDS', 'DRAWING SLATE', 'SPINNING TOPS',
            'SNAKES LADDERS', 'KIT CARDS']),
    (JEWELLERY, ['HAIRBAND', 'HAIRBANDS', 'HAIR SLIDE', 'HAIR SLIDES', 'HAIR CLIP',
                 'HAIR CLIPS', 'HAIR COMB', 'HAIR BAND', 'HAIR BANDS', 'HAIR GRIP',
                 'HAIR GRIPS']),
    (DECOR, ['METAL SIGN', 'BLACK BOARD', 'MEMO BOARD', 'MEMOBOARD', 'BLOCK WORD',
             'CARD HOLDER', 'FRIDGE MAGNET', 'FRIDGE MAGNETS', 'DOOR MAT', 'DRAWER KNOB',
             'COTTAGE GARDEN', 'MONEY BANK', 'PIGGY BANK', 'MONEY BOX']),
    (BAGS, ['LUGGAGE TAG', 'LUGGAGE TAGS', 'KEY RING', 'KEYRING', 'KEYRINGS']),
    (STATIONERY, ['WRITING SET', 'STAMP SET', 'MESSAGE CARDS', 'ADDRESS BOOK', 'MEMO PAD',
                  'EXERCISE BOOKS', 'PURSE NOTEBOOK']),
    (KITCHEN, ['NAPKIN RING', 'NAPKIN RINGS', 'NAPKIN CHARMS', 'NAPKIN BOX', 'EGG CUP',
               'EGG COSY', 'EGG HOLDER', 'MINI CASES', 'CHOPPING BOARD', 'FOOD COVER',
               'BREAKFAST SET', 'PAPER CUP CAKE', 'BOTTLE OPENER', 'SPICE TINS',
               'MEASURING SPOONS', 'MEASURING JUG', 'PASTRY BRUSH', 'TABLE CLOTH']),
    (PARTY, ['GIFT TAPE', 'GIFT BOX', 'GIFT BOXES', 'GIFT BAG', 'PAPER PLATE',
             'PAPER PLATES', 'PAPER CUPS', 'PAPER CHAIN', 'PARTY BAG', 'PARTY BAGS',
             'COCKTAIL PARASOLS']),
    (LIGHTING, ['T LIGHT', 'T LIGHTS', 'T LITE', 'TEA LIGHTS', 'NIGHT LIGHT']),
    (FRAMES, ['PHOTO CUBE']),
]

# Single words by category. The first category with a word in the description wins, so the
# order matters. TOYS appears twice: toy words come early, child words after KITCHEN so that
# children's aprons and cookie cutters stay kitchenware.
WORD_RULES = [
    (CHRISTMAS, ['CHRISTMAS', 'XMAS', 'EASTER', 'ADVENT', 'SANTA', 'BAUBLES', 'REINDEER',
                 'NOEL']),
    (GARDEN, ['GARDEN', 'GARDENERS', 'GARDENING', 'WATERING', 'PLANTER', 'PLANTERS',
              'PLANT', 'BARBECUE']),
    (CRAFT, ['SEWING', 'KNITTING', 'CROCHET', 'RIBBON', 'RIBBONS', 'SCISSORS']),
    (BAGS, ['BAG', 'SHOPPER', 'BACKPACK', 'RUCKSACK', 'PURSE', 'WALLET', 'UMBRELLA',
            'HANDBAG', 'PARASOL', 'SCARF', 'HAT', 'FOB', 'PASSPORT', 'PONCHO']),
    (TOYS, ['TOY', 'DOLL', 'JIGSAW', 'GAME', 'GAMES', 'HARMONICA', 'DOMINOES', 'BUBBLES',
            'GLIDERS', 'SKITTLES', 'BINGO', 'SKIPPING', 'PLAYHOUSE', 'TATTOOS', 'LUDO']),
    # CARD/CARDS are greeting cards here: card games, card holders, travel card wallets,
    # card-making kits and Christmas cards are already caught by earlier rules
    (PARTY, ['BUNTING', 'WRAP', 'PARTY', 'BIRTHDAY', 'GREETING', 'BADGES', 'CONFETTI',
             'BALLOON', 'BALLOONS', 'NAPKINS', 'NAPKIN', 'DOILIES', 'TAGS', 'STRAWS',
             'CARD', 'CARDS']),
    (STATIONERY, ['PEN', 'PENS', 'PENCIL', 'PENCILS', 'NOTEBOOK', 'NOTEBOOKS', 'NOTEPAD',
                  'ERASERS', 'ENVELOPE', 'CALENDAR', 'TAPE', 'RULER', 'STATIONERY',
                  'CRAYONS', 'COLOURING', 'CLAY', 'STICKER', 'STICKERS', 'PAINT', 'STENCIL',
                  'CALCULATOR', 'CHALK', 'JOURNAL']),
    (KITCHEN, ['CAKE', 'CAKES', 'CAKESTAND', 'BAKING', 'COOKIE', 'JAM', 'JELLY', 'CUTLERY',
               'MUG', 'MUGS', 'TEACUP', 'TEAPOT', 'TEA', 'SAUCER', 'PLATE', 'BOWL', 'BOWLS',
               'JUG', 'TRAY', 'TRAYS', 'RECIPE', 'APRON', 'OVEN', 'TABLECLOTH', 'PICNIC',
               'POPCORN', 'KITCHEN', 'BISCUIT', 'BISCUITS', 'COASTER', 'COASTERS', 'TUMBLER',
               'CUP', 'CUPS', 'PAN', 'DISH', 'DISHES', 'BIN', 'BREAD', 'SPOON', 'LUNCH',
               'SNACK', 'FOOD', 'PLACEMAT', 'PLACEMATS', 'BEAKER', 'BEAKERS', 'LOLLY']),
    (TOYS, ['BIB', 'CHILD', 'KIDS', 'NURSERY', 'BABY', 'FELTCRAFT']),
    (LIGHTING, ['LIGHTS', 'LIGHT', 'LANTERN', 'LAMP', 'LED', 'NIGHTLIGHT', 'TEALIGHT',
                'TLIGHT', 'MATCHES']),
    (FRAMES, ['FRAME', 'FRAMES']),
    (CLOCKS, ['CLOCK', 'MIRROR']),
    (COMFORT, ['CUSHION', 'CUSHIONS', 'THROW', 'BLANKET', 'QUILT', 'CURTAIN', 'HOTTIE']),
    (BATH, ['BATH', 'PLASTERS', 'TISSUES']),
    (JEWELLERY, ['NECKLACE', 'BRACELET', 'EARRING', 'EARRINGS', 'BROOCH', 'JEWELLERY']),
    (STORAGE, ['STORAGE', 'BOX', 'BOXES', 'TIN', 'TINS', 'BASKET', 'BASKETS', 'DRAWER',
               'DRAWERS', 'CABINET', 'CHEST', 'CHESTS', 'ORGANISER', 'RACK', 'SHELF', 'HOOK',
               'HANGER', 'HANGERS', 'CRATE', 'CRATES', 'POT', 'STAND', 'HOLDER', 'CASE']),
    (DECOR, ['SIGN', 'DOORMAT', 'DOORSTOP', 'CHALKBOARD', 'WALL', 'DECORATION', 'GARLAND',
             'WREATH', 'HANGING', 'HEART', 'HEARTS', 'PICTURE', 'MAGNET', 'MAGNETS',
             'MOBILE', 'BELL', 'BELLS', 'LETTERS', 'FAN', 'PEG', 'PEGS', 'LAUNDRY', 'BRUSH',
             'WICKER', 'GLOVES', 'ORNAMENT', 'ORNAMENTS']),
]

_WORD = re.compile(r'[A-Z]+')


def classify(description):
    """Return (category, matched keyword) for a description; first matching rule wins."""
    tokens = _WORD.findall(description.upper())
    padded = ' ' + ' '.join(tokens) + ' '
    for category, phrases in PHRASE_RULES:
        for phrase in phrases:
            if ' ' + phrase + ' ' in padded:
                return category, phrase
    present = set(tokens)
    for category, words in WORD_RULES:
        for word in words:
            if word in present:
                return category, word
    return OTHER, ''


def categorise(code, description):
    if code in NON_MERCHANDISE_CODES:
        return NON_MERCHANDISE, ''
    if code.startswith(GIFT_VOUCHER_CODE_PREFIX):
        return GIFT_VOUCHERS, ''
    return classify(description)


def most_frequent_description(rows):
    """rows = [(description, price), ...] of one code; most frequent non-empty one, Price > 0."""
    counts = Counter(description for description, price in rows if price > 0 and description != '')
    if not counts:
        return ''
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[0][0]


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def read_csv(path):
    with open(path, 'r', encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def write_csv(path, rows):
    """UTF-8 with BOM, CRLF line ends, quoting only for fields with comma, quote or line break."""
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f, quoting=csv.QUOTE_MINIMAL, lineterminator='\r\n')
        writer.writerow(OUTPUT_COLUMNS)
        writer.writerows(rows)


def cell(text):
    """Text for a Markdown table cell."""
    return text.strip().replace('|', '\\|')


def n(x):
    return f'{x:,}'


def parse_args():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description='Derive product categories from descriptions.')
    parser.add_argument('--input', default=str(here / INPUT_NAME), help='Raw_InvoiceLines.csv')
    parser.add_argument('--out', default=str(here),
                        help='output folder (default: the folder of this script)')
    return parser.parse_args()


def main():
    args = parse_args()
    raw_path = Path(args.input).resolve()
    out_dir = Path(args.out).resolve()
    if not raw_path.is_file():
        sys.exit(f'Input file not found: {raw_path}')
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path, report_path = out_dir / OUTPUT_NAME, out_dir / REPORT_NAME
    sha_before = file_sha256(raw_path)

    # ---- read the raw lines (read-only)
    header, rows = read_csv(raw_path)
    col = {name: i for i, name in enumerate(header)}
    needed = ('Invoice', 'StockCode', 'Description', 'Quantity', 'Price')
    missing = [c for c in needed if c not in col]
    if missing:
        sys.exit(f'{raw_path.name} lacks the columns {missing}')
    raw_spellings = set()
    per_code = defaultdict(list)        # code -> [(description, price), ...]
    sales_lines = Counter()             # code -> number of sales lines
    for row in rows:
        code = row[col['StockCode']].strip().upper()
        description, price = row[col['Description']], float(row[col['Price']])
        raw_spellings.add(row[col['StockCode']])
        per_code[code].append((description, price))
        if float(row[col['Quantity']]) > 0 and price > 0 and not row[col['Invoice']].startswith('C'):
            sales_lines[code] += 1

    # ---- one row per code
    lookup = []
    for code in sorted(per_code):
        description = most_frequent_description(per_code[code])
        category, keyword = categorise(code, description)
        lookup.append((code, description, category, keyword))

    # ---- write and read back the lookup
    write_csv(csv_path, lookup)
    out_header, out_rows = read_csv(csv_path)
    written_ok = out_header == OUTPUT_COLUMNS and [tuple(r) for r in out_rows] == lookup
    bom_ok = csv_path.read_bytes()[:3] == b'\xef\xbb\xbf'
    unchanged_ok = file_sha256(raw_path) == sha_before

    # ---- statistics
    products = Counter(category for _, _, category, _ in lookup)
    lines = Counter()
    for code, _, category, _ in lookup:
        lines[category] += sales_lines[code]
    total_lines = sum(lines.values())
    members = defaultdict(list)
    for row in lookup:
        members[row[2]].append(row)
    no_description = sum(1 for _, d, _, _ in lookup if d == '')
    other_no_description = sum(1 for _, d, c, _ in lookup if c == OTHER and d == '')

    report_order = sorted((c for c in products if c not in (NON_MERCHANDISE, GIFT_VOUCHERS, OTHER)),
                          key=lambda c: (-lines[c], c)) + [NON_MERCHANDISE, GIFT_VOUCHERS, OTHER]
    report_order = [c for c in report_order if products[c]]

    L = []
    add = L.append
    add('# Product category report')
    add('')
    add(f'`{OUTPUT_NAME}` was derived from `{raw_path.name}` ({n(len(rows))} rows, opened '
        f'read-only, SHA-256 unchanged: `{sha_before}`). It has **{n(len(lookup))} rows**, one '
        f'per trimmed, upper-cased StockCode ({n(len(raw_spellings))} raw spellings), with the '
        f'columns `{", ".join(OUTPUT_COLUMNS)}`.')
    add('')
    add('## How a category is derived')
    add('')
    add('- Description of a code: its most frequent non-empty description among rows with '
        'Price > 0 (a tie goes to the alphabetically first). '
        f'{n(no_description)} codes have no such row and got an empty description.')
    add('- Category, first match wins: non-merchandise codes, then codes starting with `GIFT` '
        '(Gift Vouchers), then the phrase rules, then the word rules, both in a fixed order; '
        'no match goes to Other. Words match as whole words only. Every rule is listed in '
        '`make_categories.py` (`PHRASE_RULES`, `WORD_RULES`).')
    add(f'- Non-merchandise codes ({len(NON_MERCHANDISE_CODES)}): '
        + ', '.join(f'`{c}`' for c in sorted(NON_MERCHANDISE_CODES)) + '.')
    add('- Sales line: Quantity > 0, Price > 0, not a cancellation. '
        f'{raw_path.name} has {n(total_lines)} sales lines.')
    add('')
    add('## Products and sales lines per category')
    add('')
    add('| Category | Products | Sales lines | Share of sales lines |')
    add('|---|---:|---:|---:|')
    for category in report_order:
        add(f'| {category} | {n(products[category])} | {n(lines[category])} | '
            f'{100 * lines[category] / total_lines:.2f}% |')
    add(f'| **Total** | **{n(len(lookup))}** | **{n(total_lines)}** | **100.00%** |')
    add('')
    add(f'**Other: {100 * lines[OTHER] / total_lines:.2f}% of sales lines** '
        f'({n(lines[OTHER])} of {n(total_lines)}; {n(products[OTHER])} products): '
        f'{n(products[OTHER] - other_no_description)} products whose description matched no rule '
        f'and {n(other_no_description)} products without a description (0 sales lines).')
    add('')
    add(f'## Examples: {EXAMPLES_PER_CATEGORY} random products per category (seed {SEED})')
    add('')
    add(f'Drawn with `random.Random({SEED}).sample` from the products of the category, sorted '
        'by StockCode. "Matched keyword" is the rule that decided the category (empty for '
        'Non-Merchandise, Gift Vouchers and Other).')
    add('')
    for category in report_order:
        chosen = random.Random(SEED).sample(members[category], min(EXAMPLES_PER_CATEGORY, len(members[category])))
        add(f'### {category} ({n(products[category])} products, {n(lines[category])} sales lines)')
        add('')
        add('| StockCode | Description | Matched keyword | Sales lines |')
        add('|---|---|---|---:|')
        for code, description, _, keyword in chosen:
            description_cell = cell(description) or ' '
            keyword_cell = cell(keyword) or ' '
            add(f'| {cell(code)} | {description_cell} | {keyword_cell} | '
                f'{n(sales_lines[code])} |')
        add('')
    add('## Checks')
    add('')
    add('| Check | Result |')
    add('|---|---|')
    add(f'| {OUTPUT_NAME} read back: header and every field identical to what was written | '
        f'{"PASS" if written_ok else "FAIL"} |')
    add(f'| {OUTPUT_NAME} starts with the UTF-8 BOM | {"PASS" if bom_ok else "FAIL"} |')
    add(f'| {raw_path.name} unchanged (same SHA-256 before and after) | '
        f'{"PASS" if unchanged_ok else "FAIL"} |')
    add(f'| One row per trimmed, upper-cased StockCode | '
        f'{"PASS" if len(set(r[0] for r in lookup)) == len(lookup) else "FAIL"} |')
    add('')
    add('Reproduce with `python make_categories.py`. The output is byte-identical on every run.')
    add('')
    report_path.write_text('\n'.join(L) + '\n', encoding='utf-8')

    ok = written_ok and bom_ok and unchanged_ok
    print(f'{OUTPUT_NAME}: {len(lookup):,} rows, {len(products)} categories; Other '
          f'{100 * lines[OTHER] / total_lines:.2f}% of {total_lines:,} sales lines; '
          f'{"PASS" if ok else "FAIL"}; wrote {REPORT_NAME}')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
