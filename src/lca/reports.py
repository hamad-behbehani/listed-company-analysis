"""One-page report per company in audit style: observation, evidence, risk, next step."""
from html import escape as e
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle as PS
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph as P, Table, TableStyle, Spacer
import json
from .pipeline import DATA

# Text size is the largest that keeps the report on one page; see build().
INK, GREY, HEAD = colors.HexColor("#16211d"), colors.HexColor("#56635d"), colors.HexColor("#1d5b47")
fmt = lambda x, k="x": "n/a" if x is None else f"{x:.1%}" if k == "%" else f"{x:.2f}"


def build(res, folder):
    for cid in res["companies"]:
        for size in (10, 9.6, 9.2, 8.8, 8.4, 8.0, 7.7, 7.4, 7.1):
            if one(res, cid, folder, size) == 1:
                break
        else:
            raise AssertionError(f"{cid}: report does not fit on one page")


def one(res, cid, folder, size):
    BODY = PS("b", fontName="Helvetica", fontSize=size, leading=size * 1.22, textColor=INK)
    SMALL = PS("s", parent=BODY, fontSize=size - .9, leading=size * 1.12, textColor=GREY)
    WH = PS("w", parent=BODY, fontName="Helvetica-Bold", textColor=colors.white)
    folder = Path(folder); folder.mkdir(parents=True, exist_ok=True)
    text = json.loads((DATA / "summaries.json").read_text())
    src = {s["id"]: s for s in res["sources"]}
    c = res["companies"][cid]
    i, y = c["info"], c["years"][-1]; m, v = c["metrics"][y], c["valuation"]; d = 3 if v["price"] < 1 else 2
    s = {k: x["per_share"] for k, x in v["scenarios"].items()}
    el = [P(e(i["name"]), PS("h", parent=BODY, fontName="Times-Bold", fontSize=17, leading=20)),
          P(e(f"{i['exchange']}: {i['ticker']}  |  {i['gaap']}  |  FY{y}  |  Audit-style review from public filings"), SMALL), Spacer(1, 5),
          P(f"<b>Company verdict: {c['verdict']} ({c['total']:.0f}/100).</b> {e(text[cid])}<br/><b>Price check: {v['price_check']['position'].lower()}.</b> The base DCF value is {abs(v['price_check']['base_vs_price']):.{1 if abs(v['price_check']['base_vs_price']) < .01 else 0}%} {'above' if v['price_check']['base_vs_price'] > 0 else 'below'} the share price. This does not affect the verdict.", PS("c", parent=BODY, fontSize=10, leading=13)), Spacer(1, 6)]
    kv = [["Beneish M-Score", fmt(m["m_score"])], ["Altman Z''", fmt(m["z_score"])], ["EBIT margin", fmt(m["ebit_margin"], "%")],
          ["Current ratio", fmt(m["current_ratio"])], ["Interest cover", fmt(m["interest_cover"])],
          ["Net debt / EBITDA", "EBITDA below 0" if m["net_debt_ebitda"] is None else fmt(m["net_debt_ebitda"])],
          [f"DCF range, {i['currency']}", f"{s['Pessimistic']:.{d}f} to {s['Optimistic']:.{d}f}"],
          [f"Base / price", f"{s['Base']:.{d}f} / {v['price']:.{d}f}"]]
    t = Table([[P(a, SMALL) for a, _ in kv], [P(f"<b>{b}</b>", BODY) for _, b in kv]], colWidths=[277 * mm / 8] * 8)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#e9f0ec")), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    el += [t, Spacer(1, 7)]
    data = [[P(x, WH) for x in ("Observation", "Evidence", "Risk", "Possible natural explanation", "Next step", "Rating")]]
    for r in c["risks"]:
        data.append([P(f"<b>{e(r['title'])}</b>", BODY),
                     P(f"{e(r['evidence'])} <font color='#1d5b47'><link href=\"{e(src[r['source_id']]['url'])}\">{r['source_id']}, {e(r['page'])}</link></font>", BODY),
                     P(e(r["consequence"]), BODY), P(e(r["benign_explanation"]), BODY), P(e(r["next_step"]), BODY), P(f"{r['rating']} / 25", BODY)])
    t = Table(data, colWidths=[x * mm for x in (38, 84, 38, 47, 54, 16)], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HEAD), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 1), (-1, -1), .5, colors.HexColor("#c9d3ce")),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    el += [t, Spacer(1, 6), P("Observations are signs worth examining, not findings of wrongdoing. Ratings are likelihood times impact (1-25) and are judgement. "
           "Beneish and Altman limits come from US companies. " + e(f"Price of {v['price_date']}. ") + "Page numbers are PDF pages. Educational analysis, not investment advice.", SMALL)]
    doc = SimpleDocTemplate(str(folder / f"{cid}.pdf"), pagesize=landscape(A4), leftMargin=10 * mm, rightMargin=10 * mm, topMargin=9 * mm, bottomMargin=8 * mm,
                            title=f"{i['name']}: one-page review", author="Listed company analysis")
    doc.build(el)
    return doc.page
