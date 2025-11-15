import hashlib
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Tuple

import pandas as pd

from .config import IngestionConfig
from .exceptions import IngestionError


@dataclass
class IngestionResult:
    dataset_id: str
    source_path: str
    source_name: str
    row_count: int
    column_count: int
    columns: List[str]
    file_extension: str
    checksum: str
    ingested_at: datetime


def ingest(
    path: str,
    config: IngestionConfig | None = None,
) -> Tuple[IngestionResult, pd.DataFrame]:
    if config is None:
        config = IngestionConfig()

    p = Path(path)
    if not p.exists():
        raise IngestionError(f"File not found: {path}")

    ext = p.suffix.lower()
    if ext not in config.allowed_extensions:
        raise IngestionError(
            f"Unsupported file extension '{ext}'. "
            f"Allowed: {config.allowed_extensions}"
        )

    try:
        if ext == ".csv":
            df = pd.read_csv(path)
        elif ext == ".json":
            df = pd.read_json(path)
        else:
            raise IngestionError(f"No loader registered for extension '{ext}'.")
    except IngestionError:
        raise
    except Exception as exc:
        raise IngestionError(f"Failed to load '{path}': {exc}") from exc

    if df.empty:
        raise IngestionError("Dataset is empty — no records found.")

    result = IngestionResult(
        dataset_id=str(uuid.uuid4()),
        source_path=str(p.resolve()),
        source_name=p.stem,
        row_count=len(df),
        column_count=len(df.columns),
        columns=list(df.columns),
        file_extension=ext,
        checksum=_checksum(path),
        ingested_at=datetime.now(timezone.utc),
    )
    return result, df


def _checksum(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()
