"""Numbers below are made-up round figures used only to test arithmetic. They are not company data."""
import sqlite3, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lca import db, formulas as f, scoring as s, valuation as v

P = dict(revenue=1000, cogs=600, sga=100, depreciation=50, ebit=250, net_income=180, cfo=200,
         receivables=100, current_assets=400, ppe=450, total_assets=1000, current_liabilities=200,
         long_term_debt=200, total_liabilities=500, retained_earnings=300, equity=500)


def test_beneish_unchanged_company_is_the_textbook_constant():
    # All seven indices equal 1 when nothing changes; TATA = (180-200)/1000 = -0.02.
    r = f.beneish(P, P)
    assert [round(r.parts[k], 12) for k in f.BENEISH if k != "TATA"] == [1] * 7
    assert r.value == pytest.approx(-4.84 + .92 + .528 + .404 + .892 + .115 - .172 - .327 - .02 * 4.679)


def test_beneish_components_by_hand():
    c = {**P, "revenue": 1200, "receivables": 180, "cogs": 780, "net_income": 260}
    r = f.beneish(c, P).parts
    assert r["DSRI"] == pytest.approx(1.5)
    assert r["SGI"] == pytest.approx(1.2)
    assert r["GMI"] == pytest.approx(.4 / .35)
    assert r["TATA"] == pytest.approx(.06)


@pytest.mark.parametrize("item", ["sga", "cfo", "long_term_debt"])
def test_missing_component_blocks_the_index_and_is_named(item):
    r = f.beneish({**P, item: None}, P)
    assert r.value is None and item in r.reason


def test_negative_gross_margin_blocks_beneish():
    assert f.beneish({**P, "cogs": 1100}, P).value is None


def test_altman_by_hand():
    assert f.altman_z2(P).value == pytest.approx(6.56 * .2 + 3.26 * .3 + 6.72 * .25 + 1.05)
    assert [f.altman_zone(z) for z in (1, 2, 3, None)] == ["distress zone", "grey zone", "safe zone", "not computed"]


def test_roic():
    assert f.roic({**P, "total_debt": 300, "cash": 100}, .2).value == pytest.approx(200 / 700)


def test_dcf_matches_closed_form_perpetuity():
    # No growth, no reinvestment: EV must equal FCF / WACC exactly.
    sc = v.Scenario(0, .1, 0, 0, 0, 0, .1, 0)
    r = v.dcf(1000, .1, 200, 0, 10, sc)
    assert r["ev"] == pytest.approx(1000) and r["per_share"] == pytest.approx(80)
    with pytest.raises(ValueError):
        v.dcf(1000, .1, 0, 0, 1, v.Scenario(0, .1, 0, 0, 0, 0, .02, .03))


def test_scores_and_verdict():
    assert s.scale(5, 0, 10) == 50 and s.scale(0, 4, 0) == 100 and s.scale(99, 0, 10) == 100
    good = {a: 80 for a in s.AXES}
    assert s.verdict(good, s.DEFAULT_WEIGHTS) == "Strong"
    assert s.verdict({**good, "strategy": 20}, s.DEFAULT_WEIGHTS) == "Needs follow-up"
    assert s.verdict({a: 30 for a in s.AXES}, s.DEFAULT_WEIGHTS) == "High risk"
    assert s.total({**good, "risk": None}, s.DEFAULT_WEIGHTS) == pytest.approx(80)


def load(con, rows):
    con.execute("INSERT INTO company VALUES ('T','Test','-','-','-','-','IFRS','-','-','core')")
    con.execute("INSERT INTO source VALUES ('S','T','t','u',NULL,'2027-01-01')")
    for fy, data in rows.items():
        for k, x in data.items():
            con.execute("INSERT INTO fact VALUES ('T',?,?,?,'S','1',?)", (fy, k, x, None if x is not None else "n/d"))


def test_sql_and_python_agree_including_gaps():
    con = db.connect()
    load(con, {2023: P, 2024: {**P, "revenue": 1300, "receivables": 170, "ebit": -20}, 2025: {**P, "sga": None}})
    rows = db.cross_check(con, "T")
    assert len(rows) == 5 and all(r["agree"] for r in rows)
    assert [r["python"] is None for r in rows if r["index"] == "beneish"] == [False, True]


def test_number_without_page_is_rejected():
    con = db.connect()
    load(con, {})
    with pytest.raises(sqlite3.IntegrityError):
        con.execute("INSERT INTO fact VALUES ('T',2025,'revenue',5,'S',NULL,NULL)")


# ---------- the whole pipeline on the real data ----------
import pytest
from lca import db as _db
from lca.pipeline import run
from lca.valuation import Scenario as _S, dcf as _dcf, capm_wacc


@pytest.fixture(scope="module")
def result():
    return run()


def test_python_and_sql_agree_on_every_company_year(result):
    res, con = result
    for cid in res["companies"]:
        assert all(r["agree"] for r in _db.cross_check(con, cid)), cid


def test_every_number_has_source_and_page(result):
    _, con = result
    assert con.execute("SELECT COUNT(*) FROM fact WHERE value IS NOT NULL AND (source_id IS NULL OR page IS NULL)").fetchone()[0] == 0


def test_enron_is_not_scored_without_sga(result):
    e = result[0]["enron"]
    assert e["strict_value"] is None and "sga" in e["strict_reason"]
    assert e["proxy_value"] > e["threshold"]


def test_every_risk_has_benign_explanation_and_next_step(result):
    for c in result[0]["companies"].values():
        assert len(c["risks"]) >= 5
        assert all(r["benign_explanation"] and r["next_step"] for r in c["risks"])


def test_dcf_matches_hand_calculation():
    # No growth, no reinvestment gap, no tax: value is simply EBIT / WACC.
    s = _S(0, .10, 0, .05, .05, 0, .10, 0)
    assert _dcf(1000, .10, 200, 0, 10, s)["per_share"] == pytest.approx((100 / .10 - 200) / 10)


def test_capm_without_debt_is_cost_of_equity():
    w = capm_wacc(.05, .05, .5, 0, 100, .06, .2)
    assert w["wacc"] == pytest.approx(.075) and w["beta"] == .5


def test_scenarios_are_ordered(result):
    for c in result[0]["companies"].values():
        s = c["valuation"]["scenarios"]
        assert s["Pessimistic"]["per_share"] < s["Base"]["per_share"] < s["Optimistic"]["per_share"]


def test_one_pricing_date_and_one_wacc_method(result):
    res, _ = result
    rate = next(m for m in res["market"] if m["key"] == "us10y")
    for c in res["companies"].values():
        v = c["valuation"]
        assert v["price_date"] == rate["as_of"]
        assert v["base_wacc"] == v["capm"]["wacc"]


def test_loss_year_caps_earnings_quality(result):
    p = result[0]["companies"]["mawashi"]["parts"]["earnings_quality"]
    assert p["Beneish M-Score (latest)"][1] == 50 and p["Accruals / assets (5-yr average)"][1] == 50
    assert result[0]["companies"]["almarai"]["parts"]["earnings_quality"]["Accruals / assets (5-yr average)"][1] == 100


def test_mawashi_net_debt_is_the_reported_september_2026_figure(result):
    assert result[0]["companies"]["mawashi"]["valuation"]["net_debt"] == 11_730_706 - 7_744_006


def test_adding_a_minor_risk_cannot_raise_the_risk_score(result):
    c = result[0]["companies"]["mawashi"]
    top = sorted((r["rating"] for r in c["risks"]), reverse=True)[:5]
    assert len(c["risks"]) > 5 and c["scores"]["risk"] == pytest.approx(100 - 4 * sum(top) / 5)


def test_price_check_positions():
    assert s.price_check(5, 10, 20, 30)["position"] == "Below range"
    assert s.price_check(10, 10, 20, 30)["position"] == "Within range"
    assert s.price_check(31, 10, 20, 30)["position"] == "Above range"
    assert s.price_check(25, 10, 20, 30)["base_vs_price"] == pytest.approx(-.2)


def test_share_price_cannot_move_the_verdict(result, monkeypatch):
    """Almarai closed at SAR 40.12 on 30 Dec and 39.80 on 31 Dec 2026. Also try half and double the price."""
    import json as j
    from lca import pipeline
    base = {k: c["verdict"] for k, c in result[0]["companies"].items()}
    text = (pipeline.DATA / "valuation.json").read_text(); real = j.loads
    assert "valuation" not in s.AXES
    for factor in (.5, 40.12 / 39.80, 2):
        def scaled(x, factor=factor):
            d = real(x)
            if x == text:
                for c in d.values(): c["price"] *= factor
            return d
        monkeypatch.setattr(pipeline.json, "loads", scaled)
        again, _ = run()
        assert again["companies"]["almarai"]["valuation"]["price"] == pytest.approx(39.80 * factor)
        assert {k: c["verdict"] for k, c in again["companies"].items()} == base
