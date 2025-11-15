import pytest

from dtsf.schema_validator import SchemaValidationResult
from dtsf.quality_assessor import QualityReport
from dtsf.bias_checker import BiasCheckResult
from dtsf.governance_checker import GovernanceResult, GovernanceDecision
from dtsf.trust_score import compute_trust_score, TrustScoreResult
from dtsf.config import ScoringWeights


def _make_schema(score=100.0, valid=True):
    return SchemaValidationResult(dataset_id="ds-1", is_valid=valid, score=score)


def _make_quality(score=100.0):
    return QualityReport(
        dataset_id="ds-1",
        missing_percentage=0.0,
        missing_by_column={},
        duplicate_percentage=0.0,
        invalid_value_count=0,
        completeness_score=100.0,
        consistency_score=100.0,
        overall_quality_score=score,
    )


def _make_bias(score=100.0, risk="low"):
    return BiasCheckResult(dataset_id="ds-1", score=score, risk_level=risk)


def _make_governance(passed=True, score=100.0):
    return GovernanceResult(dataset_id="ds-1", passed=passed, decisions=[], score=score)


def test_perfect_score_all_green():
    trust = compute_trust_score(
        "ds-1",
        _make_schema(100.0),
        _make_quality(100.0),
        _make_bias(100.0, "low"),
        _make_governance(True, 100.0),
        has_lineage=True,
        audit_event_count=5,
    )
    assert trust.score == pytest.approx(100.0)
    assert trust.grade == "A"
    assert trust.recommendation == "approve"


def test_quarantine_when_score_below_60():
    trust = compute_trust_score(
        "ds-1",
        _make_schema(0.0),
        _make_quality(0.0),
        _make_bias(0.0, "low"),
        _make_governance(True, 0.0),
        has_lineage=False,
        audit_event_count=0,
    )
    assert trust.score < 60.0
    assert trust.recommendation == "quarantine"
    assert trust.grade == "F"


def test_high_risk_forces_quarantine():
    trust = compute_trust_score(
        "ds-1",
        _make_schema(100.0),
        _make_quality(100.0),
        _make_bias(30.0, "high"),
        _make_governance(True, 100.0),
        has_lineage=True,
        audit_event_count=5,
    )
    assert trust.recommendation == "quarantine"
    assert trust.grade == "F"


def test_governance_failure_triggers_review():
    trust = compute_trust_score(
        "ds-1",
        _make_schema(100.0),
        _make_quality(100.0),
        _make_bias(100.0, "low"),
        _make_governance(False, 80.0),
        has_lineage=True,
        audit_event_count=5,
    )
    assert trust.recommendation == "review"


def test_no_lineage_reduces_score():
    with_lineage = compute_trust_score(
        "ds-1",
        _make_schema(100.0), _make_quality(100.0),
        _make_bias(100.0, "low"), _make_governance(True, 100.0),
        has_lineage=True, audit_event_count=5,
    )
    without_lineage = compute_trust_score(
        "ds-1",
        _make_schema(100.0), _make_quality(100.0),
        _make_bias(100.0, "low"), _make_governance(True, 100.0),
        has_lineage=False, audit_event_count=5,
    )
    assert with_lineage.score > without_lineage.score


def test_audit_score_capped_at_100():
    trust = compute_trust_score(
        "ds-1",
        _make_schema(100.0), _make_quality(100.0),
        _make_bias(100.0, "low"), _make_governance(True, 100.0),
        has_lineage=True, audit_event_count=100,
    )
    assert trust.component_scores["audit_completeness"] == 100.0


def test_five_events_gives_full_audit_score():
    trust = compute_trust_score(
        "ds-1",
        _make_schema(100.0), _make_quality(100.0),
        _make_bias(100.0, "low"), _make_governance(True, 100.0),
        has_lineage=True, audit_event_count=5,
    )
    assert trust.component_scores["audit_completeness"] == 100.0


def test_component_scores_all_present():
    trust = compute_trust_score(
        "ds-1",
        _make_schema(), _make_quality(),
        _make_bias(), _make_governance(),
        has_lineage=True, audit_event_count=3,
    )
    expected_keys = {
        "schema_validity", "data_quality", "governance_compliance",
        "responsible_ai", "lineage_completeness", "audit_completeness",
    }
    assert set(trust.component_scores.keys()) == expected_keys


def test_custom_weights_applied():
    # Put all weight on schema and quality; ignore the rest
    focused_weights = ScoringWeights(
        schema_validity=0.5,
        data_quality=0.5,
        governance_compliance=0.0,
        responsible_ai=0.0,
        lineage_completeness=0.0,
        audit_completeness=0.0,
    )
    trust = compute_trust_score(
        "ds-1",
        _make_schema(80.0), _make_quality(60.0),
        _make_bias(100.0, "low"), _make_governance(True, 100.0),
        has_lineage=False, audit_event_count=0,
        weights=focused_weights,
    )
    assert trust.score == pytest.approx(70.0, abs=0.1)


def test_computed_at_populated():
    trust = compute_trust_score(
        "ds-1",
        _make_schema(), _make_quality(),
        _make_bias(), _make_governance(),
    )
    assert "T" in trust.computed_at


def test_grade_b_for_governance_issue_high_score():
    trust = compute_trust_score(
        "ds-1",
        _make_schema(100.0), _make_quality(95.0),
        _make_bias(100.0, "low"), _make_governance(False, 85.0),
        has_lineage=True, audit_event_count=5,
    )
    assert trust.grade == "B"
    assert trust.recommendation == "review"
