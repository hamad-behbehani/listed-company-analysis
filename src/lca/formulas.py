"""Financial indicators. Pure functions over one or two years of reported figures.

Rule: if any input is missing (None) or a denominator is zero, the indicator is NOT computed.
The result then has value=None and a reason naming what was missing. Nothing is estimated.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Mapping, Optional

Year = Mapping[str, Optional[float]]

# Beneish (1999) eight-variable model and its usual review threshold.
BENEISH = {"DSRI": .920, "GMI": .528, "AQI": .404, "SGI": .892,
           "DEPI": .115, "SGAI": -.172, "LVGI": -.327, "TATA": 4.679}
BENEISH_CONST, BENEISH_THRESHOLD = -4.84, -1.78
# Altman Z'' (non-manufacturers / private): book equity, no sales term.
ALTMAN = {"X1": 6.56, "X2": 3.26, "X3": 6.72, "X4": 1.05}
ALTMAN_DISTRESS, ALTMAN_SAFE = 1.10, 2.60


@dataclass
class Result:
    value: Optional[float]
    reason: str = ""
    parts: dict = field(default_factory=dict)


def _missing(year: Year, keys, label: str) -> list[str]:
    return [f"{k} ({label})" for k in keys if year.get(k) is None]


def ratio(num: Optional[float], den: Optional[float], name: str = "ratio") -> Result:
    if num is None or den is None:
        return Result(None, f"{name}: input not disclosed")
    if den == 0:
        return Result(None, f"{name}: denominator is zero")
    return Result(num / den)


def beneish(cur: Year, prev: Year) -> Result:
    """M-Score. Above -1.78 is a sign worth examining, never proof of manipulation."""
    need = ["revenue", "cogs", "sga", "depreciation", "receivables", "current_assets", "ppe",
            "total_assets", "current_liabilities", "long_term_debt"]
    gaps = _missing(cur, need + ["net_income", "cfo"], "current") + _missing(prev, need, "prior")
    if gaps:
        return Result(None, "missing: " + ", ".join(gaps))

    def gross_margin(y): return (y["revenue"] - y["cogs"]) / y["revenue"]
    def soft_assets(y): return 1 - (y["current_assets"] + y["ppe"]) / y["total_assets"]
    def dep_rate(y): return y["depreciation"] / (y["depreciation"] + y["ppe"])
    def leverage(y): return (y["long_term_debt"] + y["current_liabilities"]) / y["total_assets"]
    try:
        parts = {
            "DSRI": (cur["receivables"] / cur["revenue"]) / (prev["receivables"] / prev["revenue"]),
            "GMI": gross_margin(prev) / gross_margin(cur),
            "AQI": soft_assets(cur) / soft_assets(prev),
            "SGI": cur["revenue"] / prev["revenue"],
            "DEPI": dep_rate(prev) / dep_rate(cur),
            "SGAI": (cur["sga"] / cur["revenue"]) / (prev["sga"] / prev["revenue"]),
            "LVGI": leverage(cur) / leverage(prev),
            "TATA": (cur["net_income"] - cur["cfo"]) / cur["total_assets"],
        }
    except ZeroDivisionError:
        return Result(None, "a component has a zero denominator")
    warn = ""
    if gross_margin(cur) <= 0 or gross_margin(prev) <= 0:
        # GMI flips sign when margin is negative, so the index stops meaning what it should.
        return Result(None, "gross margin is zero or negative, so GMI is not meaningful", parts)
    return Result(BENEISH_CONST + sum(BENEISH[k] * v for k, v in parts.items()), warn, parts)


def altman_z2(y: Year) -> Result:
    gaps = _missing(y, ["current_assets", "current_liabilities", "total_assets", "retained_earnings",
                        "ebit", "equity", "total_liabilities"], "current")
    if gaps:
        return Result(None, "missing: " + ", ".join(gaps))
    if not y["total_assets"] or not y["total_liabilities"]:
        return Result(None, "zero denominator")
    ta = y["total_assets"]
    parts = {"X1": (y["current_assets"] - y["current_liabilities"]) / ta,
             "X2": y["retained_earnings"] / ta, "X3": y["ebit"] / ta,
             "X4": y["equity"] / y["total_liabilities"]}
    return Result(sum(ALTMAN[k] * v for k, v in parts.items()), "", parts)


def altman_zone(z: Optional[float]) -> str:
    if z is None:
        return "not computed"
    return "distress zone" if z < ALTMAN_DISTRESS else "safe zone" if z > ALTMAN_SAFE else "grey zone"


def roic(y: Year, tax_rate: float) -> Result:
    """NOPAT / (equity + debt - cash), closing balances. Losses get no tax credit."""
    gaps = _missing(y, ["ebit", "equity", "total_debt", "cash"], "current")
    if gaps:
        return Result(None, "missing: " + ", ".join(gaps))
    nopat = y["ebit"] * (1 - tax_rate) if y["ebit"] > 0 else y["ebit"]
    return ratio(nopat, y["equity"] + y["total_debt"] - y["cash"], "ROIC")
