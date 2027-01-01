"""Read figures out of the filings and write data/facts.csv, data/comparatives.csv, data/sources.csv.

Usage: python scripts/extract_facts.py RAW_DIR
RAW_DIR holds the text of each filing, one page per form feed (pdftotext -layout), or OCR text
for scanned filings. Every row keeps the PDF page it came from. Lines are matched by label, never
by position, and scripts/verify_facts.py then proves the totals add up.
"""
import csv, re, sys
from pathlib import Path

RAW = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("raw")
OUT = Path(__file__).resolve().parents[1] / "data"
NICE = "https://assets.nicepagecdn.com/d6226150/6621840/files/"
AGT = "https://www.agthia.com/sites/default/files/2026-04/FY%20{}%20-%20Audited%20Financial%20Statements_EN.pdf"
ALM = "https://almmedia.almarai.com/FinancialReports/Annual_Report_{}.pdf"
TSN = "https://s203.q4cdn.com/483587180/files/"

# id, company, fiscal year, title, url, auditor-report date, text file
SOURCES = [
    ("MAW21", "mawashi", 2021, "Al Mawashi audited financial statements FY2021", NICE + "yearly10Mar2022En.pdf", "2022-03-10"),
    ("MAW22", "mawashi", 2022, "Al Mawashi audited financial statements FY2022", NICE + "yearly14Mar2023En.pdf", "2023-03-13"),
    ("MAW23", "mawashi", 2023, "Al Mawashi audited financial statements FY2023", NICE + "yearly19Feb2024En.pdf", "2024-02-19"),
    ("MAW24", "mawashi", 2024, "Al Mawashi audited financial statements FY2024", NICE + "yearly27mar2025en.pdf", "2025-03-26"),
    ("MAW25", "mawashi", 2025, "Al Mawashi audited financial statements FY2025", NICE + "yearly30mar2026En.pdf", "2026-03-29"),
    ("ALM21", "almarai", 2021, "Almarai Annual Report 2021", ALM.format("2021_EN419202633426AM"), "2022-01-23"),
    ("ALM22", "almarai", 2022, "Almarai Annual Report 2022", ALM.format("2022_EN419202633316AM"), "2023-01-22"),
    ("ALM23", "almarai", 2023, "Almarai Annual Report 2023", ALM.format("2023_EN419202633156AM"), "2024-01-21"),
    ("ALM24", "almarai", 2024, "Almarai Annual Report 2024", ALM.format("2024_EN418202680525AM"), "2025-01-19"),
    ("ALM25", "almarai", 2025, "Almarai Integrated Annual Report 2025", ALM.format("2025_EN419202633053AM"), "2026-01-19"),
    ("AGT21", "agthia", 2021, "Agthia Group audited financial statements FY2021", AGT.format(2021), "2022-03-07"),
    ("AGT22", "agthia", 2022, "Agthia Group audited financial statements FY2022", AGT.format(2022), "2023-03-07"),
    ("AGT24", "agthia", 2024, "Agthia Group audited financial statements FY2024", AGT.format(2024), "2025-02-26"),
    ("AGT25", "agthia", 2025, "Agthia Group audited financial statements FY2025", AGT.format(2025), "2026-03-03"),
    ("TSN22", "tyson", 2022, "Tyson Foods Form 10-K FY2022", TSN + "doc_financials/2022/q4/TSN-2022-10K-FINAL.pdf", ""),
    ("TSN23", "tyson", 2023, "Tyson Foods Form 10-K FY2023", TSN + "doc_financials/annual/2023/tsn-2023-10k-final.pdf", ""),
    ("TSN25", "tyson", 2025, "Tyson Foods Form 10-K FY2025", TSN + "doc_financials/2025/ar/TSN-FY25-10K.pdf", ""),
    ("TSN26", "tyson", 2026, "Tyson Foods Form 10-K FY2026", TSN + "doc_downloads/2026/Nov/TSN-2026-10K-11.pdf", "2026-11-16"),
    ("ENR00", "enron", 2000, "Enron Corp. Form 10-K FY2000, filed 2 April 2001 (US Department of Justice trial exhibit 4636)", "https://www.justice.gov/archive/enron/exhibit/03-28-p1/BBC-0001/OCR/4636.001.TXT", "2001-02-23"),
]
DIRS = {"mawashi": "mawashi/img", "almarai": "almarai", "agthia": "agthia", "tyson": "tyson"}
STEM = {"almarai": "ar", "agthia": "fs", "tyson": "fy"}
SCALE = {"mawashi": 1, "almarai": 1000, "agthia": 1000, "tyson": 1_000_000}
NUM = re.compile(r"[\(\{]?-?\$?\d{1,3}(?:,\d{3})+[\)\}]?|\(\d+\)|(?<![\w,.])\d{1,4}(?![\w,.%])|(?<= )[-–—](?= |$)")


def page_text(company, fy, page):
    d = RAW / DIRS[company]
    if company == "mawashi":
        # OCR reads a leading 5 as "$" on these scans; the filings never print a dollar sign.
        return (d / f"{fy}-{page:02d}.txt").read_text().replace("$", "5")
    f = d / f"{STEM[company]}{fy}.txt"
    return f.read_text().split("\f")[page - 1]


def nums(line):
    out = []
    for m in NUM.finditer(line.replace("$", " ")):
        t = m.group()
        if t in "-–—":
            out.append(0.0); continue
        v = float(re.sub(r"[^\d]", "", t))
        out.append(-v if t[0] in "({" or t[-1] in ")}" else v)
    return out


def find(company, fy, page, label, nth=0, cols=2):
    lines = [re.sub(r"\s+", " ", l).strip() for l in page_text(company, fy, page).splitlines()]
    hits = [l for l in lines if re.match(label, l, re.I)]
    if len(hits) <= nth:
        raise LookupError(f"{company} {fy} p{page}: {label!r}")
    n = nums(re.sub(label, "", hits[nth], count=1, flags=re.I))
    if len(n) < cols:
        raise LookupError(f"{company} {fy} p{page}: too few numbers in {hits[nth]!r}")
    return n[-cols], n[-cols + 1]


facts, comps = {}, {}


def put(company, src, fy, item, parts, pages, note=""):
    """parts: list of (current, prior); summed. Costs are stored as positive numbers."""
    k = SCALE[company]
    pg = "; ".join(f"PDF p.{p}" for p in dict.fromkeys(pages))
    facts[(company, fy, item)] = (sum(p[0] for p in parts) * k, src, pg, note)
    comps[(company, fy - 1, item)] = (sum(p[1] for p in parts) * k, src, pg, note)


def grab(company, src, fy, spec, cols_by_page=None):
    for item, entries, note in spec:
        parts, pages = [], []
        for e in entries:
            page, label, sign = e[0], e[1], e[2]
            nth = e[3] if len(e) > 3 else 0
            a, b = find(company, fy, page, label, nth, (cols_by_page or {}).get(page, 2))
            if sign == "abs":
                a, b = abs(a), abs(b)
            parts.append((a * (-1 if sign == "neg" else 1), b * (-1 if sign == "neg" else 1)))
            pages.append(page)
        put(company, src, fy, item, parts, pages, note)


LEASE = "Includes lease liabilities (IFRS 16)"
# ---------------------------------------------------------------- Al Mawashi
for fy, (b, i, c, d, dl) in {2021: (8, 9, 12, 38, None), 2022: (8, 9, 12, 39, None), 2023: (8, 9, 12, 39, None),
                             2024: (8, 9, 12, 40, None), 2025: (9, 10, 13, 43, None)}.items():
    s = f"MAW{fy % 100}"
    spec = [
        ("revenue", [(i, "Operating revenue", "abs")], ""),
        ("cogs", [(i, "Operating costs", "abs")], "Reported as operating costs; includes depreciation"),
        ("gross_profit", [(i, "Gross profit", "raw")], "As printed"),
        ("sga", [(i, "Marketing expenses", "abs"), (i, "General and administrative", "abs")], "Marketing + general and administrative"),
        ("ebit", [(i, r"Operating (\(?loss[\)\}]?)?( / )?\(?(profit|loss)?\)?( / )?\(?(profit|loss)?\)?(?= [\(\d])", "raw")], "Operating profit as reported"),
        ("finance_cost", [(i, "Finance costs", "abs")], ""),
        ("cfo", [(c, r"Net cash flows .*operating activities", "raw")], ""),
        ("capex", [(c, "Purchase of property", "abs")], "Property, plant and equipment"),
        ("dep_total", [(c, "Depreciation", "abs")], "Includes right-of-use depreciation"),
        ("ppe", [(b, "Property, plant and equipment", "abs")], "Excludes right-of-use assets"),
        ("inventories", [(b, "Inventories", "abs")], ""),
        ("receivables", [(b, "Trade and other receivables", "abs")], "Trade and other receivables"),
        ("cash", [(b, "Cash and cash equivalents", "abs")], ""),
        ("total_assets", [(b, "Total assets", "abs")], ""),
        ("long_term_debt", [(b, "Bank borrowing", "abs", 0), (b, "Lease liabilities .{1,3}non-current", "abs")], LEASE),
        ("short_term_debt", [(b, "Bank borrowing", "abs", 1), (b, "Bank overdraft", "abs"), (b, "Lease liabilities .{1,3}current", "abs")], "Includes overdraft and lease liabilities"),
        ("total_liabilities", [(b, "Total liabilities", "abs", 0)], ""),
        ("retained_earnings", [(b, "Accumulated losses", "raw")], "Accumulated losses"),
        ("equity", [(b, "(Total|Net) equity", "abs", 0)], ""),
        ("net_income", [(c, r"\(?(Loss|Profit)\)?( / ?\(?(profit|loss)\)?)? for the year", "raw")], ""),
    ]
    grab("mawashi", s, fy, spec)
# ---------------------------------------------------------------- Almarai
alm = {2021: (125, 125, 125, 126, 129, 129, 129, 176), 2022: (131, 131, 131, 132, 135, 135, 135, 180),
       2023: (133, 133, 133, 134, 137, 137, 137, 180), 2024: (140, 140, 140, 141, 144, 144, 144, 189),
       2025: (156, 157, 158, 159, 164, 165, 166, 204)}
for fy, (a, e, l, i, c, cw, cf, n) in alm.items():
    one = a == l
    grab("almarai", f"ALM{fy % 100}", fy, [
        ("revenue", [(i, "Revenue", "abs")], ""), ("cogs", [(i, "Cost of Sales", "abs")], "Includes depreciation and biological-asset costs"),
        ("gross_profit", [(i, "Gross Profit", "raw")], "As printed"),
        ("sga", [(i, "Selling and Distribution", "abs"), (i, "General and Administration", "abs")], "Selling and distribution + general and administration"),
        ("ebit", [(i, "Operating Profit", "raw")], "Operating profit as reported"),
        ("net_income", [(i, "Profit for the year", "raw")], "Including non-controlling interests"),
        ("cfo", [(cw, r"Net Cash (Generated )?from Operating", "raw")], ""),
        ("capex", [(cw, "Additions to Property", "abs"), (cw, "Additions to Intangible", "abs"), (cw, "Additions to Biological", "abs"), (cw, "Proceeds from the Disposal of Biological", "neg")], "PP&E + intangibles + biological assets net of herd disposals"),
        ("interest_paid_fin", [(cf, "Finance Cost Paid", "abs"), (cf, "Interest Element of Lease", "abs")], "Interest classified as financing"),
        ("depreciation", [(c, "Depreciation of Property", "abs")], "PP&E only"),
        ("dep_total", [(c, "Depreciation of Property", "abs"), (c, "Amortisation of Long-term", "abs"), (c, "Depreciation of Right", "abs"), (c, "Amortisation of Intang", "abs"), (c, "Depreciation of Biological", "abs")], "All depreciation and amortisation including biological assets"),
        ("ppe", [(a, "Property, Plant and Equipment", "abs")], "Excludes right-of-use and biological assets"),
        ("inventories", [(a, "Inventories", "abs")], ""), ("receivables", [(a, "Trade Receivables", "abs")], "Trade receivables, prepayments and other receivables"),
        ("cash", [(a, "Cash and Cash Equivalents", "abs")], ""), ("total_assets", [(a, "TOTAL ASSETS", "abs")], ""),
        ("retained_earnings", [(e, "Retained Earnings", "raw")], ""), ("equity", [(e, "TOTAL EQUITY(?! AND)", "abs")], "Including non-controlling interests"),
        ("nci", [(e, "Non-Controlling Interest", "raw")], ""),
        ("long_term_debt", [(e, "Loans and Borrowings", "abs", 0), (e, "Lease Liabilities", "abs", 0)], LEASE),
        ("short_term_debt", [(l, "Bank Overdrafts", "abs"), (l, "Loans and Borrowings", "abs", 1 if one else 0), (l, "Lease Liabilities", "abs", 1 if one else 0)], "Includes overdraft and lease liabilities"),
        ("total_liabilities", [(l, "TOTAL LIABILITIES(?! AND)", "abs")], ""),
        ("finance_cost", [(n, r"(.*\| )?Interest and Finance Charges", "abs"), (n, r"(.*\| )?Interest on Lease Liabilities", "abs")], "Gross interest before income and capitalisation"),
    ])
# ---------------------------------------------------------------- Agthia (FY2023 file on the company site is cut off; see overrides)
for fy, (a, e, i, c, cf) in {2021: (13, 14, 15, 19, 20), 2022: (8, 9, 10, 14, 15), 2024: (9, 10, 11, 15, 16), 2025: (8, 9, 10, 14, 15)}.items():
    spec = [
        ("revenue", [(i, "Revenue", "abs")], ""), ("cogs", [(i, "Cost of sales", "abs")], ""),
        ("gross_profit", [(i, "Gross profit", "raw")], "As printed"),
        ("sga", [(i, "Selling and distribution", "abs"), (i, "General and administrative", "abs")], "Selling and distribution + general and administrative"),
        ("ebit", [(i, "Operating profit", "raw")], "Operating profit as reported"),
        ("finance_cost", [(i, "Finance expense", "abs")], "Finance expense as reported"),
        ("net_income", [(i, "Profit for the year", "raw")], "Including non-controlling interests"),
        ("cfo", [(c, r"Net cash (flows from|generated from) operating", "raw")], ""),
        ("capex", [(c, "(Payment for purchase|Acquisition) of property", "abs")], "Property, plant and equipment"),
        ("interest_paid_fin", [(cf, "Interest paid", "abs")], "Interest classified as financing"),
        ("depreciation", [(c, "Depreciation of property", "abs")], "PP&E only"),
        ("dep_total", [(c, "Depreciation of property", "abs"), (c, "Amortisation of right", "abs"), (c, "Amortisation of intang", "abs")], "Depreciation and amortisation"),
        ("ppe", [(a, "Property, plant and equipment", "abs")], "Excludes right-of-use assets"),
        ("inventories", [(a, "Inventories", "abs")], ""), ("receivables", [(a, "Trade and other receivables", "abs")], "Trade and other receivables"),
        ("cash", [(a, "Cash and bank balances", "abs")], "Includes fixed deposits"),
        ("current_assets", [(a, "Total current assets", "abs")], ""), ("total_assets", [(a, "Total assets", "abs")], "")]
    if fy in (2021, 2025):
        spec += [("retained_earnings", [(e, "Retained earnings", "raw")], ""), ("equity", [(e, "Total equity(?! and)", "abs")], "Including non-controlling interests"),
                 ("nci", [(e, "Non-controlling interests", "abs")], ""),
                 ("long_term_debt", [(e, "Bank borrowings", "abs", 0), (e, "Lease liabilities", "abs", 0)], LEASE),
                 ("short_term_debt", [(e, "Bank borrowings", "abs", 1), (e, "Lease liabilities", "abs", 1)], "Includes lease liabilities"),
                 ("current_liabilities", [(e, "Total current liabilities", "abs")], ""), ("total_liabilities", [(e, "Total liabilities", "abs")], "")]
    grab("agthia", f"AGT{fy % 100}", fy, spec)
# ---------------------------------------------------------------- Tyson
for fy, (i, b, c) in {2022: (46, 48, 50), 2023: (48, 50, 52), 2025: (45, 47, 49), 2026: (48, 50, 52)}.items():
    grab("tyson", f"TSN{fy % 100}", fy, [
        ("revenue", [(i, "Sales", "abs")], "Net of legal contingency accruals"), ("cogs", [(i, "Cost of Sales", "abs")], ""),
        ("gross_profit", [(i, "Gross Profit", "raw")], "As printed"),
        ("sga", [(i, "Selling, General", "abs")], ""), ("ebit", [(i, r"Operating Income( \(Loss\))?", "raw")], "Operating income as reported"),
        ("finance_cost", [(i, "Interest expense", "abs")], ""),
        ("net_income", [(i, r"Net Income( \(Loss\))?(?= [\$\(\d])", "raw")], "Including non-controlling interests"),
        ("cfo", [(c, "Cash Provided by Operating", "raw")], "Interest paid is inside operating cash flow (US GAAP)"),
        ("capex", [(c, "Additions to property", "abs")], "Property, plant and equipment"),
        ("depreciation", [(c, "Depreciation", "abs")], ""), ("dep_total", [(c, "Depreciation", "abs"), (c, "Amortization", "abs")], ""),
        ("receivables", [(b, "Accounts receivable, net", "abs")], "Trade receivables, net"), ("inventories", [(b, "Inventories", "abs")], ""),
        ("cash", [(b, "Cash and cash equivalents", "abs")], ""), ("current_assets", [(b, "Total Current Assets", "abs")], ""),
        ("ppe", [(b, "Net Property", "abs")], ""), ("total_assets", [(b, "Total Assets", "abs")], ""),
        ("short_term_debt", [(b, "Current debt", "abs")], "Excludes operating leases (US GAAP)"), ("long_term_debt", [(b, "Long-Term Debt", "abs")], "Excludes operating leases (US GAAP)"),
        ("current_liabilities", [(b, "Total Current Liabilities", "abs")], ""), ("retained_earnings", [(b, "Retained earnings", "raw")], ""),
        ("equity", [(b, "Total Shareholders.{1,2} Equity", "abs")], "Including non-controlling interests"), ("nci", [(b, "Noncontrolling Interests", "abs")], ""),
    ], {i: 3, c: 3})
    for d, y in ((facts, fy), (comps, fy - 1)):
        g = lambda k: d[("tyson", y, k)]
        d[("tyson", y, "total_liabilities")] = (g("total_assets")[0] - g("equity")[0], g("equity")[1], g("equity")[2], "Calculated: total assets less total equity (no subtotal printed)")
        d[("tyson", y, "interest_paid_fin")] = (0.0, g("cfo")[1], g("cfo")[2], "None: interest is already inside operating cash flow")

# ---------------------------------------------------------------- Subtotals that carry no label, and scanned pages read by eye
M = 1  # Mawashi values in KD
def o(company, src, fy, item, cur, prior, page, note=""):
    put(company, src, fy, item, [(cur, prior)], [page], note)

for fy, p, ca, cl, pca, pcl in [(2021, 8, 24188833, 8165346, 26305448, 18928505), (2022, 8, 20917007, 10913328, 24188833, 8165346),
                                (2023, 8, 18669478, 8293203, 20917007, 10913328), (2024, 8, 17272418, 16269909, 18669478, 8293203),
                                (2025, 9, 19803422, 18828885, 17272418, 16269909)]:
    o("mawashi", f"MAW{fy % 100}", fy, "current_assets", ca, pca, p, "Includes KD 4,909,058 vessel held for sale" if fy == 2025 else "")
    o("mawashi", f"MAW{fy % 100}", fy, "current_liabilities", cl, pcl, p)
for fy, p, a, b in [(2021, 38, 4119217, 3745470), (2022, 39, 3657444, 4119217), (2023, 39, 4307997, 3657444), (2024, 40, 4569013, 4307997), (2025, 43, 5564517, 4569013)]:
    o("mawashi", f"MAW{fy % 100}", fy, "depreciation", a, b, p, "PP&E only, note 7")
for fy, a, b, note in [(2021, 0, 0, "None: bank interest is inside operating cash flow in this report"), (2022, 0, 0, "None: bank interest is inside operating cash flow in this report"),
                       (2023, 820388, 718360, "Loan and overdraft interest classified as financing"), (2024, 624462, 820388, "Loan and overdraft interest classified as financing"), (2025, 957855, 624462, "Loan and overdraft interest classified as financing")]:
    o("mawashi", f"MAW{fy % 100}", fy, "interest_paid_fin", a, b, 13 if fy == 2025 else 12, note)
for fy, pa, pl, ca, cl, pca, pcl in [(2021, 125, 125, 7102185, 6624045, 7289457, 4675443), (2022, 131, 131, 8126308, 5083452, 7102185, 6624045),
                                     (2023, 133, 133, 11455071, 8186689, 8126512, 5083452), (2024, 140, 140, 8784170, 5838638, 11455071, 8186689),
                                     (2025, 156, 158, 9391608, 6392154, 8784170, 5838638)]:
    o("almarai", f"ALM{fy % 100}", fy, "current_assets", ca, pca, pa)
    o("almarai", f"ALM{fy % 100}", fy, "current_liabilities", cl, pcl, pl)
SC = "Scanned page, read by eye"
for src, fy, p, rows in [
    ("AGT22", 2022, 9, {"retained_earnings": (1267967, 1166698), "equity": (3085893, 2969397), "nci": (272619, 209504), "long_term_debt": (1710816 + 55551, 1636953 + 74107),
                        "short_term_debt": (675651 + 30394, 422224 + 33092), "current_liabilities": (1816986, 1491308), "total_liabilities": (3722911, 3355125)}),
    ("AGT24", 2024, 10, {"retained_earnings": (1346033, 1374609), "equity": (2993228, 3193547), "nci": (168604, 283770), "long_term_debt": (1507602 + 76002, 1229603 + 75126),
                         "short_term_debt": (181849 + 33188, 320496 + 33326), "current_liabilities": (1859855, 1972589), "total_liabilities": (3610451, 3446765)})]:
    for item, (a, b) in rows.items():
        facts[("agthia", fy, item)] = (a * 1000, src, f"PDF p.{p}", SC)
        comps[("agthia", fy - 1, item)] = (b * 1000, src, f"PDF p.{p}", SC)

# ---------------------------------------------------------------- Enron (indicator test). The Justice Department copy is OCR text whose
# columns are split, so these were read by eye. Page = page printed in the 10-K / page stamp of the exhibit.
ENRON = {  # item: (2000, 1999, page, note)
    "revenue": (100789, 40112, "10-K p.F-3 (exhibit p.61)", "Total revenues"),
    "cogs": (94517, 34761, "10-K p.F-3 (exhibit p.61)", "Cost of gas, electricity, metals and other products"),
    "gross_profit": (100789 - 94517, 40112 - 34761, "10-K p.F-3 (exhibit p.61)", "Calculated: no gross profit line is printed"),
    "operating_expenses": (3184, 3045, "10-K p.F-3 (exhibit p.61)", "Operating expenses. SG&A is not disclosed separately"),
    "depreciation": (855, 870, "10-K p.F-3 (exhibit p.61)", "Depreciation, depletion and amortization"),
    "net_income": (979, 893, "10-K p.F-3 (exhibit p.62)", "1999 is after a USD 131m accounting-change charge"),
    "cfo": (4779, 1228, "10-K p.F-6 (exhibit p.65)", ""),
    "receivables": (10396, 3030, "10-K p.F-4 (exhibit p.63)", "Trade receivables, net"),
    "current_assets": (30381, 7255, "10-K p.F-4 (exhibit p.63)", ""), "ppe": (11743, 10681, "10-K p.F-4 (exhibit p.63)", ""),
    "total_assets": (65503, 33381, "10-K p.F-4 (exhibit p.63)", ""),
    "current_liabilities": (28406, 6759, "10-K p.F-5 (exhibit p.64)", ""), "long_term_debt": (8550, 7151, "10-K p.F-5 (exhibit p.64)", ""),
    "equity": (11470, 9570, "10-K p.F-5 (exhibit p.64)", "Shareholders' equity"),
}
for item, (a, b, pg, note) in ENRON.items():
    facts[("enron", 2000, item)] = (a * 1e6, "ENR00", pg, note)
    facts[("enron", 1999, item)] = (b * 1e6, "ENR00", pg, note)


def fill_base_years():
    """Years with no report of their own in the set take the comparative column of the next report."""
    for company, fy, why in [("mawashi", 2020, "Comparative column of FY2021 report (base year)"), ("almarai", 2020, "Comparative column of FY2021 report (base year)"),
                             ("agthia", 2020, "Comparative column of FY2021 report (base year)"), ("agthia", 2023, "Comparative column of FY2024 report: the FY2023 PDF on the company site is cut off at 2 MB and will not open"),
                             ("tyson", 2021, "Comparative column of FY2022 10-K (base year)"), ("tyson", 2024, "Comparative column of FY2025 10-K")]:
        for (c, y, item), (v, s, p, n) in list(comps.items()):
            if (c, y) == (company, fy) and (c, y, item) not in facts:
                facts[(c, y, item)] = (v, s, p, (n + ". " if n else "") + why)


if __name__ == "__main__":
    fill_base_years()
    for name, d in (("facts", facts), ("comparatives", comps)):
        with (OUT / f"{name}.csv").open("w", newline="") as fh:
            w = csv.writer(fh); w.writerow(["company_id", "fiscal_year", "item", "value", "source_id", "page", "note"])
            for (c, y, item), (v, s, p, n) in sorted(d.items()):
                w.writerow([c, y, item, int(round(v)), s, p, n])
    with (OUT / "sources.csv").open("w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["id", "company_id", "title", "url", "published", "retrieved"])
        for s in SOURCES:
            w.writerow([s[0], s[1], s[3], s[4], s[5], "2027-01-01"])
    print(len(facts), "facts,", len(comps), "comparatives")
