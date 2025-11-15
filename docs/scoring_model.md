# Scoring Model

The Data Trust Score is a single number from 0 to 100 that reflects a dataset's
readiness for safe and reliable AI use. It is a weighted aggregate of six
component scores, each also expressed on a 0–100 scale.

## Component weights

| Component | Weight | What it measures |
|-----------|--------|-----------------|
| Schema validity | 25% | Required columns present; declared types correct |
| Data quality | 30% | Null rates, duplicate rate, invalid values |
| Governance compliance | 20% | Policy rules passed vs. total rules evaluated |
| Responsible AI | 15% | Sensitive column exposure; class imbalance risk |
| Lineage completeness | 5% | Provenance record exists (binary: 100 or 0) |
| Audit completeness | 5% | Audit events recorded (5+ events → 100) |
| **Total** | **100%** | |

## Component score formulas

### Schema validity score

```
score = 100
score -= (missing_required / total_required) × 60     # up to 60 pts off
score -= min(40, type_error_count × 10)               # up to 40 pts off
score = max(0, score)
```

### Data quality score

```
completeness = max(0, 100 − min(100, missing_pct × 2))
consistency  = max(0, 100 − min(100, dup_pct × 5))
invalid_penalty = min(20, invalid_count × 2)
quality_score = completeness × 0.5 + consistency × 0.3 + (20 − invalid_penalty)
```

### Governance compliance score

```
score = (rules_passed / total_rules) × 100
```

`GovernanceResult.passed` is `True` only when every rule passes.

### Responsible AI score

```
score = 100
score -= min(60, sensitive_column_count × 20)   # 1→80, 2→60, 3+→<50
score -= 20  if class imbalance detected
score = max(0, score)
```

Risk levels derived from score:

| Score range | Risk level |
|-------------|-----------|
| ≥ 80 | low |
| 50 – 79 | medium |
| < 50 | high |

### Lineage completeness score

| Lineage record found? | Score |
|-----------------------|-------|
| Yes | 100 |
| No | 0 |

### Audit completeness score

```
audit_score = min(100, audit_event_count × 20)
```

Five or more distinct audit events earn the full 100 points.

## Trust score calculation

```
trust_score = (
    schema_validity   × 0.25
  + data_quality      × 0.30
  + governance        × 0.20
  + responsible_ai    × 0.15
  + lineage           × 0.05
  + audit             × 0.05
)
```

## Grade and recommendation thresholds

| Condition | Grade | Recommendation |
|-----------|-------|---------------|
| `risk_level == "high"` or `score < 60` | F | quarantine |
| `governance.passed == False` and `score ≥ 75` | B | review |
| `governance.passed == False` and `score < 75` | C | review |
| `score ≥ 90` | A | approve |
| `score ≥ 75` | B | approve |
| `score ≥ 60` | C | review |

Datasets with a `quarantine` recommendation must not proceed to AI use until
the underlying issues are resolved and the pipeline is re-run.
