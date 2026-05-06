"""
Main entry point for the temple cases pipeline.
Implements Ingestion Layer (Part 1) and Parsing Layer (Part 2).
"""

import sys
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from config import get_settings
from core.exceptions import CorruptFileError, IngestionError
from core.logging import get_logger, setup_logging
from ingestion import DocumentIngestor
from parsing import DocumentParser


def main() -> int:
    """
    Main function to run the ingestion and parsing pipeline.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    # Setup logging with text format for better readability
    setup_logging()
    logger = get_logger(__name__)

    print("\n" + "="*70)
    print("  TEMPLE CASES PIPELINE - PARTS 1 & 2")
    print("  Ingestion -> Parsing")
    print("="*70 + "\n")

    logger.info("pipeline_started", stages=["ingestion", "parsing"])

    try:
        # Get settings
        settings = get_settings()

        # ====================================================================
        # PART 1: INGESTION LAYER
        # ====================================================================
        print("PART 1: INGESTION LAYER")
        print("-" * 70)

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
            print(f"\n[WARNING] Document already processed: {input_path.name}")
            print(f"  To reprocess, delete from database:")
            print(f"  sqlite3 data/processed_docs.db \"DELETE FROM processed_documents WHERE filename='{input_path.name}';\"")
            return 0

        # Log ingestion success
        logger.info(
            "ingestion_successful",
            doc_hash=raw_document.doc_hash[:16] + "...",
            filename=raw_document.filename,
            num_paragraphs=len(raw_document.paragraphs),
            content_type=raw_document.content_type,
            trace_id=raw_document.trace_id,
        )

        print(f"\n[OK] Ingestion completed")
        print(f"  Document Hash: {raw_document.doc_hash[:16]}...")
        print(f"  Trace ID: {raw_document.trace_id}")
        print(f"  Content Type: {raw_document.content_type}")
        print(f"  Paragraphs: {len(raw_document.paragraphs)}")

        # ====================================================================
        # PART 2: PARSING LAYER
        # ====================================================================
        print("\n" + "="*70)
        print("PART 2: PARSING LAYER")
        print("-" * 70)

        # Initialize parser
        parser = DocumentParser()

        # Parse document
        raw_record_list = parser.parse(raw_document)

        # Log parsing success
        logger.info(
            "parsing_successful",
            trace_id=raw_document.trace_id,
            num_temples=raw_record_list.total_temples(),
            total_cases=raw_record_list.total_cases(),
        )

        print(f"\n[OK] Parsing completed")
        print(f"  Temples extracted: {raw_record_list.total_temples()}")
        print(f"  Total cases: {raw_record_list.total_cases()}")
        print(f"  LLM enabled: {raw_record_list.metadata.get('llm_enabled', False)}")

        # Display sample records
        print(f"\n  Sample temple records:")
        for i, record in enumerate(raw_record_list.records[:3], 1):
            print(f"\n  {i}. {record.temple_name} (Serial: {record.serial})")
            print(f"     History: {record.history[:100] if record.history else 'N/A'}...")
            print(f"     Cases: {len(record.cases)}")

            # Show first case
            if record.cases:
                case = record.cases[0]
                print(f"     First case: {case.case_number}")
                print(f"       Status: {case.status}")
                print(f"       Bench: {case.bench}")
                print(f"       Confidence: {case.confidence:.2f}")
                print(f"       Source: {case.source}")

        # Show statistics
        print(f"\n  Extraction statistics:")
        rule_based_count = sum(
            1 for r in raw_record_list.records
            for c in r.cases
            if c.source == "rule_based"
        )
        llm_count = sum(
            1 for r in raw_record_list.records
            for c in r.cases
            if c.source == "llm"
        )

        print(f"    Rule-based extractions: {rule_based_count}")
        print(f"    LLM-assisted extractions: {llm_count}")

        avg_confidence = (
            sum(c.confidence for r in raw_record_list.records for c in r.cases)
            / raw_record_list.total_cases()
            if raw_record_list.total_cases() > 0
            else 0
        )
        print(f"    Average confidence: {avg_confidence:.2f}")

        # Show where data is stored
        print(f"\n  Data stored in:")
        print(f"    Database: {settings.db_path}")
        print(f"    Logs: {settings.logs_dir}")

        print("\n" + "="*70)
        print("  PIPELINE COMPLETE (Parts 1 & 2)")
        print("="*70 + "\n")

        return 0

    except CorruptFileError as e:
        logger.error(
            "corrupt_file_error",
            error=str(e),
            stage=e.stage,
            context=e.context,
        )
        print(f"\n[ERROR] Corrupt file - {e.message}")
        print(f"  File has been moved to: {settings.failed_dir}")
        return 1

    except IngestionError as e:
        logger.error(
            "ingestion_error",
            error=str(e),
            stage=e.stage,
            context=e.context,
        )
        print(f"\n[ERROR] Ingestion Error: {e.message}")
        return 1

    except Exception as e:
        logger.exception("unexpected_error", error=str(e))
        print(f"\n[ERROR] Unexpected Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
