-- Listed-company analysis database (SQLite).
-- FACT rows are copied from filings. CALC lives in views and in Python. OPINION rows are
-- analyst judgements and always carry evidence. The three never share a table.
PRAGMA foreign_keys = ON;

CREATE TABLE company (
  id TEXT PRIMARY KEY, name TEXT NOT NULL, country TEXT NOT NULL, exchange TEXT NOT NULL,
  ticker TEXT NOT NULL, currency TEXT NOT NULL, gaap TEXT NOT NULL CHECK (gaap IN ('IFRS','US GAAP')),
  fiscal_year_end TEXT NOT NULL, tax_regime TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('core','comparator','indicator_test'))
);
CREATE TABLE source (
  id TEXT PRIMARY KEY, company_id TEXT NOT NULL REFERENCES company(id),
  title TEXT NOT NULL, url TEXT NOT NULL, published TEXT, retrieved TEXT NOT NULL
);
-- value is in units of the reporting currency (not thousands). NULL = not disclosed / not found;
-- a NULL must say why. A number must have a source and a page.
CREATE TABLE fact (
  company_id TEXT NOT NULL REFERENCES company(id), fiscal_year INTEGER NOT NULL,
  item TEXT NOT NULL, value REAL, source_id TEXT REFERENCES source(id), page TEXT, note TEXT,
  PRIMARY KEY (company_id, fiscal_year, item),
  CHECK ((value IS NOT NULL AND source_id IS NOT NULL AND page IS NOT NULL)
      OR (value IS NULL AND note IS NOT NULL))
);
-- Prior-year figure as re-presented in the following year's report: the restatement check.
CREATE TABLE comparative (
  company_id TEXT NOT NULL REFERENCES company(id), fiscal_year INTEGER NOT NULL,
  item TEXT NOT NULL, value REAL NOT NULL, source_id TEXT NOT NULL REFERENCES source(id),
  page TEXT NOT NULL, PRIMARY KEY (company_id, fiscal_year, item)
);
CREATE TABLE opinion (
  id INTEGER PRIMARY KEY, company_id TEXT NOT NULL REFERENCES company(id), axis TEXT NOT NULL,
  topic TEXT NOT NULL, judgement TEXT NOT NULL, evidence TEXT NOT NULL,
  source_id TEXT NOT NULL REFERENCES source(id), page TEXT,
  score REAL CHECK (score BETWEEN 0 AND 100)   -- NULL = not scored (SWOT lines)
);
CREATE TABLE market (                           -- public prices and rates used in the valuation
  key TEXT PRIMARY KEY, value REAL NOT NULL, as_of TEXT NOT NULL, url TEXT NOT NULL, note TEXT
);
CREATE TABLE scenario (                         -- valuation assumptions: opinion, never fact
  company_id TEXT NOT NULL REFERENCES company(id), name TEXT NOT NULL,
  growth REAL, ebit_margin REAL, tax REAL, capex_pct REAL, dep_pct REAL, nwc_pct REAL,
  wacc_spread REAL, terminal_growth REAL, rationale TEXT NOT NULL,
  PRIMARY KEY (company_id, name)
);
CREATE TABLE risk (
  id INTEGER PRIMARY KEY, company_id TEXT NOT NULL REFERENCES company(id), title TEXT NOT NULL,
  likelihood INTEGER NOT NULL CHECK (likelihood BETWEEN 1 AND 5),
  impact INTEGER NOT NULL CHECK (impact BETWEEN 1 AND 5),
  evidence TEXT NOT NULL, benign_explanation TEXT NOT NULL, consequence TEXT NOT NULL, next_step TEXT NOT NULL,
  source_id TEXT NOT NULL REFERENCES source(id), page TEXT
);
CREATE TABLE fx (currency TEXT, rate_date TEXT, usd_per_unit REAL NOT NULL, url TEXT NOT NULL,
  PRIMARY KEY (currency, rate_date));

-- One row per company-year. NULL propagates, so an index with a missing component stays NULL.
CREATE VIEW v_wide AS
SELECT company_id, fiscal_year,
  MAX(CASE item WHEN 'revenue' THEN value END) revenue,
  MAX(CASE item WHEN 'cogs' THEN value END) cogs,
  MAX(CASE item WHEN 'sga' THEN value END) sga,
  MAX(CASE item WHEN 'depreciation' THEN value END) depreciation,
  MAX(CASE item WHEN 'ebit' THEN value END) ebit,
  MAX(CASE item WHEN 'net_income' THEN value END) net_income,
  MAX(CASE item WHEN 'cfo' THEN value END) cfo,
  MAX(CASE item WHEN 'receivables' THEN value END) receivables,
  MAX(CASE item WHEN 'current_assets' THEN value END) current_assets,
  MAX(CASE item WHEN 'ppe' THEN value END) ppe,
  MAX(CASE item WHEN 'total_assets' THEN value END) total_assets,
  MAX(CASE item WHEN 'current_liabilities' THEN value END) current_liabilities,
  MAX(CASE item WHEN 'long_term_debt' THEN value END) long_term_debt,
  MAX(CASE item WHEN 'total_liabilities' THEN value END) total_liabilities,
  MAX(CASE item WHEN 'retained_earnings' THEN value END) retained_earnings,
  MAX(CASE item WHEN 'equity' THEN value END) equity
FROM fact GROUP BY company_id, fiscal_year;

-- SECOND METHOD: the indices written again in SQL, independently of src/lca/formulas.py.
CREATE VIEW v_beneish AS
WITH c AS (
  SELECT t.company_id, t.fiscal_year,
    (t.receivables/t.revenue)/(p.receivables/p.revenue) dsri,
    ((p.revenue-p.cogs)/p.revenue)/((t.revenue-t.cogs)/t.revenue) gmi,
    (1-(t.current_assets+t.ppe)/t.total_assets)/(1-(p.current_assets+p.ppe)/p.total_assets) aqi,
    t.revenue/p.revenue sgi,
    (p.depreciation/(p.depreciation+p.ppe))/(t.depreciation/(t.depreciation+t.ppe)) depi,
    (t.sga/t.revenue)/(p.sga/p.revenue) sgai,
    ((t.long_term_debt+t.current_liabilities)/t.total_assets)
      /((p.long_term_debt+p.current_liabilities)/p.total_assets) lvgi,
    (t.net_income-t.cfo)/t.total_assets tata
  FROM v_wide t JOIN v_wide p ON p.company_id=t.company_id AND p.fiscal_year=t.fiscal_year-1)
SELECT *, -4.84+0.92*dsri+0.528*gmi+0.404*aqi+0.892*sgi+0.115*depi-0.172*sgai-0.327*lvgi+4.679*tata m_score
FROM c;

CREATE VIEW v_altman AS
SELECT company_id, fiscal_year,
  6.56*(current_assets-current_liabilities)/total_assets + 3.26*retained_earnings/total_assets
  + 6.72*ebit/total_assets + 1.05*equity/total_liabilities z2
FROM v_wide;
