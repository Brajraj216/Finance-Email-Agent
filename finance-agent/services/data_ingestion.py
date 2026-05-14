"""
services/data_ingestion.py — Load invoices CSV and compute stages.
"""
import pandas as pd
from datetime import datetime
from config import CSV_PATH, RUN_DATE, STAGE_THRESHOLDS


def get_run_date() -> datetime:
    """Return the frozen demo date from .env, or today if not set."""
    if RUN_DATE:
        return datetime.strptime(RUN_DATE, "%Y-%m-%d")
    return datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)


def determine_stage(days_overdue: int) -> str:
    """Map days overdue to a collection stage label."""
    if days_overdue > STAGE_THRESHOLDS["Escalation Flag"]:
        return "Escalation Flag"
    elif days_overdue >= STAGE_THRESHOLDS["Stage 4"]:
        return "Stage 4"
    elif days_overdue >= STAGE_THRESHOLDS["Stage 3"]:
        return "Stage 3"
    elif days_overdue >= STAGE_THRESHOLDS["Stage 2"]:
        return "Stage 2"
    elif days_overdue >= STAGE_THRESHOLDS["Stage 1"]:
        return "Stage 1"
    return "Not Due"


def load_overdue_invoices() -> list[dict]:
    """
    Read invoices.csv, compute days_overdue relative to RUN_DATE,
    and return only overdue rows as a list of dicts with 'days_overdue' and 'stage' added.
    """
    today = get_run_date()
    df = pd.read_csv(CSV_PATH)
    df["due_date"] = pd.to_datetime(df["due_date"])

    results = []
    for _, row in df.iterrows():
        days_overdue = (today - row["due_date"]).days
        if days_overdue <= 0:
            continue
        row_dict = row.to_dict()
        row_dict["days_overdue"] = int(days_overdue)
        row_dict["stage"] = determine_stage(days_overdue)
        # Normalise due_date back to string so it's JSON-serialisable
        row_dict["due_date"] = row["due_date"].strftime("%Y-%m-%d")
        results.append(row_dict)

    return results
