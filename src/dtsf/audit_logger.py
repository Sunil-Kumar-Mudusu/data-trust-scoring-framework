import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List

from .exceptions import AuditError


@dataclass
class AuditEvent:
    event_id: str
    dataset_id: str
    timestamp: str
    actor: str
    action: str
    status: str
    reason: str


class AuditLogger:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                    event_id   TEXT PRIMARY KEY,
                    dataset_id TEXT NOT NULL,
                    timestamp  TEXT NOT NULL,
                    actor      TEXT NOT NULL,
                    action     TEXT NOT NULL,
                    status     TEXT NOT NULL,
                    reason     TEXT
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def log(
        self,
        dataset_id: str,
        actor: str,
        action: str,
        status: str,
        reason: str = "",
    ) -> AuditEvent:
        event = AuditEvent(
            event_id=str(uuid.uuid4()),
            dataset_id=dataset_id,
            timestamp=datetime.now(timezone.utc).isoformat(),
            actor=actor,
            action=action,
            status=status,
            reason=reason,
        )
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO audit_events
                (event_id, dataset_id, timestamp, actor, action, status, reason)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.event_id,
                    event.dataset_id,
                    event.timestamp,
                    event.actor,
                    event.action,
                    event.status,
                    event.reason,
                ),
            )
            conn.commit()
        finally:
            conn.close()
        return event

    def get_events(self, dataset_id: str) -> List[AuditEvent]:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                "SELECT event_id, dataset_id, timestamp, actor, action, status, reason "
                "FROM audit_events WHERE dataset_id = ? ORDER BY timestamp",
                (dataset_id,),
            )
            rows = cursor.fetchall()
        finally:
            conn.close()

        return [
            AuditEvent(
                event_id=r[0],
                dataset_id=r[1],
                timestamp=r[2],
                actor=r[3],
                action=r[4],
                status=r[5],
                reason=r[6],
            )
            for r in rows
        ]

    def event_count(self, dataset_id: str) -> int:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                "SELECT COUNT(*) FROM audit_events WHERE dataset_id = ?",
                (dataset_id,),
            )
            return int(cursor.fetchone()[0])
        finally:
            conn.close()
