"""
Parsing Layer for the Temple Cases Pipeline.

This module implements Part 2 of the architecture:
- Rule-based extraction using regex patterns
- LLM fallback for ambiguous content
- Hybrid parsing strategy for optimal accuracy and cost
"""

from parsing.parser import DocumentParser

__all__ = ["DocumentParser"]
