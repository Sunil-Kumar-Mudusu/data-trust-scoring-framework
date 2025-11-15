import pandas as pd
import pytest

from dtsf.ingestion import ingest, IngestionResult
from dtsf.exceptions import IngestionError


def test_ingest_valid_csv(csv_file):
    result, df = ingest(csv_file)
    assert isinstance(result, IngestionResult)
    assert isinstance(df, pd.DataFrame)


def test_result_has_uuid(csv_file):
    result, _ = ingest(csv_file)
    assert len(result.dataset_id) == 36
    assert result.dataset_id.count("-") == 4


def test_result_row_count_matches(csv_file, clean_df):
    result, df = ingest(csv_file)
    assert result.row_count == len(clean_df)
    assert result.column_count == len(clean_df.columns)


def test_result_has_checksum(csv_file):
    result, _ = ingest(csv_file)
    assert len(result.checksum) == 64
    assert all(c in "0123456789abcdef" for c in result.checksum)


def test_result_ingested_at_populated(csv_file):
    result, _ = ingest(csv_file)
    assert result.ingested_at is not None


def test_result_columns_list(csv_file, clean_df):
    result, _ = ingest(csv_file)
    assert result.columns == list(clean_df.columns)


def test_file_not_found_raises():
    with pytest.raises(IngestionError, match="File not found"):
        ingest("/nonexistent/path/data.csv")


def test_unsupported_extension_raises(tmp_path):
    p = tmp_path / "data.xlsx"
    p.write_text("dummy")
    with pytest.raises(IngestionError, match="Unsupported file extension"):
        ingest(str(p))


def test_empty_csv_raises(tmp_path):
    p = tmp_path / "empty.csv"
    p.write_text("col1,col2\n")
    with pytest.raises(IngestionError, match="empty"):
        ingest(str(p))


def test_source_name_is_stem(csv_file):
    result, _ = ingest(csv_file)
    assert result.source_name == "sample"


def test_each_run_produces_unique_dataset_id(csv_file):
    r1, _ = ingest(csv_file)
    r2, _ = ingest(csv_file)
    assert r1.dataset_id != r2.dataset_id
