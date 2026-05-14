"""
models/schemas.py — Pydantic data models and LangGraph AgentState.
"""
from typing import TypedDict, Optional
from pydantic import BaseModel, Field


# ── Structured output model (used by email_composer) ──────────────────────────
class EmailOutput(BaseModel):
    """Structured output enforced by Groq via with_structured_output()."""
    subject: str = Field(description="A concise, professional email subject line.")
    body: str = Field(description="The complete, professional email body text.")


# ── LangGraph shared state ─────────────────────────────────────────────────────
class AgentState(TypedDict):
    invoice: dict
    stage: str
    days_overdue: int
    follow_up_count: int       # reminders already sent
    tone_label: str            # e.g. 'Warm & Friendly'
    cta: str                   # stage-specific call to action
    tone_strategy: str
    subject: str
    body: str
    is_compliant: bool
    retries: int
    status: str


# ── Invoice row validation ─────────────────────────────────────────────────────
class InvoiceRecord(BaseModel):
    invoice_no: str
    client_name: str
    amount: float
    due_date: str
    payment_link: str

    @classmethod
    def from_row(cls, row: dict) -> "InvoiceRecord":
        return cls(
            invoice_no=str(row["invoice_no"]),
            client_name=str(row["client_name"]),
            amount=float(row["amount"]),
            due_date=str(row["due_date"]),
            payment_link=str(row["payment_link"]),
        )
