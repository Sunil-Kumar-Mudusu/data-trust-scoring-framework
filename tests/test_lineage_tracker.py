import pytest

from dtsf.lineage_tracker import LineageTracker, LineageRecord
from dtsf.exceptions import LineageError


def test_create_record(tmp_db):
    tracker = LineageTracker(tmp_db)
    record = tracker.create_record("ds-1", "/data/file.csv", "file")
    assert isinstance(record, LineageRecord)
    assert record.dataset_id == "ds-1"
    assert record.source_name == "file"
    assert record.version == "1.0"
    assert record.steps == []


def test_get_record_returns_saved(tmp_db):
    tracker = LineageTracker(tmp_db)
    tracker.create_record("ds-2", "/data/x.csv", "x")
    record = tracker.get_record("ds-2")
    assert record is not None
    assert record.dataset_id == "ds-2"


def test_get_record_returns_none_for_unknown(tmp_db):
    tracker = LineageTracker(tmp_db)
    assert tracker.get_record("nonexistent-id") is None


def test_has_lineage_true(tmp_db):
    tracker = LineageTracker(tmp_db)
    tracker.create_record("ds-3", "/data/y.csv", "y")
    assert tracker.has_lineage("ds-3") is True


def test_has_lineage_false(tmp_db):
    tracker = LineageTracker(tmp_db)
    assert tracker.has_lineage("no-such-id") is False


def test_add_step_persists(tmp_db):
    tracker = LineageTracker(tmp_db)
    tracker.create_record("ds-4", "/data/z.csv", "z")
    tracker.add_step("ds-4", "ingest", "File loaded and checksum computed")
    tracker.add_step("ds-4", "schema_validate", "Required columns validated")

    record = tracker.get_record("ds-4")
    assert len(record.steps) == 2
    assert record.steps[0].step_name == "ingest"
    assert record.steps[1].step_name == "schema_validate"


def test_add_step_descriptions_preserved(tmp_db):
    tracker = LineageTracker(tmp_db)
    tracker.create_record("ds-5", "/data/a.csv", "a")
    tracker.add_step("ds-5", "quality", "Quality score computed: 91.5")
    record = tracker.get_record("ds-5")
    assert record.steps[0].description == "Quality score computed: 91.5"


def test_add_step_raises_for_unknown_dataset(tmp_db):
    tracker = LineageTracker(tmp_db)
    with pytest.raises(LineageError, match="No lineage record"):
        tracker.add_step("ghost-id", "step", "desc")


def test_lineage_id_is_uuid(tmp_db):
    tracker = LineageTracker(tmp_db)
    record = tracker.create_record("ds-6", "/data/b.csv", "b")
    assert len(record.lineage_id) == 36
    assert record.lineage_id.count("-") == 4


def test_version_default(tmp_db):
    tracker = LineageTracker(tmp_db)
    record = tracker.create_record("ds-7", "/data/c.csv", "c")
    assert record.version == "1.0"


def test_custom_version(tmp_db):
    tracker = LineageTracker(tmp_db)
    record = tracker.create_record("ds-8", "/data/d.csv", "d", version="2.3")
    assert record.version == "2.3"
