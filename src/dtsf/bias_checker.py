from dataclasses import dataclass, field
from typing import List, Optional

import pandas as pd

from .exceptions import BiasCheckError


@dataclass
class BiasCheckResult:
    dataset_id: str
    sensitive_columns_detected: List[str] = field(default_factory=list)
    high_risk_fields: List[str] = field(default_factory=list)
    class_imbalance_warnings: List[str] = field(default_factory=list)
    responsible_ai_warnings: List[str] = field(default_factory=list)
    risk_level: str = "low"
    score: float = 100.0


def check_bias(
    dataset_id: str,
    df: pd.DataFrame,
    sensitive_column_keywords: List[str],
    target_column: Optional[str] = None,
    max_imbalance_ratio: float = 3.0,
) -> BiasCheckResult:
    detected = [
        col
        for col in df.columns
        if any(kw.lower() in col.lower() for kw in sensitive_column_keywords)
    ]
    high_risk = list(detected)

    imbalance_warnings: List[str] = []
    if target_column and target_column in df.columns:
        counts = df[target_column].value_counts()
        if len(counts) >= 2:
            ratio = counts.iloc[0] / counts.iloc[-1]
            if ratio > max_imbalance_ratio:
                imbalance_warnings.append(
                    f"Class imbalance in '{target_column}': dominant class is "
                    f"{ratio:.1f}x the minority class (threshold: {max_imbalance_ratio}x). "
                    "Consider resampling or stratified sampling before training."
                )

    warnings: List[str] = []
    if detected:
        warnings.append(
            f"Sensitive columns detected: {detected}. "
            "Apply data masking or anonymization before AI training or inference."
        )
    if high_risk:
        warnings.append(
            f"High-risk fields identified: {high_risk}. "
            "Review applicable data privacy regulations before sharing this dataset."
        )
    warnings.extend(imbalance_warnings)

    score = 100.0
    score -= min(60.0, len(detected) * 20.0)
    if imbalance_warnings:
        score -= 20.0
    score = max(0.0, score)

    if score >= 80.0:
        risk_level = "low"
    elif score >= 50.0:
        risk_level = "medium"
    else:
        risk_level = "high"

    return BiasCheckResult(
        dataset_id=dataset_id,
        sensitive_columns_detected=detected,
        high_risk_fields=high_risk,
        class_imbalance_warnings=imbalance_warnings,
        responsible_ai_warnings=warnings,
        risk_level=risk_level,
        score=round(score, 2),
    )
