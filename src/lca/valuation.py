"""Unlevered DCF: five explicit years, then Gordon growth."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Scenario:
    growth: float          # yearly revenue growth
    ebit_margin: float     # margin reached in year 5 (straight line from the base year)
    tax: float             # cash tax / zakat rate on positive EBIT
    capex_pct: float       # capex as % of revenue reached in year 5
    dep_pct: float         # depreciation as % of revenue reached in year 5
    nwc_pct: float         # working capital tied up per unit of extra revenue
    wacc: float
    terminal_growth: float
    capex0: float | None = None  # starting ratios; None = same as the year-5 target
    dep0: float | None = None


def capm_wacc(rf: float, erp: float, unlevered_beta: float, debt: float, market_cap: float,
              kd_pretax: float, tax: float) -> dict:
    """Cost of capital from sector beta relevered at the company's own debt/market-cap ratio."""
    beta = unlevered_beta * (1 + (1 - tax) * debt / market_cap)
    ke, wd = rf + beta * erp, debt / (debt + market_cap)
    return {"beta": beta, "ke": ke, "kd_after_tax": kd_pretax * (1 - tax), "debt_weight": wd,
            "wacc": ke * (1 - wd) + kd_pretax * (1 - tax) * wd}


def dcf(revenue: float, base_margin: float, net_debt: float, minorities: float,
        shares: float, s: Scenario, years: int = 5) -> dict:
    if s.wacc <= s.terminal_growth:
        raise ValueError("WACC must exceed terminal growth")
    pv, rev, rows = 0.0, revenue, []
    for t in range(1, years + 1):
        new = rev * (1 + s.growth)
        margin = base_margin + (s.ebit_margin - base_margin) * t / years
        ebit = new * margin
        c0 = s.capex_pct if s.capex0 is None else s.capex0
        d0 = s.dep_pct if s.dep0 is None else s.dep0
        capex = new * (c0 + (s.capex_pct - c0) * t / years)
        dep = new * (d0 + (s.dep_pct - d0) * t / years)
        fcf = ebit - max(ebit, 0) * s.tax + dep - capex - (new - rev) * s.nwc_pct
        pv += fcf / (1 + s.wacc) ** t
        rows.append({"year": t, "revenue": new, "ebit": ebit, "fcf": fcf})
        rev = new
    tv = rows[-1]["fcf"] * (1 + s.terminal_growth) / (s.wacc - s.terminal_growth)
    pv_tv = tv / (1 + s.wacc) ** years
    ev = pv + pv_tv
    equity = ev - net_debt - minorities
    # A negative equity value is reported as is: it means debt exceeds the modelled business value.
    return {"ev": ev, "equity": equity, "per_share": equity / shares, "rows": rows,
            "terminal_share": pv_tv / ev if ev else None}
