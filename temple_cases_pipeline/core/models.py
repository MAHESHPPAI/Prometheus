"""
Pydantic models for the temple cases pipeline.
All data structures use Pydantic v2 for validation and serialization.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class ContentType(str, Enum):
    """Document content type enumeration."""

    PARAGRAPH_BASED = "paragraph_based"
    TABLE_BASED = "table_based"
    MIXED = "mixed"


class CaseStatus(str, Enum):
    """Case status enumeration."""

    PENDING = "PENDING"
    DISPOSED = "DISPOSED"
    ONGOING = "ONGOING"
    UNKNOWN = "UNKNOWN"


class BenchType(str, Enum):
    """Court bench type enumeration."""

    SINGLE = "SINGLE"
    DIVISION = "DIVISION"
    UNKNOWN = "UNKNOWN"


class ExtractionSource(str, Enum):
    """Source of data extraction."""

    RULE_BASED = "rule_based"
    LLM = "llm"
    MANUAL = "manual"


class ParagraphData(BaseModel):
    """Structured paragraph data from document."""

    text: str = Field(..., description="Paragraph text content")
    style_name: str = Field(default="Normal", description="Paragraph style name")
    paragraph_index: int = Field(..., description="Zero-based paragraph index")
    is_bold: bool = Field(default=False, description="Whether text is bold")
    is_italic: bool = Field(default=False, description="Whether text is italic")

    model_config = {"frozen": False}


class RawDocument(BaseModel):
    """
    Raw document object emitted by the Ingestion Layer.
    Contains unprocessed document content with metadata.
    """

    doc_hash: str = Field(..., description="SHA-256 hash of document content")
    filename: str = Field(..., description="Original filename")
    paragraphs: List[ParagraphData] = Field(
        default_factory=list, description="List of paragraph data"
    )
    raw_text: str = Field(..., description="Complete raw text content")
    content_type: ContentType = Field(..., description="Detected content type")
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Additional metadata"
    )
    trace_id: str = Field(..., description="Unique trace ID for this document")
    ingested_at: datetime = Field(
        default_factory=datetime.utcnow, description="Ingestion timestamp"
    )

    model_config = {"frozen": False, "use_enum_values": True}

    @field_validator("doc_hash")
    @classmethod
    def validate_hash(cls, v: str) -> str:
        """Validate SHA-256 hash format."""
        if len(v) != 64:
            raise ValueError("doc_hash must be a valid SHA-256 hash (64 characters)")
        return v.lower()


class CaseRecord(BaseModel):
    """
    Structured case record after parsing and transformation.
    Represents a single court case with all extracted fields.
    """

    # Core identifiers
    serial_number: int = Field(..., description="Temple case serial number")
    temple_name: str = Field(..., description="Temple name")
    case_number: str = Field(..., description="Court case number")

    # Case details
    status: CaseStatus = Field(..., description="Case status")
    bench_type: BenchType = Field(..., description="Bench type")
    coram: Optional[str] = Field(None, description="Judge names")
    court: str = Field(
        default="THE HIGH COURT OF KERALA", description="Court name"
    )

    # Content
    history: Optional[str] = Field(None, description="Temple history")
    description: Optional[str] = Field(None, description="Case description")

    # Location and property
    property_extent: Optional[str] = Field(None, description="Land extent")
    survey_numbers: Optional[str] = Field(None, description="Survey numbers")
    village: Optional[str] = Field(None, description="Village name")
    district: Optional[str] = Field(None, description="District name")

    # Metadata
    extraction_source: ExtractionSource = Field(
        default=ExtractionSource.RULE_BASED, description="Extraction method"
    )
    confidence_score: float = Field(
        default=1.0, ge=0.0, le=1.0, description="Confidence score"
    )
    validation_errors: List[str] = Field(
        default_factory=list, description="Validation errors"
    )
    flagged_for_review: bool = Field(
        default=False, description="Needs human review"
    )

    # Traceability
    source_doc_hash: Optional[str] = Field(
        None, description="Source document hash"
    )
    extracted_at: datetime = Field(
        default_factory=datetime.utcnow, description="Extraction timestamp"
    )

    model_config = {"frozen": False, "use_enum_values": True}

    @field_validator("confidence_score")
    @classmethod
    def validate_confidence(cls, v: float) -> float:
        """Ensure confidence score is between 0 and 1."""
        if not 0.0 <= v <= 1.0:
            raise ValueError("confidence_score must be between 0.0 and 1.0")
        return v


class ProcessingMetadata(BaseModel):
    """Metadata for document processing tracking."""

    doc_hash: str
    filename: str
    processed_at: datetime
    status: str
    error_message: Optional[str] = None

    model_config = {"frozen": False}


# ============================================================================
# PARSING LAYER MODELS (Part 2)
# ============================================================================


class ParsedCase(BaseModel):
    """
    Parsed case record from the Parsing Layer.
    Represents a single case with extracted fields before transformation.
    """

    case_number: str = Field(..., description="Court case number")
    status: str = Field(..., description="Case status (PENDING/DISPOSED/UNKNOWN)")
    bench: str = Field(..., description="Bench type (SINGLE/DIVISION/UNKNOWN)")
    coram: Optional[str] = Field(None, description="Raw judge names")
    court: str = Field(
        default="THE HIGH COURT OF KERALA", description="Court name"
    )
    description: Optional[str] = Field(None, description="Case description")
    petitioner: Optional[str] = Field(None, description="Petitioner information")
    confidence: float = Field(
        default=1.0, ge=0.0, le=1.0, description="Extraction confidence"
    )
    source: ExtractionSource = Field(
        default=ExtractionSource.RULE_BASED, description="Extraction source"
    )

    # Optional property details
    property_extent: Optional[str] = Field(None, description="Property extent")
    survey_numbers: Optional[str] = Field(None, description="Survey numbers")
    village: Optional[str] = Field(None, description="Village name")
    district: Optional[str] = Field(None, description="District name")

    model_config = {"frozen": False, "use_enum_values": True}


class TempleRecord(BaseModel):
    """
    Temple record with history and associated cases.
    Output from the Parsing Layer.
    """

    serial: int = Field(..., description="Temple serial number")
    temple_name: str = Field(..., description="Temple name")
    history: Optional[str] = Field(None, description="Temple history")
    cases: List[ParsedCase] = Field(
        default_factory=list, description="List of associated cases"
    )

    model_config = {"frozen": False}


class RawRecordList(BaseModel):
    """
    Complete list of raw records from parsing.
    This is the output of the Parsing Layer (Part 2).
    """

    records: List[TempleRecord] = Field(
        default_factory=list, description="List of temple records"
    )
    source_doc_hash: str = Field(..., description="Source document hash")
    trace_id: str = Field(..., description="Trace ID for this parsing run")
    parsed_at: datetime = Field(
        default_factory=datetime.utcnow, description="Parsing timestamp"
    )
    metadata: Dict[str, Any] = Field(
        default_factory=dict, description="Parsing metadata"
    )

    model_config = {"frozen": False}

    def total_cases(self) -> int:
        """Get total number of cases across all temples."""
        return sum(len(record.cases) for record in self.records)

    def total_temples(self) -> int:
        """Get total number of temple records."""
        return len(self.records)
