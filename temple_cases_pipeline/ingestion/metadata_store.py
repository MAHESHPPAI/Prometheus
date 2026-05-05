"""
SQLite-based metadata store for tracking processed documents.
Implements idempotency by storing document hashes.
"""

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from config import get_settings
from core.logging import get_logger

logger = get_logger(__name__)


class MetadataStore:
    """
    SQLite-based store for document processing metadata.
    Ensures idempotency by tracking processed document hashes.
    """

    def __init__(self, db_path: Optional[Path] = None) -> None:
        """
        Initialize metadata store.

        Args:
            db_path: Path to SQLite database file. If None, uses settings.
        """
        settings = get_settings()
        self.db_path = db_path or settings.db_path
        self._init_database()

    def _init_database(self) -> None:
        """Initialize database schema if it doesn't exist."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Create processed_documents table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS processed_documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_hash TEXT UNIQUE NOT NULL,
                    filename TEXT NOT NULL,
                    processed_at TIMESTAMP NOT NULL,
                    status TEXT NOT NULL,
                    error_message TEXT,
                    trace_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create index on doc_hash for fast lookups
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_doc_hash 
                ON processed_documents(doc_hash)
            """)

            # Create index on filename
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_filename 
                ON processed_documents(filename)
            """)

            conn.commit()

        logger.info("metadata_store_initialized", db_path=str(self.db_path))

    def is_processed(self, doc_hash: str) -> bool:
        """
        Check if a document has already been processed.

        Args:
            doc_hash: SHA-256 hash of document content

        Returns:
            True if document has been processed, False otherwise
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT COUNT(*) FROM processed_documents WHERE doc_hash = ?",
                (doc_hash,),
            )
            count = cursor.fetchone()[0]

        is_processed = count > 0
        logger.debug(
            "checked_document_status",
            doc_hash=doc_hash[:16] + "...",
            is_processed=is_processed,
        )
        return is_processed

    def record_processing(
        self,
        doc_hash: str,
        filename: str,
        status: str = "success",
        error_message: Optional[str] = None,
        trace_id: Optional[str] = None,
    ) -> None:
        """
        Record that a document has been processed.

        Args:
            doc_hash: SHA-256 hash of document content
            filename: Original filename
            status: Processing status (success, failed, skipped)
            error_message: Error message if processing failed
            trace_id: Trace ID for this processing run
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            try:
                cursor.execute(
                    """
                    INSERT INTO processed_documents 
                    (doc_hash, filename, processed_at, status, error_message, trace_id)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        doc_hash,
                        filename,
                        datetime.utcnow().isoformat(),
                        status,
                        error_message,
                        trace_id,
                    ),
                )
                conn.commit()

                logger.info(
                    "recorded_processing",
                    doc_hash=doc_hash[:16] + "...",
                    filename=filename,
                    status=status,
                    trace_id=trace_id,
                )

            except sqlite3.IntegrityError:
                # Document already exists, update it
                cursor.execute(
                    """
                    UPDATE processed_documents 
                    SET processed_at = ?, status = ?, error_message = ?, trace_id = ?
                    WHERE doc_hash = ?
                    """,
                    (
                        datetime.utcnow().isoformat(),
                        status,
                        error_message,
                        trace_id,
                        doc_hash,
                    ),
                )
                conn.commit()

                logger.info(
                    "updated_processing_record",
                    doc_hash=doc_hash[:16] + "...",
                    filename=filename,
                    status=status,
                    trace_id=trace_id,
                )

    def get_processing_info(self, doc_hash: str) -> Optional[dict]:
        """
        Get processing information for a document.

        Args:
            doc_hash: SHA-256 hash of document content

        Returns:
            Dictionary with processing info, or None if not found
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute(
                """
                SELECT doc_hash, filename, processed_at, status, error_message, trace_id
                FROM processed_documents 
                WHERE doc_hash = ?
                """,
                (doc_hash,),
            )

            row = cursor.fetchone()
            if row:
                return dict(row)

        return None

    def get_all_processed(self) -> list[dict]:
        """
        Get all processed documents.

        Returns:
            List of dictionaries with processing info
        """
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            cursor.execute("""
                SELECT doc_hash, filename, processed_at, status, error_message, trace_id
                FROM processed_documents 
                ORDER BY processed_at DESC
            """)

            return [dict(row) for row in cursor.fetchall()]

    def clear_all(self) -> None:
        """Clear all records from the database. Use with caution!"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM processed_documents")
            conn.commit()

        logger.warning("cleared_all_metadata")
