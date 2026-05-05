"""
Main entry point for the temple cases pipeline.
Currently implements the Ingestion Layer (Part 1).
"""

import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from config import get_settings
from core.exceptions import CorruptFileError, IngestionError
from core.logging import get_logger, setup_logging
from ingestion import DocumentIngestor


def main() -> int:
    """
    Main function to run the ingestion pipeline.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    # Setup logging with text format for better readability
    setup_logging()
    logger = get_logger(__name__)

    print("\n" + "="*70)
    print("  TEMPLE CASES PIPELINE - INGESTION LAYER")
    print("="*70 + "\n")

    logger.info("pipeline_started", stage="ingestion")

    try:
        # Get settings
        settings = get_settings()

        # Initialize ingestor
        ingestor = DocumentIngestor()

        # Get input file path from command line or use default
        if len(sys.argv) > 1:
            input_path = Path(sys.argv[1])
        else:
            # Default to the provided document
            input_path = Path("cases 1 to 60 (2).docx")

        if not input_path.exists():
            logger.error("input_file_not_found", file_path=str(input_path))
            print(f"Error: File not found: {input_path}")
            return 1

        logger.info("processing_file", file_path=str(input_path))

        # Ingest document
        raw_document = ingestor.ingest(input_path)

        if raw_document is None:
            logger.info("document_already_processed")
            print(f"\n⚠ Document already processed: {input_path.name}")
            print(f"  To reprocess, delete from database:")
            print(f"  sqlite3 data/processed_docs.db \"DELETE FROM processed_documents WHERE filename='{input_path.name}';\"")
            return 0

        # Log success
        logger.info(
            "ingestion_successful",
            doc_hash=raw_document.doc_hash[:16] + "...",
            filename=raw_document.filename,
            num_paragraphs=len(raw_document.paragraphs),
            content_type=raw_document.content_type,
            trace_id=raw_document.trace_id,
        )

        print(f"\n✓ Successfully ingested: {raw_document.filename}")
        print(f"  Document Hash: {raw_document.doc_hash[:16]}...")
        print(f"  Trace ID: {raw_document.trace_id}")
        print(f"  Content Type: {raw_document.content_type}")
        print(f"  Paragraphs: {len(raw_document.paragraphs)}")
        print(f"  Raw Text Length: {len(raw_document.raw_text)} characters")

        # Display first few paragraphs as sample
        print(f"\n  First 5 paragraphs:")
        for i, para in enumerate(raw_document.paragraphs[:5], 1):
            preview = para.text[:100] + "..." if len(para.text) > 100 else para.text
            print(f"    {i}. [{para.style_name}] {preview}")

        # Show where data is stored
        print(f"\n  Data stored in:")
        print(f"    Database: {settings.db_path}")
        print(f"    Logs: {settings.logs_dir}")
        
        print(f"\n  To view database:")
        print(f"    sqlite3 {settings.db_path} \"SELECT * FROM processed_documents;\"")
        
        print("\n" + "="*70)
        print("  INGESTION COMPLETE")
        print("="*70 + "\n")

        return 0

    except CorruptFileError as e:
        logger.error(
            "corrupt_file_error",
            error=str(e),
            stage=e.stage,
            context=e.context,
        )
        print(f"\n✗ Error: Corrupt file - {e.message}")
        print(f"  File has been moved to: {settings.failed_dir}")
        return 1

    except IngestionError as e:
        logger.error(
            "ingestion_error",
            error=str(e),
            stage=e.stage,
            context=e.context,
        )
        print(f"\n✗ Ingestion Error: {e.message}")
        return 1

    except Exception as e:
        logger.exception("unexpected_error", error=str(e))
        print(f"\n✗ Unexpected Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
