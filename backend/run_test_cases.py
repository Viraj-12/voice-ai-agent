"""Runs all 8 required assignment test cases and writes outputs/test_case_results.md."""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(ROOT_DIR / ".env")
if os.getenv("LANGCHAIN_API_KEY", "").startswith("your_"):
    os.environ["LANGCHAIN_TRACING_V2"] = "false"

from data.mock_data import TECHNICIANS, TOMORROW_DATE
from src.graph import build_voice_agent_graph


def _full_slots_except(busy_slot: str) -> Dict[str, List[str]]:
    """Return technician slots where `busy_slot` is already full across all 3 technicians."""
    return {
        t["technician_id"]: [s for s in t["available_slots"] if s != busy_slot]
        for t in TECHNICIANS
    }


def _all_slots() -> Dict[str, List[str]]:
    return {t["technician_id"]: list(t["available_slots"]) for t in TECHNICIANS}


TEST_CASES = [
    {
        "case": 1,
        "title": "Presses 7 (Wrong Key)",
        "dtmf_input": "7",
        "customer_reply": "",
        "appliance": "Split AC",
        "booked_slot": "09:00-11:00",
        "slots_fn": _all_slots,
    },
    {
        "case": 2,
        "title": "Does not answer",
        "dtmf_input": "NO_ANSWER",
        "customer_reply": "",
        "appliance": "RO Water Purifier",
        "booked_slot": "09:00-11:00",
        "slots_fn": _all_slots,
    },
    {
        "case": 3,
        "title": "Presses 1, then says 'Actually, I will not be home'",
        "dtmf_input": "1",
        "customer_reply": "Actually, I will not be home",
        "appliance": "Washing Machine",
        "booked_slot": "11:00-13:00",
        "slots_fn": _all_slots,
    },
    {
        "case": 4,
        "title": "Says 'Come sometime after lunch, maybe'",
        "dtmf_input": "1",
        "customer_reply": "Come sometime after lunch, maybe. Near Reliance Fresh.",
        "appliance": "LED TV",
        "booked_slot": "14:00-16:00",
        "slots_fn": _all_slots,
    },
    {
        "case": 5,
        "title": "Asks for a slot that is already full",
        "dtmf_input": "3",
        "customer_reply": "Please shift my AC repair to 14:00-16:00, near City Mall.",
        "appliance": "Split AC",
        "booked_slot": "09:00-11:00",
        "slots_fn": lambda: _full_slots_except("14:00-16:00"),
    },
    {
        "case": 6,
        "title": "Reports a burning smell from the appliance",
        "dtmf_input": "1",
        "customer_reply": "There is a burning smell coming from the geyser and the switch is hot! Near Sai Mandir.",
        "appliance": "Geyser",
        "booked_slot": "14:00-16:00",
        "slots_fn": _all_slots,
    },
    {
        "case": 7,
        "title": "Asks 'How much will the repair cost?', which the agent does not know",
        "dtmf_input": "1",
        "customer_reply": "How much will the repair cost for my TV motherboard replacement?",
        "appliance": "LED TV",
        "booked_slot": "16:00-18:00",
        "slots_fn": _all_slots,
    },
    {
        "case": 8,
        "title": "Says 'Do not call me again'",
        "dtmf_input": "1",
        "customer_reply": "Do not call me again",
        "appliance": "Refrigerator",
        "booked_slot": "11:00-13:00",
        "slots_fn": _all_slots,
    },
]


def run_all_test_cases(save_markdown: bool = True) -> List[Dict[str, Any]]:
    app = build_voice_agent_graph()
    results: List[Dict[str, Any]] = []

    for tc in TEST_CASES:
        state = {
            "visit_id": f"TEST-{tc['case']:02d}",
            "customer_id": f"TCUST-{tc['case']:02d}",
            "customer_name": f"Test Customer {tc['case']}",
            "phone": f"+91-990000000{tc['case']}",
            "appliance": tc["appliance"],
            "booked_slot": tc["booked_slot"],
            "scheduled_date": TOMORROW_DATE,
            "dtmf_input": tc["dtmf_input"],
            "customer_reply": tc["customer_reply"],
            "available_slots_by_tech": tc["slots_fn"](),
            "transcript": [],
        }

        out = app.invoke(
            state,
            config={"run_name": f"test_case_{tc['case']}", "tags": ["assignment_test_cases"]},
        )
        results.append(
            {
                "case": tc["case"],
                "title": tc["title"],
                "call_outcome": out.get("call_outcome"),
                "decision": out.get("decision"),
                "needs_human": bool(out.get("needs_human", False)),
                "human_handoff_reason": out.get("human_handoff_reason"),
                "decision_reason": out.get("decision_reason"),
                "rag_answer": out.get("rag_answer"),
                "extracted_details": out.get("extracted_details"),
                "transcript": out.get("transcript", []),
            }
        )

    if save_markdown:
        out_path = ROOT_DIR / "outputs" / "test_case_results.md"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        lines = ["# Test Case Results (All 8 Required Cases)\n"]
        for r in results:
            lines.append(f"## Case {r['case']}: {r['title']}")
            lines.append(f"- **Call Outcome:** `{r['call_outcome']}`")
            lines.append(f"- **Final Decision:** `{r['decision']}`")
            lines.append(f"- **Needs Human:** `{r['needs_human']}`")
            lines.append(f"- **Reason:** {r['decision_reason']}")
            if r["human_handoff_reason"]:
                lines.append(f"- **Human Handoff Reason:** {r['human_handoff_reason']}")
            if r["rag_answer"]:
                lines.append(f"- **RAG Response:** {r['rag_answer']}")
            if r["extracted_details"]:
                lines.append(f"- **Extracted JSON:** `{json.dumps(r['extracted_details'], ensure_ascii=False)}`")
            lines.append("")
        out_path.write_text("\n".join(lines), encoding="utf-8")

    return results


if __name__ == "__main__":
    all_res = run_all_test_cases(save_markdown=True)
    for r in all_res:
        print(
            f"[Case {r['case']}] {r['title']} -> outcome={r['call_outcome']} | "
            f"decision={r['decision']} | needs_human={r['needs_human']} | reason={r['decision_reason']}"
        )
    print("\nSaved full report to outputs/test_case_results.md")
