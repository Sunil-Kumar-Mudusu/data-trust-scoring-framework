from dataclasses import dataclass, field
from typing import Dict

import numpy as np
import pandas as pd

from .exceptions import QualityAssessmentError


@dataclass
class QualityReport:
    dataset_id: str
    missing_percentage: float
    missing_by_column: Dict[str, float]
    duplicate_percentage: float
    invalid_value_count: int
    completeness_score: float
    consistency_score: float
    overall_quality_score: float


def assess_quality(dataset_id: str, df: pd.DataFrame) -> QualityReport:
    if df.empty:
        raise QualityAssessmentError("Cannot assess quality of an empty DataFrame.")

    total_cells = df.shape[0] * df.shape[1]
    total_missing = int(df.isna().sum().sum())
    missing_pct = (total_missing / total_cells * 100.0) if total_cells > 0 else 0.0

    missing_by_col: Dict[str, float] = {}
    for col in df.columns:
        col_missing_pct = df[col].isna().sum() / len(df) * 100.0
        if col_missing_pct > 0:
            missing_by_col[col] = round(col_missing_pct, 2)

    dup_count = int(df.duplicated().sum())
    dup_pct = (dup_count / len(df) * 100.0) if len(df) > 0 else 0.0

    invalid_count = 0
    for col in df.select_dtypes(include=[np.number]).columns:
        invalid_count += int(np.isinf(df[col].dropna()).sum())

    completeness = max(0.0, 100.0 - min(100.0, missing_pct * 2.0))
    consistency = max(0.0, 100.0 - min(100.0, dup_pct * 5.0))
    invalid_penalty = min(20.0, invalid_count * 2.0)
    overall = completeness * 0.5 + consistency * 0.3 + max(0.0, 20.0 - invalid_penalty)

    return QualityReport(
        dataset_id=dataset_id,
        missing_percentage=round(missing_pct, 2),
        missing_by_column=missing_by_col,
        duplicate_percentage=round(dup_pct, 2),
        invalid_value_count=invalid_count,
        completeness_score=round(completeness, 2),
        consistency_score=round(consistency, 2),
        overall_quality_score=round(overall, 2),
    )
