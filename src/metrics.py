"""Step 2 - compute five financial health metrics for every company.

All five use simple school-level formulas:
    ROE              = Net Profit / (Equity Capital + Reserves) x 100
    Net Margin       = Net Profit / Sales x 100
    Debt to Equity   = Borrowings / (Equity Capital + Reserves)
    3-yr CAGR        = (Latest / Value 3 years ago) ^ (1/3) - 1
"""

import sqlite3

import pandas as pd

from src.config import DB_PATH, MAX_BELIEVABLE_ROE


def cagr(start: float, end: float, years: int) -> float | None:
    """Compound annual growth rate in %. Undefined when either value is not positive."""
    if pd.isna(start) or pd.isna(end) or start <= 0 or end <= 0:
        return None
    return ((end / start) ** (1 / years) - 1) * 100


def safe_divide(a: float, b: float) -> float | None:
    if pd.isna(a) or pd.isna(b) or b == 0:
        return None
    return a / b


def load_financials() -> pd.DataFrame:
    """One row per company-year: P&L joined with the balance sheet of the same year."""
    query = """
        SELECT p.company_id, p.year, p.sales, p.net_profit,
               b.equity_capital, b.reserves, b.borrowings
        FROM profit_loss p
        LEFT JOIN balance_sheet b ON b.company_id = p.company_id AND b.year = p.year
        ORDER BY p.company_id, p.year
    """
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql(query, conn)


def company_metrics(history: pd.DataFrame) -> dict:
    """Metrics for one company, from its year-sorted history."""
    latest = history.iloc[-1]
    equity = latest["equity_capital"] + latest["reserves"]
    notes = []

    roe = safe_divide(latest["net_profit"], equity)
    roe = roe * 100 if roe is not None else None
    if roe is not None and (equity <= 0 or roe > MAX_BELIEVABLE_ROE):
        notes.append(f"ROE of {roe:.0f}% looks unrealistic (data check) - not scored")
        roe = None
    if pd.isna(latest["equity_capital"]):
        notes.append("Balance sheet not available for the latest year")

    margin = safe_divide(latest["net_profit"], latest["sales"])
    debt_to_equity = safe_divide(latest["borrowings"], equity) if equity and equity > 0 else None

    sales_cagr = profit_cagr = None
    if len(history) >= 4:
        three_years_ago = history.iloc[-4]
        sales_cagr = cagr(three_years_ago["sales"], latest["sales"], 3)
        profit_cagr = cagr(three_years_ago["net_profit"], latest["net_profit"], 3)
        if profit_cagr is None:
            notes.append("Profit growth undefined (loss in start or end year)")
    else:
        notes.append("Less than 4 years of history - growth not scored")

    return {
        "latest_year": latest["year"],
        "years_of_data": len(history),
        "sales": latest["sales"],
        "net_profit": latest["net_profit"],
        "roe": roe,
        "net_margin": margin * 100 if margin is not None else None,
        "debt_to_equity": debt_to_equity,
        "sales_cagr_3y": sales_cagr,
        "profit_cagr_3y": profit_cagr,
        "notes": "; ".join(notes),
    }


def compute_all_metrics() -> pd.DataFrame:
    financials = load_financials()
    rows = []
    for company_id, history in financials.groupby("company_id"):
        rows.append({"company_id": company_id, **company_metrics(history.reset_index(drop=True))})
    return pd.DataFrame(rows)
