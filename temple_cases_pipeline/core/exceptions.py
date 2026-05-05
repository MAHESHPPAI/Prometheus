"""
Custom exceptions for the temple cases pipeline.
Provides specific error types for each stage of processing.
"""


class PipelineError(Exception):
    """Base exception for all pipeline errors."""

    def __init__(self, message: str, stage: str | None = None, **context: object) -> None:
        self.message = message
        self.stage = stage
        self.context = context
        super().__init__(self.message)


class IngestionError(PipelineError):
    """Raised when document ingestion fails."""

    def __init__(self, message: str, **context: object) -> None:
        super().__init__(message, stage="ingestion", **context)


class CorruptFileError(IngestionError):
    """Raised when a file is corrupt or unreadable."""

    pass


class ParsingError(PipelineError):
    """Raised when document parsing fails."""

    def __init__(self, message: str, **context: object) -> None:
        super().__init__(message, stage="parsing", **context)


class TransformationError(PipelineError):
    """Raised when data transformation fails."""

    def __init__(self, message: str, **context: object) -> None:
        super().__init__(message, stage="transformation", **context)


class ValidationError(PipelineError):
    """Raised when data validation fails."""

    def __init__(self, message: str, **context: object) -> None:
        super().__init__(message, stage="validation", **context)


class ExportError(PipelineError):
    """Raised when data export fails."""

    def __init__(self, message: str, **context: object) -> None:
        super().__init__(message, stage="export", **context)
