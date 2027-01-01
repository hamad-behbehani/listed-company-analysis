"""Excel workbook in which every ratio, index, score and DCF is a live formula over the Facts sheet."""
from openpyxl import Workbook
from functools import partial
from openpyxl.styles import Font as _Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from . import formulas as f
from .scoring import AXES, STRONG, HIGH_RISK, WEAK_AXIS

Font = partial(_Font, name="Calibri")
HEAD, SUB, INPUT = (PatternFill("solid", fgColor=c) for c in ("1F3A4D", "E4EBEF", "FFF6D6"))
WHITE, BOLD, GREY = Font(color="FFFFFF", bold=True), Font(bold=True), Font(color="666666", italic=True)
BLUE, LINK = Font(color="0000FF"), Font(color="0563C1", underline="single")
THIN = Border(bottom=Side(style="thin", color="C8D2D8"))
NUM, PCT, X2, M0 = '#,##0;(#,##0);-', '0.0%', '0.00', '#,##0.0,,;(#,##0.0,,);-'
NAMES = {"mawashi": "Mawashi", "almarai": "Almarai", "agthia": "Agthia", "tyson": "Tyson"}
LABEL = {"revenue": "Revenue", "cogs": "Cost of sales", "gross_profit": "Gross profit", "sga": "SG&A",
    "ebit": "Operating profit (EBIT)", "finance_cost": "Finance cost", "net_income": "Net income",
    "depreciation": "Depreciation of PP&E", "dep_total": "Total depreciation and amortisation",
    "receivables": "Receivables", "inventories": "Inventories", "cash": "Cash", "current_assets": "Current assets",
    "ppe": "Property, plant and equipment", "total_assets": "Total assets", "current_liabilities": "Current liabilities",
    "short_term_debt": "Short-term debt", "long_term_debt": "Long-term debt", "total_liabilities": "Total liabilities",
    "retained_earnings": "Retained earnings / (accumulated losses)", "equity": "Total equity",
    "nci": "Non-controlling interests", "cfo": "Operating cash flow", "capex": "Capital expenditure",
    "interest_paid_fin": "Interest paid shown in financing"}


def head(ws, r, vals, c0=1):
    for i, v in enumerate(vals):
        c = ws.cell(r, c0 + i, v); c.fill, c.font = HEAD, WHITE
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="right" if str(v).startswith("FY") or v in NAMES.values() else None)


def widths(ws, ws_):
    for i, w in enumerate(ws_, 1):
        ws.column_dimensions[L(i)].width = w


def table(ws, r, header, data, wrap=True):
    head(ws, r, header)
    for row in data:
        r += 1
        for i, v in enumerate(row, 1):
            c = ws.cell(r, i, v); c.border = THIN
            c.alignment = Alignment(wrap_text=wrap, vertical="top")
            if isinstance(v, str) and v.startswith("http"):
                c.hyperlink, c.font = v, LINK
    return r


def title(ws, text, sub=""):
    ws["A1"], ws["A2"] = text, sub
    ws["A1"].font, ws["A2"].font = Font(bold=True, size=14), GREY
    ws.sheet_view.showGridLines = False


def company_sheet(wb, cid, c):
    ws = wb.create_sheet(NAMES[cid]); i = c["info"]
    title(ws, i["name"], f"{i['exchange']}: {i['ticker']} | {i['currency']} millions | {i['gaap']} | year-end {i['fiscal_year_end']}")
    ys = [c["base_year"]] + c["years"]; cols = {y: L(2 + k) for k, y in enumerate(ys)}
    head(ws, 4, ["Reported figures (facts, from the Facts sheet)"] + [f"FY{y}" for y in ys])
    row, r = {}, 5
    for it, lab in LABEL.items():
        if it not in c["facts"][ys[-1]]:
            continue
        ws.cell(r, 1, lab); row[it] = r
        for y in ys:
            k = ws[f"{cols[y]}{r}"]
            k.value = f'=INDEX(Facts!$E:$E,MATCH("{cid}|{y}|{it}",Facts!$A:$A,0))'
            k.number_format = M0
        r += 1
    R = lambda it, y: f"{cols[y]}{row[it]}"
    r += 1; head(ws, r, ["Ratios (calculations)"] + [f"FY{y}" for y in ys]); r += 1
    calc = {}

    def line(key, lab, fn, fmt, first=True):
        nonlocal r
        ws.cell(r, 1, lab); calc[key] = r
        for y in ys:
            if y == ys[0] and not first:
                ws[f"{cols[y]}{r}"] = "n/a"; ws[f"{cols[y]}{r}"].font = GREY; continue
            k = ws[f"{cols[y]}{r}"]; k.value, k.number_format = "=" + fn(y), fmt
        r += 1
    C = lambda key, y: f"{cols[y]}{calc[key]}"
    debt = lambda y: f"({R('short_term_debt', y)}+{R('long_term_debt', y)})"
    line("gross_margin", "Gross margin", lambda y: f"{R('gross_profit', y)}/{R('revenue', y)}", PCT)
    line("ebit_margin", "EBIT margin", lambda y: f"{R('ebit', y)}/{R('revenue', y)}", PCT)
    line("net_margin", "Net margin", lambda y: f"{R('net_income', y)}/{R('revenue', y)}", PCT)
    line("growth", "Revenue growth", lambda y: f"{R('revenue', y)}/{R('revenue', y - 1)}-1", PCT, False)
    line("accruals", "Accruals / assets", lambda y: f"({R('net_income', y)}-{R('cfo', y)})/{R('total_assets', y)}", PCT)
    line("cash_backed", "Profit backed by cash (1 = yes)", lambda y: f"IF(AND({R('net_income', y)}>0,{R('cfo', y)}>={R('net_income', y)}),1,0)", "0")
    line("current_ratio", "Current ratio", lambda y: f"{R('current_assets', y)}/{R('current_liabilities', y)}", X2)
    line("quick_ratio", "Quick ratio", lambda y: f"({R('current_assets', y)}-{R('inventories', y)})/{R('current_liabilities', y)}", X2)
    line("interest_cover", "Interest cover (EBIT / finance cost)", lambda y: f"{R('ebit', y)}/{R('finance_cost', y)}", X2)
    line("ebitda", "EBITDA", lambda y: f"{R('ebit', y)}+{R('dep_total', y)}", M0)
    line("net_debt", "Net debt", lambda y: f"{debt(y)}-{R('cash', y)}", M0)
    line("net_debt_ebitda", "Net debt / EBITDA", lambda y: f'IF({C("ebitda", y)}>0,{C("net_debt", y)}/{C("ebitda", y)},"n/m")', X2)
    line("roic", "ROIC (after tax)", lambda y: f"IF({R('ebit', y)}>0,{R('ebit', y)}*(1-{NAMES[cid]}_DCF!$C$9),{R('ebit', y)})/({R('equity', y)}+{debt(y)}-{R('cash', y)})", PCT)
    line("fcf", "Free cash flow", lambda y: f"{R('cfo', y)}-{R('capex', y)}-{R('interest_paid_fin', y)}", M0)
    line("fcf_margin", "Free cash flow margin", lambda y: f"{C('fcf', y)}/{R('revenue', y)}", PCT)
    r += 1; head(ws, r, ["Beneish M-Score (above -1.78 = a sign worth examining)"] + [f"FY{y}" for y in ys]); r += 1
    gm = lambda y: f"(({R('revenue', y)}-{R('cogs', y)})/{R('revenue', y)})"
    soft = lambda y: f"(1-({R('current_assets', y)}+{R('ppe', y)})/{R('total_assets', y)})"
    dr = lambda y: f"({R('depreciation', y)}/({R('depreciation', y)}+{R('ppe', y)}))"
    lev = lambda y: f"(({R('long_term_debt', y)}+{R('current_liabilities', y)})/{R('total_assets', y)})"
    line("DSRI", "DSRI receivables against sales", lambda y: f"({R('receivables', y)}/{R('revenue', y)})/({R('receivables', y - 1)}/{R('revenue', y - 1)})", X2, False)
    line("GMI", "GMI gross margin", lambda y: f"{gm(y - 1)}/{gm(y)}", X2, False)
    line("AQI", "AQI asset quality", lambda y: f"{soft(y)}/{soft(y - 1)}", X2, False)
    line("SGI", "SGI sales growth", lambda y: f"{R('revenue', y)}/{R('revenue', y - 1)}", X2, False)
    line("DEPI", "DEPI depreciation rate", lambda y: f"{dr(y - 1)}/{dr(y)}", X2, False)
    line("SGAI", "SGAI overhead", lambda y: f"({R('sga', y)}/{R('revenue', y)})/({R('sga', y - 1)}/{R('revenue', y - 1)})", X2, False)
    line("LVGI", "LVGI leverage", lambda y: f"{lev(y)}/{lev(y - 1)}", X2, False)
    line("TATA", "TATA accruals", lambda y: f"({R('net_income', y)}-{R('cfo', y)})/{R('total_assets', y)}", '0.000', False)
    line("m_score", "M-Score", lambda y: f"{f.BENEISH_CONST}" + "".join(f"{w:+}*{C(k, y)}" for k, w in f.BENEISH.items()), X2, False)
    r += 1; head(ws, r, ["Altman Z'' (below 1.10 distress, above 2.60 safe)"] + [f"FY{y}" for y in ys]); r += 1
    line("X1", "X1 working capital / assets", lambda y: f"({R('current_assets', y)}-{R('current_liabilities', y)})/{R('total_assets', y)}", '0.000')
    line("X2", "X2 retained earnings / assets", lambda y: f"{R('retained_earnings', y)}/{R('total_assets', y)}", '0.000')
    line("X3", "X3 EBIT / assets", lambda y: f"{R('ebit', y)}/{R('total_assets', y)}", '0.000')
    line("X4", "X4 equity / liabilities", lambda y: f"{R('equity', y)}/{R('total_liabilities', y)}", '0.000')
    line("z_score", "Z''-Score", lambda y: "+".join(f"{w}*{C(k, y)}" for k, w in f.ALTMAN.items()), X2)
    for k in ("m_score", "z_score"):
        for col in range(1, 8):
            ws.cell(calc[k], col).font = BOLD; ws.cell(calc[k], col).fill = SUB
    red, amb, grn = (PatternFill("solid", bgColor=x) for x in ("F4C7C3", "FCE8B2", "CFE8D5"))
    rng = f"C{calc['m_score']}:G{calc['m_score']}"
    ws.conditional_formatting.add(rng, CellIsRule(operator="greaterThan", formula=["-1.78"], fill=red))
    rng = f"B{calc['z_score']}:G{calc['z_score']}"
    ws.conditional_formatting.add(rng, CellIsRule(operator="lessThan", formula=["1.1"], fill=red))
    ws.conditional_formatting.add(rng, CellIsRule(operator="between", formula=["1.1", "2.6"], fill=amb))
    ws.conditional_formatting.add(rng, CellIsRule(operator="greaterThan", formula=["2.6"], fill=grn))
    widths(ws, [50] + [13] * 6); ws.freeze_panes = "B5"
    return {"row": row, "calc": calc, "cols": cols, "ys": ys}


def dcf_sheet(wb, cid, c, ref):
    n = NAMES[cid]; ws = wb.create_sheet(f"{n}_DCF"); v = c["valuation"]; cur = c["info"]["currency"]
    title(ws, f"{c['info']['name']}: DCF", f"Opinion, not fact. {cur}, base year FY{v['base_year']}. Yellow cells can be changed. Educational analysis, not investment advice.")
    col = ref["cols"][v["base_year"]]; pcol = ref["cols"][v["base_year"] - 1]
    F = lambda it, k=col: f"{n}!{k}{ref['row'][it]}"
    names = ["Pessimistic", "Base", "Optimistic"]
    head(ws, 4, ["Assumptions"] + names + ["Why"])
    keys = [("growth", "Revenue growth a year"), ("ebit_margin", "EBIT margin in year 5"), None, None, ("tax", "Tax / zakat rate")]
    order = [(5, "growth", "Revenue growth a year"), (6, "ebit_margin", "EBIT margin in year 5"), (7, "capex_pct", "Capex / revenue in year 5"),
             (8, "dep_pct", "PP&E depreciation / revenue in year 5"), (9, "tax", "Tax / zakat rate"), (10, "nwc_pct", "Working capital / extra revenue"),
             (11, "wacc_spread", "WACC add-on against base"), (12, "terminal_growth", "Terminal growth")]
    for r, k, lab in order:
        ws.cell(r, 1, lab)
        for j, s in enumerate(names):
            x = ws.cell(r, 2 + j, v["scenarios"][s]["assumptions"][k]); x.number_format = PCT; x.fill = INPUT; x.font = BLUE
    for j, s in enumerate(names):
        ws.cell(5 + j, 5, f"{s}: {v['scenarios'][s]['assumptions']['rationale']}")
    ws["A13"] = "WACC"
    for j in range(3):
        ws.cell(13, 2 + j, f"=$B$30+{L(2 + j)}11").number_format = '0.00%'
    head(ws, 15, ["Cost of capital", "Value", "Source"])
    mk = {"us10y": "Risk-free: US 10-year yield", "beta_u": "Unlevered beta, food processing"}
    M = lambda k: f'INDEX(Market!$B:$B,MATCH("{k}",Market!$A:$A,0))'
    weights = c["valuation_cfg"]["erp_weights"]
    lines = [("Risk-free: US 10-year yield", f"={M('us10y')}", '0.00%'), ("Unlevered beta, food processing", f"={M('beta_u')}", X2),
        ("Equity risk premium (country weights)", "=" + "+".join(f"{w}*{M(k)}" for k, w in weights.items()), '0.00%'),
        ("Share price", v["price"], '0.000'), ("Shares", v["shares"], NUM), ("Market value", "=B19*B20", NUM),
        ("Debt used for weights", v["debt_now"] if v["net_debt_items"] else f"={F('short_term_debt')}+{F('long_term_debt')}", NUM),
        ("Pre-tax cost of debt (finance cost / average debt)", f"={F('finance_cost')}/AVERAGE({F('short_term_debt')}+{F('long_term_debt')},{F('short_term_debt', pcol)}+{F('long_term_debt', pcol)})", '0.00%'),
        ("Relevered beta", "=B17*(1+(1-C9)*B22/B21)", X2), ("Cost of equity", "=B16+B24*B18", '0.00%'),
        ("After-tax cost of debt", "=B23*(1-C9)", '0.00%'), ("Debt weight", "=B22/(B22+B21)", PCT), ("CAPM WACC", "=B25*(1-B27)+B26*B27", '0.00%'),
        ("Your own WACC (blank = use CAPM)", None, '0.00%'), ("Base WACC used", '=IF(B29="",B28,B29)', '0.00%')]
    for k, (lab, val, fmt) in enumerate(lines):
        r = 16 + k; ws.cell(r, 1, lab); x = ws.cell(r, 2, val); x.number_format = fmt
        if not str(val).startswith("="): x.fill, x.font = INPUT, BLUE
    ws["C18"] = c["valuation_cfg"].get("erp_note", ""); ws["C19"] = f"Close of {v['price_date']}: {v['price_url']}"
    ws["C20"] = " ".join(c["valuation_cfg"]["shares_source"]); ws["C29"] = v["company_rate_note"]; ws["C22"] = v["net_debt_note"]
    r = 32; head(ws, r, ["Net debt bridge", "Value", "Source"])
    r += 1
    if v["net_debt_items"]:
        for lab, val in v["net_debt_items"]:
            ws.cell(r, 1, lab); ws.cell(r, 2, val).number_format = NUM; ws.cell(r, 3, ", ".join(v["net_debt_source"])); r += 1
    else:
        ws.cell(r, 1, "Debt less cash, at year-end"); ws.cell(r, 2, f"=B22-{F('cash')}").number_format = NUM; r += 1
    ws.cell(r, 1, "Net debt used").font = BOLD; ws.cell(r, 2, f"=SUM(B33:B{r - 1})").number_format = NUM; nd = f"$B${r}"; r += 1
    ws.cell(r, 1, "Non-controlling interests"); nci = f"$B${r}"
    ws.cell(r, 2, f"={F('nci')}" if "nci" in ref["row"] else 0).number_format = NUM; r += 1
    ws.cell(r, 1, "Starting EBIT margin"); m0 = f"$B${r}"
    ws.cell(r, 2, f"=({F('ebit')}+{v['addback']})/{F('revenue')}").number_format = PCT; ws.cell(r, 3, v["margin_note"]); r += 1
    ws.cell(r, 1, "Starting capex / revenue"); c0 = f"$B${r}"; ws.cell(r, 2, f"={F('capex')}/{F('revenue')}").number_format = PCT; r += 1
    ws.cell(r, 1, "Starting depreciation / revenue"); d0 = f"$B${r}"; ws.cell(r, 2, f"={F('depreciation')}/{F('revenue')}").number_format = PCT; r += 2
    result = {}
    for j, s in enumerate(names):
        a = f"${L(2 + j)}$"
        head(ws, r, [f"{s}", "Year 1", "Year 2", "Year 3", "Year 4", "Year 5"]); h = r
        for k, lab in enumerate(["Revenue", "EBIT", "Free cash flow to the firm", "Present value"], 1):
            ws.cell(h + k, 1, lab)
        for t in range(1, 6):
            q = L(1 + t); prev = f"{L(t)}{h + 1}" if t > 1 else F("revenue")
            ws[f"{q}{h+1}"] = f"={prev}*(1+{a}5)"
            ws[f"{q}{h+2}"] = f"={q}{h+1}*({m0}+({a}6-{m0})*{t}/5)"
            ws[f"{q}{h+3}"] = (f"={q}{h+2}-MAX({q}{h+2},0)*{a}9+{q}{h+1}*(({d0}+({a}8-{d0})*{t}/5)-({c0}+({a}7-{c0})*{t}/5))"
                               f"-({q}{h+1}-{prev})*{a}10")
            ws[f"{q}{h+4}"] = f"={q}{h+3}/(1+{a}13)^{t}"
            for k in range(1, 5): ws[f"{q}{h+k}"].number_format = M0
        for k, (lab, fx, fmt) in enumerate([
                ("Terminal value, present", f"=F{h+3}*(1+{a}12)/({a}13-{a}12)/(1+{a}13)^5", M0),
                ("Enterprise value", f"=SUM(B{h+4}:F{h+4})+B{h+5}", M0), ("Equity value", f"=B{h+6}-{nd}-{nci}", M0),
                ("Value per share", f"=B{h+7}/$B$20", '0.000')], 5):
            ws.cell(h + k, 1, lab); ws.cell(h + k, 2, fx).number_format = fmt
        ws.cell(h + 8, 1).font = ws.cell(h + 8, 2).font = BOLD
        result[s] = f"B{h+8}"; hb = h if s == "Base" else None or (hb if j == 2 else None); r = h + 10
    head(ws, r, ["Base case value per share: WACC (down) x terminal growth (across)"] + [""] * 5)
    for k, d in enumerate([-.01, -.005, 0, .005, .01]):
        ws.cell(r + 1, 2 + k, f"=$C$12+{d}").number_format = PCT
    for w, d in enumerate([-.02, -.01, 0, .01, .02]):
        q = r + 2 + w; ws.cell(q, 1, f"=$C$13+{d}").number_format = '0.00%'; ws.cell(q, 1).alignment = Alignment(horizontal="right")
        for k in range(5):
            g = f"{L(2+k)}${r+1}"
            ws.cell(q, 2 + k, f"=(NPV($A{q},$B${hb+3}:$F${hb+3})+$F${hb+3}*(1+{g})/($A{q}-{g})/(1+$A{q})^5-{nd}-{nci})/$B$20").number_format = X2 if cid != "mawashi" else '0.000'
    r += 8; head(ws, r, ["Base case at the company's own impairment rates", "WACC", "Value per share"])
    for a in c["alternatives"][1:]:
        if "own rate" not in a["label"]: continue
        r += 1; ws.cell(r, 1, a["label"]); ws.cell(r, 2, a["wacc"]).number_format = PCT
        ws.cell(r, 3, f"=(NPV($B{r},$B${hb+3}:$F${hb+3})+$F${hb+3}*(1+$C$12)/($B{r}-$C$12)/(1+$B{r})^5-{nd}-{nci})/$B$20").number_format = '0.000'
        result[a["label"]] = f"C{r}"
    r += 1; ws.cell(r, 1, v["company_rate_note"] + " Impairment rates are set for single units and can be pre-tax, so they are a check and not a like-for-like rate.").font = GREY
    r += 2; ws.cell(r, 1, "A negative value means debt is larger than the modelled value of the business. It is shown as calculated.").font = GREY
    widths(ws, [52, 18, 18, 18, 18, 18]); ws.freeze_panes = "B5"
    return result


def build(res, path, cfgs):
    wb = Workbook(); ws = wb.active; ws.title = "Read me"
    for cid, c in res["companies"].items(): c["valuation_cfg"] = cfgs[cid]
    title(ws, "Listed company analysis, phase 1: food", "Educational analysis from public documents. Not investment advice.")
    notes = ["Facts: numbers copied from filings, each with a link and a page. Calculations: live formulas. Opinions: Opinions, Risks and the yellow DCF cells.",
        "Change the yellow weights on the Scores sheet and the verdict updates. Change yellow DCF cells and the value updates.",
        "Ratios use each company's own currency. US dollars are used only on the Comparison sheet to compare size.",
        "Beneish and Altman limits come from US companies. They point to what to examine and prove nothing on their own.",
        "Al Mawashi, Almarai and Agthia report under IFRS with December year-ends. Tyson reports under US GAAP with a year-end near 30 September, and is a comparator only.",
        "IFRS 16 puts most leases in debt. US GAAP keeps operating leases out of finance cost, so Tyson's debt excludes them.",
        "Missing inputs stay blank and the index is not computed. See the Enron sheet for an example.",
        "No sheet says that a company manipulates its accounts."]
    for k, t in enumerate(notes, 4):
        ws.cell(k, 1, t).alignment = Alignment(wrap_text=True, vertical="top")
    ws.column_dimensions["A"].width = 120
    order = ["Scores", "Comparison"]; sc = wb.create_sheet("Scores"); cp = wb.create_sheet("Comparison")
    refs, vals = {}, {}
    for cid, c in res["companies"].items():
        refs[cid] = company_sheet(wb, cid, c)
    for cid, c in res["companies"].items():
        vals[cid] = dcf_sheet(wb, cid, c, refs[cid])
    # Comparison on the same fiscal year
    y = res["compare_year"]; title(cp, f"Comparison on FY{y}", "Same fiscal year for all four. Tyson's FY2025 ended 27 September 2025.")
    head(cp, 4, ["Measure"] + list(NAMES.values()))
    def ref(cid, kind, k, yy=y): return f"{NAMES[cid]}!{refs[cid]['cols'][yy]}{refs[cid][kind][k]}"
    r = 5
    for lab, kind, k, fmt in [("Revenue, own currency (m)", "row", "revenue", M0), ("Total assets, own currency (m)", "row", "total_assets", M0)]:
        cp.cell(r, 1, lab)
        for j, cid in enumerate(NAMES): cp.cell(r, 2 + j, "=" + ref(cid, kind, k)).number_format = fmt
        r += 1
    cp.cell(r, 1, "USD per unit of currency, 31 Dec 2025"); fxr = r
    for j, cid in enumerate(NAMES):
        x = cp.cell(r, 2 + j, res["fx"][res["companies"][cid]["info"]["currency"]]["usd_per_unit"]); x.number_format = '0.0000'; x.font = BLUE
    r += 1; cp.cell(r, 1, "Revenue in USD (m), for size only")
    for j in range(4): cp.cell(r, 2 + j, f"={L(2+j)}5*{L(2+j)}{fxr}").number_format = M0
    r += 1
    for lab, k, fmt in [("Gross margin", "gross_margin", PCT), ("EBIT margin", "ebit_margin", PCT), ("ROIC", "roic", PCT), ("Current ratio", "current_ratio", X2),
            ("Interest cover", "interest_cover", X2), ("Net debt / EBITDA", "net_debt_ebitda", X2), ("Free cash flow margin", "fcf_margin", PCT),
            ("Beneish M-Score", "m_score", X2), ("Altman Z''", "z_score", X2)]:
        cp.cell(r, 1, lab)
        for j, cid in enumerate(NAMES):
            x = cp.cell(r, 2 + j, "=" + ref(cid, "calc", k)); x.number_format = fmt; x.alignment = Alignment(horizontal="right")
        r += 1
    widths(cp, [42, 16, 16, 16, 16])
    # Scores with live anchors
    title(sc, "Company verdict and price check", "Yellow weights can be changed. Each axis is the plain average of its parts, 0-100. In a loss year, M-Score and accruals score 50 at most, because both look for inflated profit.")
    head(sc, 4, ["Axis", "Weight"] + list(NAMES.values()))
    for k, a in enumerate(AXES):
        sc.cell(5 + k, 1, a.replace("_", " ").capitalize()); x = sc.cell(5 + k, 2, res["weights"][a]); x.fill, x.font = INPUT, BLUE
    sc["A11"] = "Weighted score"; sc["A12"] = "Company verdict"; sc["A13"] = f"Strong: {STRONG}+ and no weighted axis below {WEAK_AXIS}. High risk: below {HIGH_RISK}. Otherwise: Needs follow-up."
    sc["A13"].font = GREY
    for j in range(4):
        q = L(3 + j); sc[f"{q}11"] = f"=SUMPRODUCT($B$5:$B$10,{q}5:{q}10)/SUM($B$5:$B$10)"; sc[f"{q}11"].number_format = '0.0'
        sc[f"{q}12"] = f'=IF({q}11<{HIGH_RISK},"High risk",IF(AND({q}11>={STRONG},SUMPRODUCT(($B$5:$B$10>0)*({q}5:{q}10<{WEAK_AXIS}))=0),"Strong","Needs follow-up"))'
        sc[f"{q}11"].font = sc[f"{q}12"].font = BOLD
    sc["A11"].font = sc["A12"].font = BOLD
    head(sc, 15, ["Price check (not part of the verdict)", ""] + list(NAMES.values()))
    for k, lab in enumerate(["Share price, 31 December 2026", "DCF low", "DCF base", "DCF high", "Base value against price", "Price position"]):
        sc.cell(16 + k, 1, lab)
        for j, cid in enumerate(NAMES):
            s_, q = f"{NAMES[cid]}_DCF!", L(3 + j)
            x = sc.cell(16 + k, 3 + j, [f"={s_}B19", f"={s_}{vals[cid]['Pessimistic']}", f"={s_}{vals[cid]['Base']}", f"={s_}{vals[cid]['Optimistic']}",
                f"={q}18/{q}16-1", f'=IF({q}16<{q}17,"Below range",IF({q}16>{q}19,"Above range","Within range"))'][k])
            x.number_format = PCT if k == 4 else "0.000" if cid == "mawashi" else X2; x.alignment = Alignment(horizontal="right")
    r = 24; head(sc, r, ["Part of axis", "Axis"] + list(NAMES.values()) + ["Score 0 at", "Score 100 at"] + [f"{n} score" for n in NAMES.values()]); r += 1
    last = lambda cid: res["companies"][cid]["years"][-1]
    avg = lambda cid, k: f"AVERAGE({NAMES[cid]}!C{refs[cid]['calc'][k]}:G{refs[cid]['calc'][k]})"
    parts = [
      ("Beneish M-Score, latest", "earnings_quality", lambda c: ref(c, "calc", "m_score", last(c)), -1, -2.8, X2),
      ("Accruals / assets, 5-yr average", "earnings_quality", lambda c: avg(c, "accruals"), .05, -.05, PCT),
      ("Years with a profit backed by cash", "earnings_quality", lambda c: avg(c, "cash_backed").replace("AVERAGE", "SUM"), 0, 5, "0"),
      ("Altman Z'', latest", "financial_health", lambda c: ref(c, "calc", "z_score", last(c)), 1.1, 2.6, X2),
      ("Current ratio", "financial_health", lambda c: ref(c, "calc", "current_ratio", last(c)), .8, 1.8, X2),
      ("Interest cover", "financial_health", lambda c: ref(c, "calc", "interest_cover", last(c)), 1, 6, X2),
      ("Net debt / EBITDA (n/m scores 0)", "financial_health", lambda c: ref(c, "calc", "net_debt_ebitda", last(c)), 5, 1, X2),
      ("Revenue growth a year, 5 years", "future", lambda c: f"({NAMES[c]}!G{refs[c]['row']['revenue']}/{NAMES[c]}!B{refs[c]['row']['revenue']})^(1/5)-1", -.05, .08, PCT),
      ("EBIT margin against prior 5-yr average", "future", lambda c: f"{NAMES[c]}!G{refs[c]['calc']['ebit_margin']}-AVERAGE({NAMES[c]}!B{refs[c]['calc']['ebit_margin']}:F{refs[c]['calc']['ebit_margin']})", -.05, .03, PCT),
      ("ROIC minus WACC", "future", lambda c: f"{ref(c, 'calc', 'roic', last(c))}-{NAMES[c]}_DCF!B30", -.05, .05, PCT),
      ("Free cash flow margin, 5-yr average", "future", lambda c: avg(c, "fcf_margin"), -.05, .08, PCT),
      ("Likelihood x impact, five highest", "risk", lambda c: f'SUMPRODUCT(LARGE((Risks!$A$5:$A$60="{c}")*Risks!$L$5:$L$60,{{1,2,3,4,5}}))/5', 25, 0, "0.0")]
    p0 = r
    for lab, axis, fn, bad, good, fmt in parts:
        sc.cell(r, 1, lab); sc.cell(r, 2, axis); sc.cell(r, 7, bad).font = BLUE; sc.cell(r, 8, good).font = BLUE
        for j, cid in enumerate(NAMES):
            x = sc.cell(r, 3 + j, "=" + fn(cid)); x.number_format = fmt; x.alignment = Alignment(horizontal="right"); q = L(3 + j)
            top = f"IF({NAMES[cid]}!G{refs[cid]['row']['net_income']}<0,50,100)" if lab.startswith(("Beneish", "Accruals")) else "100"
            sc.cell(r, 9 + j, f"=IF(ISNUMBER({q}{r}),MAX(0,MIN({top},100*({q}{r}-$G{r})/($H{r}-$G{r}))),0)").number_format = "0"
        r += 1
    for k, a in enumerate(AXES):
        for j, cid in enumerate(NAMES):
            x = sc.cell(5 + k, 3 + j); x.number_format = "0"
            x.value = (f'=AVERAGEIFS(Opinions!$E:$E,Opinions!$A:$A,"{cid}",Opinions!$B:$B,"{a}")' if a in ("governance", "strategy")
                       else f'=AVERAGEIF($B${p0}:$B${r-1},"{a}",{L(9+j)}${p0}:{L(9+j)}${r-1})')
    r += 1; head(sc, r, ["Verdict under other weights (Python run)", ""] + list(NAMES.values())); r += 1
    for k in res["companies"]["mawashi"]["weights_test"]:
        sc.cell(r, 1, k.replace("_", " "))
        for j, cid in enumerate(NAMES): sc.cell(r, 3 + j, res["companies"][cid]["weights_test"][k])
        r += 1
    r += 1; head(sc, r, ["Price check under other discount rates and dates (Python run)", "WACC", "Base value", "Price", "Base value against price", "Price position", "Total", "Company verdict"]); r += 1
    for cid, c in res["companies"].items():
        for a in c["alternatives"]:
            for k, (v_, fm) in enumerate([(f"{NAMES[cid]}: {a['label']}", None), (a["wacc"], PCT), (a["value"], "0.000"), (a["price"], "0.000"), (a["base_vs_price"], PCT), (a["position"], None), (a["total"], "0.0"), (a["verdict"], None)], 1):
                x = sc.cell(r, k, v_); x.alignment = Alignment(wrap_text=True, vertical="top")
                if fm: x.number_format = fm
            r += 1
    widths(sc, [44, 18, 17, 17, 17, 17, 11, 13, 11, 11, 11, 11]); sc.freeze_panes = "C5"
    src = {s["id"]: s for s in res["sources"]}
    w = wb.create_sheet("Opinions"); title(w, "Opinions with evidence", "Analyst judgement. 100 is most favourable to the company. SWOT lines are not scored.")
    table(w, 4, ["Company", "Axis", "Topic", "Judgement", "Score", "Evidence", "Source", "Page", "Link"],
          [[o["company_id"], o["axis"], o["topic"], o["judgement"], o["score"], o["evidence"], o["source_id"], o["page"], src[o["source_id"]]["url"]] for c in res["companies"].values() for o in c["opinions"]])
    widths(w, [11, 12, 24, 45, 8, 60, 10, 15, 30]); w.freeze_panes = "A5"
    w = wb.create_sheet("Risks"); title(w, "Risk register", "Signs worth examining. Likelihood and impact are judgements from 1 to 5.")
    end = table(w, 4, ["Company", "Risk", "Likelihood", "Impact", "Rating", "Evidence", "Possible natural explanation", "Next audit step", "Source", "Page", "Link"],
          [[x["company_id"], x["title"], x["likelihood"], x["impact"], None, x["evidence"], x["benign_explanation"], x["next_step"], x["source_id"], x["page"], src[x["source_id"]]["url"]] for c in res["companies"].values() for x in c["risks"]])
    w["L4"] = "Rating (number)"
    for q in range(5, 61): w.cell(q, 12, f"=N(C{q})*N(D{q})")
    for q in range(5, end + 1): w.cell(q, 5, f"=C{q}*D{q}")
    w.column_dimensions["L"].hidden = True
    widths(w, [11, 28, 10, 9, 8, 50, 42, 48, 10, 13, 28]); w.freeze_panes = "C5"
    w = wb.create_sheet("Changed figures"); title(w, "Prior-year figures that changed by more than 1% in the next report", "The analysis uses the figure as first reported.")
    table(w, 4, ["Company", "Year", "Item", "As first reported", "As shown one year later", "Source", "Page", "Link"],
          [[cid, x["fiscal_year"], LABEL.get(x["item"], x["item"]), x["original"], x["later"], x["source_id"], x["page"], src[x["source_id"]]["url"]] for cid, c in res["companies"].items() for x in c["restatements"]])
    for row in w.iter_rows(min_row=5, min_col=4, max_col=5):
        for x in row: x.number_format = NUM
    widths(w, [11, 8, 34, 20, 24, 10, 13, 40])
    # Enron
    w = wb.create_sheet("Enron test"); e = res["enron"]; title(w, "Indicator test: Beneish on Enron, FY2000", "USD millions. Filed 2 April 2001, eight months before the bankruptcy filing. One case proves nothing about the accuracy of the index.")
    head(w, 4, ["Item", "FY1999", "FY2000", "Page"]); pos = {}
    items = ["revenue", "cogs", "operating_expenses", "depreciation", "net_income", "cfo", "receivables", "current_assets", "ppe", "total_assets", "current_liabilities", "long_term_debt"]
    pages = {(x["item"], x["fiscal_year"]): x["page"] for x in e["facts"]}
    for k, it in enumerate(items, 5):
        pos[it] = k; w.cell(k, 1, LABEL.get(it, "Operating expenses (not SG&A)")); w.cell(k, 4, pages[(it, 2000)])
        for j, yy in ((2, 1999), (3, 2000)):
            w.cell(k, j, f'=INDEX(Facts!$E:$E,MATCH("enron|{yy}|{it}",Facts!$A:$A,0))').number_format = M0
    q = lambda it, j: f"{'B' if j == 0 else 'C'}{pos[it]}"
    g = lambda j: f"(({q('revenue', j)}-{q('cogs', j)})/{q('revenue', j)})"; so = lambda j: f"(1-({q('current_assets', j)}+{q('ppe', j)})/{q('total_assets', j)})"
    d = lambda j: f"({q('depreciation', j)}/({q('depreciation', j)}+{q('ppe', j)}))"; l = lambda j: f"(({q('long_term_debt', j)}+{q('current_liabilities', j)})/{q('total_assets', j)})"
    fx = {"DSRI": f"({q('receivables',1)}/{q('revenue',1)})/({q('receivables',0)}/{q('revenue',0)})", "GMI": f"{g(0)}/{g(1)}", "AQI": f"{so(1)}/{so(0)}", "SGI": f"{q('revenue',1)}/{q('revenue',0)}",
          "DEPI": f"{d(0)}/{d(1)}", "SGAI": f"({q('operating_expenses',1)}/{q('revenue',1)})/({q('operating_expenses',0)}/{q('revenue',0)})", "LVGI": f"{l(1)}/{l(0)}", "TATA": f"({q('net_income',1)}-{q('cfo',1)})/{q('total_assets',1)}"}
    r = 19; w.cell(r, 1, "Strict result: not computed. " + "SG&A is not disclosed as its own line, so the eight-part index has a missing component.").font = BOLD
    r += 2; head(w, r, ["Proxy run: operating expenses used in place of SG&A", "Value", "Weight", "Contribution"]); r0 = r + 1
    for k, (n, ff) in enumerate(fx.items(), r0):
        w.cell(k, 1, n + (" (proxy)" if n == "SGAI" else "")); w.cell(k, 2, "=" + ff).number_format = '0.000'; w.cell(k, 3, f.BENEISH[n]); w.cell(k, 4, f"=B{k}*C{k}").number_format = '0.000'
    r = r0 + 8; w.cell(r, 1, "Proxy M-Score").font = BOLD; w.cell(r, 2, f"={f.BENEISH_CONST}+SUM(D{r0}:D{r0+7})").number_format = X2
    w.cell(r + 1, 1, "Score without the SGAI term"); w.cell(r + 1, 2, f"=B{r}-D{r0+5}").number_format = X2
    w.cell(r + 2, 1, "SGAI needed to fall to -1.78"); w.cell(r + 2, 2, f"=(-1.78-B{r+1})/C{r0+5}").number_format = X2
    widths(w, [58, 14, 14, 16])
    w = wb.create_sheet("Market"); title(w, "Market inputs", "Public rates used in the DCF")
    table(w, 4, ["Key", "Value", "As of", "Link", "Note"], [[m["key"], m["value"], m["as_of"], m["url"], m["note"]] for m in res["market"]] + [[f"fx_{k}", v["usd_per_unit"], v["rate_date"], v["url"], "US dollars per unit"] for k, v in res["fx"].items()])
    widths(w, [14, 12, 12, 60, 80])
    w = wb.create_sheet("Facts"); head(w, 1, ["Key", "Company", "Year", "Item", "Value (currency units)", "Source", "Page", "Link", "Note"]); r = 2
    for row in [x for c in res["companies"].values() for x in c["fact_rows"]] + e["facts"]:
        u = src[row["source_id"]]["url"] if row["source_id"] else None
        for j, v in enumerate([f"{row['company_id']}|{row['fiscal_year']}|{row['item']}", row["company_id"], row["fiscal_year"], LABEL.get(row["item"], row["item"]), row["value"], row["source_id"], row["page"], u, row["note"]], 1):
            w.cell(r, j, v)
        w.cell(r, 5).number_format = '#,##0;(#,##0);0'
        if u: w.cell(r, 8).hyperlink = u; w.cell(r, 8).font = LINK
        r += 1
    widths(w, [32, 11, 8, 34, 22, 10, 14, 50, 60]); w.freeze_panes = "E2"; w.auto_filter.ref = f"A1:I{r-1}"
    w = wb.create_sheet("Sources"); title(w, "Sources", "Official filings. Page numbers are pages of the PDF file, not the printed numbers.")
    table(w, 4, ["Id", "Company", "Document", "Published / signed", "Retrieved", "Link"], [[s["id"], s["company_id"], s["title"], s["published"], s["retrieved"], s["url"]] for s in res["sources"]])
    widths(w, [10, 11, 60, 16, 12, 90])
    for w in wb.worksheets:
        w.page_setup.orientation = "landscape"; w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(path)
    return refs, vals
