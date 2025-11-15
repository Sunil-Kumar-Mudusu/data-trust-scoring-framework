import pandas as pd
import pytest

from dtsf.schema_validator import validate_schema, SchemaValidationResult


def test_all_required_columns_present(clean_df):
    result = validate_schema("ds-1", clean_df, ["customer_id", "age", "purchase_amount"])
    assert result.is_valid is True
    assert result.missing_required_columns == []
    assert result.score == 100.0


def test_missing_one_required_column(clean_df):
    result = validate_schema("ds-1", clean_df, ["customer_id", "nonexistent_col"])
    assert result.is_valid is False
    assert "nonexistent_col" in result.missing_required_columns


def test_missing_all_required_columns():
    df = pd.DataFrame({"a": [1, 2]})
    result = validate_schema("ds-1", df, ["x", "y", "z"])
    assert len(result.missing_required_columns) == 3
    assert result.score < 50.0


def test_score_100_when_valid(clean_df):
    result = validate_schema("ds-1", clean_df, list(clean_df.columns))
    assert result.score == 100.0


def test_score_reduced_for_missing_columns(clean_df):
    full_score = validate_schema("ds-1", clean_df, ["customer_id"]).score
    partial = validate_schema("ds-1", clean_df, ["customer_id", "missing_col"])
    assert partial.score < full_score


def test_type_validation_numeric_pass(clean_df):
    result = validate_schema(
        "ds-1", clean_df, [], expected_types={"age": "numeric"}
    )
    assert "age" not in result.type_errors


def test_type_validation_numeric_fail():
    df = pd.DataFrame({"age": ["twenty-five", "thirty"]})
    result = validate_schema("ds-1", df, [], expected_types={"age": "numeric"})
    assert "age" in result.type_errors
    assert result.is_valid is False


def test_type_validation_string_pass():
    df = pd.DataFrame({"name": ["Alice", "Bob"]})
    result = validate_schema("ds-1", df, [], expected_types={"name": "string"})
    assert "name" not in result.type_errors


def test_type_errors_reduce_score():
    df = pd.DataFrame({"age": ["old", "young"], "income": ["high", "low"]})
    result = validate_schema(
        "ds-1", df, [],
        expected_types={"age": "numeric", "income": "numeric"},
    )
    assert result.score < 100.0


def test_unexpected_columns_reported_when_strict():
    df = pd.DataFrame({"a": [1], "b": [2], "c": [3]})
    result = validate_schema("ds-1", df, ["a"], allow_extra_columns=False)
    assert set(result.unexpected_columns) == {"b", "c"}


def test_extra_columns_ignored_by_default(clean_df):
    result = validate_schema("ds-1", clean_df, ["customer_id"])
    assert result.unexpected_columns == []


def test_empty_required_list_gives_full_score(clean_df):
    result = validate_schema("ds-1", clean_df, [])
    assert result.score == 100.0
    assert result.is_valid is True


def test_missing_column_not_in_type_check(clean_df):
    result = validate_schema(
        "ds-1", clean_df, [],
        expected_types={"nonexistent": "numeric"},
    )
    assert "nonexistent" not in result.type_errors
