"""
Document ingestor for the Ingestion Layer.
Handles file reading, validation, hashing, and content extraction.
"""

import hashlib
import shutil
import uuid
from pathlib import Path
from typing import Optional

import mammoth
from docx import Document
from docx.text.paragraph import Paragraph

from config import get_settings
from core.exceptions import CorruptFileError, IngestionError
from core.logging import get_logger
from core.models import ContentType, ParagraphData, RawDocument
from ingestion.metadata_store import MetadataStore

logger = get_logger(__name__)


class DocumentIngestor:
    """
    Ingests .docx documents and produces RawDocument objects.
    Implements idempotency via hash-based deduplication.
    """

    def __init__(self, metadata_store: Optional[MetadataStore] = None) -> None:
        """
        Initialize document ingestor.

        Args:
            metadata_store: Metadata store instance. If None, creates new one.
        """
        self.settings = get_settings()
        self.metadata_store = metadata_store or MetadataStore()

    def compute_hash(self, file_path: Path) -> str:
        """
        Compute SHA-256 hash of file content.

        Args:
            file_path: Path to file

        Returns:
            Hexadecimal SHA-256 hash string
        """
        sha256_hash = hashlib.sha256()

        with open(file_path, "rb") as f:
            # Read file in chunks to handle large files
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)

        return sha256_hash.hexdigest()

    def validate_file(self, file_path: Path) -> bool:
        """
        Validate that file is readable by python-docx.

        Args:
            file_path: Path to .docx file

        Returns:
            True if file is valid

        Raises:
            CorruptFileError: If file is corrupt or unreadable
        """
        try:
            # Try to open with python-docx
            doc = Document(file_path)
            # Try to access paragraphs to ensure document is readable
            _ = len(doc.paragraphs)
            return True

        except Exception as e:
            raise CorruptFileError(
                f"Unable to read file: {e}",
                filename=file_path.name,
                error=str(e),
            )

    def detect_content_type(self, doc: Document) -> ContentType:
        """
        Detect document content type (paragraph-based, table-based, or mixed).

        Args:
            doc: python-docx Document object

        Returns:
            ContentType enum value
        """
        num_paragraphs = len([p for p in doc.paragraphs if p.text.strip()])
        num_tables = len(doc.tables)

        if num_tables == 0:
            return ContentType.PARAGRAPH_BASED
        elif num_paragraphs == 0:
            return ContentType.TABLE_BASED
        else:
            return ContentType.MIXED

    def extract_paragraphs(self, doc: Document) -> list[ParagraphData]:
        """
        Extract structured paragraph data from document.

        Args:
            doc: python-docx Document object

        Returns:
            List of ParagraphData objects
        """
        paragraphs = []

        for idx, para in enumerate(doc.paragraphs):
            # Skip empty paragraphs
            if not para.text.strip():
                continue

            # Detect formatting
            is_bold = False
            is_italic = False

            if para.runs:
                # Check if majority of runs are bold/italic
                bold_count = sum(1 for run in para.runs if run.bold)
                italic_count = sum(1 for run in para.runs if run.italic)

                is_bold = bold_count > len(para.runs) / 2
                is_italic = italic_count > len(para.runs) / 2

            paragraph_data = ParagraphData(
                text=para.text.strip(),
                style_name=para.style.name if para.style else "Normal",
                paragraph_index=idx,
                is_bold=is_bold,
                is_italic=is_italic,
            )

            paragraphs.append(paragraph_data)

        return paragraphs

    def extract_raw_text(self, doc: Document) -> str:
        """
        Extract complete raw text from document.

        Args:
            doc: python-docx Document object

        Returns:
            Complete document text
        """
        return "\n\n".join(para.text for para in doc.paragraphs if para.text.strip())

    def fallback_extract_with_mammoth(self, file_path: Path) -> str:
        """
        Fallback extraction using mammoth library.

        Args:
            file_path: Path to .docx file

        Returns:
            Extracted text content
        """
        try:
            with open(file_path, "rb") as docx_file:
                result = mammoth.extract_raw_text(docx_file)
                return result.value
        except Exception as e:
            logger.warning(
                "mammoth_extraction_failed",
                filename=file_path.name,
                error=str(e),
            )
            return ""

    def move_to_failed(self, file_path: Path, trace_id: str) -> None:
        """
        Move corrupt file to failed directory.

        Args:
            file_path: Path to file
            trace_id: Trace ID for logging
        """
        failed_dir = self.settings.failed_dir
        failed_path = failed_dir / f"{trace_id}_{file_path.name}"

        try:
            shutil.move(str(file_path), str(failed_path))
            logger.error(
                "moved_to_failed_folder",
                filename=file_path.name,
                failed_path=str(failed_path),
                trace_id=trace_id,
            )
        except Exception as e:
            logger.error(
                "failed_to_move_file",
                filename=file_path.name,
                error=str(e),
                trace_id=trace_id,
            )

    def ingest(self, file_path: Path) -> Optional[RawDocument]:
        """
        Ingest a .docx file and produce a RawDocument object.

        Args:
            file_path: Path to .docx file

        Returns:
            RawDocument object, or None if already processed

        Raises:
            IngestionError: If ingestion fails
            CorruptFileError: If file is corrupt
        """
        # Generate trace ID for this document
        trace_id = str(uuid.uuid4())

        logger_ctx = logger.bind(
            trace_id=trace_id,
            filename=file_path.name,
            stage="ingestion",
        )

        logger_ctx.info("ingestion_started", file_path=str(file_path))

        try:
            # Step 1: Compute hash
            doc_hash = self.compute_hash(file_path)
            logger_ctx = logger_ctx.bind(doc_hash=doc_hash[:16] + "...")

            logger_ctx.info("computed_hash")

            # Step 2: Check if already processed (idempotency)
            if self.metadata_store.is_processed(doc_hash):
                logger_ctx.info("document_already_processed_skipping")
                return None

            # Step 3: Validate file
            try:
                self.validate_file(file_path)
                logger_ctx.info("file_validation_passed")
            except CorruptFileError as e:
                logger_ctx.error(
                    "file_validation_failed",
                    error=str(e),
                    error_type=type(e).__name__,
                )
                self.move_to_failed(file_path, trace_id)
                self.metadata_store.record_processing(
                    doc_hash=doc_hash,
                    filename=file_path.name,
                    status="failed",
                    error_message=str(e),
                    trace_id=trace_id,
                )
                raise

            # Step 4: Extract content
            doc = Document(file_path)

            # Detect content type
            content_type = self.detect_content_type(doc)
            logger_ctx.info("detected_content_type", content_type=content_type.value)

            # Extract paragraphs
            paragraphs = self.extract_paragraphs(doc)
            logger_ctx.info("extracted_paragraphs", count=len(paragraphs))

            # Extract raw text
            raw_text = self.extract_raw_text(doc)

            # If raw text is empty, try mammoth fallback
            if not raw_text.strip():
                logger_ctx.warning("empty_raw_text_trying_mammoth_fallback")
                raw_text = self.fallback_extract_with_mammoth(file_path)

            # Step 5: Create RawDocument object
            raw_document = RawDocument(
                doc_hash=doc_hash,
                filename=file_path.name,
                paragraphs=paragraphs,
                raw_text=raw_text,
                content_type=content_type,
                metadata={
                    "file_size_bytes": file_path.stat().st_size,
                    "num_paragraphs": len(paragraphs),
                    "num_tables": len(doc.tables),
                },
                trace_id=trace_id,
            )

            # Step 6: Record processing
            self.metadata_store.record_processing(
                doc_hash=doc_hash,
                filename=file_path.name,
                status="success",
                trace_id=trace_id,
            )

            logger_ctx.info(
                "ingestion_completed",
                num_paragraphs=len(paragraphs),
                content_type=content_type.value,
            )

            return raw_document

        except CorruptFileError:
            # Already handled above
            raise

        except Exception as e:
            logger_ctx.error(
                "ingestion_failed",
                error=str(e),
                error_type=type(e).__name__,
            )

            # Try to record failure
            try:
                doc_hash = self.compute_hash(file_path)
                self.metadata_store.record_processing(
                    doc_hash=doc_hash,
                    filename=file_path.name,
                    status="failed",
                    error_message=str(e),
                    trace_id=trace_id,
                )
            except Exception:
                pass

            raise IngestionError(
                f"Ingestion failed: {e}",
                filename=file_path.name,
                trace_id=trace_id,
                error=str(e),
            )
