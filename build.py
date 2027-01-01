"""One command builds everything: python build.py"""
import json, shutil, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "src"))
from lca import dashboard, excel, readme, reports
from lca.pipeline import DATA, ROOT, run

out = ROOT / "outputs"; out.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:      # build the database on a local disk, then copy it
    res, con = run(Path(tmp) / "analysis.db"); con.close()
    shutil.copyfile(Path(tmp) / "analysis.db", out / "analysis.db")
excel.build(res, out / "analysis.xlsx", json.loads((DATA / "valuation.json").read_text()))
if shutil.which("soffice"):                     # store calculated values, so previews show numbers
    import subprocess
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["soffice", "--headless", "--convert-to", "xlsx", "--outdir", tmp, str(out / "analysis.xlsx")], check=True, capture_output=True)
        shutil.copyfile(Path(tmp) / "analysis.xlsx", out / "analysis.xlsx")
dashboard.build(res, out / "dashboard.html")
reports.build(res, out / "reports")
readme.build(res)
for cid, c in res["companies"].items():
    print(f"{cid:8} {c['total']:5.1f}  {c['verdict']}")
