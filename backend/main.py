"""CLI runner for the 10-visit + 4-waitlist Voice AI Agent simulation."""

import os
import sys
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

# Ensure backend/ is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(BACKEND_DIR.parent / ".env")
if os.getenv("LANGCHAIN_API_KEY", "").startswith("your_"):
    os.environ["LANGCHAIN_TRACING_V2"] = "false"

from data.mock_data import MOCK_VISITS, TECHNICIANS, TOMORROW_DATE, WAITING_LIST
from src.agents.decision_agent import assign_waitlist_customers
from src.db.mongodb import MongoStore
from src.db.postgres import PostgresStore
from src.graph import build_voice_agent_graph


def run_batch_simulation() -> Dict[str, Any]:
    app = build_voice_agent_graph()
    pg = PostgresStore()
    mongo = MongoStore()

    pg_mode = pg.init_and_seed(TECHNICIANS, MOCK_VISITS, WAITING_LIST, TOMORROW_DATE)
    mongo.clear_demo_logs()

    available_slots_by_tech: Dict[str, List[str]] = {
        t["technician_id"]: list(t["available_slots"]) for t in TECHNICIANS
    }

    visit_results: List[Dict[str, Any]] = []

    for visit in MOCK_VISITS:
        initial_state = {
            "visit_id": visit["visit_id"],
            "customer_id": visit["customer_id"],
            "customer_name": visit["customer_name"],
            "phone": visit["phone"],
            "appliance": visit["appliance"],
            "booked_slot": visit["booked_slot"],
            "scheduled_date": TOMORROW_DATE,
            "dtmf_input": visit["simulated_key"],
            "customer_reply": visit["simulated_reply"],
            "available_slots_by_tech": available_slots_by_tech,
            "transcript": [],
        }

        result = app.invoke(
            initial_state,
            config={"run_name": f"visit_{visit['visit_id']}", "tags": ["batch_simulation"]},
        )

        # Update shared available slots if a technician was booked
        if result.get("decision") == "scheduled" and result.get("assigned_technician"):
            available_slots_by_tech = result["available_slots_by_tech"]
            details = result.get("extracted_details") or {}
            pg.book_final_slot(
                {
                    "technician_id": result["assigned_technician"],
                    "technician_name": next(
                        t["name"] for t in TECHNICIANS if t["technician_id"] == result["assigned_technician"]
                    ),
                    "scheduled_date": TOMORROW_DATE,
                    "time_slot": result["assigned_slot"],
                    "visit_id": visit["visit_id"],
                    "customer_id": visit["customer_id"],
                    "customer_name": visit["customer_name"],
                    "phone": visit["phone"],
                    "appliance": visit["appliance"],
                    "problem": details.get("appliance_problem") or visit["appliance"],
                    "landmark": details.get("address_landmark") or "On file",
                    "source": "rescheduled" if result.get("call_outcome") == "rescheduled" else "booked",
                    "decision_reason": result["decision_reason"],
                }
            )

        pg_status = (
            "confirmed"
            if result.get("decision") == "scheduled"
            else result.get("decision", "human_handoff")
        )
        pg.save_call_response(
            visit_id=visit["visit_id"],
            customer_id=visit["customer_id"],
            dtmf_input=visit["simulated_key"],
            call_outcome=result.get("call_outcome", ""),
            reply_message=visit["simulated_reply"],
            visit_status=pg_status,
            opt_out=(result.get("decision") == "opt_out"),
        )
        mongo.log_interaction(result)
        visit_results.append(result)

    # Fill freed slots from waiting list
    waitlist_results = assign_waitlist_customers(WAITING_LIST, available_slots_by_tech)
    for w in waitlist_results:
        if w["status"] == "assigned":
            pg.book_final_slot(
                {
                    "technician_id": w["assigned_technician"],
                    "technician_name": next(
                        t["name"] for t in TECHNICIANS if t["technician_id"] == w["assigned_technician"]
                    ),
                    "scheduled_date": TOMORROW_DATE,
                    "time_slot": w["assigned_slot"],
                    "visit_id": w["wait_id"],
                    "customer_id": w["customer_id"],
                    "customer_name": w["customer_name"],
                    "phone": next(x["phone"] for x in WAITING_LIST if x["wait_id"] == w["wait_id"]),
                    "appliance": w["appliance"],
                    "problem": w["problem"],
                    "landmark": w["landmark"],
                    "source": "waitlist",
                    "decision_reason": w["decision_reason"],
                }
            )

    final_schedule = pg.get_schedule_by_technician(TOMORROW_DATE)
    human_handoffs = mongo.get_human_handoff_cases()

    return {
        "scheduled_date": TOMORROW_DATE,
        "postgres_mode": pg_mode,
        "mongo_mode": "mongodb" if mongo.enabled else "memory_fallback",
        "visit_results": visit_results,
        "waitlist_results": waitlist_results,
        "final_schedule": final_schedule,
        "human_handoffs": human_handoffs,
    }


if __name__ == "__main__":
    summary = run_batch_simulation()
    print(f"\n=== Voice AI Agent Batch Simulation ({summary['scheduled_date']}) ===")
    print(f"DB Modes -> PostgreSQL: {summary['postgres_mode']} | MongoDB: {summary['mongo_mode']}\n")

    print("--- 10 Booked Visits Outcomes ---")
    for r in summary["visit_results"]:
        print(
            f"[{r['visit_id']}] {r['customer_name']} | Outcome: {r.get('call_outcome')} "
            f"| Decision: {r.get('decision')} | Tech: {r.get('assigned_technician')} "
            f"| Slot: {r.get('assigned_slot')} | Reason: {r.get('decision_reason')}"
        )

    print("\n--- 4 Waiting List Outcomes ---")
    for w in summary["waitlist_results"]:
        print(
            f"[{w['wait_id']}] {w['customer_name']} | Status: {w['status']} "
            f"| Tech: {w['assigned_technician']} | Slot: {w['assigned_slot']} | Reason: {w['decision_reason']}"
        )

    print("\n--- Tomorrow's Final Schedule (by Technician) ---")
    for s in summary["final_schedule"]:
        print(
            f"{s['technician_id']} ({s['technician_name']}) | {s['time_slot']} | "
            f"{s['visit_id']} - {s['customer_name']} ({s['appliance']}) [{s['source']}]"
        )

    print(f"\n--- Human Handoffs ({len(summary['human_handoffs'])}) ---")
    for h in summary["human_handoffs"]:
        print(f"[{h['visit_id']}] {h['customer_name']}: {h['human_handoff_reason']}")
