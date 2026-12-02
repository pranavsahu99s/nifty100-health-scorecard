"""Step 4 - filter the scorecard with simple, readable criteria."""

import sqlite3

import pandas as pd

from src.config import DB_PATH


def load_scorecard() -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql("SELECT * FROM scorecard ORDER BY rank", conn)


def screen(
    df: pd.DataFrame,
    sectors: list[str] | None = None,
    grades: list[str] | None = None,
    min_score: float = 0,
    min_roe: float | None = None,
    max_debt_to_equity: float | None = None,
    min_sales_growth: float | None = None,
) -> pd.DataFrame:
    """Return the companies that pass every filter that was given (None = filter off)."""
    mask = df["health_score"].fillna(-1) >= min_score
    if sectors:
        mask &= df["sector"].isin(sectors)
    if grades:
        mask &= df["grade"].isin(grades)
    if min_roe is not None:
        mask &= df["roe"] >= min_roe
    if max_debt_to_equity is not None:
        # Financials have no D/E score, so let them through this filter
        mask &= (df["debt_to_equity"] <= max_debt_to_equity) | (df["sector"] == "Financials")
    if min_sales_growth is not None:
        mask &= df["sales_cagr_3y"] >= min_sales_growth
    return df[mask].reset_index(drop=True)


def sector_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Average health and the best company of each sector."""
    best = df.dropna(subset=["health_score"]).sort_values("health_score", ascending=False).groupby("sector").head(1)
    summary = (
        df.groupby("sector")
        .agg(
            companies=("company_id", "count"),
            avg_score=("health_score", "mean"),
            avg_roe=("roe", "mean"),
            avg_net_margin=("net_margin", "mean"),
            grade_a=("grade", lambda g: (g == "A").sum()),
        )
        .round(1)
        .reset_index()
    )
    summary = summary.merge(best[["sector", "company_name"]].rename(columns={"company_name": "top_company"}), on="sector")
    return summary.sort_values("avg_score", ascending=False).reset_index(drop=True)
