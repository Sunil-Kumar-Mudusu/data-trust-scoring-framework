# Architecture

## Pipeline data flow

```
Input file (CSV / JSON)
        │
        ▼
┌───────────────────┐
│    Ingestion      │  Extension guard, metadata, SHA-256 checksum, dataset ID
└────────┬──────────┘
         │ IngestionResult
         ▼
┌───────────────────┐
│ Lineage Tracker   │  Create lineage record, append processing steps
└────────┬──────────┘
         │ LineageRecord
         ▼
┌───────────────────┐
│ Schema Validator  │  Required columns, unexpected columns, data types
└────────┬──────────┘
         │ SchemaValidationResult
         ▼
┌───────────────────┐
│ Quality Assessor  │  Null rates, duplicate detection, invalid values
└────────┬──────────┘
         │ QualityReport
         ▼
┌───────────────────┐
│  Bias Checker     │  Sensitive column detection, class imbalance, risk level
└────────┬──────────┘
         │ BiasCheckResult
         ▼
┌───────────────────┐
│ Governance Checker│  YAML policy evaluation — metadata, types, quality, lineage
└────────┬──────────┘
         │ GovernanceResult
         ▼
┌───────────────────┐
│  Audit Logger     │  Immutable-style event log per pipeline stage
└────────┬──────────┘
         │ audit events
         ▼
┌───────────────────┐
│  Metadata Store   │  SQLite persistence for all stage results
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│   Trust Score     │  Weighted 0–100 aggregate from all signals + grade
└───────────────────┘
```

## Module responsibilities

| Module | Responsibility |
|--------|---------------|
| `ingestion.py` | File I/O, extension check, row/column count, SHA-256 checksum |
| `schema_validator.py` | Required column presence, unexpected column detection, data-type checks |
| `quality_assessor.py` | Null rates per column, duplicate row rate, invalid value detection, scoring |
| `bias_checker.py` | Sensitive keyword matching, class imbalance detection, responsible AI warnings |
| `governance_checker.py` | Load and evaluate YAML policies; per-rule pass/fail decisions |
| `lineage_tracker.py` | Create and update lineage records in SQLite; step-by-step provenance |
| `audit_logger.py` | Write timestamped, actor-attributed audit events to SQLite |
| `trust_score.py` | Weighted aggregation of component scores; grade and recommendation |
| `metadata_store.py` | SQLite persistence and retrieval for all result types |
| `config.py` | Configuration dataclasses: scoring weights, storage paths, ingestion rules |
| `exceptions.py` | Typed exception hierarchy, one class per pipeline stage |

## Storage

`MetadataStore` and `LineageTracker` both use SQLite via the standard library
`sqlite3` module. Six tables:

- `ingestion_results`
- `schema_validation_results`
- `quality_reports`
- `bias_check_results`
- `governance_results`
- `trust_score_results`

Plus two tables in the same database used by `LineageTracker` and `AuditLogger`:

- `lineage_records`
- `audit_events`

No external database server is required. The database path is configurable via
`StorageConfig`.
