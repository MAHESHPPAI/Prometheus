"""
Manual Parsing Inspection Tool

This script allows you to manually inspect parsing results in detail.
Useful for debugging and verifying extraction accuracy.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.logging import setup_logging
from ingestion import DocumentIngestor
from parsing import DocumentParser


def print_separator(char="=", length=80):
    """Print a separator line."""
    print(char * length)


def print_section(title):
    """Print a section header."""
    print("\n")
    print_separator()
    print(f"  {title}")
    print_separator()
    print()


def inspect_temple(temple, index):
    """Display detailed information about a temple record."""
    print(f"\n{'─' * 80}")
    print(f"TEMPLE {index}: {temple.temple_name}")
    print(f"{'─' * 80}")
    
    print(f"\n📋 Basic Information:")
    print(f"  Serial Number: {temple.serial}")
    print(f"  Temple Name: {temple.temple_name}")
    print(f"  Number of Cases: {len(temple.cases)}")
    
    print(f"\n📜 History:")
    if temple.history:
        # Wrap text at 70 characters
        history = temple.history
        if len(history) > 500:
            history = history[:500] + "..."
        
        words = history.split()
        lines = []
        current_line = "  "
        
        for word in words:
            if len(current_line) + len(word) + 1 <= 78:
                current_line += word + " "
            else:
                lines.append(current_line.rstrip())
                current_line = "  " + word + " "
        
        if current_line.strip():
            lines.append(current_line.rstrip())
        
        print("\n".join(lines))
    else:
        print("  [No history found]")
    
    print(f"\n⚖️  Cases ({len(temple.cases)}):")
    for i, case in enumerate(temple.cases, 1):
        print(f"\n  Case {i}:")
        print(f"    Case Number: {case.case_number}")
        print(f"    Status: {case.status}")
        print(f"    Bench: {case.bench}")
        print(f"    Court: {case.court}")
        
        if case.coram:
            print(f"    Coram: {case.coram}")
        
        if case.petitioner:
            petitioner = case.petitioner
            if len(petitioner) > 100:
                petitioner = petitioner[:100] + "..."
            print(f"    Petitioner: {petitioner}")
        
        if case.property_extent:
            print(f"    Property Extent: {case.property_extent}")
        
        if case.survey_numbers:
            print(f"    Survey Numbers: {case.survey_numbers}")
        
        if case.village:
            print(f"    Village: {case.village}")
        
        if case.district:
            print(f"    District: {case.district}")
        
        print(f"    Confidence: {case.confidence:.2f}")
        print(f"    Source: {case.source}")
        
        if case.description:
            desc = case.description
            if len(desc) > 200:
                desc = desc[:200] + "..."
            print(f"    Description: {desc}")


def export_to_json(raw_record_list, output_path):
    """Export parsing results to JSON file."""
    data = {
        "metadata": {
            "source_doc_hash": raw_record_list.source_doc_hash,
            "trace_id": raw_record_list.trace_id,
            "parsed_at": raw_record_list.parsed_at.isoformat(),
            "total_temples": raw_record_list.total_temples(),
            "total_cases": raw_record_list.total_cases(),
        },
        "temples": []
    }
    
    for temple in raw_record_list.records:
        temple_data = {
            "serial": temple.serial,
            "temple_name": temple.temple_name,
            "history": temple.history,
            "cases": []
        }
        
        for case in temple.cases:
            case_data = {
                "case_number": case.case_number,
                "status": case.status,
                "bench": case.bench,
                "coram": case.coram,
                "court": case.court,
                "description": case.description,
                "petitioner": case.petitioner,
                "property_extent": case.property_extent,
                "survey_numbers": case.survey_numbers,
                "village": case.village,
                "district": case.district,
                "confidence": case.confidence,
                "source": case.source,
            }
            temple_data["cases"].append(case_data)
        
        data["temples"].append(temple_data)
    
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\n[OK] Exported to: {output_path}")


def show_statistics(raw_record_list):
    """Display parsing statistics."""
    print_section("PARSING STATISTICS")
    
    print(f"Total Temples: {raw_record_list.total_temples()}")
    print(f"Total Cases: {raw_record_list.total_cases()}")
    
    # Count by status
    status_counts = {}
    for temple in raw_record_list.records:
        for case in temple.cases:
            status_counts[case.status] = status_counts.get(case.status, 0) + 1
    
    print(f"\nCases by Status:")
    for status, count in sorted(status_counts.items()):
        print(f"  {status}: {count}")
    
    # Count by bench
    bench_counts = {}
    for temple in raw_record_list.records:
        for case in temple.cases:
            bench_counts[case.bench] = bench_counts.get(case.bench, 0) + 1
    
    print(f"\nCases by Bench:")
    for bench, count in sorted(bench_counts.items()):
        print(f"  {bench}: {count}")
    
    # Count by source
    source_counts = {}
    for temple in raw_record_list.records:
        for case in temple.cases:
            source_counts[case.source] = source_counts.get(case.source, 0) + 1
    
    print(f"\nCases by Extraction Source:")
    for source, count in sorted(source_counts.items()):
        print(f"  {source}: {count}")
    
    # Average confidence
    total_confidence = sum(
        case.confidence
        for temple in raw_record_list.records
        for case in temple.cases
    )
    avg_confidence = total_confidence / raw_record_list.total_cases() if raw_record_list.total_cases() > 0 else 0
    
    print(f"\nAverage Confidence: {avg_confidence:.2f}")
    
    # Temples with history
    temples_with_history = sum(1 for t in raw_record_list.records if t.history)
    print(f"\nTemples with History: {temples_with_history}/{raw_record_list.total_temples()}")
    
    # Cases with property details
    cases_with_property = sum(
        1 for t in raw_record_list.records
        for c in t.cases
        if c.property_extent or c.survey_numbers or c.village
    )
    print(f"Cases with Property Details: {cases_with_property}/{raw_record_list.total_cases()}")


def interactive_mode(raw_record_list):
    """Interactive inspection mode."""
    print_section("INTERACTIVE INSPECTION MODE")
    
    print("Commands:")
    print("  list - List all temples")
    print("  show <number> - Show temple details (e.g., 'show 1')")
    print("  stats - Show statistics")
    print("  export <filename> - Export to JSON (e.g., 'export results.json')")
    print("  quit - Exit")
    
    while True:
        print()
        try:
            command = input("inspect> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n\nExiting...")
            break
        
        if not command:
            continue
        
        parts = command.split(maxsplit=1)
        cmd = parts[0]
        
        if cmd == "quit" or cmd == "exit" or cmd == "q":
            print("Exiting...")
            break
        
        elif cmd == "list" or cmd == "ls":
            print("\nTemples:")
            for i, temple in enumerate(raw_record_list.records, 1):
                print(f"  {i}. {temple.temple_name} ({len(temple.cases)} cases)")
        
        elif cmd == "show" or cmd == "view":
            if len(parts) < 2:
                print("Usage: show <number>")
                continue
            
            try:
                index = int(parts[1])
                if 1 <= index <= len(raw_record_list.records):
                    inspect_temple(raw_record_list.records[index - 1], index)
                else:
                    print(f"Invalid temple number. Use 1-{len(raw_record_list.records)}")
            except ValueError:
                print("Invalid number")
        
        elif cmd == "stats" or cmd == "statistics":
            show_statistics(raw_record_list)
        
        elif cmd == "export":
            if len(parts) < 2:
                print("Usage: export <filename>")
                continue
            
            filename = parts[1]
            if not filename.endswith(".json"):
                filename += ".json"
            
            export_to_json(raw_record_list, filename)
        
        elif cmd == "help" or cmd == "?":
            print("\nCommands:")
            print("  list - List all temples")
            print("  show <number> - Show temple details")
            print("  stats - Show statistics")
            print("  export <filename> - Export to JSON")
            print("  quit - Exit")
        
        else:
            print(f"Unknown command: {cmd}. Type 'help' for commands.")


def main():
    """Main inspection function."""
    setup_logging()
    
    print_separator()
    print("  PARSING INSPECTION TOOL")
    print_separator()
    
    # Get input file
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    else:
        input_path = Path("cases 1 to 60 (2).docx")
    
    if not input_path.exists():
        print(f"\n[ERROR] File not found: {input_path}")
        print("\nUsage: python inspect_parsing.py [document.docx]")
        return 1
    
    print(f"\nProcessing: {input_path.name}")
    
    # Ingest document
    print("\n[1/2] Ingesting document...")
    ingestor = DocumentIngestor()
    raw_document = ingestor.ingest(input_path)
    
    if raw_document is None:
        print("[INFO] Document already processed. Reading from cache...")
        # For inspection, we need to re-ingest
        # Delete from DB and try again
        print("[INFO] Re-ingesting for inspection...")
        from ingestion.metadata_store import MetadataStore
        store = MetadataStore()
        doc_hash = ingestor.compute_hash(input_path)
        # We'll just proceed with a fresh ingest
        # In production, you'd want to load from cache
        print("[ERROR] Cannot inspect cached document. Please delete from DB first.")
        return 1
    
    print(f"  Paragraphs: {len(raw_document.paragraphs)}")
    print(f"  Content Type: {raw_document.content_type}")
    
    # Parse document
    print("\n[2/2] Parsing document...")
    parser = DocumentParser()
    raw_record_list = parser.parse(raw_document)
    
    print(f"  Temples: {raw_record_list.total_temples()}")
    print(f"  Cases: {raw_record_list.total_cases()}")
    
    # Show statistics
    show_statistics(raw_record_list)
    
    # Show first 3 temples as preview
    print_section("PREVIEW (First 3 Temples)")
    
    for i, temple in enumerate(raw_record_list.records[:3], 1):
        inspect_temple(temple, i)
    
    if len(raw_record_list.records) > 3:
        print(f"\n... and {len(raw_record_list.records) - 3} more temples")
    
    # Interactive mode
    print("\n")
    print_separator()
    response = input("\nEnter interactive mode? (y/n): ").strip().lower()
    
    if response == "y" or response == "yes":
        interactive_mode(raw_record_list)
    else:
        # Ask about export
        response = input("\nExport to JSON? (y/n): ").strip().lower()
        if response == "y" or response == "yes":
            filename = input("Filename (default: parsing_results.json): ").strip()
            if not filename:
                filename = "parsing_results.json"
            if not filename.endswith(".json"):
                filename += ".json"
            
            export_to_json(raw_record_list, filename)
    
    print("\n")
    print_separator()
    print("  INSPECTION COMPLETE")
    print_separator()
    print()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
