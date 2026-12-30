"""FastAPI backend serving the Voice AI Agent API and the frontend dashboard."""

import os
import sys
from pathlib import Path
from typing import Dict, Any

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parent
ROOT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(ROOT_DIR / ".env")
if os.getenv("LANGCHAIN_API_KEY", "").startswith("your_"):
    os.environ["LANGCHAIN_TRACING_V2"] = "false"

from data.mock_data import TECHNICIANS, TOMORROW_DATE
from main import run_batch_simulation
from run_test_cases import run_all_test_cases
from src.graph import build_voice_agent_graph

app = FastAPI(title="Voice AI Agent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = ROOT_DIR / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


class SimulateCallRequest(BaseModel):
    customer_name: str = "Demo Customer"
    appliance: str = "Split AC"
    booked_slot: str = "09:00-11:00"
    dtmf_input: str = "1"
    customer_reply: str = "AC cooling nahi kar raha hai, near City Mall, 09:00-11:00."


@app.get("/")
def serve_index():
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok",
        "gemini_configured": bool(os.getenv("GEMINI_API_KEY") and "your_" not in os.getenv("GEMINI_API_KEY", "")),
        "langsmith_configured": bool(os.getenv("LANGCHAIN_API_KEY") and "your_" not in os.getenv("LANGCHAIN_API_KEY", "")),
        "postgres_configured": bool(os.getenv("POSTGRES_URL") and "user:password" not in os.getenv("POSTGRES_URL", "")),
        "mongo_configured": bool(os.getenv("MONGO_URI") and "user:password" not in os.getenv("MONGO_URI", "")),
    }


@app.post("/api/run-batch")
def api_run_batch():
    return run_batch_simulation()


@app.post("/api/run-test-cases")
def api_run_test_cases():
    return {"results": run_all_test_cases(save_markdown=True)}


@app.post("/api/simulate-call")
def api_simulate_call(req: SimulateCallRequest):
    graph = build_voice_agent_graph()
    slots = {t["technician_id"]: list(t["available_slots"]) for t in TECHNICIANS}
    state = {
        "visit_id": "SIM-001",
        "customer_id": "SIM-CUST",
        "customer_name": req.customer_name,
        "phone": "+91-9999999999",
        "appliance": req.appliance,
        "booked_slot": req.booked_slot,
        "scheduled_date": TOMORROW_DATE,
        "dtmf_input": req.dtmf_input,
        "customer_reply": req.customer_reply,
        "available_slots_by_tech": slots,
        "transcript": [],
    }
    return graph.invoke(state, config={"run_name": "interactive_sim", "tags": ["frontend_demo"]})
