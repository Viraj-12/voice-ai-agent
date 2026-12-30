"""Task 3: Decision & Scheduling Agent.

Assigns a technician for confirmed/rescheduled visits without double-booking any slot,
escalates full-slot or unclear cases to a human, and gives a one-line reason per choice.
Also fills freed slots from the waiting list.
"""

from typing import Any, Dict, List, Tuple
from src.state import AgentState


APPLIANCE_SPECIALTY_MAP = {
    "ac": "TECH-1",
    "split ac": "TECH-1",
    "refrigerator": "TECH-1",
    "fridge": "TECH-1",
    "washing machine": "TECH-2",
    "microwave": "TECH-2",
    "dishwasher": "TECH-2",
    "tv": "TECH-3",
    "led tv": "TECH-3",
    "ro": "TECH-3",
    "ro water purifier": "TECH-3",
    "geyser": "TECH-3",
}


def _pick_technician(
    appliance: str,
    requested_slot: str,
    available_slots_by_tech: Dict[str, List[str]],
) -> Tuple[str | None, str]:
    """Return (technician_id, reason_note) or (None, reason) if slot is full."""
    preferred_tech = APPLIANCE_SPECIALTY_MAP.get(appliance.lower().strip())

    # 1. Try specialist technician first
    if preferred_tech and requested_slot in available_slots_by_tech.get(preferred_tech, []):
        return preferred_tech, f"Matched specialist {preferred_tech} for {appliance} at {requested_slot}."

    # 2. Try any other available technician for that slot
    for tech_id, slots in available_slots_by_tech.items():
        if requested_slot in slots:
            return tech_id, f"Assigned available technician {tech_id} for {appliance} at {requested_slot}."

    return None, f"Requested slot {requested_slot} is full across all 3 technicians."


def decision_agent_node(state: AgentState) -> Dict[str, Any]:
    """Assign a technician slot or escalate if the requested slot is already full."""
    transcript = list(state.get("transcript") or [])
    details = state.get("extracted_details") or {}
    requested_slot = details.get("preferred_time_slot") or state.get("booked_slot", "")
    appliance = state.get("appliance", "Appliance")

    # Deep copy available slots map so mutations stay clean
    available = {
        k: list(v) for k, v in (state.get("available_slots_by_tech") or {}).items()
    }

    tech_id, reason = _pick_technician(appliance, requested_slot, available)

    if tech_id is None:
        msg = (
            f"Sorry, the {requested_slot} slot is already full across all technicians. "
            "Passing your request to a human coordinator to arrange an alternative slot."
        )
        transcript.append({"speaker": "decision_agent", "text": msg})
        return {
            "decision": "human_handoff",
            "assigned_technician": None,
            "assigned_slot": None,
            "needs_human": True,
            "human_handoff_reason": reason,
            "decision_reason": reason,
            "transcript": transcript,
        }

    # Reserve the slot so it cannot be double-booked
    available[tech_id].remove(requested_slot)
    msg = f"Confirmed! Assigned {tech_id} for {requested_slot}."
    transcript.append({"speaker": "decision_agent", "text": msg})

    return {
        "decision": "scheduled",
        "assigned_technician": tech_id,
        "assigned_slot": requested_slot,
        "available_slots_by_tech": available,
        "needs_human": False,
        "decision_reason": reason,
        "transcript": transcript,
    }


def assign_waitlist_customers(
    waiting_list: List[Dict[str, Any]],
    available_slots_by_tech: Dict[str, List[str]],
) -> List[Dict[str, Any]]:
    """Fill freed technician slots from the waiting list in priority order."""
    assignments: List[Dict[str, Any]] = []
    sorted_waitlist = sorted(waiting_list, key=lambda x: x["priority"])

    for w in sorted_waitlist:
        slot = w["preferred_slot"]
        tech_id, reason = _pick_technician(w["appliance"], slot, available_slots_by_tech)
        if tech_id:
            available_slots_by_tech[tech_id].remove(slot)
            assignments.append(
                {
                    "wait_id": w["wait_id"],
                    "customer_id": w["customer_id"],
                    "customer_name": w["customer_name"],
                    "appliance": w["appliance"],
                    "problem": w["problem"],
                    "landmark": w["landmark"],
                    "assigned_technician": tech_id,
                    "assigned_slot": slot,
                    "status": "assigned",
                    "decision_reason": f"Waitlist priority #{w['priority']} filled freed slot: {reason}",
                }
            )
        else:
            assignments.append(
                {
                    "wait_id": w["wait_id"],
                    "customer_id": w["customer_id"],
                    "customer_name": w["customer_name"],
                    "appliance": w["appliance"],
                    "problem": w["problem"],
                    "landmark": w["landmark"],
                    "assigned_technician": None,
                    "assigned_slot": None,
                    "status": "unassigned",
                    "decision_reason": f"Waitlist priority #{w['priority']} kept on hold: {reason}",
                }
            )
    return assignments
