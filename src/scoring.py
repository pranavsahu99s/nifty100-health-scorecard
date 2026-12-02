"""Step 3 - turn the five metrics into a 0-100 health score and an A-D grade.

Each metric earns 0-20 points from the bands in config.SCORING_RULES.
Missing metrics are skipped, and the score is scaled to what was available:
    score = points earned / points possible x 100
"""

import pandas as pd

from src.config import FINANCIALS_SECTOR, GRADES, SCORING_RULES


def points_for(value: float | None, rule: dict) -> int | None:
    """Points a single metric value earns under its rule (None if the value is missing)."""
    if value is None or pd.isna(value):
        return None
    for threshold, points in rule["bands"]:
        if rule["direction"] == "higher" and value >= threshold:
            return points
        if rule["direction"] == "lower" and value <= threshold:
            return points
    return 0


def grade_for(score: float) -> str:
    for minimum, grade in GRADES:
        if score >= minimum:
            return grade
    return "D"


def score_company(row: pd.Series) -> dict:
    earned, possible = 0, 0
    breakdown = {}
    for metric, rule in SCORING_RULES.items():
        if metric == "debt_to_equity" and row.get("sector") == FINANCIALS_SECTOR:
            breakdown[f"{metric}_points"] = None  # borrowing is a bank's raw material
            continue
        points = points_for(row[metric], rule)
        breakdown[f"{metric}_points"] = points
        if points is not None:
            earned += points
            possible += 20

    score = round(earned / possible * 100, 1) if possible else None
    return {
        **breakdown,
        "metrics_scored": possible // 20,
        # fewer than 4 of 5 metrics means the grade rests on too little evidence
        "confidence": "High" if possible >= 80 else "Low",
        "health_score": score,
        "grade": grade_for(score) if score is not None else "N/A",
    }


def build_scorecard(metrics: pd.DataFrame, companies: pd.DataFrame) -> pd.DataFrame:
    """Join metrics with company info, score every company and rank them."""
    df = companies[["company_id", "company_name", "sector", "sub_sector"]].merge(metrics, on="company_id", how="left")
    scores = df.apply(score_company, axis=1, result_type="expand")
    df = pd.concat([df, scores], axis=1)
    df["rank"] = df["health_score"].rank(ascending=False, method="min").astype("Int64")
    return df.sort_values("rank").reset_index(drop=True)
