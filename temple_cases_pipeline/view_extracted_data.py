"""
View extracted document data from the database.
Shows both metadata and the actual extracted content.
"""

import sqlite3
import sys
from pathlib import Path

def view_database_schema():
    """Show the database schema."""
    db_path = Path("data/processed_docs.db")
    
    if not db_path.exists():
        print("❌ Database not found!")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n" + "="*70)
    print("  DATABASE SCHEMA")
    print("="*70 + "\n")
    
    cursor.execute("PRAGMA table_info(processed_documents)")
    columns = cursor.fetchall()
    
    print("Columns in 'processed_documents' table:")
    print("-" * 70)
    for col in columns:
        col_id, name, col_type, not_null, default, pk = col
        print(f"  {name:20} {col_type:15} {'PRIMARY KEY' if pk else ''}")
    
    conn.close()


def view_document_details(filename=None):
    """View detailed information about processed documents."""
    db_path = Path("data/processed_docs.db")
    
    if not db_path.exists():
        print("❌ Database not found!")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("\n" + "="*70)
    print("  PROCESSED DOCUMENTS - DETAILED VIEW")
    print("="*70 + "\n")
    
    if filename:
        cursor.execute(
            "SELECT * FROM processed_documents WHERE filename = ?",
            (filename,)
        )
    else:
        cursor.execute("SELECT * FROM processed_documents ORDER BY processed_at DESC")
    
    rows = cursor.fetchall()
    
    if not rows:
        print("No documents found.")
        conn.close()
        return
    
    for idx, row in enumerate(rows, 1):
        row_id, doc_hash, filename, processed_at, status, error_msg, trace_id, created_at = row
        
        print(f"{idx}. {filename}")
        print("-" * 70)
        print(f"   Hash:       {doc_hash}")
        print(f"   Status:     {status}")
        print(f"   Processed:  {processed_at}")
        print(f"   Trace ID:   {trace_id}")
        
        if error_msg:
            print(f"   Error:      {error_msg}")
        
        print()
    
    conn.close()


def main():
    """Main function."""
    print("\n" + "="*70)
    print("  TEMPLE CASES PIPELINE - DATABASE VIEWER")
    print("="*70)
    
    # Show schema
    view_database_schema()
    
    # Show document details
    if len(sys.argv) > 1:
        filename = sys.argv[1]
        view_document_details(filename)
    else:
        view_document_details()
    
    print("\n" + "="*70)
    print("  IMPORTANT NOTE")
    print("="*70)
    print("""
The database currently stores only METADATA (processing history):
  - Document hash (for idempotency)
  - Filename
  - Status (success/failed)
  - Error messages (if any)
  - Processing timestamp
  - Trace ID (for debugging)

The ACTUAL EXTRACTED CONTENT (paragraphs, text, etc.) is currently
only returned as a RawDocument object in memory during processing.

To persist the extracted content, we need to either:
  1. Add it to the database (can make DB large)
  2. Save to JSON files (one per document)
  3. Export directly to Google Sheets (Phase 5)

Would you like me to add content storage to the database?
""")
    
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
