"""
Simple test script to verify the pipeline is working.
Creates a sample document and processes it.
"""

import sys
from pathlib import Path
from docx import Document

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from main import main as run_pipeline


def create_sample_document():
    """Create a sample .docx document for testing."""
    doc = Document()
    
    # Add sample content similar to the real document
    doc.add_paragraph("COURT CASES", style="Heading 1")
    doc.add_paragraph("")
    doc.add_paragraph("1.VANIYANNUR SHIVA SUBRAMANYA SWAMI TEMPLE", style="Heading 2")
    doc.add_paragraph("")
    doc.add_paragraph("History :")
    doc.add_paragraph(
        "Vaniyanoor Shiva Subramanaiya Swamy Temple situated in Cheriyamundam Village "
        "and belongs to the 'Zamorin' of Calicut. The temple is in possession of 1.98 acre "
        "of land in Sy.No. 13/15 of Cheriyamundam Village of Malappuram District."
    )
    doc.add_paragraph("")
    doc.add_paragraph("CASES", style="Heading 3")
    doc.add_paragraph("")
    doc.add_paragraph("WP(C) 10614/2019- DISPOSED")
    doc.add_paragraph("BENCH :  SINGLE")
    doc.add_paragraph("CORAM : JUSTICE A.MUHAMED MUSTAQUE")
    doc.add_paragraph("COURT : THE HIGH COURT OF KERALA")
    doc.add_paragraph("")
    doc.add_paragraph(
        "This case was filed for directing the revenue authorities to issue possession "
        "certificate so as to enable the Devaswom to rebuild the temple destroyed by Tippu."
    )
    
    # Save the document
    sample_path = Path("sample_test_document.docx")
    doc.save(str(sample_path))
    
    return sample_path


def main():
    """Run the test."""
    print("\n" + "="*70)
    print("  TESTING TEMPLE CASES PIPELINE")
    print("="*70 + "\n")
    
    # Create sample document
    print("Creating sample test document...")
    sample_path = create_sample_document()
    print(f"✓ Created: {sample_path}\n")
    
    # Update sys.argv to pass the file to the pipeline
    sys.argv = ["main.py", str(sample_path)]
    
    # Run the pipeline
    print("Running ingestion pipeline...\n")
    exit_code = run_pipeline()
    
    if exit_code == 0:
        print("\n✓ TEST PASSED - Pipeline working correctly!")
        print("\nYou can now:")
        print("  1. Check the database: sqlite3 data/processed_docs.db \"SELECT * FROM processed_documents;\"")
        print("  2. Run again to test idempotency (should skip already processed)")
        print("  3. Process your real document: python main.py \"path/to/cases 1 to 60 (2).docx\"")
    else:
        print("\n✗ TEST FAILED - Check errors above")
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
