"""Company verdict: six axis scores (0-100), weighted total, and the test of whether weights change it.

The share price is not an axis. price_check() reports it on its own line and never touches the verdict.
"""
from __future__ import annotations
from typing import Mapping, Optional

AXES = ["earnings_quality", "financial_health", "governance", "strategy", "future", "risk"]
DEFAULT_WEIGHTS = dict(zip(AXES, [20, 20, 15, 10, 15, 10]))
STRONG, HIGH_RISK, WEAK_AXIS = 70, 45, 35


def scale(x: Optional[float], bad: float, good: float) -> Optional[float]:
    """Linear 0-100 between a 'bad' and a 'good' anchor. Works in either direction."""
    if x is None:
        return None
    return max(0.0, min(100.0, 100 * (x - bad) / (good - bad)))


def total(scores: Mapping[str, Optional[float]], weights: Mapping[str, float]) -> Optional[float]:
    """Axes without a score are dropped and the remaining weights re-based."""
    used = [(scores[a], weights[a]) for a in AXES if scores.get(a) is not None and weights[a] > 0]
    w = sum(x[1] for x in used)
    return sum(s * k for s, k in used) / w if w else None


def verdict(scores, weights) -> str:
    t = total(scores, weights)
    if t is None:
        return "Not rated"
    if t < HIGH_RISK:
        return "High risk"
    # One very weak axis blocks "Strong", so a good average cannot hide it.
    weak = any(scores.get(a) is not None and scores[a] < WEAK_AXIS for a in AXES if weights[a] > 0)
    return "Strong" if t >= STRONG and not weak else "Needs follow-up"


def price_check(price: float, low: float, base: float, high: float) -> dict:
    """Where the price sits against the DCF range, and how far the base value is from the price."""
    position = "Below range" if price < low else "Above range" if price > high else "Within range"
    return {"position": position, "price": price, "low": low, "base": base, "high": high, "base_vs_price": base / price - 1}


def weight_sensitivity(scores, weights=DEFAULT_WEIGHTS) -> dict[str, str]:
    """Verdict under equal weights and with each axis doubled or removed in turn."""
    out = {"base": verdict(scores, weights), "equal": verdict(scores, {a: 1 for a in AXES})}
    for a in AXES:
        out[f"{a} x2"] = verdict(scores, {**weights, a: weights[a] * 2})
        out[f"{a} off"] = verdict(scores, {**weights, a: 0})
    return out
