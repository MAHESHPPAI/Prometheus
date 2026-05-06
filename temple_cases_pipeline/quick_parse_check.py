"""
Quick Parsing Check

A simple script to quickly verify parsing results without interactive mode.
Shows a summary table of all extracted temples and cases.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.logging import setup_logging, get_logger
from ingestion import DocumentIngestor
from parsing import DocumentParser

# Suppress detailed logs for cleaner output
import logging
logging.getLogger().setLevel(logging.WARNING)


def print_table_row(cols, widths):
    """Print a table row with proper column widths."""
    row = "| "
    for col, width in zip(cols, widths):
        row += str(col).ljust(width) + " | "
    print(row)


def print_table_separator(widths):
    """Print table separator."""
    sep = "+"
    for width in widths:
        sep += "-" * (width + 2) + "+"
    print(sep)


def main():
    """Quick parsing check."""
    print("\n" + "=" * 100)
    print("  QUICK PARSING CHECK")
    print("=" * 100 + "\n")
    
    # Get input file
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    else:
        input_path = Path("cases 1 to 60 (2).docx")
    
    if not input_path.exists():
        print(f"[ERROR] File not found: {input_path}")
        print("\nUsage: python quick_parse_check.py [document.docx]")
        return 1
    
    print(f"Document: {input_path.name}\n")
    
    # Ingest
    print("Ingesting...", end=" ", flush=True)
    ingestor = DocumentIngestor()
    raw_document = ingestor.ingest(input_path)
    
    if raw_document is None:
        print("[CACHED]")
        print("\n[INFO] Document already processed.")
        print("To re-process, delete from database:")
        print(f"  sqlite3 data/processed_docs.db \"DELETE FROM processed_documents WHERE filename='{input_path.name}';\"")
        return 1
    
    print(f"[OK] {len(raw_document.paragraphs)} paragraphs")
    
    # Parse
    print("Parsing...", end=" ", flush=True)
    parser = DocumentParser()
    result = parser.parse(raw_document)
    print(f"[OK] {result.total_temples()} temples, {result.total_cases()} cases")
    
    # Summary statistics
    print("\n" + "-" * 100)
    print("SUMMARY STATISTICS")
    print("-" * 100)
    
    print(f"\nTotal Temples: {result.total_temples()}")
    print(f"Total Cases: {result.total_cases()}")
    
    # Status breakdown
    status_counts = {}
    for temple in result.records:
        for case in temple.cases:
            status_counts[case.status] = status_counts.get(case.status, 0) + 1
    
    print(f"\nStatus Breakdown:")
    for status in ["PENDING", "DISPOSED", "UNKNOWN"]:
        count = status_counts.get(status, 0)
        pct = (count / result.total_cases() * 100) if result.total_cases() > 0 else 0
        print(f"  {status:12} {count:3} ({pct:5.1f}%)")
    
    # Confidence
    avg_conf = sum(c.confidence for t in result.records for c in t.cases) / result.total_cases() if result.total_cases() > 0 else 0
    print(f"\nAverage Confidence: {avg_conf:.2f}")
    
    # Extraction source
    rule_based = sum(1 for t in result.records for c in t.cases if c.source == "rule_based")
    llm_based = sum(1 for t in result.records for c in t.cases if c.source == "llm")
    print(f"\nExtraction Source:")
    print(f"  Rule-based: {rule_based}")
    print(f"  LLM-based:  {llm_based}")
    
    # Temples table
    print("\n" + "-" * 100)
    print("TEMPLES OVERVIEW")
    print("-" * 100 + "\n")
    
    widths = [4, 50, 8, 8]
    print_table_separator(widths)
    print_table_row(["#", "Temple Name", "Cases", "History"], widths)
    print_table_separator(widths)
    
    for temple in result.records:
        has_history = "Yes" if temple.history else "No"
        name = temple.temple_name
        if len(name) > 48:
            name = name[:45] + "..."
        
        print_table_row([
            temple.serial,
            name,
            len(temple.cases),
            has_history
        ], widths)
    
    print_table_separator(widths)
    
    # Cases table (first 20)
    print("\n" + "-" * 100)
    print("CASES OVERVIEW (First 20)")
    print("-" * 100 + "\n")
    
    widths = [4, 25, 12, 10, 10, 8]
    print_table_separator(widths)
    print_table_row(["#", "Case Number", "Status", "Bench", "Temple", "Conf"], widths)
    print_table_separator(widths)
    
    case_num = 0
    for temple in result.records:
        for case in temple.cases:
            case_num += 1
            if case_num > 20:
                break
            
            case_number = case.case_number
            if len(case_number) > 23:
                case_number = case_number[:20] + "..."
            
            temple_name = temple.temple_name
            if len(temple_name) > 8:
                temple_name = temple_name[:8]
            
            print_table_row([
                case_num,
                case_number,
                case.status,
                case.bench,
                temple_name,
                f"{case.confidence:.2f}"
            ], widths)
        
        if case_num > 20:
            break
    
    print_table_separator(widths)
    
    if result.total_cases() > 20:
        print(f"\n... and {result.total_cases() - 20} more cases")
    
    # Quality checks
    print("\n" + "-" * 100)
    print("QUALITY CHECKS")
    print("-" * 100 + "\n")
    
    # Check for missing data
    missing_coram = sum(1 for t in result.records for c in t.cases if not c.coram)
    missing_desc = sum(1 for t in result.records for c in t.cases if not c.description)
    low_conf = sum(1 for t in result.records for c in t.cases if c.confidence < 0.7)
    
    print(f"Cases missing coram: {missing_coram}/{result.total_cases()}")
    print(f"Cases missing description: {missing_desc}/{result.total_cases()}")
    print(f"Cases with low confidence (<0.7): {low_conf}/{result.total_cases()}")
    
    # Temples without history
    no_history = sum(1 for t in result.records if not t.history)
    print(f"Temples without history: {no_history}/{result.total_temples()}")
    
    print("\n" + "=" * 100)
    print("  CHECK COMPLETE")
    print("=" * 100 + "\n")
    
    print("For detailed inspection, run:")
    print(f"  python inspect_parsing.py \"{input_path}\"")
    print()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
