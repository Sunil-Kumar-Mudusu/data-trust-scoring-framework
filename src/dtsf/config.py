from dataclasses import dataclass, field
from typing import List


@dataclass
class IngestionConfig:
    allowed_extensions: List[str] = field(default_factory=lambda: [".csv", ".json"])
    max_file_size_mb: float = 500.0


@dataclass
class ScoringWeights:
    schema_validity: float = 0.25
    data_quality: float = 0.30
    governance_compliance: float = 0.20
    responsible_ai: float = 0.15
    lineage_completeness: float = 0.05
    audit_completeness: float = 0.05


@dataclass
class StorageConfig:
    db_path: str = "dtsf_metadata.db"


@dataclass
class PipelineConfig:
    ingestion: IngestionConfig = field(default_factory=IngestionConfig)
    scoring: ScoringWeights = field(default_factory=ScoringWeights)
    storage: StorageConfig = field(default_factory=StorageConfig)
    policies_path: str = "trust_policies.yaml"
