"""
Export Parsed Data to JSON

Exports the complete parsed document to a formatted JSON file
for easy viewing and analysis.
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from ingestion import DocumentIngestor
from parsing import DocumentParser


def main():
    """Export parsed data to JSON."""
    print("\n" + "=" * 80)
    print("  EXPORT PARSED DATA TO JSON")
    print("=" * 80 + "\n")
    
    # Get input file
    if len(sys.argv) > 1:
        input_path = Path(sys.argv[1])
    else:
        input_path = Path("cases 1 to 60 (2).docx")
    
    if not input_path.exists():
        print(f"[ERROR] File not found: {input_path}")
        print("\nUsage: python export_parsed_data.py [document.docx]")
        return 1
    
    print(f"Document: {input_path.name}")
    
    # Output file
    output_path = Path("data") / "parsed_output.json"
    output_path.parent.mkdir(exist_ok=True)
    
    print(f"Output: {output_path}\n")
    
    # Ingest
    print("Step 1: Ingesting document...", end=" ", flush=True)
    
    # Always re-ingest to get fresh data
    import logging
    logging.getLogger().setLevel(logging.ERROR)  # Suppress logs
    
    ingestor = DocumentIngestor()
    raw_document = ingestor.ingest(input_path)
    
    if raw_document is None:
        # Document is cached, need to clear and re-ingest
        print("[CACHED - Re-ingesting...]")
        from ingestion.metadata_store import MetadataStore
        store = MetadataStore()
        store.clear_all()
        raw_document = ingestor.ingest(input_path)
    
    print("[OK]")
    
    # Parse
    print("Step 2: Parsing document...", end=" ", flush=True)
    parser = DocumentParser()
    result = parser.parse(raw_document)
    print("[OK]")
    
    # Convert to dict
    print("Step 3: Converting to JSON...", end=" ", flush=True)
    
    data = {
        "metadata": {
            "source_filename": input_path.name,
            "source_doc_hash": result.source_doc_hash,
            "trace_id": result.trace_id,
            "total_temples": result.total_temples(),
            "total_cases": result.total_cases(),
            "llm_enabled": result.metadata.get("llm_enabled", False)
        },
        "temples": []
    }
    
    for temple in result.records:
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
                "source": case.source
            }
            temple_data["cases"].append(case_data)
        
        data["temples"].append(temple_data)
    
    print("[OK]")
    
    # Write to file
    print("Step 4: Writing to file...", end=" ", flush=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print("[OK]")
    
    # Summary
    print("\n" + "-" * 80)
    print("EXPORT COMPLETE")
    print("-" * 80)
    print(f"\nFile: {output_path}")
    print(f"Size: {output_path.stat().st_size:,} bytes")
    print(f"\nContents:")
    print(f"  - {result.total_temples()} temples")
    print(f"  - {result.total_cases()} cases")
    print(f"  - Full details for each temple and case")
    print(f"  - All extracted fields (coram, bench, status, etc.)")
    
    print("\n" + "=" * 80)
    print("  You can now open the JSON file in any text editor")
    print("=" * 80 + "\n")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
