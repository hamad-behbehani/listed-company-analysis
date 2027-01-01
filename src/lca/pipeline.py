"""Facts in, results out: load the CSV inputs, compute every axis, and return one dictionary.

Order of work: load -> cross-check Python against SQL -> ratios -> DCF -> axis scores -> verdict.
"""
from __future__ import annotations
import csv, json
from dataclasses import replace
from pathlib import Path
from . import db, formulas as f
from .scoring import AXES, DEFAULT_WEIGHTS, price_check, scale, total, verdict, weight_sensitivity
from .valuation import Scenario, capm_wacc, dcf

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
ORDER = ["mawashi", "almarai", "agthia", "tyson"]
TABLES = {"company": "companies", "source": "sources", "fact": "facts", "comparative": "comparatives",
          "opinion": "opinions", "risk": "risks", "fx": "fx", "market": "market", "scenario": "scenarios"}
LOSS_CAP = 50.0
COMPARE_YEAR = 2025       # the same fiscal year for everybody, so the comparison is fair


def load(path=":memory:"):
    con = db.connect(path)
    for table, name in TABLES.items():
        cols = {c[1] for c in con.execute(f"PRAGMA table_info({table})")}
        for row in csv.DictReader(open(DATA / f"{name}.csv", encoding="utf-8")):
            row = {k: (v if v != "" else None) for k, v in row.items() if k in cols}
            con.execute(f"INSERT INTO {table} ({','.join(row)}) VALUES ({','.join('?' * len(row))})",
                        list(row.values()))
    con.commit()
    return con


def rows(con, sql, *args):
    return [dict(r) for r in con.execute(sql, args)]


def metrics(y, prev, tax):
    """All ratios for one year. None means an input is missing."""
    debt = y["long_term_debt"] + y["short_term_debt"]
    ebitda = y["ebit"] + y["dep_total"]
    fcf = y["cfo"] - y["capex"] - y["interest_paid_fin"]
    m = f.beneish(y, prev) if prev else f.Result(None, "no earlier year in the data set")
    z = f.altman_z2(y)
    div = lambda a, b: f.ratio(a, b).value
    return {
        "m_score": m.value, "m_reason": m.reason, "m_parts": m.parts,
        "z_score": z.value, "z_parts": z.parts, "z_zone": f.altman_zone(z.value),
        "accruals": div(y["net_income"] - y["cfo"], y["total_assets"]),
        "cash_backed": y["net_income"] > 0 and y["cfo"] >= y["net_income"],
        "current_ratio": div(y["current_assets"], y["current_liabilities"]),
        "quick_ratio": div(y["current_assets"] - y["inventories"], y["current_liabilities"]),
        "interest_cover": div(y["ebit"], y["finance_cost"]),
        "ebitda": ebitda, "total_debt": debt, "net_debt": debt - y["cash"],
        # A multiple of a negative EBITDA has no meaning, so it is left empty.
        "net_debt_ebitda": div(debt - y["cash"], ebitda) if ebitda > 0 else None,
        "debt_equity": div(debt, y["equity"]),
        "gross_margin": div(y["gross_profit"], y["revenue"]), "ebit_margin": div(y["ebit"], y["revenue"]),
        "net_margin": div(y["net_income"], y["revenue"]),
        "growth": div(y["revenue"], prev["revenue"]) - 1 if prev else None,
        "roic": f.roic({**y, "total_debt": debt}, tax).value,
        "roe": div(y["net_income"], y["equity"]),
        "fcf": fcf, "fcf_margin": div(fcf, y["revenue"]), "capex_revenue": div(y["capex"], y["revenue"]),
    }


def valuation(con, cid, data, cfg, wacc=None, rf=None, price=None):
    """Base case uses the same CAPM method for every company. wacc, rf and price allow re-runs."""
    mk = {r["key"]: r["value"] for r in rows(con, "SELECT key,value FROM market")}
    mk["us10y"] = rf or mk["us10y"]; price = price or cfg["price"]; items = cfg.get("net_debt_items")
    by, y = cfg["base_year"], data[cfg["base_year"]]
    prev = data[by - 1]
    debt = lambda d: d["long_term_debt"] + d["short_term_debt"]
    scen = {r["name"]: r for r in rows(con, "SELECT * FROM scenario WHERE company_id=?", cid)}
    erp = sum(mk[k] * w for k, w in cfg["erp_weights"].items())
    kd = y["finance_cost"] / ((debt(y) + debt(prev)) / 2)
    mcap = price * cfg["shares"]
    debt_now = sum(x[1] for x in items if x[1] > 0) if items else debt(y)
    capm = capm_wacc(mk["us10y"], erp, mk["beta_u"], debt_now, mcap, kd, scen["Base"]["tax"])
    base_wacc = wacc or capm["wacc"]
    net_debt = sum(x[1] for x in items) if items else debt(y) - y["cash"]
    margin0 = (y["ebit"] + cfg.get("base_margin_addback", 0)) / y["revenue"]
    nci = y.get("nci") or 0.0
    args = (y["revenue"], margin0, net_debt, nci, cfg["shares"])

    def scenario(r):
        return Scenario(r["growth"], r["ebit_margin"], r["tax"], r["capex_pct"], r["dep_pct"], r["nwc_pct"],
                        base_wacc + r["wacc_spread"], r["terminal_growth"],
                        capex0=y["capex"] / y["revenue"], dep0=y["depreciation"] / y["revenue"])
    out = {n: {**dcf(*args, scenario(r)), "assumptions": {**r, "wacc": base_wacc + r["wacc_spread"]}}
           for n, r in scen.items()}
    b = scenario(scen["Base"])
    dw, dg, dm = [-.02, -.01, 0, .01, .02], [-.01, -.005, 0, .005, .01], [-.02, -.01, 0, .01, .02]
    grid = lambda s: dcf(*args, s)["per_share"]
    sens = {"wacc": [b.wacc + d for d in dw], "tg": [b.terminal_growth + d for d in dg],
            "margin": [b.ebit_margin + d for d in dm],
            "wacc_tg": [[grid(replace(b, wacc=b.wacc + w, terminal_growth=b.terminal_growth + g)) for g in dg] for w in dw],
            "wacc_margin": [[grid(replace(b, wacc=b.wacc + w, ebit_margin=b.ebit_margin + m)) for m in dm] for w in dw]}
    mid = out["Base"]["per_share"]
    return {"base_year": by, "price": price, "price_date": cfg["price_date"], "price_url": cfg["price_url"],
            "shares": cfg["shares"], "market_cap": mcap, "erp": erp, "kd": kd, "capm": capm, "base_wacc": base_wacc,
            "wacc_note": cfg.get("erp_note", ""), "company_rate_note": cfg["company_rate_note"], "net_debt": net_debt,
            "margin0": margin0, "margin_note": cfg.get("base_margin_addback_note", ""),
            "addback": cfg.get("base_margin_addback", 0), "nci": nci,
            "capex0": y["capex"] / y["revenue"], "dep0": y["depreciation"] / y["revenue"],
            "net_debt_items": items or [], "net_debt_note": cfg.get("net_debt_note", ""), "net_debt_source": cfg.get("net_debt_source"), "debt_now": debt_now, "scenarios": out, "sensitivity": sens,
            "price_check": price_check(price, out["Pessimistic"]["per_share"], mid, out["Optimistic"]["per_share"])}


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def axis_scores(con, cid, ms, years5, val):
    """Each axis is the plain average of its parts. Anchors are judgement and are listed in the README."""
    last = ms[years5[-1]]
    # M-Score and accruals look for inflated profit. In a loss year a "good" value says little,
    # so neither part may score above 50.
    cap = LOSS_CAP if last["_loss"] else 100.0
    capped = lambda s: None if s is None else min(s, cap)
    cagr = last["_rev5"]
    parts = {
        "earnings_quality": {
            "Beneish M-Score (latest)": (last["m_score"], capped(scale(last["m_score"], -1.0, -2.8))),
            "Accruals / assets (5-yr average)": (mean(ms[y]["accruals"] for y in years5),
                                                 capped(scale(mean(ms[y]["accruals"] for y in years5), .05, -.05))),
            "Years with a profit backed by cash (of 5)": (sum(ms[y]["cash_backed"] for y in years5),
                                                          20.0 * sum(ms[y]["cash_backed"] for y in years5))},
        "financial_health": {
            "Altman Z''": (last["z_score"], scale(last["z_score"], 1.1, 2.6)),
            "Current ratio": (last["current_ratio"], scale(last["current_ratio"], .8, 1.8)),
            "Interest cover": (last["interest_cover"], scale(last["interest_cover"], 1, 6)),
            "Net debt / EBITDA": (last["net_debt_ebitda"], 0.0 if last["ebitda"] <= 0 else scale(last["net_debt_ebitda"], 5, 1))},
        "future": {
            "Revenue growth a year (5 years)": (cagr, scale(cagr, -.05, .08)),
            "EBIT margin against its prior 5-yr average": (last["_margin_gap"], scale(last["_margin_gap"], -.05, .03)),
            "ROIC minus WACC": (last["roic"] - val["base_wacc"], scale(last["roic"] - val["base_wacc"], -.05, .05)),
            "Free cash flow margin (5-yr average)": (mean(ms[y]["fcf_margin"] for y in years5),
                                                     scale(mean(ms[y]["fcf_margin"] for y in years5), -.05, .08))},
    }
    for axis in ("governance", "strategy"):
        parts[axis] = {r["topic"]: (None, r["score"]) for r in rows(
            con, "SELECT topic,score FROM opinion WHERE company_id=? AND axis=? AND score IS NOT NULL", cid, axis)}
    risks = rows(con, "SELECT likelihood*impact x FROM risk WHERE company_id=?", cid)
    # The five highest only, so that adding a minor point can never improve the score.
    avg = mean(sorted((r["x"] for r in risks), reverse=True)[:5])
    parts["risk"] = {"Likelihood x impact, five highest (1-25)": (avg, 100 - 4 * avg)}
    return parts, {a: mean(v[1] for v in parts[a].values()) for a in AXES}


def restatements(con, cid):
    return rows(con, """SELECT c.fiscal_year, c.item, f.value original, c.value later, c.source_id, c.page
        FROM comparative c JOIN fact f USING (company_id, fiscal_year, item)
        WHERE c.company_id=? AND f.value IS NOT NULL AND ABS(c.value-f.value) > 0.01*MAX(ABS(f.value),1)
        ORDER BY 1,2""", cid)


def enron(con):
    """Strict result first (not computable), then a labelled proxy run and how far SGAI would have to go."""
    d = db.years(con, "enron")
    strict = f.beneish(d[2000], d[1999])
    proxy = {y: {**d[y], "sga": d[y]["operating_expenses"]} for y in d}
    p = f.beneish(proxy[2000], proxy[1999])
    rest = p.value - f.BENEISH["SGAI"] * p.parts["SGAI"]
    return {"strict_value": strict.value, "strict_reason": strict.reason, "proxy_value": p.value, "proxy_parts": p.parts,
            "without_sgai": rest, "sgai_needed": (f.BENEISH_THRESHOLD - rest) / f.BENEISH["SGAI"],
            "threshold": f.BENEISH_THRESHOLD, "facts": rows(con, "SELECT * FROM fact WHERE company_id='enron'")}


def run(path=":memory:"):
    con = load(path)
    cfgs = json.loads((DATA / "valuation.json").read_text())
    fx = {r["currency"]: r for r in rows(con, "SELECT * FROM fx")}
    res = {"companies": {}, "weights": DEFAULT_WEIGHTS, "axes": AXES, "fx": fx, "compare_year": COMPARE_YEAR}
    for cid in ORDER:
        check = db.cross_check(con, cid)
        if not all(r["agree"] for r in check):
            raise SystemExit(f"{cid}: Python and SQL disagree")
        data, cfg = db.years(con, cid), cfgs[cid]
        tax = con.execute("SELECT tax FROM scenario WHERE company_id=? AND name='Base'", (cid,)).fetchone()[0]
        ms = {y: metrics(data[y], data.get(y - 1), tax) for y in sorted(data)}
        ys = sorted(data)
        for y in ys:
            ms[y]["_loss"] = data[y]["net_income"] < 0
        for y in ys[5:]:
            ms[y]["_rev5"] = (data[y]["revenue"] / data[y - 5]["revenue"]) ** (1 / 5) - 1
            ms[y]["_margin_gap"] = ms[y]["ebit_margin"] - mean(ms[k]["ebit_margin"] for k in range(y - 5, y))
        val = valuation(con, cid, data, cfg)
        parts, scores = axis_scores(con, cid, ms, ys[-5:], val)
        alts = []                                # same model, other discount rates or dates
        runs = [(f"Company's own rate, {r:.1%}", {"wacc": r}) for r in cfg["company_rates"]]
        if "dated_check" in cfg:
            runs.append((cfg["dated_check"]["label"], {k: cfg["dated_check"][k] for k in ("rf", "price")}))
        for label, kw in [("CAPM, main case", {})] + runs:
            w = valuation(con, cid, data, cfg, **kw)
            sc = axis_scores(con, cid, ms, ys[-5:], w)[1]
            alts.append({"label": label, "wacc": w["base_wacc"], "value": w["scenarios"]["Base"]["per_share"], "price": w["price"],
                         "position": w["price_check"]["position"], "base_vs_price": w["price_check"]["base_vs_price"], "total": total(sc, DEFAULT_WEIGHTS), "verdict": verdict(sc, DEFAULT_WEIGHTS)})
        info = rows(con, "SELECT * FROM company WHERE id=?", cid)[0]
        res["companies"][cid] = {
            "info": info, "years": ys[-5:], "base_year": ys[0], "facts": data, "metrics": ms, "valuation": val,
            "parts": parts, "scores": scores, "total": total(scores, DEFAULT_WEIGHTS),
            "verdict": verdict(scores, DEFAULT_WEIGHTS), "weights_test": weight_sensitivity(scores),
            "opinions": rows(con, "SELECT * FROM opinion WHERE company_id=?", cid),
            "risks": rows(con, "SELECT *, likelihood*impact AS rating FROM risk WHERE company_id=? ORDER BY rating DESC, id", cid),
            "restatements": restatements(con, cid), "alternatives": alts, "cross_check": check,
            "fact_rows": rows(con, "SELECT * FROM fact WHERE company_id=? ORDER BY fiscal_year,item", cid)}
    res["enron"] = enron(con)
    res["sources"] = rows(con, "SELECT * FROM source")
    res["market"] = rows(con, "SELECT * FROM market")
    return res, con
