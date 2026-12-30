# Booking Platform Integration Design (1-Page Overview)

This document explains how the Voice AI Agent plugs into an existing home appliance repair booking platform in production.

## 1. Architecture Diagram

```mermaid
flowchart LR
    BP[Existing Booking Platform] -->|1. POST /api/v1/confirmations/trigger| ORCH[Voice AI Orchestrator<br/>FastAPI + LangGraph]
    ORCH -->|2. Place Call / IVR| TEL[Telephony Provider<br/>Twilio / Exotel]
    TEL -->|3. Webhooks: DTMF & Speech/Transcript| ORCH
    ORCH -->|4. Read/Write Operational State| PG[(PostgreSQL<br/>Visits, Slots, Final Schedule)]
    ORCH -->|5. Store Unstructured Logs| MG[(MongoDB<br/>Transcripts, JSON, Decision Logs)]
    ORCH -->|6. POST /webhooks/booking-updates| BP
    ORCH -->|7. Escalation Ticket| CRM[Human Agent Queue / CRM]
```

## 2. APIs & Webhooks

| Direction | Endpoint / Event | Purpose |
| :--- | :--- | :--- |
| **Platform $\rightarrow$ AI** | `POST /api/v1/confirmations/trigger` | Sends tomorrow's pending `visit_id` batch + customer phone + booked slot. |
| **Telephony $\rightarrow$ AI** | `POST /webhooks/telephony/dtmf` | Receives keypad press (`1`, `2`, `3`, wrong key, or `no-answer` status). |
| **Telephony $\rightarrow$ AI** | `POST /webhooks/telephony/speech` | Receives STT transcript (Hindi/English) for the Detail & RAG agents. |
| **AI $\rightarrow$ Platform** | `POST /webhooks/booking-updates` | Pushes final outcome (`confirmed`, `cancelled`, `rescheduled`, `waitlist_assigned`, `human_handoff`) with `technician_id` and `time_slot`. |

## 3. Database Tables & Collections

* **PostgreSQL (Transactional / Relational):**
  * `customers` (`customer_id`, `phone`, `do_not_call`)
  * `visits` (`visit_id`, `customer_id`, `appliance`, `scheduled_date`, `booked_slot`, `status`)
  * `technicians` (`technician_id`, `name`, `specialty`)
  * `waiting_list` (`wait_id`, `customer_id`, `preferred_slot`, `priority`, `status`)
  * `call_responses` (`response_id`, `visit_id`, `dtmf_input`, `call_outcome`, `recorded_at`)
  * `final_schedule` (`technician_id`, `scheduled_date`, `time_slot`, `visit_id`, `source`, `decision_reason`) with `UNIQUE (technician_id, scheduled_date, time_slot)`.
* **MongoDB (Document / Audit Logs):**
  * `call_transcripts` (full turn-by-turn conversation array)
  * `extracted_details` (raw LLM JSON output + RAG answer)
  * `agent_decision_logs` (`needs_human`, `human_handoff_reason`, `decision_reason`, timestamps).

## 4. Failure Handling & Safeguards

1. **Double-Booking Prevention:** Enforced at the database level via `UNIQUE (technician_id, scheduled_date, time_slot)` in PostgreSQL; concurrent writes catch `UniqueViolation` and route to an alternate technician or human handoff.
2. **Telephony / Webhook Retries:** Idempotency key (`visit_id + call_attempt`) prevents duplicate state transitions if Twilio/Exotel retries a webhook.
3. **LLM / RAG Timeout or Missing Answer:** If Gemini API times out or RAG cannot find a policy/price answer, the graph routes immediately to `human_handoff` instead of guessing.
4. **DND / Opt-Out Compliance:** `customers.do_not_call = TRUE` is checked before every outbound call trigger so opted-out numbers are never dialed again.
5. **No-Answer Handling:** Automatically logs `no_answer`, schedules 1–2 delayed retries (e.g., +30 mins), and escalates to human SMS/WhatsApp follow-up if still unreachable.
