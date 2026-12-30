"""MongoDB persistence layer for transcripts, extracted JSON, and decision logs."""

import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from pymongo import MongoClient


class MongoStore:
    def __init__(self, uri: Optional[str] = None, db_name: Optional[str] = None):
        self.uri = uri or os.getenv("MONGO_URI")
        self.db_name = db_name or os.getenv("MONGO_DB_NAME", "voice_ai_agent")
        self.enabled = bool(self.uri and "user:password" not in self.uri)
        self._client = MongoClient(self.uri, serverSelectionTimeoutMS=4000) if self.enabled else None
        self._db = self._client[self.db_name] if self._client else None
        self._mem_logs: List[Dict[str, Any]] = []

    def clear_demo_logs(self) -> None:
        self._mem_logs.clear()
        if self.enabled and self._db is not None:
            self._db["call_transcripts"].delete_many({})
            self._db["extracted_details"].delete_many({})
            self._db["agent_decision_logs"].delete_many({})

    def log_interaction(self, result: Dict[str, Any]) -> None:
        now = datetime.now(timezone.utc).isoformat()
        visit_id = result.get("visit_id")
        customer_id = result.get("customer_id")

        transcript_doc = {
            "visit_id": visit_id,
            "customer_id": customer_id,
            "customer_name": result.get("customer_name"),
            "transcript": result.get("transcript", []),
            "recorded_at": now,
        }
        extracted_doc = {
            "visit_id": visit_id,
            "customer_id": customer_id,
            "extracted_details": result.get("extracted_details") or {},
            "rag_answer": result.get("rag_answer"),
            "recorded_at": now,
        }
        decision_doc = {
            "visit_id": visit_id,
            "customer_id": customer_id,
            "customer_name": result.get("customer_name"),
            "call_outcome": result.get("call_outcome"),
            "decision": result.get("decision"),
            "assigned_technician": result.get("assigned_technician"),
            "assigned_slot": result.get("assigned_slot"),
            "decision_reason": result.get("decision_reason"),
            "needs_human": bool(result.get("needs_human", False)),
            "human_handoff_reason": result.get("human_handoff_reason"),
            "recorded_at": now,
        }

        self._mem_logs.append(
            {
                "transcript_doc": transcript_doc,
                "extracted_doc": extracted_doc,
                "decision_doc": decision_doc,
            }
        )

        if self.enabled and self._db is not None:
            self._db["call_transcripts"].insert_one(dict(transcript_doc))
            self._db["extracted_details"].insert_one(dict(extracted_doc))
            self._db["agent_decision_logs"].insert_one(dict(decision_doc))

    def get_human_handoff_cases(self) -> List[Dict[str, Any]]:
        """Query MongoDB for all cases escalated to a human."""
        if self.enabled and self._db is not None:
            cursor = self._db["agent_decision_logs"].find(
                {"needs_human": True}, {"_id": 0}
            )
            return list(cursor)

        return [
            item["decision_doc"]
            for item in self._mem_logs
            if item["decision_doc"].get("needs_human") is True
        ]

    def get_all_decision_logs(self) -> List[Dict[str, Any]]:
        if self.enabled and self._db is not None:
            return list(self._db["agent_decision_logs"].find({}, {"_id": 0}))
        return [item["decision_doc"] for item in self._mem_logs]
