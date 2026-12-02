"""Streamlit dashboard for the Nifty 100 Company Health Scorecard.

Run:  streamlit run app.py
"""

import sqlite3

import pandas as pd
import plotly.express as px
import streamlit as st

from src.config import DB_PATH, GRADE_MEANING, SCORING_RULES
from src.screener import screen, sector_summary

st.set_page_config(page_title="Nifty 100 Health Scorecard", page_icon="📊", layout="wide")
PLOT_CONFIG = {"displayModeBar": False}

GRADE_COLORS = {"A": "#1a7f4b", "B": "#5b9bd5", "C": "#e3a21a", "D": "#c0392b", "N/A": "#9e9e9e"}
SERIES_COLOR = "#2a6fdb"
METRIC_LABELS = {key: rule["label"] for key, rule in SCORING_RULES.items()}
TABLE_COLUMNS = {
    "rank": "Rank",
    "company_name": "Company",
    "sector": "Sector",
    "health_score": "Score",
    "grade": "Grade",
    "roe": "ROE %",
    "net_margin": "Net Margin %",
    "debt_to_equity": "Debt/Equity",
    "sales_cagr_3y": "Sales CAGR %",
    "profit_cagr_3y": "Profit CAGR %",
}


@st.cache_data
def load(query: str, params: tuple = ()) -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql(query, conn, params=params)


def pretty(df: pd.DataFrame) -> pd.DataFrame:
    return df[list(TABLE_COLUMNS)].rename(columns=TABLE_COLUMNS).round(1)


def table(df: pd.DataFrame) -> None:
    """Show a table with clean number formatting."""
    numeric = df.select_dtypes("number").columns
    st.dataframe(df.round(1).style.format("{:g}", subset=numeric, na_rep="—"),
                 hide_index=True, width="stretch")
    if df[numeric].isna().any().any():
        st.caption("None = could not be calculated from the available data (see the company's data notes).")


if not DB_PATH.exists():
    st.error("Database not found. Run `python main.py` first.")
    st.stop()

scorecard = load("SELECT * FROM scorecard ORDER BY rank")

st.sidebar.title("Health Scorecard")
st.sidebar.caption("Nifty 100 · Bluestock Fintech")
PAGES = ["Overview", "Company Report Card", "Screener", "Sector Comparison", "Methodology"]
start = st.query_params.get("page", "Overview")  # allows links like ?page=Screener
page = st.sidebar.radio("Go to", PAGES, index=PAGES.index(start) if start in PAGES else 0)
st.sidebar.divider()
st.sidebar.caption(f"{len(scorecard)} companies · latest fiscal year {scorecard['latest_year'].max()[:4]}")

# ---------------------------------------------------------------- Overview
if page == "Overview":
    st.title("Nifty 100 Company Health Scorecard")
    st.write("Every company is rated 0–100 on five financial health measures and given a grade from A to D.")

    graded = scorecard[scorecard["grade"] != "N/A"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Companies analysed", len(scorecard))
    c2.metric("Average health score", f"{graded['health_score'].mean():.1f}")
    c3.metric("Grade A companies", int((graded["grade"] == "A").sum()))
    c4.metric("Grade D companies", int((graded["grade"] == "D").sum()))

    left, right = st.columns(2)
    with left:
        counts = graded["grade"].value_counts().reindex(["A", "B", "C", "D"], fill_value=0).reset_index()
        fig = px.bar(counts, x="grade", y="count", color="grade", color_discrete_map=GRADE_COLORS, text="count",
                     title="How many companies got each grade")
        fig.update_layout(showlegend=False, xaxis_title="Grade", yaxis_title="Companies")
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
    with right:
        fig = px.histogram(graded, x="health_score", nbins=10, title="Distribution of health scores",
                           color_discrete_sequence=[SERIES_COLOR])
        fig.update_layout(xaxis_title="Health score", yaxis_title="Companies", bargap=0.1)
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

    st.subheader("Top 10 healthiest companies")
    table(pretty(scorecard.head(10)))

# ---------------------------------------------------------------- Company Report Card
elif page == "Company Report Card":
    st.title("Company Report Card")
    names = scorecard.sort_values("company_name")
    wanted = st.query_params.get("company", "TCS")  # allows links like ?page=Company%20Report%20Card&company=INFY
    default = names["company_id"].eq(wanted)
    choice = st.selectbox("Choose a company", names["company_name"],
                          index=int(default.argmax()) if default.any() else 0)
    row = scorecard[scorecard["company_name"] == choice].iloc[0]

    st.subheader(f"{row['company_name']}  ·  {row['sector']} / {row['sub_sector']}")
    c1, c2, c3 = st.columns(3)
    c1.metric("Health score", f"{row['health_score']:.1f} / 100")
    c2.metric("Grade", row["grade"], help=GRADE_MEANING.get(row["grade"], ""))
    c3.metric("Rank", f"#{row['rank']} of {len(scorecard)}")
    st.info(f"**Grade {row['grade']}**: {GRADE_MEANING.get(row['grade'], '')}  ·  Confidence: {row['confidence']} "
            f"({row['metrics_scored']} of 5 metrics scored)")
    if row["notes"]:
        st.warning(f"Data notes: {row['notes']}")

    breakdown = pd.DataFrame(
        {
            "Metric": [METRIC_LABELS[m] for m in SCORING_RULES],
            "Value": [row[m] for m in SCORING_RULES],
            "Points (out of 20)": [row[f"{m}_points"] for m in SCORING_RULES],
        }
    )
    left, right = st.columns([3, 2])
    with left:
        st.markdown("**Score breakdown**")
        table(breakdown)
    with right:
        chart = breakdown.dropna(subset=["Points (out of 20)"])
        fig = px.bar(chart, x="Points (out of 20)", y="Metric", orientation="h", range_x=[0, 20],
                     color_discrete_sequence=[SERIES_COLOR])
        fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), yaxis_title=None)
        fig.update_yaxes(autorange="reversed")
        st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

    history = load("SELECT year, sales, net_profit FROM profit_loss WHERE company_id = ?", (row["company_id"],))
    history["Fiscal year"] = history["year"].str[:4]
    left, right = st.columns(2)
    for column, title, box in [("sales", "Sales (₹ crore)", left), ("net_profit", "Net profit (₹ crore)", right)]:
        fig = px.bar(history, x="Fiscal year", y=column, title=title, color_discrete_sequence=[SERIES_COLOR])
        fig.update_layout(yaxis_title="₹ crore")
        box.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

    about = load("SELECT about_company, website FROM companies WHERE company_id = ?", (row["company_id"],)).iloc[0]
    with st.expander("About the company"):
        st.write(about["about_company"])
        st.write(about["website"])

# ---------------------------------------------------------------- Screener
elif page == "Screener":
    st.title("Stock Screener")
    st.write("Set your criteria. The list updates instantly.")
    c1, c2, c3 = st.columns(3)
    sectors = c1.multiselect("Sector", sorted(scorecard["sector"].dropna().unique()))
    grades = c2.multiselect("Grade", ["A", "B", "C", "D"])
    min_score = c3.slider("Minimum health score", 0, 100, 0, step=5)
    c4, c5, c6 = st.columns(3)
    min_roe = c4.slider("Minimum ROE %", 0, 50, 0)
    max_de = c5.slider("Maximum Debt/Equity", 0.0, 5.0, 5.0, step=0.1)
    min_growth = c6.slider("Minimum sales growth %", 0, 50, 0)

    result = screen(scorecard, sectors=sectors, grades=grades, min_score=min_score,
                    min_roe=min_roe or None, max_debt_to_equity=max_de if max_de < 5 else None,
                    min_sales_growth=min_growth or None)
    st.success(f"{len(result)} companies match")
    table(pretty(result))
    st.download_button("Download as CSV", pretty(result).to_csv(index=False), "screener_result.csv", "text/csv")

# ---------------------------------------------------------------- Sector Comparison
elif page == "Sector Comparison":
    st.title("Sector Comparison")
    summary = sector_summary(scorecard)
    fig = px.bar(summary.sort_values("avg_score"), x="avg_score", y="sector", orientation="h", text="avg_score",
                 title="Average health score by sector", color_discrete_sequence=[SERIES_COLOR])
    fig.update_traces(textangle=0, textposition="outside")
    fig.update_layout(xaxis_title="Average health score", yaxis_title=None)
    st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)
    st.dataframe(
        summary.rename(columns={"sector": "Sector", "companies": "Companies", "avg_score": "Avg Score",
                                "avg_roe": "Avg ROE %", "avg_net_margin": "Avg Net Margin %",
                                "grade_a": "Grade A", "top_company": "Top Company"}),
        hide_index=True, width="stretch",
    )

    sector = st.selectbox("Look inside a sector", summary["sector"])
    inside = scorecard[scorecard["sector"] == sector]
    fig = px.bar(inside.sort_values("health_score"), x="health_score", y="company_name", orientation="h",
                 color="grade", color_discrete_map=GRADE_COLORS, title=f"Companies in {sector}",
                 category_orders={"grade": ["A", "B", "C", "D", "N/A"]})
    fig.update_layout(xaxis_title="Health score", yaxis_title=None, legend_title="Grade")
    st.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)

# ---------------------------------------------------------------- Methodology
else:
    st.title("How the score works")
    st.markdown(
        """
Each company earns **0–20 points on five measures**, using its latest full financial year.

| Measure | Formula | What it tells us |
|---|---|---|
| Return on Equity | Net Profit ÷ Shareholders' Equity × 100 | How well the company uses owners' money |
| Net Profit Margin | Net Profit ÷ Sales × 100 | How much of each ₹100 of sales is kept as profit |
| Debt to Equity | Borrowings ÷ Shareholders' Equity | How much the company relies on loans |
| Sales Growth | 3-year CAGR of sales | Is the business getting bigger? |
| Profit Growth | 3-year CAGR of net profit | Are profits growing? |

**Score = points earned ÷ points possible × 100.** A measure that cannot be calculated is skipped, not counted as zero.

**Grades:** A ≥ 75 · B ≥ 55 · C ≥ 40 · D below 40.

**Special rules**
- Banks and finance companies are not scored on Debt to Equity, because borrowing is their business.
- ROE above 150% is treated as a data problem and not scored.
- Growth needs at least 4 years of data and positive values at both ends.
"""
    )
    st.subheader("Points bands")
    bands = []
    for key, rule in SCORING_RULES.items():
        sign = "≥" if rule["direction"] == "higher" else "≤"
        bands.append({"Measure": rule["label"],
                      **{f"{pts} pts": f"{sign} {thr}" for thr, pts in rule["bands"]}, "0 pts": "otherwise"})
    st.dataframe(pd.DataFrame(bands), hide_index=True, width="stretch")
