import pandas as pd
import pytest

from dtsf.bias_checker import check_bias, BiasCheckResult


SENSITIVE_KWS = ["email", "ssn", "credit_card", "phone", "password"]


def test_no_sensitive_columns(clean_df):
    result = check_bias("ds-1", clean_df, SENSITIVE_KWS)
    assert result.sensitive_columns_detected == []
    assert result.risk_level == "low"
    assert result.score == 100.0


def test_single_sensitive_column_detected():
    df = pd.DataFrame({"customer_id": [1, 2], "email": ["a@b.com", "c@d.com"]})
    result = check_bias("ds-1", df, SENSITIVE_KWS)
    assert "email" in result.sensitive_columns_detected
    assert result.score == 80.0


def test_two_sensitive_columns_medium_risk():
    df = pd.DataFrame({
        "customer_id": [1, 2],
        "email": ["a@b.com", "c@d.com"],
        "ssn": ["111-22-3333", "444-55-6666"],
    })
    result = check_bias("ds-1", df, SENSITIVE_KWS)
    assert result.risk_level == "medium"
    assert result.score == pytest.approx(60.0)


def test_three_sensitive_columns_high_risk():
    df = pd.DataFrame({
        "customer_id": [1],
        "email": ["a@b.com"],
        "ssn": ["111-22-3333"],
        "phone": ["555-0100"],
    })
    result = check_bias("ds-1", df, SENSITIVE_KWS)
    assert result.risk_level == "high"
    assert result.score < 50.0


def test_class_imbalance_warning_triggered():
    df = pd.DataFrame({
        "feature": [1] * 10,
        "label": ["A"] * 9 + ["B"],
    })
    result = check_bias("ds-1", df, [], target_column="label", max_imbalance_ratio=3.0)
    assert len(result.class_imbalance_warnings) == 1
    assert result.score < 100.0


def test_balanced_classes_no_warning():
    df = pd.DataFrame({
        "feature": range(6),
        "label": ["A", "B", "C"] * 2,
    })
    result = check_bias("ds-1", df, [], target_column="label", max_imbalance_ratio=3.0)
    assert result.class_imbalance_warnings == []


def test_missing_target_column_no_crash(clean_df):
    result = check_bias("ds-1", clean_df, [], target_column="nonexistent")
    assert result.class_imbalance_warnings == []


def test_responsible_ai_warnings_populated_for_sensitive():
    df = pd.DataFrame({"email": ["x@y.com"]})
    result = check_bias("ds-1", df, SENSITIVE_KWS)
    assert len(result.responsible_ai_warnings) > 0


def test_high_risk_fields_match_detected_sensitive():
    df = pd.DataFrame({"ssn": ["123-45-6789"]})
    result = check_bias("ds-1", df, SENSITIVE_KWS)
    assert result.high_risk_fields == result.sensitive_columns_detected


def test_risk_level_low_for_clean_no_imbalance(clean_df):
    result = check_bias("ds-1", clean_df, SENSITIVE_KWS, target_column="product_category")
    assert result.risk_level == "low"


def test_score_capped_at_zero():
    df = pd.DataFrame({
        "email": ["a@b.com"],
        "ssn": ["1"],
        "phone": ["2"],
        "password": ["3"],
        "credit_card": ["4"],
    })
    result = check_bias("ds-1", df, SENSITIVE_KWS, target_column=None, max_imbalance_ratio=1.5)
    assert result.score >= 0.0
