# Governance Model

## Policy schema

Governance policies are defined in `trust_policies.yaml`. All keys are optional —
only the rules present in the file are evaluated.

```yaml
required_metadata:        # IngestionResult field names that must be non-empty
  - dataset_id
  - source_path
  - row_count
  - checksum
  - ingested_at

allowed_file_types:       # File extensions accepted by the pipeline
  - .csv
  - .json

sensitive_columns:        # Substrings in column names that trigger a PII flag
  - email
  - phone
  - ssn
  - credit_card
  - password
  - account_number

minimum_quality_score:    # Float — overall_quality_score must meet or exceed this
  70.0

require_checksum:         # Bool — ingestion must produce a non-empty checksum
  true

require_lineage:          # Bool — a lineage record must exist for the dataset
  true

max_missing_percentage:   # Float — overall null rate must not exceed this
  20.0

max_duplicate_percentage: # Float — duplicate row rate must not exceed this
  10.0
```

## Decision output

Each evaluated rule produces a `GovernanceDecision`:

| Field | Type | Description |
|-------|------|-------------|
| `rule` | str | Rule name matching the YAML key |
| `passed` | bool | Whether this rule passed for the current dataset |
| `reason` | str | Human-readable explanation of the outcome |

`GovernanceResult.passed` is `True` only when **every** declared rule passes.

## Sensitive field detection

The engine checks whether any column name in the dataset contains a substring
from the `sensitive_columns` list (case-insensitive). This is a name-based
heuristic — it does not scan cell values. When flagged, the rule is marked
**failed** and a masking recommendation is included in the reason string.

## Extending the policy

To add a new governance rule:

1. Add the key to `trust_policies.yaml`
2. Add a corresponding branch in `governance_checker.check_governance`
3. Add a test in `tests/test_governance_checker.py`
