# Voice AI Agent — Home Appliance Repair Scheduling

A multi-agent **LangGraph + LangChain + RAG** system that simulates outbound confirmation calls for 10 tomorrow repair visits across 3 technicians and a 4-customer waiting list, with Hindi/English structured extraction, PostgreSQL + MongoDB persistence, LangSmith tracing, and a FastAPI + HTML dashboard.

---

## Submission Deliverables

- **3-Minute Demo Video:** `<PASTE_DEMO_VIDEO_LINK_HERE>`
- **LangSmith Successful Trace:** `<PASTE_SUCCESS_TRACE_LINK_HERE>`
- **LangSmith Failed Trace:** `<PASTE_FAILED_TRACE_LINK_HERE>`
- **Flow Diagram:** [docs/flow_diagram.md](docs/flow_diagram.md)
- **Integration Design (1-Page):** [docs/integration_design.md](docs/integration_design.md)
- **8 Test Case Results:** [outputs/test_case_results.md](outputs/test_case_results.md)
- **Fine-Tuning Samples (10 JSONL):** [backend/data/fine_tuning_samples.jsonl](backend/data/fine_tuning_samples.jsonl)

---

## Project Structure

- `backend/` — FastAPI server, LangGraph multi-agent workflow, RAG pipeline, PostgreSQL & MongoDB layers, mock data, SQL schemas, and test-case runner.
- `frontend/` — Lightweight HTML/CSS/JS dashboard for live call simulation, batch scheduling, and running all 8 test cases.
- `docs/` — [LangGraph Flow Diagram](docs/flow_diagram.md) and [1-Page Integration Design](docs/integration_design.md).
- `outputs/` — Generated test case results (`outputs/test_case_results.md`).

---

## Setup Steps (100% Free Tier)

1. **Clone / open the project** (`D:\Assignment\voice-ai-agent`).
2. **Create a Python virtual environment and install dependencies:**
   ```powershell
   git clone https://github.com/Viraj-12/voice-ai-agent.git
   cd voice-ai-agent
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r backend\requirements.txt
   ```
3. **Configure environment variables:**
   Copy `.env.example` to `.env` and fill in your free keys:
   - `GEMINI_API_KEY` from [Google AI Studio](https://aistudio.google.com)
   - `LANGCHAIN_API_KEY` from [LangSmith](https://smith.langchain.com) (`LANGCHAIN_TRACING_V2=true`)
   - `POSTGRES_URL` from [Neon](https://neon.tech) or [Supabase](https://supabase.com)
   - `MONGO_URI` from [MongoDB Atlas](https://www.mongodb.com/atlas)

   > **Note:** If `POSTGRES_URL` or `MONGO_URI` are left unset, the app cleanly falls back to in-memory storage so you can test locally right away.

4. **Run the 10-visit batch simulation (CLI):**
   ```powershell
   python backend\main.py
   ```
5. **Run all 8 required test cases (CLI):**
   ```powershell
   python backend\run_test_cases.py
   ```
   Results are saved to `outputs/test_case_results.md`.
6. **Launch the Web Dashboard (for the 3-minute demo):**
   ```powershell
   python -m uvicorn backend.api:app --reload
   ```
   Open `http://127.0.0.1:8000` in your browser.

---

## Why PostgreSQL vs. MongoDB?

| Database | Data Stored | Why It Belongs Here |
| :--- | :--- | :--- |
| **PostgreSQL** | `customers`, `visits`, `technicians`, `waiting_list`, `call_responses`, `final_schedule` | Highly relational operational data requiring ACID transactions, foreign keys, and strict uniqueness (`UNIQUE (technician_id, scheduled_date, time_slot)`) so the same technician slot can **never** be double-booked. |
| **MongoDB** | `call_transcripts`, `extracted_details`, `agent_decision_logs` | Variable-length, semi-structured conversational payloads (turn-by-turn transcripts, multilingual extracted JSON, evolving LLM metadata, and human-handoff audit logs) fit naturally as JSON documents without rigid schema migrations. |

---

## Demo Queries

### 1. PostgreSQL — Tomorrow's Schedule by Technician
See [`backend/sql/queries.sql`](backend/sql/queries.sql):
```sql
SELECT
    t.technician_id,
    t.name AS technician_name,
    fs.time_slot,
    fs.visit_id,
    c.name AS customer_name,
    fs.appliance,
    fs.source,
    fs.decision_reason
FROM final_schedule fs
JOIN technicians t ON fs.technician_id = t.technician_id
JOIN customers c ON fs.customer_id = c.customer_id
WHERE fs.scheduled_date = CURRENT_DATE + INTERVAL '1 day'
ORDER BY t.technician_id, fs.time_slot;
```

### 2. MongoDB — Find All Cases Sent to a Human
```javascript
db.agent_decision_logs.find(
  { needs_human: true },
  { _id: 0, visit_id: 1, customer_name: 1, decision: 1, human_handoff_reason: 1, recorded_at: 1 }
);
```

---

## LangSmith Traces (1 Successful + 1 Failed)

With `LANGCHAIN_TRACING_V2=true` and `LANGCHAIN_API_KEY` set in `.env`:
1. **Successful Trace:** Run `python backend\main.py` and open your `voice-ai-agent` project on `smith.langchain.com`. Pick any `visit_VIS-101` run (completed end-to-end with structured extraction and technician scheduling).
2. **Failed Trace:** Temporarily set an invalid `GEMINI_API_KEY=invalid_key` in `.env` (or pass a malformed model name `GEMINI_MODEL=nonexistent-model`) and run `python backend\run_test_cases.py` once—LangSmith will capture the failed run with the error stack trace. Share both trace links!

---

## Fine-Tuning Data

`backend/data/fine_tuning_samples.jsonl` contains **10 JSONL training examples** converting Hindi, Hinglish, and English customer replies into the exact `CustomerDetails` JSON schema.
