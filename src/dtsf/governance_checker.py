from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

import yaml

from .ingestion import IngestionResult
from .quality_assessor import QualityReport
from .exceptions import GovernanceError


@dataclass
class GovernanceDecision:
    rule: str
    passed: bool
    reason: str


@dataclass
class GovernanceResult:
    dataset_id: str
    passed: bool
    decisions: List[GovernanceDecision] = field(default_factory=list)
    score: float = 100.0


def load_policies(path: str) -> Dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise GovernanceError(f"Policies file not found: {path}")
    with open(p) as fh:
        data = yaml.safe_load(fh)
    return data or {}


def check_governance(
    dataset_id: str,
    ingestion: IngestionResult,
    quality: QualityReport,
    policies: Dict[str, Any],
    has_lineage: bool = False,
) -> GovernanceResult:
    decisions: List[GovernanceDecision] = []

    if "required_metadata" in policies:
        meta_map = {
            "dataset_id": ingestion.dataset_id,
            "source_path": ingestion.source_path,
            "row_count": ingestion.row_count,
            "checksum": ingestion.checksum,
            "ingested_at": str(ingestion.ingested_at),
        }
        missing = [k for k in policies["required_metadata"] if not meta_map.get(k)]
        decisions.append(
            GovernanceDecision(
                rule="required_metadata",
                passed=len(missing) == 0,
                reason=(
                    "All required metadata fields are populated."
                    if not missing
                    else f"Missing metadata fields: {missing}"
                ),
            )
        )

    if "allowed_file_types" in policies:
        allowed = policies["allowed_file_types"]
        ok = ingestion.file_extension in allowed
        decisions.append(
            GovernanceDecision(
                rule="allowed_file_types",
                passed=ok,
                reason=(
                    f"File extension '{ingestion.file_extension}' is permitted."
                    if ok
                    else f"File extension '{ingestion.file_extension}' not in allowed list: {allowed}"
                ),
            )
        )

    if "sensitive_columns" in policies:
        keywords = policies["sensitive_columns"]
        flagged = [
            c for c in ingestion.columns
            if any(kw.lower() in c.lower() for kw in keywords)
        ]
        ok = len(flagged) == 0
        decisions.append(
            GovernanceDecision(
                rule="sensitive_column_handling",
                passed=ok,
                reason=(
                    "No sensitive columns detected."
                    if ok
                    else (
                        f"Sensitive columns require masking before AI use: {flagged}. "
                        "Apply anonymization or differential privacy techniques."
                    )
                ),
            )
        )

    if "minimum_quality_score" in policies:
        threshold = float(policies["minimum_quality_score"])
        ok = quality.overall_quality_score >= threshold
        decisions.append(
            GovernanceDecision(
                rule="minimum_quality_score",
                passed=ok,
                reason=(
                    f"Quality score {quality.overall_quality_score:.1f} meets "
                    f"the minimum threshold of {threshold}."
                    if ok
                    else f"Quality score {quality.overall_quality_score:.1f} is below "
                    f"the required minimum of {threshold}."
                ),
            )
        )

    if policies.get("require_checksum", False):
        ok = bool(ingestion.checksum)
        decisions.append(
            GovernanceDecision(
                rule="checksum_required",
                passed=ok,
                reason=(
                    "SHA-256 checksum present — data integrity can be verified."
                    if ok
                    else "Checksum is missing. Data integrity cannot be confirmed."
                ),
            )
        )

    if policies.get("require_lineage", False):
        decisions.append(
            GovernanceDecision(
                rule="lineage_required",
                passed=has_lineage,
                reason=(
                    "Lineage record found for this dataset."
                    if has_lineage
                    else "No lineage record found. Provenance is unverifiable."
                ),
            )
        )

    if "max_missing_percentage" in policies:
        limit = float(policies["max_missing_percentage"])
        ok = quality.missing_percentage <= limit
        decisions.append(
            GovernanceDecision(
                rule="max_missing_percentage",
                passed=ok,
                reason=(
                    f"Missing rate {quality.missing_percentage:.1f}% is within the "
                    f"{limit}% policy limit."
                    if ok
                    else f"Missing rate {quality.missing_percentage:.1f}% exceeds the "
                    f"{limit}% policy limit."
                ),
            )
        )

    if "max_duplicate_percentage" in policies:
        limit = float(policies["max_duplicate_percentage"])
        ok = quality.duplicate_percentage <= limit
        decisions.append(
            GovernanceDecision(
                rule="max_duplicate_percentage",
                passed=ok,
                reason=(
                    f"Duplicate rate {quality.duplicate_percentage:.1f}% is within the "
                    f"{limit}% policy limit."
                    if ok
                    else f"Duplicate rate {quality.duplicate_percentage:.1f}% exceeds the "
                    f"{limit}% policy limit."
                ),
            )
        )

    passed_count = sum(1 for d in decisions if d.passed)
    all_passed = passed_count == len(decisions)
    score = (passed_count / len(decisions) * 100.0) if decisions else 100.0

    return GovernanceResult(
        dataset_id=dataset_id,
        passed=all_passed,
        decisions=decisions,
        score=round(score, 2),
    )
