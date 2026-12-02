-- Nifty 100 Health Scorecard: database schema (SQLite)
-- Rebuilt from scratch on every pipeline run.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS scorecard;
DROP TABLE IF EXISTS balance_sheet;
DROP TABLE IF EXISTS profit_loss;
DROP TABLE IF EXISTS companies;

CREATE TABLE companies (
    company_id     TEXT PRIMARY KEY,          -- NSE ticker, e.g. TCS
    company_name   TEXT NOT NULL,
    about_company  TEXT,
    website        TEXT,
    sector         TEXT,
    sub_sector     TEXT
);

CREATE TABLE profit_loss (
    company_id         TEXT NOT NULL REFERENCES companies(company_id),
    year               TEXT NOT NULL,         -- 'YYYY-MM' (year end)
    sales              REAL,
    expenses           REAL,
    operating_profit   REAL,
    opm_percentage     REAL,
    other_income       REAL,
    interest           REAL,
    depreciation       REAL,
    profit_before_tax  REAL,
    tax_percentage     REAL,
    net_profit         REAL,
    eps                REAL,
    dividend_payout    REAL,
    PRIMARY KEY (company_id, year)
);

CREATE TABLE balance_sheet (
    company_id         TEXT NOT NULL REFERENCES companies(company_id),
    year               TEXT NOT NULL,
    equity_capital     REAL,
    reserves           REAL,
    borrowings         REAL,
    other_liabilities  REAL,
    total_liabilities  REAL,
    fixed_assets       REAL,
    cwip               REAL,
    investments        REAL,
    other_asset        REAL,
    total_assets       REAL,
    PRIMARY KEY (company_id, year)
);

CREATE TABLE scorecard (
    company_id             TEXT PRIMARY KEY REFERENCES companies(company_id),
    company_name           TEXT,
    sector                 TEXT,
    sub_sector             TEXT,
    latest_year            TEXT,
    years_of_data          INTEGER,
    sales                  REAL,
    net_profit             REAL,
    roe                    REAL,
    net_margin             REAL,
    debt_to_equity         REAL,
    sales_cagr_3y          REAL,
    profit_cagr_3y         REAL,
    notes                  TEXT,
    roe_points             INTEGER,
    net_margin_points      INTEGER,
    sales_cagr_3y_points   INTEGER,
    profit_cagr_3y_points  INTEGER,
    debt_to_equity_points  INTEGER,
    metrics_scored         INTEGER,
    confidence             TEXT CHECK (confidence IN ('High', 'Low')),
    health_score           REAL CHECK (health_score BETWEEN 0 AND 100),
    grade                  TEXT CHECK (grade IN ('A', 'B', 'C', 'D', 'N/A')),
    rank                   INTEGER
);
