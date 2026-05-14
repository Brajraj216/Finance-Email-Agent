"""
app.py — Streamlit Dashboard for the Finance Credit Follow-Up Agent.
 
Run:
    streamlit run app.py
"""
import sqlite3
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from config import DB_PATH
 
st.set_page_config(
    page_title="Finance Agent · Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)
 
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Serif+Display&family=DM+Sans:wght@300;400;500;600&display=swap');
 
html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}
 
.block-container {
    padding: 2rem 3rem 3rem 3rem;
    max-width: 1400px;
}
 
/* Header */
.dash-header {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    margin-bottom: 2rem;
    padding-bottom: 1.5rem;
    border-bottom: 1px solid #e2e8f0;
}
.dash-title {
    font-family: 'DM Serif Display', serif;
    font-size: 2.4rem;
    color: #0f172a;
    margin: 0;
    line-height: 1.1;
}
.dash-sub {
    font-size: 0.85rem;
    color: #94a3b8;
    margin-top: 0.3rem;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
 
/* KPI Cards */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 1rem;
    margin-bottom: 2rem;
}
.kpi-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    position: relative;
    overflow: hidden;
    transition: box-shadow 0.2s;
}
.kpi-card:hover { box-shadow: 0 4px 20px rgba(0,0,0,0.08); }
.kpi-card::before {
    content: '';
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 3px;
}
.kpi-card.blue::before  { background: #3b82f6; }
.kpi-card.green::before { background: #10b981; }
.kpi-card.amber::before { background: #f59e0b; }
.kpi-card.red::before   { background: #ef4444; }
.kpi-card.purple::before{ background: #8b5cf6; }
 
.kpi-label {
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: #94a3b8;
    margin-bottom: 0.5rem;
}
.kpi-value {
    font-family: 'DM Serif Display', serif;
    font-size: 2.2rem;
    color: #0f172a;
    line-height: 1;
}
.kpi-sub {
    font-size: 0.75rem;
    color: #94a3b8;
    margin-top: 0.3rem;
}
 
/* Stage badge */
.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 0.72rem;
    font-weight: 600;
    letter-spacing: 0.04em;
}
.badge-1  { background: #dbeafe; color: #1d4ed8; }
.badge-2  { background: #fef3c7; color: #b45309; }
.badge-3  { background: #fed7aa; color: #c2410c; }
.badge-4  { background: #fee2e2; color: #b91c1c; }
.badge-esc{ background: #fce7f3; color: #9d174d; }
 
/* Section headers */
.section-header {
    font-family: 'DM Serif Display', serif;
    font-size: 1.3rem;
    color: #0f172a;
    margin: 0 0 1rem 0;
    padding: 0;
}
 
/* Email preview card */
.email-card {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-left: 4px solid #3b82f6;
    border-radius: 8px;
    padding: 1.4rem 1.6rem;
    font-size: 0.9rem;
    line-height: 1.7;
    color: #334155;
    white-space: pre-wrap;
}
.email-meta {
    display: flex;
    gap: 2rem;
    margin-bottom: 1rem;
    font-size: 0.8rem;
    color: #64748b;
}
.email-meta strong { color: #0f172a; }
.email-subject {
    font-size: 1rem;
    font-weight: 600;
    color: #0f172a;
    margin-bottom: 1rem;
    padding-bottom: 0.7rem;
    border-bottom: 1px solid #e2e8f0;
}
 
/* Tone pill colours */
.tone-warm     { background:#dcfce7; color:#166534; padding:2px 10px; border-radius:20px; font-size:0.72rem; font-weight:600; }
.tone-polite   { background:#dbeafe; color:#1d4ed8; padding:2px 10px; border-radius:20px; font-size:0.72rem; font-weight:600; }
.tone-formal   { background:#fef3c7; color:#b45309; padding:2px 10px; border-radius:20px; font-size:0.72rem; font-weight:600; }
.tone-stern    { background:#fee2e2; color:#b91c1c; padding:2px 10px; border-radius:20px; font-size:0.72rem; font-weight:600; }
.tone-escalate { background:#fce7f3; color:#9d174d; padding:2px 10px; border-radius:20px; font-size:0.72rem; font-weight:600; }
 
/* Hide streamlit chrome */
#MainMenu, footer, header { visibility: hidden; }
.stDeployButton { display: none; }
</style>
""", unsafe_allow_html=True)
 
 
# ── Load data ──────────────────────────────────────────────────────────────────
@st.cache_data(ttl=10)
def load_data() -> pd.DataFrame:
    if not os.path.exists(DB_PATH):
        return pd.DataFrame()
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM email_logs ORDER BY timestamp DESC", conn)
    conn.close()
    return df
 
df = load_data()
 
# ── Header ─────────────────────────────────────────────────────────────────────
col_title, col_refresh = st.columns([6, 1])
with col_title:
    st.markdown("""
    <div class="dash-header">
        <div>
            <div class="dash-title">Finance Credit Follow-Up Agent</div>
            <div class="dash-sub">LangGraph · Groq Llama 3.3 · SQLite Audit Trail</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
with col_refresh:
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("↺  Refresh", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
 
if df.empty:
    st.info("No audit logs yet. Run `python run_agent.py` first.")
    st.stop()
 
# ── KPIs ───────────────────────────────────────────────────────────────────────
total       = len(df)
sent        = len(df[df["status"].str.contains("Sent", na=False)])
escalated   = len(df[df["status"].str.contains("Escalat", na=False)])
failed      = len(df[df["status"].str.contains("Failed", na=False)])
avg_retries = round(df["retries"].mean(), 1) if "retries" in df.columns else 0
send_rate   = f"{round(sent/total*100)}%" if total else "0%"
 
st.markdown(f"""
<div class="kpi-grid">
  <div class="kpi-card blue">
    <div class="kpi-label">Total Processed</div>
    <div class="kpi-value">{total}</div>
    <div class="kpi-sub">invoices this run</div>
  </div>
  <div class="kpi-card green">
    <div class="kpi-label">Emails Sent</div>
    <div class="kpi-value">{sent}</div>
    <div class="kpi-sub">{send_rate} success rate</div>
  </div>
  <div class="kpi-card amber">
    <div class="kpi-label">Escalated</div>
    <div class="kpi-value">{escalated}</div>
    <div class="kpi-sub">flagged for legal review</div>
  </div>
  <div class="kpi-card red">
    <div class="kpi-label">Failed Compliance</div>
    <div class="kpi-value">{failed}</div>
    <div class="kpi-sub">manual review needed</div>
  </div>
  <div class="kpi-card purple">
    <div class="kpi-label">Avg Retries</div>
    <div class="kpi-value">{avg_retries}</div>
    <div class="kpi-sub">per invoice</div>
  </div>
</div>
""", unsafe_allow_html=True)
 
# ── Charts ─────────────────────────────────────────────────────────────────────
chart_col1, chart_col2 = st.columns(2)
 
STAGE_ORDER  = ["Stage 1", "Stage 2", "Stage 3", "Stage 4", "Escalation Flag"]
STAGE_COLORS = {
    "Stage 1": "#3b82f6",
    "Stage 2": "#f59e0b",
    "Stage 3": "#f97316",
    "Stage 4": "#ef4444",
    "Escalation Flag": "#ec4899",
}
 
with chart_col1:
    st.markdown('<p class="section-header">Invoices by Collection Stage</p>', unsafe_allow_html=True)
    stage_counts = df["stage"].value_counts().reindex(STAGE_ORDER).dropna().reset_index()
    stage_counts.columns = ["Stage", "Count"]
    colors = [STAGE_COLORS.get(s, "#94a3b8") for s in stage_counts["Stage"]]
    fig1 = go.Figure(go.Bar(
        x=stage_counts["Stage"], y=stage_counts["Count"],
        marker_color=colors,
        text=stage_counts["Count"], textposition="outside",
        hovertemplate="<b>%{x}</b><br>%{y} invoice(s)<extra></extra>",
    ))
    fig1.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(t=10, b=10, l=0, r=0),
        xaxis=dict(showgrid=False, tickfont=dict(size=12)),
        yaxis=dict(showgrid=True, gridcolor="#f1f5f9", zeroline=False),
        font=dict(family="DM Sans"),
        height=280,
    )
    st.plotly_chart(fig1, use_container_width=True)
 
with chart_col2:
    st.markdown('<p class="section-header">Outcome Distribution</p>', unsafe_allow_html=True)
    status_counts = df["status"].value_counts().reset_index()
    status_counts.columns = ["Status", "Count"]
    STATUS_COLORS = {
        "Sent (Dry-Run)": "#10b981",
        "Escalated – Legal Review": "#ec4899",
        "Failed Compliance – Manual Review Required": "#ef4444",
    }
    fig2 = go.Figure(go.Pie(
        labels=status_counts["Status"],
        values=status_counts["Count"],
        hole=0.55,
        marker_colors=[STATUS_COLORS.get(s, "#94a3b8") for s in status_counts["Status"]],
        textinfo="percent+label",
        hovertemplate="<b>%{label}</b><br>%{value} invoice(s) (%{percent})<extra></extra>",
        textfont=dict(size=11),
    ))
    fig2.update_layout(
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(t=10, b=10, l=0, r=0),
        showlegend=False,
        font=dict(family="DM Sans"),
        height=280,
    )
    st.plotly_chart(fig2, use_container_width=True)
 
st.markdown("<br>", unsafe_allow_html=True)
 
# ── Audit Trail ────────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">📄 Audit Trail</p>', unsafe_allow_html=True)
 
filter_col1, filter_col2 = st.columns([2, 5])
with filter_col1:
    stages     = ["All"] + sorted(df["stage"].dropna().unique().tolist())
    sel_stage  = st.selectbox("Filter by Stage", stages, label_visibility="collapsed")
 
filtered = df if sel_stage == "All" else df[df["stage"] == sel_stage]
 
TONE_CLASS = {
    "Warm & Friendly":  "tone-warm",
    "Polite but Firm":  "tone-polite",
    "Formal & Serious": "tone-formal",
    "Stern & Urgent":   "tone-stern",
}
 
display_cols = ["timestamp", "invoice_no", "client_name", "days_overdue",
                "stage", "tone_label", "status", "retries", "subject"]
available    = [c for c in display_cols if c in filtered.columns]
 
st.dataframe(
    filtered[available].rename(columns={
        "timestamp":   "Timestamp",
        "invoice_no":  "Invoice #",
        "client_name": "Client",
        "days_overdue":"Days Overdue",
        "stage":       "Stage",
        "tone_label":  "Tone",
        "status":      "Status",
        "retries":     "Retries",
        "subject":     "Email Subject",
    }),
    use_container_width=True,
    hide_index=True,
    height=300,
)
 
st.markdown("<br>", unsafe_allow_html=True)
 
# ── Email Preview ──────────────────────────────────────────────────────────────
st.markdown('<p class="section-header">📧 Email Preview</p>', unsafe_allow_html=True)
 
sent_df = df[df["status"].str.contains("Sent", na=False)]
 
if sent_df.empty:
    st.info("No sent emails to preview yet.")
else:
    options  = sent_df.apply(lambda r: f"{r['invoice_no']} — {r['client_name']}", axis=1).tolist()
    selected = st.selectbox("Select invoice", options, label_visibility="collapsed")
    idx      = options.index(selected)
    row      = sent_df.iloc[idx]
 
    tone     = row.get("tone_label", "")
    tone_cls = TONE_CLASS.get(tone, "tone-warm")
 
    st.markdown(f"""
    <div style="display:flex; gap:1.5rem; margin-bottom:1rem; font-size:0.82rem; color:#64748b; align-items:center;">
        <span><strong style="color:#0f172a;">Client:</strong> {row.get('client_name','')}</span>
        <span><strong style="color:#0f172a;">Invoice:</strong> {row.get('invoice_no','')}</span>
        <span><strong style="color:#0f172a;">Stage:</strong> {row.get('stage','')}</span>
        <span><strong style="color:#0f172a;">Days Overdue:</strong> {row.get('days_overdue','')}</span>
        <span class="{tone_cls}">{tone}</span>
    </div>
    <div class="email-card">
        <div class="email-subject">✉ {row.get('subject','No subject')}</div>
        {row.get('body','No body recorded.').replace(chr(10), '<br>')}
    </div>
    """, unsafe_allow_html=True)