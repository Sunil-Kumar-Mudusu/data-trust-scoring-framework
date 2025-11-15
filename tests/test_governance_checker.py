import pytest
from pathlib import Path

from dtsf.ingestion import ingest
from dtsf.quality_assessor import assess_quality, QualityReport
from dtsf.governance_checker import (
    check_governance,
    load_policies,
    GovernanceResult,
    GovernanceDecision,
)
from dtsf.exceptions import GovernanceError


def _make_quality(
    dataset_id="ds-1",
    missing_pct=1.0,
    dup_pct=2.0,
    quality_score=90.0,
):
    return QualityReport(
        dataset_id=dataset_id,
        missing_percentage=missing_pct,
        missing_by_column={},
        duplicate_percentage=dup_pct,
        invalid_value_count=0,
        completeness_score=99.0,
        consistency_score=90.0,
        overall_quality_score=quality_score,
    )


def test_all_rules_pass(csv_file, basic_policies):
    ingestion, df = ingest(csv_file)
    quality = assess_quality(ingestion.dataset_id, df)
    result = check_governance(
        ingestion.dataset_id, ingestion, quality, basic_policies, has_lineage=True
    )
    assert result.passed is True
    assert result.score == 100.0
    assert all(d.passed for d in result.decisions)


def test_sensitive_column_fails_governance(csv_file, basic_policies):
    import pandas as pd

    df_sensitive = pd.read_csv(csv_file)
    df_sensitive["email"] = "x@y.com"
    tmp_csv = csv_file.replace("sample", "sensitive")
    df_sensitive.to_csv(tmp_csv, index=False)

    ingestion, df = ingest(tmp_csv)
    quality = assess_quality(ingestion.dataset_id, df)
    result = check_governance(
        ingestion.dataset_id, ingestion, quality, basic_policies, has_lineage=True
    )
    assert result.passed is False
    rule_names = [d.rule for d in result.decisions if not d.passed]
    assert "sensitive_column_handling" in rule_names


def test_low_quality_score_fails_governance(csv_file, basic_policies):
    ingestion, df = ingest(csv_file)
    poor_quality = _make_quality(ingestion.dataset_id, quality_score=50.0)
    result = check_governance(
        ingestion.dataset_id, ingestion, poor_quality, basic_policies, has_lineage=True
    )
    assert result.passed is False
    failing = [d.rule for d in result.decisions if not d.passed]
    assert "minimum_quality_score" in failing


def test_missing_lineage_fails_governance(csv_file, basic_policies):
    ingestion, df = ingest(csv_file)
    quality = assess_quality(ingestion.dataset_id, df)
    result = check_governance(
        ingestion.dataset_id, ingestion, quality, basic_policies, has_lineage=False
    )
    assert result.passed is False
    failing = [d.rule for d in result.decisions if not d.passed]
    assert "lineage_required" in failing


def test_governance_score_proportional(csv_file):
    policies = {
        "allowed_file_types": [".csv"],
        "minimum_quality_score": 70.0,
    }
    ingestion, df = ingest(csv_file)
    quality = _make_quality(ingestion.dataset_id, quality_score=80.0)
    result = check_governance(ingestion.dataset_id, ingestion, quality, policies)
    assert result.score == 100.0
    assert result.passed is True


def test_exceeded_missing_percentage_fails(csv_file, basic_policies):
    ingestion, df = ingest(csv_file)
    high_missing_quality = _make_quality(ingestion.dataset_id, missing_pct=25.0, quality_score=75.0)
    result = check_governance(
        ingestion.dataset_id, ingestion, high_missing_quality, basic_policies, has_lineage=True
    )
    failing = [d.rule for d in result.decisions if not d.passed]
    assert "max_missing_percentage" in failing


def test_load_policies_file_not_found():
    with pytest.raises(GovernanceError, match="not found"):
        load_policies("/nonexistent/trust_policies.yaml")


def test_load_policies_valid_file(tmp_path):
    p = tmp_path / "policies.yaml"
    p.write_text("minimum_quality_score: 70\nrequire_checksum: true\n")
    policies = load_policies(str(p))
    assert policies["minimum_quality_score"] == 70
    assert policies["require_checksum"] is True


def test_empty_policies_all_pass(csv_file):
    ingestion, df = ingest(csv_file)
    quality = assess_quality(ingestion.dataset_id, df)
    result = check_governance(ingestion.dataset_id, ingestion, quality, {})
    assert result.passed is True
    assert result.decisions == []
    assert result.score == 100.0


def test_governance_decisions_have_reasons(csv_file, basic_policies):
    ingestion, df = ingest(csv_file)
    quality = assess_quality(ingestion.dataset_id, df)
    result = check_governance(
        ingestion.dataset_id, ingestion, quality, basic_policies, has_lineage=True
    )
    for d in result.decisions:
        assert isinstance(d.reason, str)
        assert len(d.reason) > 0
