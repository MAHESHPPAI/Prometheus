"""
View the contents of the processed documents database.
"""

import sqlite3
import sys
from pathlib import Path
from datetime import datetime

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from config import get_settings


def view_database():
    """Display all processed documents from the database."""
    settings = get_settings()
    db_path = settings.db_path
    
    if not db_path.exists():
        print(f"\n✗ Database not found: {db_path}")
        print("  Run the pipeline first to create the database.")
        return
    
    print("\n" + "="*70)
    print("  PROCESSED DOCUMENTS DATABASE")
    print("="*70 + "\n")
    print(f"Database: {db_path}\n")
    
    # Connect to database
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    # Get all records
    cursor.execute("""
        SELECT doc_hash, filename, processed_at, status, error_message, trace_id
        FROM processed_documents 
        ORDER BY processed_at DESC
    """)
    
    rows = cursor.fetchall()
    
    if not rows:
        print("No documents processed yet.\n")
        conn.close()
        return
    
    print(f"Total documents: {len(rows)}\n")
    print("-" * 70)
    
    for i, row in enumerate(rows, 1):
        print(f"\n{i}. {row['filename']}")
        print(f"   Hash: {row['doc_hash'][:16]}...")
        print(f"   Status: {row['status']}")
        print(f"   Processed: {row['processed_at']}")
        print(f"   Trace ID: {row['trace_id']}")
        if row['error_message']:
            print(f"   Error: {row['error_message']}")
    
    print("\n" + "-" * 70)
    
    # Get statistics
    cursor.execute("SELECT status, COUNT(*) as count FROM processed_documents GROUP BY status")
    stats = cursor.fetchall()
    
    print("\nStatistics:")
    for stat in stats:
        print(f"  {stat['status']}: {stat['count']}")
    
    print("\n" + "="*70 + "\n")
    
    conn.close()


def clear_database():
    """Clear all records from the database."""
    settings = get_settings()
    db_path = settings.db_path
    
    if not db_path.exists():
        print(f"\n✗ Database not found: {db_path}")
        return
    
    response = input("\n⚠ Are you sure you want to clear ALL records? (yes/no): ")
    if response.lower() != 'yes':
        print("Cancelled.")
        return
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM processed_documents")
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    
    print(f"\n✓ Cleared {deleted} records from database.\n")


def main():
    """Main function."""
    if len(sys.argv) > 1 and sys.argv[1] == "--clear":
        clear_database()
    else:
        view_database()


if __name__ == "__main__":
    main()
