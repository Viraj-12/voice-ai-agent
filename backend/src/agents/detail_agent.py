"""Task 2: Detail Agent.

Collects appliance problem, address landmark, and preferred time slot in Hindi or English,
converts free text to structured JSON via LangChain structured output, and flags
urgent safety issues, contradictions, DND opt-outs, ambiguous slots, or FAQ questions.
"""

import os
from typing import Any, Dict

from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from src.state import AgentState, CustomerDetails, VALID_SLOTS


def _heuristic_extract(reply: str, call_outcome: str, booked_slot: str) -> CustomerDetails:
    """Offline fallback parser when GEMINI_API_KEY is not configured."""
    text = reply.lower()
    is_hindi = any(w in text for w in ("nahi", "subah", "shaam", "dopahar", "baje", "jalne", "badboo", "paani", "mat karna", "garam"))
    lang = "hi" if is_hindi else "en"

    if any(p in text for p in ("do not call", "don't call", "stop calling", "mat karna", "number hatao")):
        return CustomerDetails(language=lang, intent="opt_out", opt_out=True)

    if any(p in text for p in ("will not be home", "won't be home", "not at home", "cancel", "nahi rahunga")):
        return CustomerDetails(language=lang, intent="cancel")

    if any(p in text for p in ("burning smell", "jalne ki badboo", "smoke", "dhuan", "spark", "shock", "garam ho raha")):
        return CustomerDetails(
            appliance_problem=reply.strip(),
            language=lang,
            intent="urgent",
            is_urgent=True,
        )

    if "?" in reply or any(p in text for p in ("how much", "cost", "price", "kitna", "warranty")):
        return CustomerDetails(
            language=lang,
            intent="question",
            question_asked=reply.strip(),
        )

    slot = None
    for s in VALID_SLOTS:
        if s in text:
            slot = s
            break
    if not slot:
        if "9" in text and "11" in text:
            slot = "09:00-11:00"
        elif "11" in text and ("1" in text or "13" in text):
            slot = "11:00-13:00"
        elif ("2" in text and "4" in text) or "14:00" in text:
            slot = "14:00-16:00"
        elif ("4" in text and "6" in text) or "16:00" in text:
            slot = "16:00-18:00"

    is_ambiguous = slot is None and any(w in text for w in ("maybe", "sometime", "after lunch", "baad mein", "kabhi"))
    intent = "unclear" if is_ambiguous else ("reschedule" if call_outcome == "rescheduled" else "confirm")

    return CustomerDetails(
        appliance_problem=reply.strip() if not is_ambiguous else None,
        address_landmark="Extracted from reply" if "near" in text or "opposite" in text or "behind" in text else None,
        preferred_time_slot=slot if slot else (None if is_ambiguous else booked_slot),
        language=lang,
        intent=intent,
        is_ambiguous=is_ambiguous,
    )


def detail_agent_node(state: AgentState) -> Dict[str, Any]:
    """Extract structured JSON from the customer's Hindi or English follow-up reply."""
    transcript = list(state.get("transcript") or [])
    reply = str(state.get("customer_reply", "")).strip()
    call_outcome = state.get("call_outcome", "confirmed")
    booked_slot = state.get("booked_slot", "")

    transcript.append({"speaker": "customer", "text": reply})

    api_key = os.getenv("GEMINI_API_KEY", "")
    if api_key and not api_key.startswith("your_"):
        llm = ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
            google_api_key=api_key,
            temperature=0,
        )
        structured_llm = llm.with_structured_output(CustomerDetails)
        prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "You extract structured repair visit details from a customer's reply (in Hindi, Hinglish, or English).\n"
                    "Valid time slots are ONLY: 09:00-11:00, 11:00-13:00, 14:00-16:00, 16:00-18:00.\n"
                    "Rules:\n"
                    "- If the customer says 'do not call me again' or equivalent, set opt_out=true and intent='opt_out'.\n"
                    "- If the customer says they won't be home or wants to cancel (even if they previously pressed 1), set intent='cancel'.\n"
                    "- If they report burning smell, smoke, sparks, electric shock, or overheating switch, set is_urgent=true and intent='urgent'.\n"
                    "- If the time preference is vague (like 'after lunch, maybe'), leave preferred_time_slot=null, set is_ambiguous=true, intent='unclear'.\n"
                    "- If they ask a pricing/FAQ question, set intent='question' and copy their question to question_asked.\n"
                    "- Otherwise, if no new slot is mentioned and call_outcome is 'confirmed', use the existing booked_slot: {booked_slot}.",
                ),
                ("human", "Call outcome so far: {call_outcome}\nCustomer reply: {reply}"),
            ]
        )
        details: CustomerDetails = (prompt | structured_llm).invoke(
            {"call_outcome": call_outcome, "booked_slot": booked_slot, "reply": reply}
        )
    else:
        details = _heuristic_extract(reply, call_outcome, booked_slot)

    details_dict = details.model_dump()
    updates: Dict[str, Any] = {
        "extracted_details": details_dict,
        "transcript": transcript,
    }

    if details.opt_out or details.intent == "opt_out":
        msg = "Understood. We will not call you again and have updated your Do-Not-Call preference."
        transcript.append({"speaker": "detail_agent", "text": msg})
        updates.update(
            {
                "decision": "opt_out",
                "needs_human": False,
                "decision_reason": "Customer requested Do-Not-Call during follow-up; opted out immediately.",
            }
        )
    elif details.intent == "cancel":
        msg = "No problem—I have cancelled your visit for tomorrow so our technician won't visit an empty home."
        transcript.append({"speaker": "detail_agent", "text": msg})
        updates.update(
            {
                "decision": "cancelled",
                "needs_human": False,
                "decision_reason": "Customer initially pressed 1 but stated they will not be home; visit cancelled.",
            }
        )
    elif details.is_urgent or details.intent == "urgent":
        msg = (
            "Please turn off the main power switch immediately for safety. "
            "I am escalating this urgent issue to a human specialist right away."
        )
        transcript.append({"speaker": "detail_agent", "text": msg})
        updates.update(
            {
                "decision": "human_handoff",
                "needs_human": True,
                "human_handoff_reason": f"Urgent safety hazard reported: {details.appliance_problem or reply}",
                "decision_reason": "Urgent safety hazard (burning smell/overheating); escalated immediately to human.",
            }
        )
    elif details.intent == "question" or details.question_asked:
        msg = "Let me check our FAQ and price list to answer your question."
        transcript.append({"speaker": "detail_agent", "text": msg})
    elif details.is_ambiguous or details.intent == "unclear" or not details.preferred_time_slot:
        msg = (
            "Your preferred time slot is unclear. Let me connect you with a human coordinator "
            "to confirm an exact 2-hour arrival window."
        )
        transcript.append({"speaker": "detail_agent", "text": msg})
        updates.update(
            {
                "decision": "human_handoff",
                "needs_human": True,
                "human_handoff_reason": f"Ambiguous or missing time slot in reply: '{reply}'",
                "decision_reason": "Ambiguous time preference ('after lunch, maybe'); handed off to human for clarification.",
            }
        )
    else:
        msg = (
            f"Got it! Recorded issue: {details.appliance_problem or state.get('appliance')}, "
            f"landmark: {details.address_landmark or 'on file'}, slot: {details.preferred_time_slot}."
        )
        transcript.append({"speaker": "detail_agent", "text": msg})

    return updates
