"""Project-wide settings: file paths and the scoring rules.

Keeping every "magic number" here means an analyst can change a threshold
without touching the code that uses it.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
DB_PATH = ROOT / "data" / "scorecard.db"
SCHEMA_PATH = ROOT / "src" / "schema.sql"
OUTPUT_DIR = ROOT / "output"

# Source Excel files. Bluestock exports have one title row above the header.
SOURCE_FILES = {
    "companies": ("companies.xlsx", 1),
    "sectors": ("sectors.xlsx", 0),
    "profit_loss": ("profitandloss.xlsx", 1),
    "balance_sheet": ("balancesheet.xlsx", 1),
}

# Banks and NBFCs borrow as their business model, so debt-to-equity is not scored for them.
FINANCIALS_SECTOR = "Financials"

# A ROE above this is almost always a data problem (units mismatch or near-zero equity).
MAX_BELIEVABLE_ROE = 150

# Scoring bands: (threshold, points). The first band the value reaches wins.
# "higher" means bigger is better, "lower" means smaller is better.
SCORING_RULES = {
    "roe": {
        "label": "Return on Equity (%)",
        "direction": "higher",
        "bands": [(25, 20), (18, 15), (12, 10), (8, 5)],
    },
    "net_margin": {
        "label": "Net Profit Margin (%)",
        "direction": "higher",
        "bands": [(25, 20), (15, 15), (10, 10), (5, 5)],
    },
    "sales_cagr_3y": {
        "label": "Sales Growth, 3-yr CAGR (%)",
        "direction": "higher",
        "bands": [(25, 20), (15, 15), (10, 10), (5, 5)],
    },
    "profit_cagr_3y": {
        "label": "Profit Growth, 3-yr CAGR (%)",
        "direction": "higher",
        "bands": [(30, 20), (20, 15), (10, 10), (0, 5)],
    },
    "debt_to_equity": {
        "label": "Debt to Equity (x)",
        "direction": "lower",
        "bands": [(0.1, 20), (0.5, 15), (1.0, 10), (2.0, 5)],
    },
}

# Final score (0-100) to letter grade.
GRADES = [(75, "A"), (55, "B"), (40, "C"), (0, "D")]
GRADE_MEANING = {
    "A": "Excellent: strong on almost every measure",
    "B": "Good: healthy with one or two weak spots",
    "C": "Average: mixed signals, needs a closer look",
    "D": "Weak: several red flags",
}
