"""Task 1: Calling Agent.

Simulates outbound confirmation call:
"Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
Handles 1, 2, 3, wrong keys, no answer, and explicit opt-out.
"""

from typing import Dict, Any
from src.state import AgentState

IVR_PROMPT = (
    "Hello {name}, this is the Home Appliance Repair Service calling about your "
    "{appliance} visit tomorrow ({slot}). Press 1 to confirm tomorrow's visit, "
    "2 to cancel, 3 to reschedule."
)


def calling_agent_node(state: AgentState) -> Dict[str, Any]:
    """Process the customer's DTMF key or call status and record the response."""
    transcript = list(state.get("transcript") or [])
    prompt = IVR_PROMPT.format(
        name=state.get("customer_name", "Customer"),
        appliance=state.get("appliance", "appliance"),
        slot=state.get("booked_slot", ""),
    )
    transcript.append({"speaker": "calling_agent", "text": prompt})

    raw_key = str(state.get("dtmf_input", "")).strip().upper()
    reply_text = str(state.get("customer_reply", "")).strip()
    transcript.append({"speaker": "customer_dtmf", "text": raw_key or "NO_ANSWER"})

    # Check if customer immediately opted out via text/speech
    lower_reply = reply_text.lower()
    if raw_key in {"DND", "OPT_OUT"} or any(
        phrase in lower_reply
        for phrase in ("do not call", "don't call", "stop calling", "mat karna", "number hatao")
    ):
        msg = "Understood. We have marked your number as Do-Not-Call and will not contact you again."
        transcript.append({"speaker": "calling_agent", "text": msg})
        return {
            "call_outcome": "opt_out",
            "calling_agent_message": msg,
            "decision": "opt_out",
            "needs_human": False,
            "decision_reason": "Customer requested Do-Not-Call; opted out and stopped further outreach.",
            "transcript": transcript,
        }

    if raw_key == "1":
        msg = (
            "Thank you for confirming! Please tell me your appliance problem, "
            "nearest address landmark, and confirm your preferred time slot (in Hindi or English)."
        )
        outcome = "confirmed"
    elif raw_key == "2":
        msg = "Your visit for tomorrow has been cancelled. Thank you for letting us know."
        outcome = "cancelled"
    elif raw_key == "3":
        msg = (
            "Sure, let's reschedule. Please share your appliance problem, "
            "address landmark, and your new preferred time slot (in Hindi or English)."
        )
        outcome = "rescheduled"
    elif raw_key in {"", "NO_ANSWER", "NONE", "TIMEOUT"}:
        msg = "No answer from customer. Logged missed call for retry / human follow-up."
        outcome = "no_answer"
    else:
        msg = (
            f"Invalid key '{raw_key}' pressed. Valid options are 1 (confirm), 2 (cancel), "
            "or 3 (reschedule). Routing to human support for follow-up."
        )
        outcome = "wrong_key"

    transcript.append({"speaker": "calling_agent", "text": msg})

    updates: Dict[str, Any] = {
        "call_outcome": outcome,
        "calling_agent_message": msg,
        "transcript": transcript,
    }

    if outcome == "cancelled":
        updates["decision"] = "cancelled"
        updates["needs_human"] = False
        updates["decision_reason"] = "Customer pressed 2 to cancel; slot freed for waiting list."
    elif outcome == "no_answer":
        updates["decision"] = "no_answer"
        updates["needs_human"] = True
        updates["human_handoff_reason"] = "Customer did not answer the confirmation call."
        updates["decision_reason"] = "No answer on call; flagged for retry/human follow-up."
    elif outcome == "wrong_key":
        updates["decision"] = "human_handoff"
        updates["needs_human"] = True
        updates["human_handoff_reason"] = f"Customer pressed invalid IVR key '{raw_key}'."
        updates["decision_reason"] = f"Wrong key '{raw_key}' pressed; escalated to human agent."

    return updates
