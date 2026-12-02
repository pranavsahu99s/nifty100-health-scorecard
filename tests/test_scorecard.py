"""Unit tests for the cleaning, metric and scoring logic, plus a dashboard smoke test.

Run:  pytest -v
"""

import sqlite3

import pandas as pd
import pytest

from src.config import DB_PATH, ROOT, SCORING_RULES
from src.loader import clean_statement, parse_year
from src.metrics import cagr, safe_divide
from src.scoring import grade_for, points_for, score_company
from src.screener import screen


# ---------- loader ----------
@pytest.mark.parametrize(
    "raw, expected",
    [("Mar 2024", "2024-03"), ("Mar-13", "2013-03"), ("Dec 2012", "2012-12"),
     ("Mar 2016 9m", "2016-03"), ("2019", "2019-03"), ("TTM", None), ("2024.5", None)],
)
def test_parse_year_handles_every_format(raw, expected):
    assert parse_year(raw) == expected


def test_clean_statement_drops_bad_rows():
    raw = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "company_id": ["TCS", "TCS", "TCS", "XYZ"],
        "year": ["Mar 2024", "Mar 2024", "TTM", "Mar 2024"],
        "sales": [100, 999, 120, 50],
    })
    clean, stats = clean_statement(raw, valid_ids={"TCS"})
    assert clean["sales"].tolist() == [100]  # first duplicate kept
    assert stats == {"rows_in": 4, "dropped_bad_year": 1, "dropped_unknown_company": 1,
                     "dropped_duplicates": 1, "rows_out": 1}


# ---------- metrics ----------
def test_cagr_doubling_in_three_years():
    assert cagr(100, 200, 3) == pytest.approx(25.99, abs=0.01)


@pytest.mark.parametrize("start, end", [(0, 100), (-50, 100), (100, -10), (None, 100)])
def test_cagr_undefined_for_non_positive_values(start, end):
    assert cagr(start, end, 3) is None


def test_safe_divide_by_zero():
    assert safe_divide(10, 0) is None and safe_divide(10, 4) == 2.5


# ---------- scoring ----------
def test_points_higher_is_better():
    rule = SCORING_RULES["roe"]
    assert [points_for(v, rule) for v in (30, 20, 13, 9, 2)] == [20, 15, 10, 5, 0]


def test_points_lower_is_better():
    rule = SCORING_RULES["debt_to_equity"]
    assert [points_for(v, rule) for v in (0.0, 0.3, 0.9, 1.5, 4.0)] == [20, 15, 10, 5, 0]


def test_points_missing_value():
    assert points_for(None, SCORING_RULES["roe"]) is None


def test_grade_boundaries():
    assert [grade_for(s) for s in (100, 75, 74.9, 55, 40, 39.9)] == ["A", "A", "B", "B", "C", "D"]


def _company(**overrides):
    base = {"sector": "Information Technology", "roe": 30, "net_margin": 30,
            "debt_to_equity": 0, "sales_cagr_3y": 30, "profit_cagr_3y": 40}
    return pd.Series({**base, **overrides})


def test_perfect_company_scores_100():
    result = score_company(_company())
    assert result["health_score"] == 100 and result["grade"] == "A" and result["confidence"] == "High"


def test_missing_metric_is_skipped_not_zero():
    result = score_company(_company(profit_cagr_3y=None))
    assert result["health_score"] == 100 and result["metrics_scored"] == 4


def test_banks_not_scored_on_debt():
    result = score_company(_company(sector="Financials", debt_to_equity=10))
    assert result["debt_to_equity_points"] is None and result["health_score"] == 100


# ---------- screener ----------
def test_screener_filters_combine():
    df = pd.DataFrame({
        "company_id": ["A", "B", "C"], "sector": ["IT", "IT", "Energy"], "grade": ["A", "C", "A"],
        "health_score": [90, 45, 80], "roe": [25, 10, 30], "debt_to_equity": [0.1, 0.2, 3.0],
        "sales_cagr_3y": [20, 5, 15],
    })
    assert screen(df, grades=["A"])["company_id"].tolist() == ["A", "C"]
    assert screen(df, grades=["A"], max_debt_to_equity=1)["company_id"].tolist() == ["A"]
    assert screen(df, sectors=["IT"], min_roe=15)["company_id"].tolist() == ["A"]


# ---------- end-to-end on the real database ----------
@pytest.fixture(scope="module")
def scorecard():
    if not DB_PATH.exists():
        pytest.skip("run `python main.py` first")
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql("SELECT * FROM scorecard", conn)


def test_all_92_companies_present(scorecard):
    assert len(scorecard) == 92 and scorecard["company_id"].is_unique


def test_company_names_are_clean(scorecard):
    assert not scorecard["company_name"].str.contains("\n").any()
    assert (scorecard["company_name"] == scorecard["company_name"].str.strip()).all()


def test_scores_within_range(scorecard):
    assert scorecard["health_score"].between(0, 100).all()


def test_database_keys_are_enforced(scorecard):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        with pytest.raises(sqlite3.IntegrityError):  # duplicate (company, year) is rejected
            conn.execute("INSERT INTO profit_loss (company_id, year) SELECT company_id, year FROM profit_loss LIMIT 1")


def test_known_result_tcs_is_grade_a(scorecard):
    assert scorecard.set_index("company_id").at["TCS", "grade"] == "A"


@pytest.mark.parametrize("page", ["Overview", "Company Report Card", "Screener", "Sector Comparison", "Methodology"])
def test_dashboard_page_renders(page, scorecard):
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60)
    app.run()
    app.sidebar.radio[0].set_value(page).run()
    assert not app.exception
