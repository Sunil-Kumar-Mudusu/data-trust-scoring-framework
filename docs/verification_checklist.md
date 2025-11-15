# Verification Checklist

A dataset is considered ready for AI use when all of the following pass.

## Ingestion
- [ ] File exists and extension is in the allowed list
- [ ] File is non-empty (at least one record)
- [ ] `IngestionResult.dataset_id` is a valid UUID
- [ ] `IngestionResult.checksum` is a 64-character SHA-256 hex string
- [ ] `IngestionResult.ingested_at` is populated

## Lineage
- [ ] `LineageRecord` created for the dataset
- [ ] At least one processing step recorded
- [ ] `LineageTracker.has_lineage(dataset_id)` returns `True`

## Schema validation
- [ ] All required columns defined in `trust_policies.yaml` are present
- [ ] No type errors in declared columns
- [ ] `SchemaValidationResult.is_valid == True`
- [ ] `SchemaValidationResult.score >= 80`

## Data quality
- [ ] `QualityReport.missing_percentage` within governance policy limit
- [ ] `QualityReport.duplicate_percentage` within governance policy limit
- [ ] `QualityReport.invalid_value_count == 0`
- [ ] `QualityReport.overall_quality_score >= 70` (minimum governance threshold)

## Responsible AI
- [ ] No sensitive columns detected (or masking applied and documented)
- [ ] No class imbalance warnings (or imbalance mitigated)
- [ ] `BiasCheckResult.risk_level` is `"low"` or `"medium"` with documented review
- [ ] `BiasCheckResult.score >= 80` for unrestricted AI use

## Governance
- [ ] `GovernanceResult.passed == True`
- [ ] All `GovernanceDecision.passed` entries are `True`
- [ ] Source file type is in `allowed_file_types`
- [ ] All required metadata fields populated

## Audit
- [ ] At least 5 audit events recorded for the dataset
- [ ] Each pipeline stage has a corresponding audit event
- [ ] No `"fail"` or `"error"` statuses in audit trail

## Trust score
- [ ] `TrustScoreResult.score >= 75` (grade B or above) for AI use
- [ ] `TrustScoreResult.recommendation` is `"approve"` or `"review"` with documented sign-off
- [ ] Score persisted to `MetadataStore`

## Minimum passing bar

| Score | Grade | Recommendation | AI use |
|-------|-------|---------------|--------|
| ≥ 90 | A | approve | Unrestricted |
| 75 – 89 | B | approve | Unrestricted |
| 60 – 74 | C | review | Permitted with documented sign-off |
| < 60 | F | quarantine | Not permitted until issues resolved |

Any dataset flagged `quarantine` must be re-processed and re-scored after
remediation.
