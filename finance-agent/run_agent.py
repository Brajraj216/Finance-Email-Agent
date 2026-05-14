"""
run_agent.py — CLI entry-point for the Finance Credit Follow-Up Agent.

Usage
-----
  python run_agent.py                     # process all overdue invoices
  python run_agent.py --invoice INV-001   # process a single invoice
  python run_agent.py --dry-run           # print results, skip DB write
"""
import argparse
import sys
from dotenv import load_dotenv

load_dotenv()

from services.audit_logger import init_db, log_interaction
from services.data_ingestion import load_overdue_invoices
from agent.graph import agent_app
from services.audit_logger import init_db, log_interaction, get_follow_up_count

# ── ANSI colours ──────────────────────────────────────────────────────────────
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
RESET  = "\033[0m"


def run(invoice_filter: str | None = None, dry_run: bool = False) -> None:
    init_db()
    invoices = load_overdue_invoices()

    if not invoices:
        print(f"{YELLOW}No overdue invoices found for the configured RUN_DATE.{RESET}")
        return

    if invoice_filter:
        invoices = [i for i in invoices if str(i["invoice_no"]) == invoice_filter]
        if not invoices:
            print(f"{RED}Invoice '{invoice_filter}' not found or not overdue.{RESET}")
            return

    print(f"\n{CYAN}{'─'*60}")
    print(f"  Finance Credit Follow-Up Agent  |  {len(invoices)} invoice(s) to process")
    print(f"{'─'*60}{RESET}\n")

    for inv in invoices:
        invoice_no   = inv["invoice_no"]
        client_name  = inv["client_name"]
        days_overdue = inv["days_overdue"]
        stage        = inv["stage"]

        print(f"{CYAN}▶ {invoice_no}{RESET} | {client_name} | {days_overdue}d overdue | Stage: {stage}")

        # Escalation — skip LLM, flag immediately
        if stage == "Escalation Flag":
            record = {
                "invoice_no": invoice_no, "client_name": client_name,
                "days_overdue": days_overdue, "stage": stage,
                "status": "Escalated – Legal Review", "subject": "", "body": "", "retries": 0,
            }
            if not dry_run:
                log_interaction(record)
            print(f"  {YELLOW}⚠ Escalated to legal review (>{30} days overdue){RESET}\n")
            continue

        # Build initial LangGraph state
        initial_state = {
            "invoice":        inv,
            "stage":          stage,
            "days_overdue":   days_overdue,
            "follow_up_count": get_follow_up_count(inv["invoice_no"]),
            "tone_strategy":  "",
            "tone_label":     "",
            "cta":            "",
            "subject":        "",
            "body":           "",
            "is_compliant":   False,
            "retries":        0,
            "status":         "",
        }
        try:
            result = agent_app.invoke(initial_state)
        except Exception as exc:
            print(f"  {RED}✗ Agent error: {exc}{RESET}\n")
            continue

        status     = result.get("status", "Unknown")
        subject    = result.get("subject", "")
        tone_label = result.get("tone_label", "")
        retries    = result.get("retries", 0)

        status_colour = GREEN if "Sent" in status else RED
        print(f"  Tone    : {CYAN}{tone_label}{RESET}")
        print(f"  Status  : {status_colour}{status}{RESET}")
        print(f"  Subject : {subject}")
        print(f"  Retries : {retries}")
        print()

        if not dry_run:
            log_record = {
                "invoice_no":   invoice_no,
                "client_name":  client_name,
                "days_overdue": days_overdue,
                "stage":        stage,
                "status":       status,
                "subject":      subject,
                "body":         result.get("body", ""),
                "retries":      retries,
            }
            log_interaction(log_record)

    print(f"{CYAN}{'─'*60}")
    print(f"  Done. Run `streamlit run app.py` to view the dashboard.")
    print(f"{'─'*60}{RESET}\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Finance Credit Follow-Up Agent — LangGraph + Groq"
    )
    parser.add_argument(
        "--invoice", type=str, default=None,
        help="Process only the specified invoice number (e.g. INV-001)."
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Run the agent but do not write to the audit database."
    )
    args = parser.parse_args()
    run(invoice_filter=args.invoice, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
