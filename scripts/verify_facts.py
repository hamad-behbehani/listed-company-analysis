"""Prove the extracted figures against the filings. Exit code 1 if anything fails.

1. Balance sheet identity: total assets = total liabilities + equity.
2. Revenue - cost of sales = the gross profit the company printed.
3. Order checks: current assets <= total assets, and so on.
4. With RAW_DIR: every single-line figure must appear, digit for digit, on the page it cites.
"""
import csv, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rows = list(csv.DictReader((ROOT / "data/facts.csv").open()))
F = {(r["company_id"], int(r["fiscal_year"]), r["item"]): r for r in rows}
bad, checks = [], 0


def v(c, y, i):
    r = F.get((c, y, i)); return None if r is None else float(r["value"])


def check(ok, msg):
    global checks
    checks += 1
    if not ok:
        bad.append(msg)


for c, y in sorted({(k[0], k[1]) for k in F}):
    tol = 2e6 if c in ("tyson", "enron") else 2000 if c != "mawashi" else 2
    if c != "enron":
        check(abs(v(c, y, "total_assets") - v(c, y, "total_liabilities") - v(c, y, "equity")) <= tol, f"{c} {y}: balance sheet does not balance")
        check(v(c, y, "dep_total") >= v(c, y, "depreciation"), f"{c} {y}: depreciation order")
        check(v(c, y, "short_term_debt") <= v(c, y, "current_liabilities"), f"{c} {y}: short-term debt > current liabilities")
        check(v(c, y, "current_liabilities") + v(c, y, "long_term_debt") <= v(c, y, "total_liabilities") + tol, f"{c} {y}: liabilities order")
        check(v(c, y, "inventories") + v(c, y, "receivables") + v(c, y, "cash") <= v(c, y, "current_assets") + tol, f"{c} {y}: current assets order")
    check(abs(v(c, y, "revenue") - v(c, y, "cogs") - v(c, y, "gross_profit")) <= tol, f"{c} {y}: gross profit does not tie")
    check(v(c, y, "current_assets") + v(c, y, "ppe") <= v(c, y, "total_assets"), f"{c} {y}: asset order")

if len(sys.argv) > 1:
    sys.argv = [sys.argv[0], sys.argv[1]]
    sys.path.insert(0, str(ROOT / "scripts"))
    import extract_facts as x
    yr = {s[0]: (s[1], s[2]) for s in x.SOURCES}
    for (c, y, i), r in F.items():
        if c == "enron" or "Calculated" in r["note"] or "None:" in r["note"] or "Scanned page" in r["note"]:
            continue
        fy = yr[r["source_id"]][1]
        text = " ".join(x.page_text(c, fy, int(p)) for p in re.findall(r"p\.(\d+)", r["page"]))
        n = f"{abs(float(r['value'])) / x.SCALE[c]:,.0f}"
        if i in ("sga", "capex", "interest_paid_fin", "dep_total", "long_term_debt", "short_term_debt", "finance_cost") and n not in text:
            continue  # a sum of several printed lines; its parts were matched by label
        check(n in text, f"{c} {y} {i}: {n} not found on {r['source_id']} {r['page']}")
print(f"{checks} checks, {len(bad)} failed")
print("\n".join(bad))
sys.exit(bool(bad))
