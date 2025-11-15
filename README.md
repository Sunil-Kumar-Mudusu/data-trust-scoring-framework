# Data Trust Scoring Framework

A production-style reference implementation of a Data Trust Scoring Framework
that evaluates datasets for AI reliability, governance readiness, responsible AI
use, and auditability.

**Published article:**  
Mudusu, S. K. *A Data Trust Scoring Framework for Reliable and Responsible AI
Systems.* InfoWorld.  
https://www.infoworld.com/article/4150077/a-data-trust-scoring-framework-for-reliable-and-responsible-ai-systems.html

---

## What this demonstrates

- A composable, stage-by-stage data trust pipeline
- Declarative governance policies evaluated at every run
- Responsible AI checks: sensitive column detection and class imbalance analysis
- Lineage tracking and immutable-style audit logging
- A single composite trust score (0–100) with grade and actionable recommendation
- Full pytest suite (102 tests) covering positive and negative cases for every module

---

## Architecture overview

```
Input file (CSV / JSON)
        │
        ▼
  Ingestion         — extension guard, checksum, metadata capture
        │
        ▼
  Lineage Tracker   — create provenance record, append steps
        │
        ▼
  Schema Validator  — required columns, type checks
        │
        ▼
  Quality Assessor  — null rates, duplicate detection, invalid values
        │
        ▼
  Bias Checker      — sensitive columns, class imbalance, risk level
        │
        ▼
  Governance Checker — YAML policy evaluation
        │
        ▼
  Audit Logger      — timestamped event trail
        │
        ▼
  Metadata Store    — SQLite persistence for all stage results
        │
        ▼
  Trust Score       — weighted 0–100 aggregate, grade, recommendation
```

Trust score weights: schema 25% · quality 30% · governance 20% · responsible AI
15% · lineage 5% · audit 5%.

See `docs/scoring_model.md` for the full formula.

---

## Installation

**Requirements:** Python 3.11+

```bash
git clone https://github.com/reachsunilmudusu-rgb/data-trust-scoring-framework.git
cd data-trust-scoring-framework

# Create and activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

pip install -e ".[dev]"
```

---

## Quick start

```bash
python examples/sample_pipeline.py
```

The pipeline ingests `examples/sample_dataset.csv`, applies the policies in
`examples/trust_policies.yaml`, and prints a full verification summary.

---

## Example output

```
==============================================================
  Data Trust Scoring Framework — Pipeline Run
==============================================================

[1] Ingestion
    dataset_id : fa572f61-3be2-4822-ae28-caf637163499
    source     : sample_dataset
    rows       : 16
    columns    : 8
    checksum   : 22386fba2db6991a…

[3] Schema Validation
    valid      : True
    score      : 100.0/100

[4] Quality Assessment
    missing %  : 0.78%
    duplicates : 6.25%
    quality score: 89.8/100

[5] Responsible AI / Bias Check
    risk level : low
    sensitive  : ['email']
    score      : 80.0/100
    WARNING    : Sensitive columns detected: ['email']. Apply data masking …

[6] Governance Check
    passed     : False
    score      : 87.5/100
    [FAIL] sensitive_column_handling: Sensitive columns require masking …

[7] Trust Score Computation
    score      : 91.5/100
    grade      : B
    recommend  : REVIEW

    Component breakdown:
      schema_validity                 100.0
      data_quality                     89.8
      governance_compliance            87.5
      responsible_ai                   80.0
      lineage_completeness            100.0
      audit_completeness              100.0

  Trust Score   : 91.5/100  (Grade B)
  Recommendation: REVIEW
  Governance    : FAILED — review required
  Audit Events  : 7
```

---

## Tests

```bash
pytest -q
```

**102 tests — 0 failures** across all nine modules:

| Test file | Tests |
|-----------|-------|
| test_ingestion.py | 11 |
| test_schema_validator.py | 13 |
| test_quality_assessor.py | 13 |
| test_bias_checker.py | 11 |
| test_governance_checker.py | 10 |
| test_lineage_tracker.py | 11 |
| test_audit_logger.py | 11 |
| test_trust_score.py | 11 |
| test_metadata_store.py | 11 |

See `docs/test_results.md` for the full verified output.

---

## Governance policies

Edit `examples/trust_policies.yaml` to configure:

- Required columns and their expected types
- Allowed file extensions
- Sensitive column keywords (PII detection)
- Quality score thresholds
- Missing and duplicate percentage limits
- Lineage and checksum requirements

See `docs/governance_model.md` for the full policy schema.

---

## Verification checklist

A dataset is ready for AI use when:

- [ ] Schema validation passes — all required columns present, no type errors
- [ ] Quality score ≥ 70
- [ ] No unmasked sensitive columns
- [ ] Governance passed (all rules)
- [ ] Lineage record exists
- [ ] At least 5 audit events recorded
- [ ] Trust score ≥ 75 (Grade B or above)

See `docs/verification_checklist.md` for the complete checklist.

---

## Repository structure

```
data-trust-scoring-framework/
  src/dtsf/
    ingestion.py          — file loading, checksum, metadata
    schema_validator.py   — column and type validation
    quality_assessor.py   — null, duplicate, invalid value analysis
    bias_checker.py       — sensitive columns, class imbalance
    governance_checker.py — YAML policy evaluation
    lineage_tracker.py    — SQLite-backed provenance
    audit_logger.py       — immutable-style event log
    trust_score.py        — weighted 0–100 aggregate score
    metadata_store.py     — SQLite persistence layer
    config.py             — configuration dataclasses
    exceptions.py         — typed exception hierarchy
  examples/
    sample_pipeline.py    — end-to-end pipeline
    sample_dataset.csv    — demo dataset with intentional quality issues
    trust_policies.yaml   — governance policy definitions
  tests/                  — 102 pytest tests
  docs/                   — architecture, scoring model, governance model
```

---

## License

MIT License — see `LICENSE`.

---

## Citation

Mudusu, S. K. A Data Trust Scoring Framework for Reliable and Responsible AI
Systems. *InfoWorld.*
https://www.infoworld.com/article/4150077/a-data-trust-scoring-framework-for-reliable-and-responsible-ai-systems.html
