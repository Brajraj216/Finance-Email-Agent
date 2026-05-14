from langchain_groq import ChatGroq
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from config import GROQ_MODEL, MAX_RETRIES
from models.schemas import AgentState, EmailOutput

llm = ChatGroq(model=GROQ_MODEL, temperature=0.2)

STAGE_PROFILES = {
    "Stage 1": {
        "tone_label": "Warm & Friendly",
        "tone_desc": "Write in a warm, friendly tone. Assume the oversight is accidental. Be cheerful and helpful, not pushy.",
        "cta": "Include the payment link and invite them to pay now or share bank details if needed.",
        "subject_prefix": "Quick Reminder",
    },
    "Stage 2": {
        "tone_label": "Polite but Firm",
        "tone_desc": "Write in a polite but firm tone. Acknowledge payment is still pending and request a confirmation of the payment date.",
        "cta": "Ask the client to confirm the date by which payment will be made.",
        "subject_prefix": "Payment Pending",
    },
    "Stage 3": {
        "tone_label": "Formal & Serious",
        "tone_desc": "Write in a formal, serious tone. Express escalating concern. Mention that continued non-payment may impact their credit terms.",
        "cta": "Demand a response within 48 hours and include the payment link.",
        "subject_prefix": "IMPORTANT: Outstanding Payment",
    },
    "Stage 4": {
        "tone_label": "Stern & Urgent",
        "tone_desc": "Write in a stern, urgent tone. This is the FINAL automated reminder. State clearly that failure to pay will result in escalation to the legal and recovery team.",
        "cta": "Instruct the client to pay immediately or call the finance team to avoid legal action.",
        "subject_prefix": "FINAL NOTICE",
    },
}


def tone_strategist(state: AgentState) -> dict:
    stage = state["stage"]
    profile = STAGE_PROFILES.get(stage, STAGE_PROFILES["Stage 1"])
    inv = state["invoice"]
    prompt = (
        f"You are a finance communication expert.\n"
        f"Client: '{inv['client_name']}' | Invoice: #{inv['invoice_no']} | "
        f"Days overdue: {state['days_overdue']} | Stage: {stage} | "
        f"Follow-ups already sent: {state.get('follow_up_count', 0)}\n\n"
        f"Required tone: {profile['tone_label']}\n"
        f"Tone guidance: {profile['tone_desc']}\n\n"
        f"Write exactly ONE sentence summarising the tone and approach for this email."
    )
    response = llm.invoke(prompt)
    return {
        "tone_strategy": response.content.strip(),
        "tone_label": profile["tone_label"],
        "cta": profile["cta"],
    }


def email_composer(state: AgentState) -> dict:
    inv = state["invoice"]
    profile = STAGE_PROFILES.get(state["stage"], STAGE_PROFILES["Stage 1"])
    prompt = ChatPromptTemplate.from_messages([
        (
            "system",
            "You are a professional Finance AI assistant writing a credit follow-up email.\n\n"
            "TONE: {tone_label} — {tone_desc}\n"
            "STRATEGY: {strategy}\n"
            "CALL TO ACTION: {cta}\n\n"
            "STRICT RULES:\n"
            "1. Address the client by name.\n"
            "2. You MUST mention the invoice number exactly as given.\n"
            "3. You MUST state the exact amount due.\n"
            "4. You MUST include the payment link verbatim.\n"
            "5. Mention how many days overdue and the original due date.\n"
            "6. If follow-up count > 0, acknowledge this is a follow-up reminder.\n"
            "7. Keep the email under 200 words.\n"
            "8. Match the subject prefix exactly: '{subject_prefix}'."
        ),
        (
            "user",
            "Client Name: {client}\n"
            "Contact Email: {contact_email}\n"
            "Invoice Number: {invoice_no}\n"
            "Amount Due: ${amount}\n"
            "Original Due Date: {due_date}\n"
            "Days Overdue: {days_overdue}\n"
            "Follow-ups Already Sent: {follow_up_count}\n"
            "Payment Link: {link}\n"
            "Collection Stage: {stage}"
        ),
    ])
    chain = prompt | llm.with_structured_output(EmailOutput)
    result: EmailOutput = chain.invoke({
        "tone_label":      state["tone_label"],
        "tone_desc":       profile["tone_desc"],
        "strategy":        state["tone_strategy"],
        "cta":             state["cta"],
        "subject_prefix":  profile["subject_prefix"],
        "client":          inv["client_name"],
        "contact_email":   inv.get("contact_email", ""),
        "invoice_no":      inv["invoice_no"],
        "amount":          inv["amount"],
        "due_date":        inv["due_date"],
        "days_overdue":    state["days_overdue"],
        "follow_up_count": state.get("follow_up_count", 0),
        "link":            inv["payment_link"],
        "stage":           state["stage"],
    })
    return {"subject": result.subject, "body": result.body}


def compliance_reviewer(state: AgentState) -> dict:
    body = state["body"].lower()
    inv = state["invoice"]
    mandatory_checks = [
        str(inv["invoice_no"]).lower() in body,
        str(int(float(inv["amount"]))) in body or str(inv["amount"]) in body,
        str(inv["payment_link"]).lower() in body,
    ]
    return {
        "is_compliant": all(mandatory_checks),
        "retries": state.get("retries", 0) + 1,
    }


def routing_logic(state: AgentState) -> str:
    if state["is_compliant"]:
        return "send_email"
    if state.get("retries", 0) < MAX_RETRIES:
        return "email_composer"
    return "fallback_fail"


def send_email(state: AgentState) -> dict:
    return {"status": "Sent (Dry-Run)"}


def fallback_fail(state: AgentState) -> dict:
    return {"status": "Failed Compliance – Manual Review Required"}


workflow = StateGraph(AgentState)
workflow.add_node("tone_strategist", tone_strategist)
workflow.add_node("email_composer", email_composer)
workflow.add_node("compliance_reviewer", compliance_reviewer)
workflow.add_node("send_email", send_email)
workflow.add_node("fallback_fail", fallback_fail)

workflow.set_entry_point("tone_strategist")
workflow.add_edge("tone_strategist", "email_composer")
workflow.add_edge("email_composer", "compliance_reviewer")
workflow.add_conditional_edges("compliance_reviewer", routing_logic)
workflow.add_edge("send_email", END)
workflow.add_edge("fallback_fail", END)

agent_app = workflow.compile()