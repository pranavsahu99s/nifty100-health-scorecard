"""Step 1 - ETL: read the Excel files, clean them, and load them into SQLite.

Extract  -> pandas.read_excel
Transform -> standardise years, drop junk rows, remove duplicates
Load     -> sqlite3 tables
"""

import re
import sqlite3

import pandas as pd

from src.config import DB_PATH, RAW_DIR, SCHEMA_PATH, SOURCE_FILES

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], start=1)}


def parse_year(raw) -> str | None:
    """Turn the many year formats in the files into one format: 'YYYY-MM'.

    'Mar 2024' -> '2024-03'   'Mar-13' -> '2013-03'   '2019' -> '2019-03'
    'Mar 2016 9m' -> '2016-03'   'TTM' -> None (not a real year)
    """
    text = str(raw).strip()
    match = re.match(r"([A-Za-z]{3})[\s-]*(\d{2,4})", text)
    if match:
        month = MONTHS.get(match.group(1).lower())
        year = int(match.group(2))
        if year < 100:
            year += 2000
        return f"{year}-{month:02d}" if month else None
    if re.fullmatch(r"\d{4}", text):  # bare year, Indian fiscal year ends in March
        return f"{text}-03"
    return None


def read_source(name: str) -> pd.DataFrame:
    file_name, header_row = SOURCE_FILES[name]
    df = pd.read_excel(RAW_DIR / file_name, header=header_row)
    df.columns = [str(c).strip().lower() for c in df.columns]
    text_columns = df.select_dtypes(include=["object", "string"]).columns
    df[text_columns] = df[text_columns].apply(lambda col: col.str.strip())  # some names end in a stray newline
    return df


def clean_statement(df: pd.DataFrame, valid_ids: set[str]) -> tuple[pd.DataFrame, dict]:
    """Clean a yearly financial statement and report what was removed."""
    stats = {"rows_in": len(df)}

    df = df.copy()
    df["year"] = df["year"].map(parse_year)
    bad_year = df["year"].isna()
    stats["dropped_bad_year"] = int(bad_year.sum())
    df = df[~bad_year]

    unknown = ~df["company_id"].isin(valid_ids)
    stats["dropped_unknown_company"] = int(unknown.sum())
    df = df[~unknown]

    before = len(df)
    df = df.drop_duplicates(subset=["company_id", "year"], keep="first")
    stats["dropped_duplicates"] = before - len(df)

    stats["rows_out"] = len(df)
    return df.drop(columns=["id"], errors="ignore").sort_values(["company_id", "year"]), stats


def build_database() -> pd.DataFrame:
    """Run the full ETL and return a small audit table (one row per table)."""
    companies = read_source("companies")[["id", "company_name", "about_company", "website"]]
    sectors = read_source("sectors")[["company_id", "broad_sector", "sub_sector"]]
    companies = companies.merge(sectors, left_on="id", right_on="company_id", how="left").drop(columns="company_id")
    companies = companies.rename(columns={"id": "company_id", "broad_sector": "sector"})
    companies["company_name"] = companies["company_name"].str.split("\n").str[0].str.strip()  # drop pasted taglines
    valid_ids = set(companies["company_id"])

    profit_loss, pl_stats = clean_statement(read_source("profit_loss"), valid_ids)
    balance_sheet, bs_stats = clean_statement(read_source("balance_sheet"), valid_ids)

    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(SCHEMA_PATH.read_text())  # fresh tables with primary and foreign keys
        companies.to_sql("companies", conn, if_exists="append", index=False)
        profit_loss.to_sql("profit_loss", conn, if_exists="append", index=False)
        balance_sheet.to_sql("balance_sheet", conn, if_exists="append", index=False)

    audit = pd.DataFrame(
        [
            {"table": "companies", "rows_in": len(companies), "rows_out": len(companies)},
            {"table": "profit_loss", **pl_stats},
            {"table": "balance_sheet", **bs_stats},
        ]
    ).fillna(0)
    counts = audit.columns.drop("table")
    audit[counts] = audit[counts].astype(int)
    return audit
