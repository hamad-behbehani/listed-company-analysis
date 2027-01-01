# Listed company analysis: is the company sound, and what deserves a closer look?

**[Open the live dashboard](https://hamad-behbehani.github.io/listed-company-analysis/)**

Audit-style analysis of listed food companies, built from official filings: **Al Mawashi** (Kuwait), **Almarai** (Saudi Arabia), **Agthia** (UAE), with **Tyson Foods** (US) as a comparator only.

> Educational analysis of public information. Not investment advice. A signal here means "worth examining". It never means that a company manipulates its accounts.

## Results

<!-- results:start -->
| | Al Mawashi | Almarai | Agthia | Tyson (comparator) |
|---|---|---|---|---|
| Latest fiscal year | 2025 | 2025 | 2025 | 2026 |
| **Weighted score** | **28** | **80** | **66** | **65** |
| **Company verdict** | **High risk** | **Strong** | **Needs follow-up** | **Needs follow-up** |
| Earnings quality | 40 | 99 | 100 | 82 |
| Financial health | 6 | 75 | 51 | 65 |
| Governance | 60 | 86 | 76 | 80 |
| Strategy | 25 | 66 | 42 | 45 |
| Future | 3 | 76 | 61 | 42 |
| Risk | 42 | 64 | 48 | 60 |
| Beneish M-Score | -3.68 | -2.73 | -2.86 | -2.71 |
| Altman Z'' | -1.95 | 2.86 | 2.29 | 3.57 |
| DCF per share: low / base / high | -0.073 / 0.026 / 0.207 KWD | 12.87 / 35.24 / 60.96 SAR | 0.24 / 3.24 / 8.97 AED | 25.96 / 76.45 / 152.02 USD |
| Share price, 31 December 2026 | 0.159 | 39.80 | 3.25 | 64.20 |
| **Price check** | **Within range** | **Within range** | **Within range** | **Within range** |
| Base value against price | -83.7% | -11.5% | -0.3% | +19.1% |
<!-- results:end -->

**Main findings**

1. **Al Mawashi** had operating losses in four of five years. Accumulated losses were 95% of capital at the end of 2025, and would have been 114% without a KD 4.0m transfer from the voluntary reserve that year. Nine-month 2026 profit of KD 2.96m includes a government subsidy of KD 5.45m; without it and a vessel gain, operations still lost about KD 3.0m. The verdict stays High risk under every weighting tested.
2. **Almarai** turns profit into cash every year and scores Strong under every weighting tested. The item to follow is expansion spending, which pushed free cash flow below zero in 2025.
3. **Agthia** lost 69% of its profit in 2025. Gross profit in Snacks fell by AED 123m and the segment moved to a loss. Goodwill equal to 69% of equity was not impaired, with discount rates of 9.7% to 17.0% and average terminal growth of 5.6%.
4. **The two indices answer different questions.** Al Mawashi has the best M-Score and the worst Z''. Beneish looks for inflated profit, and a company with heavy losses does not fit that pattern. For this reason M-Score and accruals score 50 at most in a loss year.
5. **Enron test.** The FY2000 10-K does not disclose SG&A, so the strict rule gives no score. A labelled proxy run gives -0.56, above -1.78. One case does not prove that the index is accurate.

**Why the verdict and the price are separate.** The project asks whether the company is sound. A share price does not answer that. In an earlier version, valuation was one of seven axes, and a move of less than 1% in Almarai's price changed its verdict: SAR 40.12 on 30 December 2026 gave Needs follow-up, SAR 39.80 on 31 December gave Strong. The company had not changed in one day. The verdict now uses six axes, and the price has its own line, which never enters the verdict.

**Reading the price check.** It says whether the share price is below, within or above the DCF range (pessimistic to optimistic), and how far the base value is from the price. The ranges are wide, so "within range" is a weak statement and does not mean fairly priced. Al Mawashi is within its range although its base value is 84% below the price.

**Do weights change the verdict?** Al Mawashi, Almarai and Tyson: never in the tests run (equal weights, and each axis removed or doubled). Agthia becomes Strong if earnings quality is doubled or financial health is removed.

**Do the discount rate and the date change the price check?** Yes, for three of the four. At the company's own rate, or the top of its range, the price of Al Mawashi, Almarai and Agthia is above the DCF range. The rate also feeds the ROIC spread in the Future axis, but no verdict changes.

<!-- rates:start -->
| Case | WACC | Base value | Price | Base against price | Price check | Company verdict |
|---|---|---|---|---|---|---|
| Al Mawashi: CAPM, main case | 7.5% | 0.026 | 0.159 | -84% | Within range | High risk |
| Al Mawashi: Company's own rate, 11.2% | 11.2% | -0.004 | 0.159 | -102% | Above range | High risk |
| Almarai: CAPM, main case | 7.7% | 35.24 | 39.80 | -11% | Within range | Strong |
| Almarai: Company's own rate, 7.0% | 7.0% | 42.71 | 39.80 | +7% | Within range | Strong |
| Almarai: Company's own rate, 15.0% | 15.0% | 5.22 | 39.80 | -87% | Above range | Strong |
| Almarai: 31 December 2025 inputs: US 10-year yield 4.18% and share price SAR 43.26 (ALM25, PDF p.30) | 6.9% | 44.11 | 43.26 | +2% | Within range | Strong |
| Agthia: CAPM, main case | 7.8% | 3.24 | 3.25 | -0.3% | Within range | Needs follow-up |
| Agthia: Company's own rate, 9.7% | 9.7% | 1.93 | 3.25 | -41% | Within range | Needs follow-up |
| Agthia: Company's own rate, 17.0% | 17.0% | -0.01 | 3.25 | -100% | Above range | Needs follow-up |
| Tyson (comparator): CAPM, main case | 6.8% | 76.45 | 64.20 | +19% | Within range | Needs follow-up |
<!-- rates:end -->

The main case uses one method for all four companies: CAPM, with prices and the US 10-year yield (5.21%) of 31 December 2026. The companies' own impairment rates are shown as a check. They are set for single units and can be pre-tax. The Almarai row for 31 December 2025 pairs the price and the yield of that day; the 4.18% yield comes from an outside review, and the closest page that could be opened quotes the same level on 8 January 2026.

## What is in the folder

| Path | Content |
|---|---|
| `index.html` | Opens the dashboard on GitHub Pages |
| `outputs/dashboard.html` | Interactive dashboard. One file, works offline, phone and desktop. |
| `outputs/analysis.xlsx` | Workbook with live formulas, editable weights and DCF inputs, sources sheet |
| `outputs/reports/` | One-page report per company: observation, evidence, risk, next step |
| `outputs/analysis.db` | SQLite database |
| `data/` | Inputs: facts with source and page, later comparatives, opinions, risks, scenarios, market rates |
| `sql/schema.sql` | Tables, plus both indices written again in SQL |
| `src/lca/` | `formulas`, `valuation`, `scoring`, `db`, `pipeline`, `excel`, `dashboard`, `reports` |
| `scripts/`, `tests/`, `tools/` | Extraction and checks, formula tests, phone-width check |

```
pip install -r requirements.txt
python scripts/write_opinions.py   # only after editing judgements
python build.py                    # rebuilds everything in outputs/
python -m pytest -q
python scripts/verify_excel.py     # needs LibreOffice
python scripts/verify_outputs.py   # dashboard, Excel, database, reports and README agree
node tools/mobile_check.mjs outputs/dashboard.html   # needs Chrome
```

The filings are not included. `data/sources.csv` has every link; `scripts/extract_facts.py RAW_DIR` reads them again and `scripts/verify_facts.py RAW_DIR` checks the facts against them.

## Method

- **Three layers.** Facts are copied from filings. Calculations are formulas over facts. Opinions carry evidence. They sit in separate tables and carry a label on the dashboard.
- **Three computations.** Python, SQL and Excel compute the indices separately. The build stops if Python and SQL disagree.
- **Beneish M-Score:** eight components, review level -1.78. **Altman Z'':** distress below 1.10, safe above 2.60. Not computed if an input is missing.
- **Figures as first reported.** When a later report changed a number, the change is recorded under governance.
- **FCF** = operating cash flow - capex - interest shown in financing. **ROIC** = after-tax EBIT / (equity + debt - cash).
- **DCF:** five years plus a terminal value, three scenarios, two sensitivity tables. WACC from CAPM with country equity premiums. The same CAPM method is used for every company. Al Mawashi uses its reported net debt of 30 September 2026 (KD 3.99m), which already includes the vessel sale and the subsidy.

**Score anchors (0 to 100, straight line between them)**

| Axis | Parts |
|---|---|
| Earnings quality | M-Score -1.0 to -2.8; 5-year accruals/assets 5% to -5%; years with a cash-backed profit 0 to 5. The first two score 50 at most if the latest year is a loss |
| Financial health | Z'' 1.1 to 2.6; current ratio 0.8 to 1.8; interest cover 1 to 6; net debt/EBITDA 5 to 1 (0 if EBITDA is negative) |
| Governance | Average of five checks: opinion, auditor change, timing, changed figures, related parties |
| Strategy | Average of Porter's five forces and strategic position |
| Future | 5-year growth -5% to 8%; EBIT margin against its prior 5-year average -5 to +3 points; ROIC - WACC -5 to +5 points; FCF margin -5% to 8% |
| Risk | 100 - 4 x average of likelihood x impact, five highest risks |

Default weights: 20, 20, 15, 10, 15, 10, in the order above. They add up to 90 and are rescaled to 100%. **Strong:** 70 or more and no weighted axis below 35. **High risk:** below 45. Anything else needs follow-up. The anchors, weights and limits are judgement and were not fitted to outcomes.

## Fair comparison

- Ratios use each company's own currency. US dollars are used for size only: 1 KWD = 3.2744 (0.3054 KWD per dollar), SAR 3.75 and AED 3.6725 per dollar, at 31 December 2025.
- IFRS puts most leases in debt. US GAAP keeps operating leases out of finance cost, so Tyson's debt excludes them.
- Tyson's year ends near 30 September and FY2026 has an extra week. Same-year tables use FY2025 for all. Scores use each company's latest year.
- Zakat, Kuwaiti levies, UAE corporate tax and US federal tax differ. EBIT ratios avoid this; ROIC and net margin do not.
- The Beneish and Altman limits come from US companies. They are a reason to look, not a judgement on a Gulf company.

## Limits

- Four companies are not a sample. Nothing here tests whether the score predicts failure.
- The Strong, follow-up and High risk limits were kept from the version with seven axes. Removing valuation raised Almarai from 76 to 80, Al Mawashi from 25 to 28 and Agthia from 65 to 66.
- Public documents only: no ledgers, no management interviews.
- The DCF is very sensitive. The terminal value is most of the result, and the ranges are wide. Cash flows start from the last fiscal year, while prices are from 31 December 2026. Al Mawashi's 2026 balance sheet is paired with 2025 revenue.
- Al Mawashi's filings are scans read by OCR, then checked by totals and by eye where a check failed.
- The Agthia FY2023 file on the company website is cut off, so FY2023 uses the comparative column of the FY2024 report.
- Agthia's filings read here give no revenue by country. The 20% Egypt weight in its cost of capital is a judgement.
- Agthia's growth includes acquisitions.
- The Egypt and Kuwait risk premiums are January 2026 estimates by Prof. Damodaran; the risk-free rate and all share prices are from 31 December 2026. The Almarai price page shows "Closed 31/12" without a year and was read on 1 January 2027.
- Al Mawashi's 2026 figures are reviewed, not audited, and are used only as later events.
