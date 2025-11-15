from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Tuple

from .config import ScoringWeights
from .schema_validator import SchemaValidationResult
from .quality_assessor import QualityReport
from .bias_checker import BiasCheckResult
from .governance_checker import GovernanceResult
from .exceptions import TrustScoreError


@dataclass
class TrustScoreResult:
    dataset_id: str
    score: float
    grade: str
    recommendation: str
    component_scores: Dict[str, float]
    computed_at: str


def compute_trust_score(
    dataset_id: str,
    schema_result: SchemaValidationResult,
    quality_report: QualityReport,
    bias_result: BiasCheckResult,
    governance_result: GovernanceResult,
    has_lineage: bool = False,
    audit_event_count: int = 0,
    weights: ScoringWeights | None = None,
) -> TrustScoreResult:
    if weights is None:
        weights = ScoringWeights()

    lineage_score = 100.0 if has_lineage else 0.0
    audit_score = min(100.0, audit_event_count * 20.0)

    component_scores: Dict[str, float] = {
        "schema_validity": round(schema_result.score, 2),
        "data_quality": round(quality_report.overall_quality_score, 2),
        "governance_compliance": round(governance_result.score, 2),
        "responsible_ai": round(bias_result.score, 2),
        "lineage_completeness": round(lineage_score, 2),
        "audit_completeness": round(audit_score, 2),
    }

    raw = (
        schema_result.score * weights.schema_validity
        + quality_report.overall_quality_score * weights.data_quality
        + governance_result.score * weights.governance_compliance
        + bias_result.score * weights.responsible_ai
        + lineage_score * weights.lineage_completeness
        + audit_score * weights.audit_completeness
    )
    score = round(raw, 2)

    grade, recommendation = _grade(
        score, governance_result.passed, bias_result.risk_level
    )

    return TrustScoreResult(
        dataset_id=dataset_id,
        score=score,
        grade=grade,
        recommendation=recommendation,
        component_scores=component_scores,
        computed_at=datetime.now(timezone.utc).isoformat(),
    )


def _grade(
    score: float, governance_passed: bool, risk_level: str
) -> Tuple[str, str]:
    if risk_level == "high" or score < 60.0:
        return "F", "quarantine"
    if not governance_passed:
        if score >= 75.0:
            return "B", "review"
        return "C", "review"
    if score >= 90.0:
        return "A", "approve"
    if score >= 75.0:
        return "B", "approve"
    return "C", "review"
