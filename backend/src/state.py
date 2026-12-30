"""Shared LangGraph state and Pydantic structured output schemas."""

from typing import Any, Dict, List, Literal, Optional, TypedDict
from pydantic import BaseModel, Field


VALID_SLOTS = ("09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00")


class CustomerDetails(BaseModel):
    """Structured JSON extracted from Hindi or English customer replies."""

    appliance_problem: Optional[str] = Field(
        default=None,
        description="Concise English summary of the appliance issue reported by the customer.",
    )
    address_landmark: Optional[str] = Field(
        default=None,
        description="Address landmark mentioned by the customer.",
    )
    preferred_time_slot: Optional[
        Literal["09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00"]
    ] = Field(
        default=None,
        description="Normalized 2-hour time slot if explicitly clear; null if vague or not given.",
    )
    language: Literal["en", "hi", "other"] = Field(
        default="en",
        description="Detected language of the customer reply ('hi' for Hindi/Hinglish, 'en' for English).",
    )
    intent: Literal[
        "confirm", "cancel", "reschedule", "urgent", "unclear", "question", "opt_out"
    ] = Field(
        default="confirm",
        description="Primary intent inferred from the customer's message.",
    )
    is_urgent: bool = Field(
        default=False,
        description="True if customer reports burning smell, smoke, sparks, electric shock, or severe hazard.",
    )
    is_ambiguous: bool = Field(
        default=False,
        description="True if the time slot or request is vague (e.g. 'after lunch, maybe').",
    )
    opt_out: bool = Field(
        default=False,
        description="True if customer asks not to be called again (DND / opt-out).",
    )
    question_asked: Optional[str] = Field(
        default=None,
        description="Exact question if the customer asked about pricing, warranty, or policies.",
    )


class AgentState(TypedDict, total=False):
    """LangGraph state passed across Calling, Detail, RAG, Decision, and Handoff nodes."""

    # Input booking context
    visit_id: str
    customer_id: str
    customer_name: str
    phone: str
    appliance: str
    booked_slot: str
    scheduled_date: str

    # Simulated call inputs
    dtmf_input: str
    customer_reply: str

    # Calling agent outputs
    call_outcome: str  # confirmed | cancelled | rescheduled | no_answer | wrong_key | opt_out
    calling_agent_message: str

    # Detail & RAG outputs
    extracted_details: Dict[str, Any]
    rag_answer: Optional[str]
    rag_found: bool

    # Scheduling / Decision outputs
    available_slots_by_tech: Dict[str, List[str]]
    decision: str  # scheduled | cancelled | human_handoff | no_answer | opt_out
    assigned_technician: Optional[str]
    assigned_slot: Optional[str]
    decision_reason: str

    # Escalation & logging
    needs_human: bool
    human_handoff_reason: Optional[str]
    transcript: List[Dict[str, str]]
    error: Optional[str]
