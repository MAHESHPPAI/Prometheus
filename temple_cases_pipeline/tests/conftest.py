"""
Pytest configuration and shared fixtures.
"""

import tempfile
from pathlib import Path

import pytest
from docx import Document


@pytest.fixture
def temp_dir():
    """Create a temporary directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_docx_simple(temp_dir):
    """Create a simple sample .docx file."""
    file_path = temp_dir / "sample_simple.docx"
    doc = Document()
    doc.add_paragraph("COURT CASES")
    doc.add_paragraph("1.VANIYANNUR SHIVA SUBRAMANYA SWAMI TEMPLE")
    doc.add_paragraph("History :")
    doc.add_paragraph("Vaniyanoor Shiva Subramanaiya Swamy Temple...")
    doc.save(str(file_path))
    return file_path


@pytest.fixture
def sample_docx_complex(temp_dir):
    """Create a more complex sample .docx file with formatting."""
    file_path = temp_dir / "sample_complex.docx"
    doc = Document()
    
    # Title
    title = doc.add_paragraph("COURT CASES")
    title.runs[0].bold = True
    
    # Temple name
    temple = doc.add_paragraph("1.VANIYANNUR SHIVA SUBRAMANYA SWAMI TEMPLE")
    temple.runs[0].bold = True
    
    # History section
    doc.add_paragraph("History :")
    doc.add_paragraph("Vaniyanoor Shiva Subramanaiya Swamy Temple situated in Cheriyamundam Village...")
    
    # Case section
    doc.add_paragraph("CASES")
    doc.add_paragraph("WP(C) 10614/2019- DISPOSED")
    doc.add_paragraph("BENCH :  SINGLE")
    doc.add_paragraph("CORAM : JUSTICE A.MUHAMED MUSTAQUE")
    doc.add_paragraph("COURT : THE HIGH COURT OF KERALA")
    
    doc.save(str(file_path))
    return file_path
