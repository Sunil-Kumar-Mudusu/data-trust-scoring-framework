"""
End-to-end Data Trust Scoring pipeline demonstration.

Run from the repository root:
    python examples/sample_pipeline.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dtsf.ingestion import ingest
from dtsf.schema_validator import validate_schema
from dtsf.quality_assessor import assess_quality
from dtsf.bias_checker import check_bias
from dtsf.governance_checker import load_policies, check_governance
from dtsf.lineage_tracker import LineageTracker
from dtsf.audit_logger import AuditLogger
from dtsf.trust_score import compute_trust_score
from dtsf.metadata_store import MetadataStore

DATASET = Path(__file__).parent / "sample_dataset.csv"
POLICIES = Path(__file__).parent / "trust_policies.yaml"
DB_PATH = str(Path(__file__).parent / "pipeline_run.db")


def run_pipeline(
    dataset_path: str = str(DATASET),
    policies_path: str = str(POLICIES),
    db_path: str = DB_PATH,
):
    tracker = LineageTracker(db_path)
    auditor = AuditLogger(db_path)
    store = MetadataStore(db_path)

    _banner("Data Trust Scoring Framework — Pipeline Run")

    # ------------------------------------------------------------------ #
    # Step 1: Ingestion                                                    #
    # ------------------------------------------------------------------ #
    _section("1", "Ingestion")
    ingestion, df = ingest(dataset_path)
    store.save_ingestion(ingestion)
    auditor.log(
        ingestion.dataset_id, "pipeline", "ingest", "success",
        f"Loaded {ingestion.row_count} rows, {ingestion.column_count} columns "
        f"from '{ingestion.source_name}'",
    )
    print(f"    dataset_id : {ingestion.dataset_id}")
    print(f"    source     : {ingestion.source_name}")
    print(f"    rows       : {ingestion.row_count}")
    print(f"    columns    : {ingestion.column_count}")
    print(f"    checksum   : {ingestion.checksum[:16]}…")

    # ------------------------------------------------------------------ #
    # Step 2: Lineage initialisation                                       #
    # ------------------------------------------------------------------ #
    _section("2", "Lineage Tracking")
    lineage = tracker.create_record(
        ingestion.dataset_id,
        ingestion.source_path,
        ingestion.source_name,
    )
    tracker.add_step(
        ingestion.dataset_id, "ingest",
        "CSV file loaded; metadata and SHA-256 checksum captured",
    )
    auditor.log(
        ingestion.dataset_id, "pipeline", "lineage_init", "success",
        "Lineage record created",
    )
    print(f"    lineage_id : {lineage.lineage_id}")

    # ------------------------------------------------------------------ #
    # Step 3: Schema validation                                            #
    # ------------------------------------------------------------------ #
    _section("3", "Schema Validation")
    policies = load_policies(policies_path)
    required_cols = policies.get("required_columns", [])
    expected_types = policies.get("expected_types", {})
    schema_result = validate_schema(ingestion.dataset_id, df, required_cols, expected_types)
    store.save_schema_validation(schema_result)
    tracker.add_step(
        ingestion.dataset_id, "schema_validation",
        "Required columns and declared data types validated",
    )
    auditor.log(
        ingestion.dataset_id, "pipeline", "schema_validate",
        "pass" if schema_result.is_valid else "fail",
        f"Score: {schema_result.score:.1f}",
    )
    print(f"    valid      : {schema_result.is_valid}")
    print(f"    score      : {schema_result.score:.1f}/100")
    if schema_result.missing_required_columns:
        print(f"    missing    : {schema_result.missing_required_columns}")
    if schema_result.type_errors:
        for col, err in schema_result.type_errors.items():
            print(f"    type error : {col} — {err}")

    # ------------------------------------------------------------------ #
    # Step 4: Quality assessment                                           #
    # ------------------------------------------------------------------ #
    _section("4", "Quality Assessment")
    quality = assess_quality(ingestion.dataset_id, df)
    store.save_quality_report(quality)
    tracker.add_step(
        ingestion.dataset_id, "quality_assessment",
        "Null rates, duplicate detection, and consistency evaluated",
    )
    auditor.log(
        ingestion.dataset_id, "pipeline", "quality_assess", "success",
        f"Score: {quality.overall_quality_score:.1f}",
    )
    print(f"    missing %  : {quality.missing_percentage:.2f}%")
    print(f"    duplicates : {quality.duplicate_percentage:.2f}%")
    print(f"    completeness : {quality.completeness_score:.1f}")
    print(f"    consistency  : {quality.consistency_score:.1f}")
    print(f"    quality score: {quality.overall_quality_score:.1f}/100")
    if quality.missing_by_column:
        for col, pct in quality.missing_by_column.items():
            print(f"    null column: '{col}' — {pct:.1f}% missing")

    # ------------------------------------------------------------------ #
    # Step 5: Responsible AI / Bias check                                  #
    # ------------------------------------------------------------------ #
    _section("5", "Responsible AI / Bias Check")
    sensitive_kws = policies.get("sensitive_columns", [])
    target_col = policies.get("target_column")
    max_imbalance = float(policies.get("max_class_imbalance_ratio", 3.0))
    bias = check_bias(ingestion.dataset_id, df, sensitive_kws, target_col, max_imbalance)
    store.save_bias_result(bias)
    tracker.add_step(
        ingestion.dataset_id, "bias_check",
        "Sensitive column detection and class imbalance evaluation completed",
    )
    auditor.log(
        ingestion.dataset_id, "pipeline", "bias_check", "success",
        f"Risk: {bias.risk_level}, Score: {bias.score:.1f}",
    )
    print(f"    risk level : {bias.risk_level}")
    print(f"    sensitive  : {bias.sensitive_columns_detected or 'none detected'}")
    print(f"    score      : {bias.score:.1f}/100")
    for w in bias.responsible_ai_warnings:
        print(f"    WARNING    : {w}")

    # ------------------------------------------------------------------ #
    # Step 6: Governance check                                             #
    # ------------------------------------------------------------------ #
    _section("6", "Governance Check")
    has_lineage = tracker.has_lineage(ingestion.dataset_id)
    governance = check_governance(
        ingestion.dataset_id, ingestion, quality, policies, has_lineage
    )
    store.save_governance_result(governance)
    tracker.add_step(
        ingestion.dataset_id, "governance_check",
        "Policy compliance evaluated against trust_policies.yaml",
    )
    auditor.log(
        ingestion.dataset_id, "pipeline", "governance_check",
        "pass" if governance.passed else "fail",
        f"Score: {governance.score:.1f}, Passed: {governance.passed}",
    )
    print(f"    passed     : {governance.passed}")
    print(f"    score      : {governance.score:.1f}/100")
    for d in governance.decisions:
        tag = "PASS" if d.passed else "FAIL"
        print(f"    [{tag}] {d.rule}: {d.reason}")

    # ------------------------------------------------------------------ #
    # Step 7: Trust score computation                                      #
    # ------------------------------------------------------------------ #
    _section("7", "Trust Score Computation")
    audit_count = auditor.event_count(ingestion.dataset_id)
    trust = compute_trust_score(
        ingestion.dataset_id,
        schema_result,
        quality,
        bias,
        governance,
        has_lineage=has_lineage,
        audit_event_count=audit_count,
    )
    store.save_trust_score(trust)
    auditor.log(
        ingestion.dataset_id, "pipeline", "trust_score_computed", "success",
        f"Score: {trust.score:.1f}, Grade: {trust.grade}, "
        f"Recommendation: {trust.recommendation}",
    )

    print(f"    score      : {trust.score:.1f}/100")
    print(f"    grade      : {trust.grade}")
    print(f"    recommend  : {trust.recommendation.upper()}")
    print()
    print("    Component breakdown:")
    for component, cs in trust.component_scores.items():
        print(f"      {component:<30} {cs:>6.1f}")

    # ------------------------------------------------------------------ #
    # Verification summary                                                 #
    # ------------------------------------------------------------------ #
    _banner("VERIFICATION SUMMARY")
    print(f"  Dataset ID    : {ingestion.dataset_id}")
    print(f"  Source        : {ingestion.source_name}")
    print(f"  Rows ingested : {ingestion.row_count}")
    print(f"  Trust Score   : {trust.score:.1f}/100  (Grade {trust.grade})")
    print(f"  Recommendation: {trust.recommendation.upper()}")
    print(f"  Governance    : {'PASSED' if governance.passed else 'FAILED — review required'}")
    print(f"  Audit Events  : {auditor.event_count(ingestion.dataset_id)}")
    print("=" * 62)

    return trust


def _banner(title: str) -> None:
    print("\n" + "=" * 62)
    print(f"  {title}")
    print("=" * 62)


def _section(num: str, title: str) -> None:
    print(f"\n[{num}] {title}")


if __name__ == "__main__":
    run_pipeline()
