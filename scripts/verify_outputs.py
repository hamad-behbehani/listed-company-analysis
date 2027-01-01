"""Check that the dashboard, workbook, database, PDF reports and README carry the same results."""
import json, re, sqlite3, sys
from pathlib import Path
import pdfplumber
from openpyxl import load_workbook
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from lca.pipeline import run
from lca.readme import tables

res, _ = run(); out = ROOT / "outputs"; n = bad = 0


def same(a, b, what):
    global n, bad
    n += 1
    ok = abs(a - b) < 1e-6 * max(1, abs(b)) if isinstance(b, float) else a == b
    if not ok:
        bad += 1; print("DIFFERENT", what, a, b)


html = (out / "dashboard.html").read_text(encoding="utf-8")
dash = json.loads(re.search(r'type="application/json">(.*?)</script>', html, re.S)[1].replace("<\\/", "</"))["companies"]
xl = load_workbook(out / "analysis.xlsx", data_only=True)["Scores"]
con = sqlite3.connect(out / "analysis.db"); readme = (ROOT / "README.md").read_text(encoding="utf-8")
for j, (cid, c) in enumerate(res["companies"].items()):
    col = "CDEF"[j]
    same(dash[cid]["total"], c["total"], f"{cid} dashboard total"); same(dash[cid]["verdict"], c["verdict"], f"{cid} dashboard verdict")
    same(xl[f"{col}11"].value, c["total"], f"{cid} Excel total"); same(xl[f"{col}12"].value, c["verdict"], f"{cid} Excel verdict")
    for k, a in enumerate(res["axes"]):
        same(dash[cid]["scores"][a], c["scores"][a], f"{cid} dashboard {a}"); same(float(xl[f"{col}{5+k}"].value), c["scores"][a], f"{cid} Excel {a}")
    z = con.execute("SELECT z2 FROM v_altman WHERE company_id=? AND fiscal_year=?", (cid, c["years"][-1])).fetchone()[0]
    same(z, c["metrics"][c["years"][-1]]["z_score"], f"{cid} database Z")
    same(con.execute("SELECT COUNT(*) FROM risk WHERE company_id=?", (cid,)).fetchone()[0], len(c["risks"]), f"{cid} database risks")
    with pdfplumber.open(out / "reports" / f"{cid}.pdf") as pdf:
        same(len(pdf.pages), 1, f"{cid} report pages"); t = re.sub(r"\s+", " ", pdf.pages[0].extract_text())
    d = 3 if c["valuation"]["price"] < 1 else 2; s = c["valuation"]["scenarios"]
    pc = c["valuation"]["price_check"]
    same(xl[f"{col}21"].value, pc["position"], f"{cid} Excel price position"); same(float(xl[f"{col}20"].value), pc["base_vs_price"], f"{cid} Excel price gap")
    same(dash[cid]["valuation"]["price_check"]["position"], pc["position"], f"{cid} dashboard price position")
    same(f"Price check: {pc['position'].lower()}" in t, True, f"{cid} report price check")
    same(f"Company verdict: {c['verdict']} ({c['total']:.0f}/100)" in t, True, f"{cid} report verdict")
    same(f"{s['Base']['per_share']:.{d}f} / {c['valuation']['price']:.{d}f}" in t, True, f"{cid} report value")
for k, t in tables(res).items():
    same(t in readme, True, f"README table {k}")
print(f"{n} checks, {bad} different"); sys.exit(bool(bad))
