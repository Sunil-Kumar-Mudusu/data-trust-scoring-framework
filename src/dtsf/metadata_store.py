import json
import sqlite3
from dataclasses import asdict
from typing import Any, Dict, List, Optional

from .ingestion import IngestionResult
from .schema_validator import SchemaValidationResult
from .quality_assessor import QualityReport
from .bias_checker import BiasCheckResult
from .governance_checker import GovernanceResult
from .trust_score import TrustScoreResult
from .exceptions import StorageError


class MetadataStore:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._init_db()

    def _init_db(self) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS ingestion_results (
                    dataset_id     TEXT PRIMARY KEY,
                    source_path    TEXT,
                    source_name    TEXT,
                    row_count      INTEGER,
                    column_count   INTEGER,
                    columns        TEXT,
                    file_extension TEXT,
                    checksum       TEXT,
                    ingested_at    TEXT
                );

                CREATE TABLE IF NOT EXISTS schema_validation_results (
                    dataset_id                TEXT PRIMARY KEY,
                    is_valid                  INTEGER,
                    missing_required_columns  TEXT,
                    unexpected_columns        TEXT,
                    type_errors               TEXT,
                    score                     REAL
                );

                CREATE TABLE IF NOT EXISTS quality_reports (
                    dataset_id            TEXT PRIMARY KEY,
                    missing_percentage    REAL,
                    missing_by_column     TEXT,
                    duplicate_percentage  REAL,
                    invalid_value_count   INTEGER,
                    completeness_score    REAL,
                    consistency_score     REAL,
                    overall_quality_score REAL
                );

                CREATE TABLE IF NOT EXISTS bias_check_results (
                    dataset_id                   TEXT PRIMARY KEY,
                    sensitive_columns_detected   TEXT,
                    high_risk_fields             TEXT,
                    class_imbalance_warnings     TEXT,
                    responsible_ai_warnings      TEXT,
                    risk_level                   TEXT,
                    score                        REAL
                );

                CREATE TABLE IF NOT EXISTS governance_results (
                    dataset_id TEXT PRIMARY KEY,
                    passed     INTEGER,
                    decisions  TEXT,
                    score      REAL
                );

                CREATE TABLE IF NOT EXISTS trust_score_results (
                    dataset_id       TEXT PRIMARY KEY,
                    score            REAL,
                    grade            TEXT,
                    recommendation   TEXT,
                    component_scores TEXT,
                    computed_at      TEXT
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    # ------------------------------------------------------------------ #
    # Save methods                                                         #
    # ------------------------------------------------------------------ #

    def save_ingestion(self, result: IngestionResult) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO ingestion_results VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    result.dataset_id,
                    result.source_path,
                    result.source_name,
                    result.row_count,
                    result.column_count,
                    json.dumps(result.columns),
                    result.file_extension,
                    result.checksum,
                    result.ingested_at.isoformat(),
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def save_schema_validation(self, result: SchemaValidationResult) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO schema_validation_results VALUES (?,?,?,?,?,?)",
                (
                    result.dataset_id,
                    int(result.is_valid),
                    json.dumps(result.missing_required_columns),
                    json.dumps(result.unexpected_columns),
                    json.dumps(result.type_errors),
                    result.score,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def save_quality_report(self, report: QualityReport) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO quality_reports VALUES (?,?,?,?,?,?,?,?)",
                (
                    report.dataset_id,
                    report.missing_percentage,
                    json.dumps(report.missing_by_column),
                    report.duplicate_percentage,
                    report.invalid_value_count,
                    report.completeness_score,
                    report.consistency_score,
                    report.overall_quality_score,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def save_bias_result(self, result: BiasCheckResult) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO bias_check_results VALUES (?,?,?,?,?,?,?)",
                (
                    result.dataset_id,
                    json.dumps(result.sensitive_columns_detected),
                    json.dumps(result.high_risk_fields),
                    json.dumps(result.class_imbalance_warnings),
                    json.dumps(result.responsible_ai_warnings),
                    result.risk_level,
                    result.score,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def save_governance_result(self, result: GovernanceResult) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO governance_results VALUES (?,?,?,?)",
                (
                    result.dataset_id,
                    int(result.passed),
                    json.dumps([asdict(d) for d in result.decisions]),
                    result.score,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    def save_trust_score(self, result: TrustScoreResult) -> None:
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO trust_score_results VALUES (?,?,?,?,?,?)",
                (
                    result.dataset_id,
                    result.score,
                    result.grade,
                    result.recommendation,
                    json.dumps(result.component_scores),
                    result.computed_at,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    # ------------------------------------------------------------------ #
    # Query methods                                                        #
    # ------------------------------------------------------------------ #

    def get_trust_score(self, dataset_id: str) -> Optional[TrustScoreResult]:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                "SELECT dataset_id, score, grade, recommendation, "
                "component_scores, computed_at "
                "FROM trust_score_results WHERE dataset_id = ?",
                (dataset_id,),
            )
            row = cursor.fetchone()
        finally:
            conn.close()

        if row is None:
            return None
        return TrustScoreResult(
            dataset_id=row[0],
            score=row[1],
            grade=row[2],
            recommendation=row[3],
            component_scores=json.loads(row[4]),
            computed_at=row[5],
        )

    def list_datasets(self) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                "SELECT dataset_id, source_name, row_count, ingested_at "
                "FROM ingestion_results ORDER BY ingested_at DESC"
            )
            rows = cursor.fetchall()
        finally:
            conn.close()

        return [
            {
                "dataset_id": r[0],
                "source_name": r[1],
                "row_count": r[2],
                "ingested_at": r[3],
            }
            for r in rows
        ]

    def get_quality_report(self, dataset_id: str) -> Optional[QualityReport]:
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                "SELECT * FROM quality_reports WHERE dataset_id = ?",
                (dataset_id,),
            )
            row = cursor.fetchone()
        finally:
            conn.close()

        if row is None:
            return None
        return QualityReport(
            dataset_id=row[0],
            missing_percentage=row[1],
            missing_by_column=json.loads(row[2]),
            duplicate_percentage=row[3],
            invalid_value_count=row[4],
            completeness_score=row[5],
            consistency_score=row[6],
            overall_quality_score=row[7],
        )
