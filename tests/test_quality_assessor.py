import numpy as np
import pandas as pd
import pytest

from dtsf.quality_assessor import assess_quality, QualityReport
from dtsf.exceptions import QualityAssessmentError


def test_clean_dataset_high_score(clean_df):
    report = assess_quality("ds-1", clean_df)
    assert report.overall_quality_score >= 95.0


def test_no_missing_values(clean_df):
    report = assess_quality("ds-1", clean_df)
    assert report.missing_percentage == 0.0
    assert report.missing_by_column == {}


def test_no_duplicates(clean_df):
    report = assess_quality("ds-1", clean_df)
    assert report.duplicate_percentage == 0.0


def test_completeness_score_100_for_clean(clean_df):
    report = assess_quality("ds-1", clean_df)
    assert report.completeness_score == 100.0


def test_consistency_score_100_for_clean(clean_df):
    report = assess_quality("ds-1", clean_df)
    assert report.consistency_score == 100.0


def test_missing_values_reduce_score():
    df = pd.DataFrame(
        {
            "a": [None] * 50 + [1] * 50,
            "b": [None] * 50 + [2] * 50,
        }
    )
    report = assess_quality("ds-1", df)
    assert report.missing_percentage == 50.0
    assert report.overall_quality_score < 80.0


def test_high_missing_rate_pushes_score_below_60():
    df = pd.DataFrame(
        {
            "a": [None] * 75 + [1] * 25,
            "b": [None] * 75 + [2] * 25,
        }
    )
    report = assess_quality("ds-1", df)
    assert report.overall_quality_score < 60.0


def test_duplicate_rows_detected():
    df = pd.DataFrame({"a": [1, 1, 1, 2, 3], "b": [1, 1, 1, 2, 3]})
    report = assess_quality("ds-1", df)
    assert report.duplicate_percentage == pytest.approx(40.0, abs=0.1)


def test_duplicate_rows_reduce_score():
    df = pd.DataFrame({"a": [1, 1, 1, 1, 2], "b": [1, 1, 1, 1, 2]})
    report = assess_quality("ds-1", df)
    assert report.consistency_score < 100.0


def test_missing_by_column_populated():
    df = pd.DataFrame({"x": [None, 1, 2], "y": [1, 2, 3]})
    report = assess_quality("ds-1", df)
    assert "x" in report.missing_by_column
    assert "y" not in report.missing_by_column


def test_invalid_inf_values_counted():
    df = pd.DataFrame({"a": [1.0, np.inf, 3.0], "b": [1.0, 2.0, 3.0]})
    report = assess_quality("ds-1", df)
    assert report.invalid_value_count == 1


def test_empty_dataframe_raises():
    with pytest.raises(QualityAssessmentError, match="empty"):
        assess_quality("ds-1", pd.DataFrame())


def test_dataset_id_preserved(clean_df):
    report = assess_quality("my-dataset-123", clean_df)
    assert report.dataset_id == "my-dataset-123"
