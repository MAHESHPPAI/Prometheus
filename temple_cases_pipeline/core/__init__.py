"""Core module containing models, logging, and exceptions."""

from .exceptions import (
    CorruptFileError,
    ExportError,
    IngestionError,
    ParsingError,
    PipelineError,
    TransformationError,
    ValidationError,
)
from .logging import get_logger, setup_logging
from .models import CaseRecord, ParagraphData, RawDocument

__all__ = [
    # Models
    "RawDocument",
    "ParagraphData",
    "CaseRecord",
    # Logging
    "setup_logging",
    "get_logger",
    # Exceptions
    "PipelineError",
    "IngestionError",
    "ParsingError",
    "TransformationError",
    "ValidationError",
    "ExportError",
    "CorruptFileError",
]
