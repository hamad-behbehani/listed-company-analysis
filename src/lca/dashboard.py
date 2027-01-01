"""Write the dashboard: one self-contained HTML file with the results embedded as JSON."""
import json
from pathlib import Path
from .excel import LABEL
from .pipeline import ROOT, DATA


def build(res, path):
    keep = ["info", "years", "base_year", "facts", "metrics", "valuation", "parts", "scores", "total", "verdict",
            "weights_test", "opinions", "risks", "restatements", "alternatives"]
    out = {k: res[k] for k in ("axes", "weights", "fx", "sources", "market", "enron")}
    out["summaries"] = json.loads((DATA / "summaries.json").read_text()); out["labels"] = LABEL
    out["companies"] = {cid: {**{k: c[k] for k in keep}, "refs": {
        f"{r['fiscal_year']}|{r['item']}": [r["source_id"], r["page"], r["note"]] for r in c["fact_rows"]}}
        for cid, c in res["companies"].items()}
    blob = json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    html = (ROOT / "dashboard" / "template.html").read_text(encoding="utf-8").replace("__DATA__", blob)
    Path(path).write_text(html, encoding="utf-8")
