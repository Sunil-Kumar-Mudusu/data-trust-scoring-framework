import pytest
import pandas as pd


@pytest.fixture
def clean_df():
    return pd.DataFrame(
        {
            "customer_id": [1, 2, 3, 4, 5],
            "age": [25, 32, 45, 28, 55],
            "income": [50000.0, 75000.0, 90000.0, 42000.0, 120000.0],
            "purchase_amount": [1200.0, 350.0, 2500.0, 85.0, 3500.0],
            "product_category": [
                "electronics", "clothing", "electronics",
                "groceries", "electronics",
            ],
        }
    )


@pytest.fixture
def df_with_issues():
    return pd.DataFrame(
        {
            "customer_id": [1, 2, 3, 4, 5, 5],
            "age": [25.0, None, 45.0, 28.0, 55.0, 55.0],
            "purchase_amount": [1200.0, 350.0, 2500.0, 85.0, 3500.0, 3500.0],
            "product_category": [
                "electronics", "clothing", "electronics",
                "groceries", "electronics", "electronics",
            ],
            "email": ["a@b.com", "b@b.com", "c@b.com", "d@b.com", "e@b.com", "e@b.com"],
        }
    )


@pytest.fixture
def csv_file(tmp_path, clean_df):
    p = tmp_path / "sample.csv"
    clean_df.to_csv(p, index=False)
    return str(p)


@pytest.fixture
def tmp_db(tmp_path):
    return str(tmp_path / "test.db")


@pytest.fixture
def basic_policies():
    return {
        "required_columns": ["customer_id", "age", "purchase_amount"],
        "allowed_file_types": [".csv", ".json"],
        "sensitive_columns": ["email", "ssn", "credit_card"],
        "minimum_quality_score": 70.0,
        "require_checksum": True,
        "require_lineage": True,
        "max_missing_percentage": 20.0,
        "max_duplicate_percentage": 10.0,
    }
