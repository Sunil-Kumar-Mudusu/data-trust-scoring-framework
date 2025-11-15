# Article Mapping

Maps the conceptual contributions of the published article to implementation modules.

**Reference:**  
Mudusu, S. K. A Data Trust Scoring Framework for Reliable and Responsible AI
Systems. *InfoWorld*.  
https://www.infoworld.com/article/4150077/a-data-trust-scoring-framework-for-reliable-and-responsible-ai-systems.html

---

## Article concept → implementation

| Article concept | Module | Notes |
|----------------|--------|-------|
| Data trust scoring | `trust_score.py` | Weighted 0–100 aggregate from six independent signals |
| Schema integrity | `schema_validator.py` | Required column presence, unexpected columns, type validation |
| Data quality as a first-class concern | `quality_assessor.py` | Null rates, duplicate detection, invalid value counts |
| Responsible AI risk assessment | `bias_checker.py` | Sensitive column detection, class imbalance analysis, risk levels |
| Governance policy enforcement | `governance_checker.py` | Declarative YAML policies evaluated at every pipeline run |
| Data lineage and provenance | `lineage_tracker.py` | SQLite-backed step-by-step processing history |
| Audit trail and accountability | `audit_logger.py` | Immutable-style timestamped events with actor, action, status |
| Persistent metadata | `metadata_store.py` | SQLite storage for all stage outputs, queryable by dataset ID |
| End-to-end composition | `examples/sample_pipeline.py` | All stages orchestrated with a real CSV dataset |

## Design decisions aligned with the article

**Why YAML for governance policies?**  
The article argues that trust frameworks must be transparent and auditable by
non-engineers — data stewards, compliance teams, and AI ethics reviewers. YAML
satisfies this by being human-readable, version-controllable, and decoupled from
pipeline code. A policy change does not require a code deployment.

**Why score lineage and audit separately?**  
The article treats provenance and accountability as independent trust dimensions.
A dataset can have perfect quality but zero lineage — meaning no one can verify
where it came from. Separating these as scored components ensures that shortcuts
in provenance tracking are visible in the final trust score.

**Why include responsible AI checks in the scoring pipeline?**  
The article emphasises that data trust is not solely a quality problem: a
technically clean dataset may still be unfit for AI if it exposes sensitive
personal information or encodes structural bias. By penalising the trust score
for these risks, the framework makes responsible AI a mandatory gate rather than
an optional audit step.

**Why a single composite score rather than a dashboard of metrics?**  
Operational teams need a clear go/no-go signal. The 0–100 score with grade and
recommendation (approve / review / quarantine) distils the multi-dimensional
assessment into an actionable outcome while still exposing component breakdowns
for investigation.
