# Test Results

*Last verified run.*

## Environment

| Item | Value |
|------|-------|
| Python | 3.11+ |
| pytest | 9.0 |
| Platform | Windows 11 |

## Test suite

```
pytest -v
============================= test session starts =============================
platform win32 -- Python 3.14.4, pytest-9.0.3
collected 102 items

tests\test_audit_logger.py ...........          [ 10%]
tests\test_bias_checker.py ...........          [ 21%]
tests\test_governance_checker.py ..........     [ 31%]
tests\test_ingestion.py ...........             [ 42%]
tests\test_lineage_tracker.py ...........       [ 52%]
tests\test_metadata_store.py ...........        [ 63%]
tests\test_quality_assessor.py .............    [ 76%]
tests\test_schema_validator.py .............    [ 89%]
tests\test_trust_score.py ...........           [100%]

============================= 102 passed in 1.48s =============================
```

**102 tests — 0 failures — 0 errors**

## Sample pipeline output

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

[2] Lineage Tracking
    lineage_id : 0e5f6828-d9d4-480e-bc65-2b7e142aec36

[3] Schema Validation
    valid      : True
    score      : 100.0/100

[4] Quality Assessment
    missing %  : 0.78%
    duplicates : 6.25%
    completeness : 98.4
    consistency  : 68.8
    quality score: 89.8/100
    null column: 'age' — 6.2% missing

[5] Responsible AI / Bias Check
    risk level : low
    sensitive  : ['email']
    score      : 80.0/100
    WARNING    : Sensitive columns detected: ['email']. Apply data masking or
                 anonymization before AI training or inference.
    WARNING    : High-risk fields identified: ['email']. Review applicable data
                 privacy regulations before sharing this dataset.

[6] Governance Check
    passed     : False
    score      : 87.5/100
    [PASS] required_metadata: All required metadata fields are populated.
    [PASS] allowed_file_types: File extension '.csv' is permitted.
    [FAIL] sensitive_column_handling: Sensitive columns require masking before
           AI use: ['email']. Apply anonymization or differential privacy techniques.
    [PASS] minimum_quality_score: Quality score 89.8 meets the minimum threshold of 70.0.
    [PASS] checksum_required: SHA-256 checksum present — data integrity can be verified.
    [PASS] lineage_required: Lineage record found for this dataset.
    [PASS] max_missing_percentage: Missing rate 0.8% is within the 20.0% policy limit.
    [PASS] max_duplicate_percentage: Duplicate rate 6.2% is within the 10.0% policy limit.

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

==============================================================
  VERIFICATION SUMMARY
==============================================================
  Dataset ID    : fa572f61-3be2-4822-ae28-caf637163499
  Source        : sample_dataset
  Rows ingested : 16
  Trust Score   : 91.5/100  (Grade B)
  Recommendation: REVIEW
  Governance    : FAILED — review required
  Audit Events  : 7
==============================================================
```

## Interpretation

The pipeline correctly identifies two real issues in `sample_dataset.csv`:

1. **Sensitive column** — `email` is present without masking. Governance fails
   the `sensitive_column_handling` rule; the responsible AI score is penalised
   (100 → 80). The recommendation is `review` rather than `approve`.

2. **Duplicate row** — row 5 appears twice (6.25% duplicate rate). The quality
   consistency score is reduced from 100 to 68.8; the overall quality score
   drops to 89.8.

Despite these flags the trust score reaches 91.5/100 because schema validation,
lineage, audit, and the remaining governance rules all pass cleanly. The Grade B
/ REVIEW recommendation means the dataset may be used for AI after a documented
human review of the email masking and duplicate removal.
