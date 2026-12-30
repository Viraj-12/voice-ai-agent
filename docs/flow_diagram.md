# LangGraph Multi-Agent Flow Diagram

```mermaid
flowchart TD
    START([Start: Booked Visit]) --> CALL[Calling Agent<br/>Prompt: 1=Confirm, 2=Cancel, 3=Reschedule]

    CALL -->|1 Confirmed or 3 Rescheduled| DETAIL[Detail Agent<br/>Hindi/English -> Structured JSON<br/>Checks urgency, ambiguity, cancel, opt-out]
    CALL -->|2 Cancelled or Opt-Out| END_CANCEL([End: Cancelled / DND Logged])
    CALL -->|Wrong Key or No Answer| HANDOFF[Human Handoff Node]

    DETAIL -->|Opt-Out or Cancel| END_CANCEL
    DETAIL -->|Urgent Hazard or Ambiguous Slot| HANDOFF
    DETAIL -->|Customer Asks FAQ / Price Question| RAG[RAG Agent<br/>FAISS over faq_price_list.md]
    DETAIL -->|Valid Details & Slot| DECISION[Decision Agent<br/>Assign 1 of 3 Technicians, Prevent Double-Booking]

    RAG -->|Answer Found| DECISION
    RAG -->|Answer Not Found| HANDOFF

    DECISION -->|Slot Available| SCHEDULED([End: Scheduled in PostgreSQL + Logged in MongoDB])
    DECISION -->|All Technicians Full for Slot| HANDOFF

    HANDOFF --> END_HUMAN([End: Escalated to Human Queue])
```
