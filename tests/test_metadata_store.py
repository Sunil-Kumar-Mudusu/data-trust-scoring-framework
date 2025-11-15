import pytest
from datetime import datetime, timezone

from dtsf.ingestion import ingest
from dtsf.schema_validator import validate_schema
from dtsf.quality_assessor import assess_quality
from dtsf.bias_checker import check_bias
from dtsf.governance_checker import check_governance
from dtsf.trust_score import compute_trust_score
from dtsf.metadata_store import MetadataStore


def test_save_and_retrieve_ingestion(csv_file, tmp_db):
    store = MetadataStore(tmp_db)
    ingestion, _ = ingest(csv_file)
    store.save_ingestion(ingestion)
    datasets = store.list_datasets()
    assert len(datasets) == 1
    assert datasets[0]["dataset_id"] == ingestion.dataset_id
    assert datasets[0]["source_name"] == ingestion.source_name


def test_save_and_retrieve_trust_score(csv_file, tmp_db, basic_policies):
    store = MetadataStore(tmp_db)
    ingestion, df = ingest(csv_file)
    schema = validate_schema(ingestion.dataset_id, df, ["customer_id"])
    quality = assess_quality(ingestion.dataset_id, df)
    bias = check_bias(ingestion.dataset_id, df, [])
    governance = check_governance(ingestion.dataset_id, ingestion, quality, {})
    trust = compute_trust_score(
        ingestion.dataset_id, schema, quality, bias, governance,
        has_lineage=True, audit_event_count=5,
    )
    store.save_trust_score(trust)
    retrieved = store.get_trust_score(ingestion.dataset_id)
    assert retrieved is not None
    assert retrieved.score == trust.score
    assert retrieved.grade == trust.grade
    assert retrieved.recommendation == trust.recommendation


def test_get_trust_score_returns_none_for_unknown(tmp_db):
    store = MetadataStore(tmp_db)
    result = store.get_trust_score("no-such-id")
    assert result is None


def test_save_quality_report(csv_file, tmp_db):
    store = MetadataStore(tmp_db)
    ingestion, df = ingest(csv_file)
    quality = assess_quality(ingestion.dataset_id, df)
    store.save_quality_report(quality)
    retrieved = store.get_quality_report(ingestion.dataset_id)
    assert retrieved is not None
    assert retrieved.overall_quality_score == quality.overall_quality_score


def test_save_schema_validation(csv_file, tmp_db):
    store = MetadataStore(tmp_db)
    ingestion, df = ingest(csv_file)
    schema = validate_schema(ingestion.dataset_id, df, list(df.columns))
    store.save_schema_validation(schema)


def test_save_bias_result(csv_file, tmp_db):
    store = MetadataStore(tmp_db)
    ingestion, df = ingest(csv_file)
    bias = check_bias(ingestion.dataset_id, df, ["email", "ssn"])
    store.save_bias_result(bias)


def test_save_governance_result(csv_file, tmp_db):
    store = MetadataStore(tmp_db)
    ingestion, df = ingest(csv_file)
    quality = assess_quality(ingestion.dataset_id, df)
    governance = check_governance(ingestion.dataset_id, ingestion, quality, {})
    store.save_governance_result(governance)


def test_list_datasets_empty_initially(tmp_db):
    store = MetadataStore(tmp_db)
    assert store.list_datasets() == []


def test_list_datasets_multiple_entries(tmp_path, tmp_db):
    import pandas as pd

    store = MetadataStore(tmp_db)
    for i in range(3):
        p = tmp_path / f"data_{i}.csv"
        pd.DataFrame({"a": [1, 2], "b": [3, 4]}).to_csv(p, index=False)
        ingestion, _ = ingest(str(p))
        store.save_ingestion(ingestion)

    datasets = store.list_datasets()
    assert len(datasets) == 3


def test_idempotent_save_replaces(csv_file, tmp_db):
    store = MetadataStore(tmp_db)
    ingestion, _ = ingest(csv_file)
    store.save_ingestion(ingestion)
    store.save_ingestion(ingestion)
    assert len(store.list_datasets()) == 1


def test_component_scores_preserved(csv_file, tmp_db):
    store = MetadataStore(tmp_db)
    ingestion, df = ingest(csv_file)
    schema = validate_schema(ingestion.dataset_id, df, ["customer_id"])
    quality = assess_quality(ingestion.dataset_id, df)
    bias = check_bias(ingestion.dataset_id, df, [])
    governance = check_governance(ingestion.dataset_id, ingestion, quality, {})
    trust = compute_trust_score(
        ingestion.dataset_id, schema, quality, bias, governance
    )
    store.save_trust_score(trust)
    retrieved = store.get_trust_score(ingestion.dataset_id)
    assert retrieved.component_scores == trust.component_scores
