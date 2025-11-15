# Responsible AI Checks

The `BiasChecker` module evaluates datasets for risks that could compromise the
fairness, safety, or regulatory compliance of AI systems trained or run on that
data. It operates on column names and value distributions — not on individual
cell values.

## Sensitive column detection

The checker looks for column names that contain any of the substrings declared
under `sensitive_columns` in `trust_policies.yaml` (case-insensitive match).

**Why names rather than values?**  
Scanning cell values is expensive and brittle; column naming conventions are
generally stable and sufficient to identify structural PII exposure at the
schema level. Value-level scanning is a separate concern best handled by
dedicated data-masking tools.

Detected columns are:

- Recorded in `BiasCheckResult.sensitive_columns_detected`
- Listed as `high_risk_fields`
- Accompanied by a `responsible_ai_warnings` entry recommending masking or
  anonymization before AI use

## Class imbalance detection

When a `target_column` is configured in the policies file, the checker computes
the ratio of the dominant class to the minority class. If this ratio exceeds
`max_class_imbalance_ratio`, a warning is added and the responsible AI score is
reduced by 20 points.

**Why imbalance matters for AI:**  
Highly imbalanced training data can cause a model to develop a systematic bias
toward the majority class, producing unfair or unreliable predictions for
underrepresented groups.

## Risk level classification

| Score range | Risk level | Implication |
|-------------|-----------|-------------|
| ≥ 80 | low | Dataset may proceed with standard review |
| 50 – 79 | medium | Dataset requires documented privacy impact assessment |
| < 50 | high | Dataset is quarantined — trust score recommendation becomes `quarantine` regardless of other signals |

## Extending the checks

To add a new responsible AI check:

1. Add the detection logic in `bias_checker.check_bias`
2. Append any warnings to the `warnings` list
3. Apply an appropriate score penalty
4. Add a test in `tests/test_bias_checker.py`
