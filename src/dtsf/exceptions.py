class DTSFError(Exception):
    """Base exception for all Data Trust Scoring Framework errors."""


class IngestionError(DTSFError):
    """Raised when file loading or metadata capture fails."""


class SchemaValidationError(DTSFError):
    """Raised when schema validation encounters an unrecoverable error."""


class QualityAssessmentError(DTSFError):
    """Raised when quality assessment fails."""


class BiasCheckError(DTSFError):
    """Raised when responsible AI / bias checking fails."""


class GovernanceError(DTSFError):
    """Raised when governance policy evaluation fails."""


class LineageError(DTSFError):
    """Raised when lineage tracking operations fail."""


class AuditError(DTSFError):
    """Raised when audit logging fails."""


class TrustScoreError(DTSFError):
    """Raised when trust score computation fails."""


class StorageError(DTSFError):
    """Raised when metadata persistence operations fail."""
