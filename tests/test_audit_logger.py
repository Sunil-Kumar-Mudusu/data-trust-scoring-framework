import pytest

from dtsf.audit_logger import AuditLogger, AuditEvent


def test_log_creates_event(tmp_db):
    logger = AuditLogger(tmp_db)
    event = logger.log("ds-1", "pipeline", "ingest", "success", "Row count: 100")
    assert isinstance(event, AuditEvent)
    assert event.dataset_id == "ds-1"
    assert event.actor == "pipeline"
    assert event.action == "ingest"
    assert event.status == "success"
    assert event.reason == "Row count: 100"


def test_event_id_is_uuid(tmp_db):
    logger = AuditLogger(tmp_db)
    event = logger.log("ds-1", "pipeline", "ingest", "success")
    assert len(event.event_id) == 36
    assert event.event_id.count("-") == 4


def test_event_timestamp_populated(tmp_db):
    logger = AuditLogger(tmp_db)
    event = logger.log("ds-1", "pipeline", "schema_validate", "pass")
    assert event.timestamp is not None
    assert "T" in event.timestamp


def test_get_events_returns_all(tmp_db):
    logger = AuditLogger(tmp_db)
    logger.log("ds-2", "pipeline", "ingest", "success")
    logger.log("ds-2", "pipeline", "quality_assess", "success")
    logger.log("ds-2", "pipeline", "governance_check", "pass")
    events = logger.get_events("ds-2")
    assert len(events) == 3


def test_get_events_empty_for_unknown(tmp_db):
    logger = AuditLogger(tmp_db)
    assert logger.get_events("no-such-id") == []


def test_event_count(tmp_db):
    logger = AuditLogger(tmp_db)
    logger.log("ds-3", "pipeline", "a", "success")
    logger.log("ds-3", "pipeline", "b", "success")
    assert logger.event_count("ds-3") == 2


def test_event_count_zero_for_unknown(tmp_db):
    logger = AuditLogger(tmp_db)
    assert logger.event_count("ghost-id") == 0


def test_events_isolated_per_dataset(tmp_db):
    logger = AuditLogger(tmp_db)
    logger.log("ds-10", "pipeline", "ingest", "success")
    logger.log("ds-11", "pipeline", "ingest", "success")
    assert logger.event_count("ds-10") == 1
    assert logger.event_count("ds-11") == 1


def test_each_event_has_unique_id(tmp_db):
    logger = AuditLogger(tmp_db)
    e1 = logger.log("ds-4", "pipeline", "step-a", "success")
    e2 = logger.log("ds-4", "pipeline", "step-b", "success")
    assert e1.event_id != e2.event_id


def test_events_returned_in_timestamp_order(tmp_db):
    logger = AuditLogger(tmp_db)
    for action in ["a", "b", "c", "d"]:
        logger.log("ds-5", "pipeline", action, "success")
    events = logger.get_events("ds-5")
    actions = [e.action for e in events]
    assert actions == ["a", "b", "c", "d"]


def test_empty_reason_defaults_to_empty_string(tmp_db):
    logger = AuditLogger(tmp_db)
    event = logger.log("ds-6", "pipeline", "check", "success")
    assert event.reason == ""
