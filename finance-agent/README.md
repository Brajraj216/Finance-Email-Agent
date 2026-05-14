# 💼 Finance Credit Follow-Up Agent

> An enterprise-ready **multi-agent AI system** that automatically drafts, reviews, and logs
> overdue-invoice follow-up emails — with zero human intervention for standard cases.

Built with **LangGraph** · **Groq (Llama 3.3-70b)** · **Pydantic** · **SQLite** · **Streamlit**

---

## Table of Contents

1. [Overview](#1-overview)
2. [Key Features](#2-key-features)
3. [System Architecture](#3-system-architecture)
4. [Project Structure](#4-project-structure)
5. [Multi-Agent Workflow](#5-multi-agent-workflow)
6. [Collection Stage Logic](#6-collection-stage-logic)
7. [Data Flow](#7-data-flow)
8. [Agent State Schema](#8-agent-state-schema)
9. [Setup & Installation](#9-setup--installation)
10. [Running the Agent](#10-running-the-agent)
11. [Streamlit Dashboard](#11-streamlit-dashboard)
12. [Configuration Reference](#12-configuration-reference)
13. [Replacing Mock Data](#13-replacing-mock-data)
14. [Tech Stack](#14-tech-stack)

---

## 1. Overview

The **Finance Credit Follow-Up Agent** is a fully automated accounts-receivable assistant.
Given a CSV of invoices, it:

1. Identifies all overdue invoices relative to a configurable `RUN_DATE`
2. Routes each invoice to the correct collection stage based on days overdue
3. Invokes a 3-node LangGraph pipeline that **selects a tone → drafts an email → reviews compliance**
4. Retries non-compliant drafts (up to 2 times) before falling back to manual review
5. Escalates severely overdue invoices (> 30 days) directly to legal — no LLM involved
6. Logs every outcome to a **SQLite audit trail** with full email body, retries, and status
7. Surfaces all results in a **real-time Streamlit dashboard**

---

## 2. Key Features

| Feature | Description |
|---|---|
| 🤖 Multi-agent pipeline | Three specialised LangGraph nodes with typed state |
| 🎯 Adaptive tone engine | Tone scales from "Warm & Friendly" → "Stern & Urgent" by stage |
| 🛡️ Compliance gating | Deterministic checker ensures every email contains required fields |
| 🔁 Automatic retry | Up to 2 retry loops before graceful fallback |
| ⚡ LLM-free escalation | Stage 5 (> 30 days) bypasses LLM entirely — instant flag |
| 🗄️ Full audit trail | SQLite log captures timestamp, tone, subject, body, retries, status |
| 📊 Live dashboard | Streamlit app with KPIs, charts, filterable table, email preview |
| 🔒 Pydantic validation | All LLM outputs parsed and validated via structured Pydantic models |
| 🧪 Dry-run mode | Test the full pipeline without writing to the database |

---

## 3. System Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        FINANCE CREDIT FOLLOW-UP AGENT                   │
│                                                                         │
│  ┌─────────────┐     ┌──────────────────────────────────────────────┐  │
│  │  invoices   │     │                  run_agent.py                │  │
│  │   .csv      │────▶│   CLI entry-point  |  orchestrator loop      │  │
│  └─────────────┘     └──────────────────┬───────────────────────────┘  │
│                                         │                               │
│                          ┌──────────────▼─────────────────┐            │
│                          │       data_ingestion.py         │            │
│                          │  - load CSV                     │            │
│                          │  - calc days_overdue            │            │
│                          │  - assign stage                 │            │
│                          └──────────────┬─────────────────┘            │
│                                         │                               │
│                    ┌────────────────────▼────────────────────┐         │
│                    │            Stage Router                  │         │
│                    │                                          │         │
│                    │   days_overdue > 30? ──────────────────▶ Escalate │
│                    │   else ──────────────────────────────▶  LangGraph │
│                    └──────────────────────────────────────────┘         │
│                                         │                               │
│           ┌─────────────────────────────▼──────────────────────────┐   │
│           │                    LangGraph Pipeline                   │   │
│           │                                                         │   │
│           │  ┌────────────────┐   ┌─────────────────┐              │   │
│           │  │ tone_strategist│──▶│  email_composer  │             │   │
│           │  │                │   │  (Groq LLM call) │             │   │
│           │  └────────────────┘   └────────┬────────┘              │   │
│           │                                │                        │   │
│           │                    ┌───────────▼──────────┐            │   │
│           │                    │  compliance_reviewer  │            │   │
│           │                    │  (deterministic check)│            │   │
│           │                    └─────┬─────────────────┘            │   │
│           │                          │                               │   │
│           │          ┌───────────────┼──────────────────┐           │   │
│           │          │               │                  │           │   │
│           │    compliant?       retry < 2?          failed          │   │
│           │          │               │                  │           │   │
│           │      send_email    email_composer     fallback_fail     │   │
│           │          │               │                  │           │   │
│           │         END            (loop)              END          │   │
│           └─────────────────────────────────────────────────────────┘   │
│                                         │                               │
│                          ┌──────────────▼─────────────────┐            │
│                          │        audit_logger.py          │            │
│                          │  SQLite  ·  audit_trail.db      │            │
│                          └──────────────┬─────────────────┘            │
│                                         │                               │
│                          ┌──────────────▼─────────────────┐            │
│                          │          app.py                 │            │
│                          │     Streamlit Dashboard         │            │
│                          └─────────────────────────────────┘            │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Project Structure

```
finance-agent/
│
├── agent/
│   └── graph.py                ← LangGraph StateGraph — 3 nodes + conditional edges
│
├── models/
│   └── schemas.py              ← Pydantic models (EmailDraft) + AgentState TypedDict
│
├── services/
│   ├── audit_logger.py         ← SQLite helpers: init_db · log_interaction · get_follow_up_count
│   └── data_ingestion.py       ← CSV loader · days-overdue calculation · stage assignment
│
├── data/
│   └── invoices.csv            ← Mock invoice data (replace with live data)
│
├── logs/
│   └── audit_trail.db          ← Auto-created on first run (gitignore recommended)
│
├── config.py                   ← Reads .env, exposes constants (paths, model, thresholds)
├── run_agent.py                ← CLI entry-point with --invoice and --dry-run flags
├── app.py                      ← Streamlit dashboard
├── requirements.txt
└── .env                        ← GROQ_API_KEY + RUN_DATE (never commit to git)
```

---

## 5. Multi-Agent Workflow

The core pipeline is a **LangGraph `StateGraph`** with three agents and conditional routing.

```
                    ┌──────────────────────────────────────────────────────┐
                    │                  LangGraph StateGraph                 │
                    │                                                       │
                    │                                                       │
   initial_state    │   ┌──────────────────┐                               │
  ──────────────────┼──▶│  tone_strategist  │                               │
                    │   │                  │                               │
                    │   │  Reads:          │                               │
                    │   │  · stage         │                               │
                    │   │  · days_overdue  │                               │
                    │   │  · follow_up_cnt │                               │
                    │   │                  │                               │
                    │   │  Writes:         │                               │
                    │   │  · tone_strategy │                               │
                    │   │  · tone_label    │                               │
                    │   │  · cta           │                               │
                    │   └────────┬─────────┘                               │
                    │            │                                          │
                    │            ▼                                          │
                    │   ┌──────────────────┐                               │
                    │   │  email_composer   │◀─────────────────────┐       │
                    │   │                  │                        │       │
                    │   │  Groq API call   │                   retry loop  │
                    │   │  (Llama 3.3-70b) │                   (max 2x)   │
                    │   │                  │                        │       │
                    │   │  Structured      │                        │       │
                    │   │  output via      │                        │       │
                    │   │  Pydantic        │                        │       │
                    │   │                  │                        │       │
                    │   │  Writes:         │                        │       │
                    │   │  · subject       │                        │       │
                    │   │  · body          │                        │       │
                    │   │  · retries += 1  │                        │       │
                    │   └────────┬─────────┘                        │       │
                    │            │                                   │       │
                    │            ▼                                   │       │
                    │   ┌──────────────────┐                        │       │
                    │   │compliance_reviewer│                        │       │
                    │   │                  │                        │       │
                    │   │  Checks:         │                        │       │
                    │   │  · client name   │                        │       │
                    │   │  · invoice no    │                        │       │
                    │   │  · amount        │                        │       │
                    │   │  · payment link  │                        │       │
                    │   │  · due date      │                        │       │
                    │   │                  │                        │       │
                    │   │  Sets:           │                        │       │
                    │   │  · is_compliant  │                        │       │
                    │   └────────┬─────────┘                        │       │
                    │            │                                   │       │
                    │     ┌──────┴───────────────────┐              │       │
                    │     │                           │              │       │
                    │  is_compliant              not compliant       │       │
                    │     │                           │              │       │
                    │     │                    retries < MAX? ───────┘       │
                    │     │                           │                      │
                    │     │                    retries >= MAX                │
                    │     │                           │                      │
                    │     ▼                           ▼                      │
                    │  send_email             fallback_fail                  │
                    │  · status =             · status =                    │
                    │    "Sent"                 "Failed Compliance"          │
                    │     │                           │                      │
                    │    END                         END                     │
                    └──────────────────────────────────────────────────────┘
```

### Agent Responsibilities

| Agent | Type | Input Fields | Output Fields |
|---|---|---|---|
| `tone_strategist` | Deterministic rule-based | `stage`, `days_overdue`, `follow_up_count` | `tone_strategy`, `tone_label`, `cta` |
| `email_composer` | LLM (Groq / Llama 3.3) | `invoice`, `tone_strategy`, `cta` | `subject`, `body`, `retries` |
| `compliance_reviewer` | Deterministic rule-based | `invoice`, `subject`, `body` | `is_compliant` |

### Tone Scale

| Stage | Tone Label | Character |
|---|---|---|
| Stage 1 | Warm & Friendly | Gentle reminder, assumes good faith |
| Stage 2 | Polite but Firm | Acknowledges urgency, requests action |
| Stage 3 | Formal & Serious | References contract terms, sets deadline |
| Stage 4 | Stern & Urgent | Warns of consequences, demands response |
| Escalation | — | Skips LLM entirely — flagged for legal |

---

## 6. Collection Stage Logic

Stages are assigned in `data_ingestion.py` based on `days_overdue` computed at runtime against `RUN_DATE`.

```
  days_overdue
       │
       ├── 1 – 7 days   ────────────────▶  Stage 1   (Friendly Reminder)
       │
       ├── 8 – 14 days  ────────────────▶  Stage 2   (Polite Follow-Up)
       │
       ├── 15 – 21 days ────────────────▶  Stage 3   (Formal Notice)
       │
       ├── 22 – 30 days ────────────────▶  Stage 4   (Final Warning)
       │
       └── > 30 days    ────────────────▶  Escalation Flag
                                           (Legal Review — LLM skipped)
```

Thresholds are defined in `config.py` and can be adjusted without touching application logic:

```python
STAGE_THRESHOLDS = {
    "Escalation Flag": 30,
    "Stage 4":         22,
    "Stage 3":         15,
    "Stage 2":          8,
    "Stage 1":          1,
}
```

---

## 7. Data Flow

```
  invoices.csv
       │
       ▼
  data_ingestion.py
  ┌─────────────────────────────────────────────────────┐
  │  1. Read CSV  (invoice_no, client_name, amount,     │
  │               due_date, payment_link)               │
  │  2. Parse due_date  →  days_overdue                 │
  │  3. Assign stage via STAGE_THRESHOLDS               │
  │  4. Return list[dict]                               │
  └──────────────────────────┬──────────────────────────┘
                              │
                              ▼
                      run_agent.py loop
                              │
             ┌────────────────┴────────────────┐
             │                                 │
     stage == "Escalation Flag"          all other stages
             │                                 │
             ▼                                 ▼
      log_interaction()              agent_app.invoke(initial_state)
      status = "Escalated"                     │
                                               │
                                    ┌──────────▼──────────┐
                                    │   LangGraph result  │
                                    │   · status          │
                                    │   · subject         │
                                    │   · body            │
                                    │   · tone_label      │
                                    │   · retries         │
                                    └──────────┬──────────┘
                                               │
                                               ▼
                                       log_interaction()
                                       (audit_trail.db)
```

---

## 8. Agent State Schema

The `AgentState` TypedDict flows through every node in the LangGraph pipeline.
Each node reads what it needs and writes back only the fields it owns.

```python
class AgentState(TypedDict):
    # ── Input (from run_agent.py) ──────────────────────────────────────
    invoice:         dict          # full invoice record from CSV
    stage:           str           # "Stage 1" … "Stage 4"
    days_overdue:    int
    follow_up_count: int           # prior sends for this invoice (from DB)

    # ── Written by tone_strategist ────────────────────────────────────
    tone_strategy:   str           # long-form prompt instruction for LLM
    tone_label:      str           # human-readable label (e.g. "Polite but Firm")
    cta:             str           # call-to-action string injected into prompt

    # ── Written by email_composer (LLM) ──────────────────────────────
    subject:         str
    body:            str
    retries:         int

    # ── Written by compliance_reviewer ───────────────────────────────
    is_compliant:    bool

    # ── Written by terminal nodes ─────────────────────────────────────
    status:          str           # "Sent" | "Failed Compliance …" | "Escalated …"
```

---

## 9. Setup & Installation

### Prerequisites

- Python 3.10 or higher
- A free [Groq API key](https://console.groq.com/) (no credit card required)

### Step 1 — Clone or extract the project

```bash
git clone https://github.com/your-org/finance-credit-agent.git
cd finance-credit-agent
```

### Step 2 — Create and activate a virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1

# Windows (Command Prompt)
.\venv\Scripts\activate.bat
```

### Step 3 — Install dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Configure environment variables

Edit the `.env` file in the project root:

```env
# Get your free key at https://console.groq.com/
GROQ_API_KEY=gsk_your_key_here

# Freeze "today" for stable demo results; change to today's date for live use
RUN_DATE=2026-05-14
```

> **Note:** `RUN_DATE` is the reference date used to calculate `days_overdue`.  
> For production use, remove `RUN_DATE` from `.env` and update `data_ingestion.py`  
> to use `datetime.date.today()` instead.

### Step 5 — Verify the setup

```bash
python -c "from agent.graph import agent_app; print('✅ LangGraph loaded')"
```

---

## 10. Running the Agent

### Process all overdue invoices

```bash
python run_agent.py
```

**Sample output:**

```
────────────────────────────────────────────────────
  Finance Credit Follow-Up Agent  |  5 invoice(s) to process
────────────────────────────────────────────────────

▶ INV-001 | Acme Corp | 12d overdue | Stage: Stage 2
  Tone    : Polite but Firm
  Status  : Sent (Dry-Run)
  Subject : Friendly Follow-Up: Invoice INV-001 Payment Due
  Retries : 0

▶ INV-002 | Globex Ltd | 35d overdue | Stage: Escalation Flag
  ⚠ Escalated to legal review (>30 days overdue)
```

### Process a single invoice

```bash
python run_agent.py --invoice INV-001
```

### Dry run — full pipeline, no database writes

```bash
python run_agent.py --dry-run
```

Useful for CI/CD testing or previewing email drafts before committing to production runs.

### Combined flags

```bash
python run_agent.py --invoice INV-003 --dry-run
```

### CLI Reference

| Flag | Default | Description |
|---|---|---|
| `--invoice <id>` | `None` (all) | Process only the specified invoice number |
| `--dry-run` | `False` | Skip all database writes |

---

## 11. Streamlit Dashboard

After running the agent at least once, launch the dashboard:

```bash
streamlit run app.py
```

Opens at **http://localhost:8501**

### Dashboard Sections

```
┌─────────────────────────────────────────────────────────────────┐
│  Finance Credit Follow-Up Agent         [↺ Refresh]             │
│  LangGraph · Groq Llama 3.3 · SQLite Audit Trail                │
├──────────┬──────────┬──────────┬──────────┬─────────────────────┤
│  Total   │  Emails  │Escalated │  Failed  │    Avg Retries      │
│Processed │   Sent   │          │Compliance│                     │
│    12    │    9     │    2     │    1     │       0.3           │
├──────────┴──────────┴──────────┴──────────┴─────────────────────┤
│                                                                   │
│  Invoices by Collection Stage  │  Outcome Distribution           │
│                                │                                 │
│  ████████ Stage 1   4          │      ╭────╮                     │
│  ████████ Stage 2   3          │   ╭──┤ 75%├──╮                  │
│  ████    Stage 3   2           │   │  ╰────╯  │  Sent           │
│  ██      Stage 4   1           │   │   Donut  │  Escalated      │
│  █       Escalation 2          │   ╰──────────╯  Failed         │
│                                │                                 │
├───────────────────────────────────────────────────────────────── │
│  📄 Audit Trail        [Filter by Stage ▼]                      │
│                                                                   │
│  Timestamp  │ Invoice │ Client  │ Days │ Stage │ Tone │ Status  │
│  ───────────┼─────────┼─────────┼──────┼───────┼──────┼────────│
│  2026-05-14 │ INV-001 │ Acme    │  12  │ Stg 2 │Polite│ Sent   │
│  ...        │ ...     │ ...     │ ...  │ ...   │ ...  │ ...    │
│                                                                   │
├───────────────────────────────────────────────────────────────── │
│  📧 Email Preview      [Select invoice ▼]                        │
│                                                                   │
│  Client: Acme Corp  |  Invoice: INV-001  |  Stage: Stage 2       │
│  ┌──────────────────────────────────────────────────────────┐    │
│  │ ✉ Friendly Follow-Up: Invoice INV-001 Payment Due        │    │
│  │                                                          │    │
│  │ Dear Acme Corp,                                          │    │
│  │ We hope this message finds you well. We are writing ...  │    │
│  └──────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
```

### KPI Cards

| Card | Description |
|---|---|
| **Total Processed** | All invoices handled in the most recent run |
| **Emails Sent** | Count where `status` contains "Sent" |
| **Escalated** | Invoices flagged for legal review (> 30 days) |
| **Failed Compliance** | Emails that failed all retries |
| **Avg Retries** | Mean retry count per invoice |

---

## 12. Configuration Reference

All settings live in `config.py` and are read from `.env`.

| Constant | Source | Default | Description |
|---|---|---|---|
| `GROQ_API_KEY` | `.env` | — | Groq API key (required) |
| `RUN_DATE` | `.env` | — | Reference date for overdue calculation (YYYY-MM-DD) |
| `GROQ_MODEL` | hardcoded | `llama-3.3-70b-versatile` | LLM model used for email drafting |
| `DB_PATH` | hardcoded | `logs/audit_trail.db` | SQLite database path |
| `CSV_PATH` | hardcoded | `data/invoices.csv` | Invoice data source |
| `MAX_RETRIES` | hardcoded | `2` | Maximum LLM retry attempts per invoice |
| `STAGE_THRESHOLDS` | hardcoded | see below | Days-overdue cutoffs per stage |

### Changing thresholds

```python
# config.py
STAGE_THRESHOLDS = {
    "Escalation Flag": 30,   # > 30 days  →  legal review
    "Stage 4":         22,   # 22–30 days →  final warning
    "Stage 3":         15,   # 15–21 days →  formal notice
    "Stage 2":          8,   # 8–14 days  →  polite follow-up
    "Stage 1":          1,   #  1–7 days  →  friendly reminder
}
```

---

## 13. Replacing Mock Data

Edit `data/invoices.csv`. The file must contain these exact column names:

```csv
invoice_no,client_name,amount,due_date,payment_link
INV-001,Acme Corp,5200.00,2026-05-02,https://pay.example.com/INV-001
INV-002,Globex Ltd,12800.50,2026-04-01,https://pay.example.com/INV-002
```

| Column | Type | Format | Required |
|---|---|---|---|
| `invoice_no` | string | any unique identifier | ✅ |
| `client_name` | string | free text | ✅ |
| `amount` | float | decimal number | ✅ |
| `due_date` | date | `YYYY-MM-DD` | ✅ |
| `payment_link` | string | valid URL | ✅ |

> Any extra columns in your CSV will be ignored by the agent but available in the invoice dict passed to the LLM if you extend the prompt template.

---

## 14. Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Agent orchestration** | [LangGraph 0.2](https://github.com/langchain-ai/langgraph) | Stateful multi-node agent graph |
| **LLM** | [Groq + Llama 3.3-70b](https://console.groq.com/) | Fast, free structured email generation |
| **LLM framework** | [LangChain 0.3](https://python.langchain.com/) | Groq chat model wrapper |
| **Data validation** | [Pydantic 2](https://docs.pydantic.dev/) | Structured LLM output parsing |
| **Persistence** | SQLite (stdlib) | Zero-dependency audit trail |
| **Dashboard** | [Streamlit 1.45](https://streamlit.io/) | Real-time monitoring UI |
| **Charts** | [Plotly 6](https://plotly.com/python/) | Interactive bar + donut charts |
| **Data wrangling** | [Pandas 2.2](https://pandas.pydata.org/) | CSV loading + dashboard queries |
| **Config** | [python-dotenv](https://pypi.org/project/python-dotenv/) | `.env` file management |

---

*Generated for Finance Credit Follow-Up Agent — LangGraph + Groq edition.*
