"""PostgreSQL persistence layer with in-memory fallback when POSTGRES_URL is unset."""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import psycopg2
from psycopg2.extras import RealDictCursor

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "sql" / "schema.sql"


class PostgresStore:
    def __init__(self, dsn: Optional[str] = None):
        self.dsn = dsn or os.getenv("POSTGRES_URL")
        self.enabled = bool(self.dsn and "user:password" not in self.dsn)
        self._mem_schedule: List[Dict[str, Any]] = []
        self._mem_responses: List[Dict[str, Any]] = []

    def _connect(self):
        return psycopg2.connect(self.dsn, cursor_factory=RealDictCursor)

    def init_and_seed(
        self,
        technicians: List[Dict[str, Any]],
        visits: List[Dict[str, Any]],
        waiting_list: List[Dict[str, Any]],
        scheduled_date: str,
    ) -> str:
        self._mem_schedule.clear()
        self._mem_responses.clear()

        if not self.enabled:
            return "memory_fallback"

        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(schema_sql)
                # Clear prior mock run rows for idempotent demo runs
                cur.execute("DELETE FROM final_schedule WHERE scheduled_date = %s;", (scheduled_date,))
                cur.execute("DELETE FROM call_responses;")
                cur.execute("DELETE FROM waiting_list;")
                cur.execute("DELETE FROM visits;")

                for t in technicians:
                    cur.execute(
                        """
                        INSERT INTO technicians (technician_id, name, specialty)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (technician_id) DO UPDATE
                        SET name = EXCLUDED.name, specialty = EXCLUDED.specialty;
                        """,
                        (t["technician_id"], t["name"], t["specialty"]),
                    )

                for v in visits:
                    cur.execute(
                        """
                        INSERT INTO customers (customer_id, name, phone)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (customer_id) DO UPDATE
                        SET name = EXCLUDED.name, phone = EXCLUDED.phone;
                        """,
                        (v["customer_id"], v["customer_name"], v["phone"]),
                    )
                    cur.execute(
                        """
                        INSERT INTO visits (visit_id, customer_id, appliance, scheduled_date, booked_slot, status)
                        VALUES (%s, %s, %s, %s, %s, 'pending_confirmation')
                        ON CONFLICT (visit_id) DO UPDATE
                        SET booked_slot = EXCLUDED.booked_slot, status = 'pending_confirmation';
                        """,
                        (v["visit_id"], v["customer_id"], v["appliance"], scheduled_date, v["booked_slot"]),
                    )

                for w in waiting_list:
                    cur.execute(
                        """
                        INSERT INTO customers (customer_id, name, phone)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (customer_id) DO UPDATE
                        SET name = EXCLUDED.name, phone = EXCLUDED.phone;
                        """,
                        (w["customer_id"], w["customer_name"], w["phone"]),
                    )
                    cur.execute(
                        """
                        INSERT INTO waiting_list
                            (wait_id, customer_id, appliance, problem, landmark, preferred_slot, priority, status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, 'waiting')
                        ON CONFLICT (wait_id) DO UPDATE
                        SET status = 'waiting';
                        """,
                        (
                            w["wait_id"],
                            w["customer_id"],
                            w["appliance"],
                            w["problem"],
                            w["landmark"],
                            w["preferred_slot"],
                            w["priority"],
                        ),
                    )
        return "postgresql"

    def save_call_response(
        self,
        visit_id: str,
        customer_id: str,
        dtmf_input: str,
        call_outcome: str,
        reply_message: str,
        visit_status: str,
        opt_out: bool = False,
    ) -> None:
        self._mem_responses.append(
            {
                "visit_id": visit_id,
                "customer_id": customer_id,
                "dtmf_input": dtmf_input,
                "call_outcome": call_outcome,
                "reply_message": reply_message,
                "visit_status": visit_status,
            }
        )
        if not self.enabled:
            return

        with self._connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO call_responses (visit_id, customer_id, dtmf_input, call_outcome, reply_message)
                    VALUES (%s, %s, %s, %s, %s);
                    """,
                    (visit_id, customer_id, dtmf_input, call_outcome, reply_message),
                )
                cur.execute(
                    "UPDATE visits SET status = %s WHERE visit_id = %s;",
                    (visit_status, visit_id),
                )
                if opt_out:
                    cur.execute(
                        "UPDATE customers SET do_not_call = TRUE WHERE customer_id = %s;",
                        (customer_id,),
                    )

    def book_final_slot(self, entry: Dict[str, Any]) -> bool:
        """Insert into final_schedule; returns False if slot is already booked."""
        # In-memory uniqueness check
        for row in self._mem_schedule:
            if (
                row["technician_id"] == entry["technician_id"]
                and row["scheduled_date"] == entry["scheduled_date"]
                and row["time_slot"] == entry["time_slot"]
            ):
                return False

        if self.enabled:
            try:
                with self._connect() as conn:
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            INSERT INTO final_schedule
                                (technician_id, scheduled_date, time_slot, visit_id, customer_id,
                                 appliance, problem, landmark, source, decision_reason)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
                            """,
                            (
                                entry["technician_id"],
                                entry["scheduled_date"],
                                entry["time_slot"],
                                entry["visit_id"],
                                entry["customer_id"],
                                entry["appliance"],
                                entry.get("problem"),
                                entry.get("landmark"),
                                entry["source"],
                                entry["decision_reason"],
                            ),
                        )
            except psycopg2.errors.UniqueViolation:
                return False

        self._mem_schedule.append(entry)
        return True

    def get_schedule_by_technician(self, scheduled_date: str) -> List[Dict[str, Any]]:
        if self.enabled:
            with self._connect() as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT
                            t.technician_id,
                            t.name AS technician_name,
                            t.specialty,
                            fs.scheduled_date::text,
                            fs.time_slot,
                            fs.visit_id,
                            c.name AS customer_name,
                            c.phone,
                            fs.appliance,
                            fs.problem,
                            fs.landmark,
                            fs.source,
                            fs.decision_reason
                        FROM final_schedule fs
                        JOIN technicians t ON fs.technician_id = t.technician_id
                        JOIN customers c ON fs.customer_id = c.customer_id
                        WHERE fs.scheduled_date = %s
                        ORDER BY t.technician_id, fs.time_slot;
                        """,
                        (scheduled_date,),
                    )
                    return [dict(r) for r in cur.fetchall()]

        return sorted(
            self._mem_schedule,
            key=lambda r: (r["technician_id"], r["time_slot"]),
        )
