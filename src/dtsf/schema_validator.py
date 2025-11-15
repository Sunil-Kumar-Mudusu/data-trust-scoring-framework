from dataclasses import dataclass, field
from typing import Dict, List, Optional

import pandas as pd

from .exceptions import SchemaValidationError


@dataclass
class SchemaValidationResult:
    dataset_id: str
    is_valid: bool
    missing_required_columns: List[str] = field(default_factory=list)
    unexpected_columns: List[str] = field(default_factory=list)
    type_errors: Dict[str, str] = field(default_factory=dict)
    score: float = 100.0


def validate_schema(
    dataset_id: str,
    df: pd.DataFrame,
    required_columns: List[str],
    expected_types: Optional[Dict[str, str]] = None,
    allow_extra_columns: bool = True,
) -> SchemaValidationResult:
    missing = [c for c in required_columns if c not in df.columns]
    unexpected = (
        []
        if allow_extra_columns
        else [c for c in df.columns if c not in required_columns]
    )

    type_errors: Dict[str, str] = {}
    if expected_types:
        for col, expected in expected_types.items():
            if col not in df.columns:
                continue
            actual = str(df[col].dtype)
            if expected == "numeric" and not pd.api.types.is_numeric_dtype(df[col]):
                type_errors[col] = f"Expected numeric, got {actual}"
            elif expected == "string" and not (
                pd.api.types.is_string_dtype(df[col])
                or pd.api.types.is_object_dtype(df[col])
            ):
                type_errors[col] = f"Expected string/object, got {actual}"
            elif expected == "datetime":
                try:
                    pd.to_datetime(df[col])
                except Exception:
                    type_errors[col] = f"Cannot parse as datetime: {actual}"

    is_valid = len(missing) == 0 and len(type_errors) == 0
    score = _score(required_columns, missing, type_errors)

    return SchemaValidationResult(
        dataset_id=dataset_id,
        is_valid=is_valid,
        missing_required_columns=missing,
        unexpected_columns=unexpected,
        type_errors=type_errors,
        score=score,
    )


def _score(
    required: List[str],
    missing: List[str],
    type_errors: Dict[str, str],
) -> float:
    score = 100.0
    if required:
        missing_ratio = len(missing) / len(required)
        score -= missing_ratio * 60.0
    type_penalty = min(40.0, len(type_errors) * 10.0)
    score -= type_penalty
    return round(max(0.0, score), 2)
