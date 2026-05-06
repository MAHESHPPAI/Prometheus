"""
Regex patterns for parsing Kerala High Court temple case documents.
Contains all pattern definitions for rule-based extraction.
"""

import re
from typing import Pattern

# ============================================================================
# TEMPLE RECORD BOUNDARIES
# ============================================================================

# Temple serial number and name pattern
# Matches: "1.VANIYANNUR SHIVA SUBRAMANYA SWAMI TEMPLE"
TEMPLE_HEADER_PATTERN: Pattern = re.compile(
    r"^(\d+)\.\s*([A-Z][A-Z\s\-,.'()]+?)(?=\s*$)",
    re.MULTILINE | re.IGNORECASE
)

# History section marker
# Matches: "History :", "HISTORY:", "History:"
HISTORY_MARKER_PATTERN: Pattern = re.compile(
    r"^\s*History\s*:\s*$",
    re.MULTILINE | re.IGNORECASE
)

# Cases section marker
# Matches: "CASES", "CASE", "Cases"
CASES_MARKER_PATTERN: Pattern = re.compile(
    r"^\s*CASES?\s*$",
    re.MULTILINE | re.IGNORECASE
)

# ============================================================================
# CASE NUMBER PATTERNS
# ============================================================================

# Main case number patterns - ordered by specificity
CASE_NUMBER_PATTERNS: list[Pattern] = [
    # WP(C) No.10614/2019
    re.compile(
        r"(?:WP\(C\)|W\.P\.\(C\)|WPC)\s*(?:No\.|NO\.|no\.?)?\s*(\d+)\s*/\s*(\d{4})",
        re.IGNORECASE
    ),
    # W.P.(c)No.7650/2020
    re.compile(
        r"W\.P\.\(c\)\s*(?:No\.|NO\.|no\.?)?\s*(\d+)\s*/\s*(\d{4})",
        re.IGNORECASE
    ),
    # DBP 79/2024
    re.compile(
        r"DBP\s+(?:No\.|NO\.|no\.?)?\s*(\d+)\s*/\s*(\d{4})",
        re.IGNORECASE
    ),
    # OP(C) 2664/2024
    re.compile(
        r"OP\(C\)\s+(?:No\.|NO\.|no\.?)?\s*(\d+)\s*/\s*(\d{4})",
        re.IGNORECASE
    ),
    # SLP No. 52529 of 2024
    re.compile(
        r"SLP\s+(?:No\.|NO\.|no\.?)?\s*(\d+)\s+of\s+(\d{4})",
        re.IGNORECASE
    ),
    # DBA 11/2024
    re.compile(
        r"DBA\s+(?:No\.|NO\.|no\.?)?\s*(\d+)\s*/\s*(\d{4})",
        re.IGNORECASE
    ),
]

# Case number line pattern (to detect start of case block)
CASE_START_PATTERN: Pattern = re.compile(
    r"^(?:WP\(C\)|W\.P\.\(C\)|W\.P\.\(c\)|WPC|DBP|OP\(C\)|SLP|DBA)\s+",
    re.IGNORECASE
)

# ============================================================================
# CASE FIELD PATTERNS
# ============================================================================

# Status patterns
STATUS_PATTERN: Pattern = re.compile(
    r"(?:–|-)?\s*(DISPOSED|PENDING|ONGOING|BEING\s+FILED)",
    re.IGNORECASE
)

# Bench type patterns
BENCH_PATTERN: Pattern = re.compile(
    r"BENCH\s*:\s*(SINGLE|DIVISION)",
    re.IGNORECASE
)

# Coram (judges) pattern
CORAM_PATTERN: Pattern = re.compile(
    r"CORAM\s*:\s*(.+?)(?=\n|$)",
    re.IGNORECASE
)

# Court pattern
COURT_PATTERN: Pattern = re.compile(
    r"COURT\s*:\s*(.+?)(?=\n|$)",
    re.IGNORECASE
)

# Petitioner pattern
PETITIONER_PATTERN: Pattern = re.compile(
    r"(?:The\s+)?petitioner(?:s)?\s+(?:is|are)\s+(.+?)(?:\.|$)",
    re.IGNORECASE
)

# ============================================================================
# PROPERTY AND LOCATION PATTERNS
# ============================================================================

# Property extent patterns
PROPERTY_EXTENT_PATTERN: Pattern = re.compile(
    r"(?:having\s+an?\s+)?extent\s+of\s+([\d.]+\s+(?:acres?|cents?|hectors?))",
    re.IGNORECASE
)

# Survey number patterns
SURVEY_NUMBER_PATTERN: Pattern = re.compile(
    r"(?:Survey|Sy\.?|Re\.?Sy\.?)\s*(?:No\.?|Nos\.?|Number|Numbers)\s*[:\s]*([\d/,\s\-A-Z()]+?)(?=\s+(?:of|in|situated|belonging|village)|$)",
    re.IGNORECASE
)

# Village pattern
VILLAGE_PATTERN: Pattern = re.compile(
    r"(?:of|in)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+[Vv]illage",
    re.IGNORECASE
)

# District pattern
DISTRICT_PATTERN: Pattern = re.compile(
    r"(?:of|in)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)\s+[Dd]istrict",
    re.IGNORECASE
)

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================


def extract_case_number(text: str) -> str | None:
    """
    Extract case number from text using multiple patterns.
    
    Args:
        text: Text to search for case number
        
    Returns:
        Normalized case number or None if not found
    """
    for pattern in CASE_NUMBER_PATTERNS:
        match = pattern.search(text)
        if match:
            # Normalize format to "TYPE(SUBTYPE) NUMBER/YEAR"
            case_num = match.group(1)
            year = match.group(2)
            
            # Extract case type from original text
            case_type = text[match.start():match.start() + 10].strip()
            case_type = re.sub(r'\s+', ' ', case_type)
            
            return f"{case_type} {case_num}/{year}"
    
    return None


def extract_status(text: str) -> str:
    """
    Extract case status from text.
    
    Args:
        text: Text to search for status
        
    Returns:
        Status string (PENDING, DISPOSED, ONGOING, or UNKNOWN)
    """
    match = STATUS_PATTERN.search(text)
    if match:
        status = match.group(1).upper()
        if "BEING FILED" in status:
            return "PENDING"
        return status
    return "UNKNOWN"


def extract_bench_type(text: str) -> str:
    """
    Extract bench type from text.
    
    Args:
        text: Text to search for bench type
        
    Returns:
        Bench type (SINGLE, DIVISION, or UNKNOWN)
    """
    match = BENCH_PATTERN.search(text)
    if match:
        return match.group(1).upper()
    return "UNKNOWN"


def extract_coram(text: str) -> str | None:
    """
    Extract coram (judge names) from text.
    
    Args:
        text: Text to search for coram
        
    Returns:
        Coram string or None if not found
    """
    match = CORAM_PATTERN.search(text)
    if match:
        coram = match.group(1).strip()
        # Clean up common artifacts
        coram = re.sub(r'\s+', ' ', coram)
        return coram
    return None


def extract_court(text: str) -> str:
    """
    Extract court name from text.
    
    Args:
        text: Text to search for court name
        
    Returns:
        Court name or default Kerala High Court
    """
    match = COURT_PATTERN.search(text)
    if match:
        court = match.group(1).strip()
        # Clean up
        court = re.sub(r'\s+', ' ', court)
        return court
    return "THE HIGH COURT OF KERALA"


def extract_petitioner(text: str) -> str | None:
    """
    Extract petitioner information from text.
    
    Args:
        text: Text to search for petitioner
        
    Returns:
        Petitioner string or None if not found
    """
    match = PETITIONER_PATTERN.search(text)
    if match:
        petitioner = match.group(1).strip()
        # Clean up
        petitioner = re.sub(r'\s+', ' ', petitioner)
        return petitioner
    return None


def extract_property_extent(text: str) -> str | None:
    """
    Extract property extent from text.
    
    Args:
        text: Text to search for property extent
        
    Returns:
        Property extent string or None if not found
    """
    match = PROPERTY_EXTENT_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    return None


def extract_survey_numbers(text: str) -> str | None:
    """
    Extract survey numbers from text.
    
    Args:
        text: Text to search for survey numbers
        
    Returns:
        Survey numbers string or None if not found
    """
    match = SURVEY_NUMBER_PATTERN.search(text)
    if match:
        survey_nums = match.group(1).strip()
        # Clean up whitespace
        survey_nums = re.sub(r'\s+', ' ', survey_nums)
        return survey_nums
    return None


def extract_village(text: str) -> str | None:
    """
    Extract village name from text.
    
    Args:
        text: Text to search for village
        
    Returns:
        Village name or None if not found
    """
    match = VILLAGE_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    return None


def extract_district(text: str) -> str | None:
    """
    Extract district name from text.
    
    Args:
        text: Text to search for district
        
    Returns:
        District name or None if not found
    """
    match = DISTRICT_PATTERN.search(text)
    if match:
        return match.group(1).strip()
    return None


def is_case_boundary(text: str) -> bool:
    """
    Check if text marks the start of a new case.
    
    Args:
        text: Text to check
        
    Returns:
        True if text starts a case block
    """
    return bool(CASE_START_PATTERN.match(text.strip()))


def is_temple_header(text: str) -> bool:
    """
    Check if text is a temple header line.
    
    Args:
        text: Text to check
        
    Returns:
        True if text is a temple header
    """
    return bool(TEMPLE_HEADER_PATTERN.match(text.strip()))


def is_history_marker(text: str) -> bool:
    """
    Check if text marks the start of history section.
    
    Args:
        text: Text to check
        
    Returns:
        True if text is a history marker
    """
    return bool(HISTORY_MARKER_PATTERN.match(text.strip()))


def is_cases_marker(text: str) -> bool:
    """
    Check if text marks the start of cases section.
    
    Args:
        text: Text to check
        
    Returns:
        True if text is a cases marker
    """
    return bool(CASES_MARKER_PATTERN.match(text.strip()))
