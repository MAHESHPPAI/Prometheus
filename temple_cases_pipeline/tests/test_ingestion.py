"""
Unit tests for the Ingestion Layer.
"""

import hashlib
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from docx import Document

from temple_cases_pipeline.core.exceptions import CorruptFileError
from temple_cases_pipeline.core.models import ContentType
from temple_cases_pipeline.ingestion import DocumentIngestor, MetadataStore


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)
    
    yield db_path
    
    # Cleanup
    if db_path.exists():
        db_path.unlink()


@pytest.fixture
def metadata_store(temp_db):
    """Create a metadata store with temporary database."""
    return MetadataStore(db_path=temp_db)


@pytest.fixture
def ingestor(metadata_store):
    """Create a document ingestor with test metadata store."""
    return DocumentIngestor(metadata_store=metadata_store)


@pytest.fixture
def sample_docx():
    """Create a sample .docx file for testing."""
    with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
        doc = Document()
        doc.add_paragraph("Test paragraph 1")
        doc.add_paragraph("Test paragraph 2")
        doc.save(f.name)
        path = Path(f.name)
    
    yield path
    
    # Cleanup
    if path.exists():
        path.unlink()


class TestMetadataStore:
    """Tests for MetadataStore."""

    def test_init_creates_database(self, temp_db):
        """Test that database is created on initialization."""
        store = MetadataStore(db_path=temp_db)
        assert temp_db.exists()

    def test_is_processed_returns_false_for_new_hash(self, metadata_store):
        """Test that is_processed returns False for new document."""
        assert not metadata_store.is_processed("test_hash_123")

    def test_record_and_check_processing(self, metadata_store):
        """Test recording and checking processed documents."""
        doc_hash = "test_hash_456"
        filename = "test.docx"
        
        # Record processing
        metadata_store.record_processing(
            doc_hash=doc_hash,
            filename=filename,
            status="success",
            trace_id="trace_123",
        )
        
        # Check it's now processed
        assert metadata_store.is_processed(doc_hash)
        
        # Get processing info
        info = metadata_store.get_processing_info(doc_hash)
        assert info is not None
        assert info["doc_hash"] == doc_hash
        assert info["filename"] == filename
        assert info["status"] == "success"

    def test_get_all_processed(self, metadata_store):
        """Test getting all processed documents."""
        # Record multiple documents
        for i in range(3):
            metadata_store.record_processing(
                doc_hash=f"hash_{i}",
                filename=f"file_{i}.docx",
                status="success",
            )
        
        all_docs = metadata_store.get_all_processed()
        assert len(all_docs) == 3


class TestDocumentIngestor:
    """Tests for DocumentIngestor."""

    def test_compute_hash(self, ingestor, sample_docx):
        """Test SHA-256 hash computation."""
        hash1 = ingestor.compute_hash(sample_docx)
        hash2 = ingestor.compute_hash(sample_docx)
        
        # Same file should produce same hash
        assert hash1 == hash2
        assert len(hash1) == 64  # SHA-256 produces 64 hex characters

    def test_validate_file_success(self, ingestor, sample_docx):
        """Test successful file validation."""
        assert ingestor.validate_file(sample_docx) is True

    def test_validate_file_corrupt(self, ingestor):
        """Test validation of corrupt file."""
        # Create a fake .docx file with invalid content
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as f:
            f.write(b"This is not a valid DOCX file")
            corrupt_path = Path(f.name)
        
        try:
            with pytest.raises(CorruptFileError):
                ingestor.validate_file(corrupt_path)
        finally:
            if corrupt_path.exists():
                corrupt_path.unlink()

    def test_detect_content_type_paragraph_based(self, ingestor, sample_docx):
        """Test content type detection for paragraph-based document."""
        doc = Document(sample_docx)
        content_type = ingestor.detect_content_type(doc)
        assert content_type == ContentType.PARAGRAPH_BASED

    def test_extract_paragraphs(self, ingestor, sample_docx):
        """Test paragraph extraction."""
        doc = Document(sample_docx)
        paragraphs = ingestor.extract_paragraphs(doc)
        
        assert len(paragraphs) == 2
        assert paragraphs[0].text == "Test paragraph 1"
        assert paragraphs[1].text == "Test paragraph 2"
        assert paragraphs[0].paragraph_index == 0

    def test_extract_raw_text(self, ingestor, sample_docx):
        """Test raw text extraction."""
        doc = Document(sample_docx)
        raw_text = ingestor.extract_raw_text(doc)
        
        assert "Test paragraph 1" in raw_text
        assert "Test paragraph 2" in raw_text

    def test_ingest_success(self, ingestor, sample_docx):
        """Test successful document ingestion."""
        raw_doc = ingestor.ingest(sample_docx)
        
        assert raw_doc is not None
        assert raw_doc.filename == sample_docx.name
        assert len(raw_doc.doc_hash) == 64
        assert len(raw_doc.paragraphs) == 2
        assert raw_doc.content_type == ContentType.PARAGRAPH_BASED
        assert raw_doc.trace_id is not None

    def test_ingest_idempotency(self, ingestor, sample_docx):
        """Test that ingesting same file twice returns None on second attempt."""
        # First ingestion
        raw_doc1 = ingestor.ingest(sample_docx)
        assert raw_doc1 is not None
        
        # Second ingestion should return None (already processed)
        raw_doc2 = ingestor.ingest(sample_docx)
        assert raw_doc2 is None

    def test_ingest_records_metadata(self, ingestor, metadata_store, sample_docx):
        """Test that ingestion records metadata."""
        raw_doc = ingestor.ingest(sample_docx)
        
        assert metadata_store.is_processed(raw_doc.doc_hash)
        
        info = metadata_store.get_processing_info(raw_doc.doc_hash)
        assert info["status"] == "success"
        assert info["filename"] == sample_docx.name
