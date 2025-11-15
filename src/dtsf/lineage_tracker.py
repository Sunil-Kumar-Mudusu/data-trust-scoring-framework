import json
import sqlite3
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import List, Optional

from .exceptions import LineageError


@dataclass
class ProcessingStep:
    step_name: str
    description: str
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


@dataclass
class LineageRecord:
    lineage_id: str
    dataset_id: str
    source_path: str
    source_name: str
    version: str
    steps: List[ProcessingStep]
    created_at: str


class LineageTracker:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS lineage_records (
                    lineage_id  TEXT PRIMARY KEY,
                    dataset_id  TEXT NOT NULL,
                    source_path TEXT,
                    source_name TEXT,
                    version     TEXT,
                    steps       TEXT,
                    created_at  TEXT
                )
                """
            )
            conn.commit()
        finally:
            conn.close()

    def create_record(
        self,
        dataset_id: str,
        source_path: str,
        source_name: str,
        version: str = "1.0",
    ) -> LineageRecord:
        record = LineageRecord(
            lineage_id=str(uuid.uuid4()),
            dataset_id=dataset_id,
            source_path=source_path,
            source_name=source_name,
            version=version,
            steps=[],
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        self._save(record)
        return record

    def add_step(
        self, dataset_id: str, step_name: str, description: str
    ) -> None:
        record = self.get_record(dataset_id)
        if record is None:
            raise LineageError(
                f"No lineage record found for dataset_id '{dataset_id}'. "
                "Call create_record first."
            )
        record.steps.append(ProcessingStep(step_name=step_name, description=description))
        self._save(record)

    def get_record(self, dataset_id: str) -> Optional[LineageRecord]:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                "SELECT lineage_id, dataset_id, source_path, source_name, version, "
                "steps, created_at FROM lineage_records "
                "WHERE dataset_id = ? ORDER BY created_at DESC LIMIT 1",
                (dataset_id,),
            )
            row = cursor.fetchone()
        finally:
            conn.close()

        if row is None:
            return None

        steps = [ProcessingStep(**s) for s in json.loads(row[5])]
        return LineageRecord(
            lineage_id=row[0],
            dataset_id=row[1],
            source_path=row[2],
            source_name=row[3],
            version=row[4],
            steps=steps,
            created_at=row[6],
        )

    def has_lineage(self, dataset_id: str) -> bool:
        return self.get_record(dataset_id) is not None

    def _save(self, record: LineageRecord) -> None:
        steps_json = json.dumps([asdict(s) for s in record.steps])
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO lineage_records
                (lineage_id, dataset_id, source_path, source_name, version, steps, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.lineage_id,
                    record.dataset_id,
                    record.source_path,
                    record.source_name,
                    record.version,
                    steps_json,
                    record.created_at,
                ),
            )
            conn.commit()
        finally:
            conn.close()
