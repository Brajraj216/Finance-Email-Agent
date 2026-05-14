"""
config.py — Central configuration loader.
Reads from .env and exposes all settings as constants.
"""
import os
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
RUN_DATE: str = os.getenv("RUN_DATE", "")          # e.g. "2026-05-14"
GROQ_MODEL: str = "llama-3.3-70b-versatile"
DB_PATH: str = "logs/audit_trail.db"
CSV_PATH: str = "data/invoices.csv"
MAX_RETRIES: int = 2

# Stage thresholds (days overdue)
STAGE_THRESHOLDS = {
    "Escalation Flag": 30,
    "Stage 4": 22,
    "Stage 3": 15,
    "Stage 2": 8,
    "Stage 1": 1,
}
