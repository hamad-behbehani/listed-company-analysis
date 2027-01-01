"""Build the SQLite database and compare the Python and SQL versions of each index."""
import sqlite3
from pathlib import Path
from . import formulas as f

SCHEMA = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"


def connect(path=":memory:") -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA.read_text())
    return con


def years(con, company: str) -> dict[int, dict]:
    out: dict[int, dict] = {}
    for r in con.execute("SELECT fiscal_year, item, value FROM fact WHERE company_id=?", (company,)):
        out.setdefault(r["fiscal_year"], {})[r["item"]] = r["value"]
    return out


def cross_check(con, company: str, tol=1e-9) -> list[dict]:
    """Python result against SQL view for every year; 'agree' must be True everywhere."""
    data, rows = years(con, company), []
    for fy in sorted(data):
        pairs = [("altman", f.altman_z2(data[fy]), "SELECT z2 FROM v_altman WHERE company_id=? AND fiscal_year=?")]
        if fy - 1 in data:
            pairs.append(("beneish", f.beneish(data[fy], data[fy - 1]),
                          "SELECT m_score FROM v_beneish WHERE company_id=? AND fiscal_year=?"))
        for name, py, q in pairs:
            got = con.execute(q, (company, fy)).fetchone()
            sql = got[0] if got else None
            agree = (py.value is None) if sql is None else py.value is not None and abs(py.value - sql) < tol
            rows.append({"year": fy, "index": name, "python": py.value, "sql": sql,
                         "agree": agree, "reason": py.reason})
    return rows
