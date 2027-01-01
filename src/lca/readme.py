"""Fill the result tables in README.md from the results, so they cannot drift from the other outputs."""
import re
from .pipeline import ROOT
from .scoring import AXES

NAMES = ["Al Mawashi", "Almarai", "Agthia", "Tyson (comparator)"]


def tables(res):
    cs = list(res["companies"].values())
    row = lambda lab, f: f"| {lab} | " + " | ".join(f(c) for c in cs) + " |"
    d = lambda c: 3 if c["valuation"]["price"] < 1 else 2
    last = lambda c: c["metrics"][c["years"][-1]]
    dcf = lambda c: " / ".join(f"{c['valuation']['scenarios'][k]['per_share']:.{d(c)}f}" for k in ("Pessimistic", "Base", "Optimistic")) + " " + c["info"]["currency"]
    a = ["| | " + " | ".join(NAMES) + " |", "|---" * 5 + "|", row("Latest fiscal year", lambda c: str(c["years"][-1])),
         row("**Weighted score**", lambda c: f"**{c['total']:.0f}**"), row("**Company verdict**", lambda c: f"**{c['verdict']}**")]
    a += [row(x.replace("_", " ").capitalize(), lambda c, x=x: f"{c['scores'][x]:.0f}") for x in AXES]
    a += [row("Beneish M-Score", lambda c: f"{last(c)['m_score']:.2f}"), row("Altman Z''", lambda c: f"{last(c)['z_score']:.2f}"),
          row("DCF per share: low / base / high", dcf), row("Share price, 31 December 2026", lambda c: f"{c['valuation']['price']:.{d(c)}f}"),
          row("**Price check**", lambda c: f"**{c['valuation']['price_check']['position']}**"), row("Base value against price", lambda c: f"{c['valuation']['price_check']['base_vs_price']:+.1%}")]
    b = ["| Case | WACC | Base value | Price | Base against price | Price check | Company verdict |", "|---|---|---|---|---|---|---|"]
    for n, c in zip(NAMES, cs):
        b += [f"| {n}: {x['label']} | {x['wacc']:.1%} | {x['value']:.{d(c)}f} | {x['price']:.{d(c)}f} | {x['base_vs_price']:+.{1 if abs(x['base_vs_price']) < .01 else 0}%} | {x['position']} | {x['verdict']} |" for x in c["alternatives"]]
    return {"results": "\n".join(a), "rates": "\n".join(b)}


def build(res):
    p = ROOT / "README.md"; s = p.read_text(encoding="utf-8")
    for k, t in tables(res).items():
        s = re.sub(rf"(<!-- {k}:start -->\n).*?(<!-- {k}:end -->)", lambda m: m[1] + t + "\n" + m[2], s, flags=re.S)
    p.write_text(s, encoding="utf-8")
