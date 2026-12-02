"""Run the whole pipeline: Excel -> SQLite -> metrics -> scores -> Excel report.

Usage:
    python main.py
"""

import sqlite3

import pandas as pd

from src.config import DB_PATH, OUTPUT_DIR
from src.loader import build_database
from src.metrics import compute_all_metrics
from src.scoring import build_scorecard
from src.screener import sector_summary


def main() -> None:
    print("Step 1/4  Loading and cleaning Excel files ...")
    audit = build_database()
    print(audit.to_string(index=False))

    print("\nStep 2/4  Computing metrics ...")
    metrics = compute_all_metrics()

    print("Step 3/4  Scoring companies ...")
    with sqlite3.connect(DB_PATH) as conn:
        companies = pd.read_sql("SELECT * FROM companies", conn)
        scorecard = build_scorecard(metrics, companies)
        scorecard.to_sql("scorecard", conn, if_exists="append", index=False)

    print("Step 4/4  Writing Excel report ...")
    OUTPUT_DIR.mkdir(exist_ok=True)
    report = OUTPUT_DIR / "health_scorecard.xlsx"
    with pd.ExcelWriter(report) as writer:
        scorecard.to_excel(writer, sheet_name="Scorecard", index=False)
        sector_summary(scorecard).to_excel(writer, sheet_name="Sector Summary", index=False)
        audit.to_excel(writer, sheet_name="Data Audit", index=False)

    print(f"\nDone. {scorecard['health_score'].notna().sum()} companies scored.")
    print(scorecard["grade"].value_counts().sort_index().to_string())
    print(f"Database: {DB_PATH}\nReport:   {report}")


if __name__ == "__main__":
    main()
