"""
Tests for the Parsing Layer (Part 2).
"""

import pytest

from core.models import ContentType, ParagraphData, RawDocument
from parsing import DocumentParser
from parsing import patterns
from parsing.llm_router import LLMRouter


class TestPatterns:
    """Test regex patterns for extraction."""

    def test_temple_boundary_detection(self):
        """Test temple name boundary detection."""
        text = "1.VANIYANNUR SHIVA SUBRAMANYA SWAMI TEMPLE"
        match = patterns.TEMPLE_BOUNDARY.match(text)
        assert match is not None
        assert match.group(1) == "1"
        assert "VANIYANNUR" in match.group(2)

    def test_case_number_extraction(self):
        """Test case number extraction."""
        test_cases = [
            ("WP(C) 10614/2019- DISPOSED", "WP(C) 10614/2019"),
            ("W.P.(c)No.7650/2020-PENDING", "W.P.(c) 7650/2020"),
            ("DBP 79/2024 - DISPOSED", "DBP 79/2024"),
            ("SLP No. 52529 of 2024", "SLP 52529/2024"),
        ]

        for text, expected in test_cases:
            result = patterns.extract_case_number(text)
            assert result is not None, f"Failed to extract from: {text}"
            # Check that key components are present
            assert any(num in result for num in expected.split())

    def test_status_extraction(self):
        """Test status extraction."""
        assert patterns.extract_status("WP(C) 10614/2019- DISPOSED") == "DISPOSED"
        assert patterns.extract_status("WP(C) 20146/2023 – PENDING") == "PENDING"
        assert patterns.extract_status("Some random text") == "UNKNOWN"

    def test_bench_extraction(self):
        """Test bench type extraction."""
        assert patterns.extract_bench_type("BENCH : SINGLE") == "SINGLE"
        assert patterns.extract_bench_type("BENCH : DIVISION") == "DIVISION"
        assert patterns.extract_bench_type("No bench info") == "UNKNOWN"

    def test_coram_extraction(self):
        """Test coram extraction."""
        text = "CORAM : JUSTICE A.MUHAMED MUSTAQUE"
        coram = patterns.extract_coram(text)
        assert coram is not None
        assert "JUSTICE" in coram
        assert "MUSTAQUE" in coram

    def test_property_extent_extraction(self):
        """Test property extent extraction."""
        text = "property having an extent of 1.98 acres"
        match = patterns.PROPERTY_EXTENT_PATTERN.search(text)
        assert match is not None
        assert "1.98" in match.group(1)
        assert "acres" in match.group(1).lower()


class TestLLMRouter:
    """Test LLM router functionality."""

    def test_llm_router_initialization(self):
        """Test LLM router can be initialized."""
        router = LLMRouter()
        # Should initialize even without API key
        assert router is not None

    def test_llm_router_disabled_without_key(self):
        """Test LLM router is disabled without API key."""
        router = LLMRouter(api_key=None)
        assert not router.is_enabled()

    def test_empty_response_structure(self):
        """Test empty response has correct structure."""
        router = LLMRouter()
        empty = router._empty_response()

        assert "case_number" in empty
        assert "status" in empty
        assert "bench" in empty
        assert empty["status"] == "UNKNOWN"


class TestDocumentParser:
    """Test document parser functionality."""

    def test_parser_initialization(self):
        """Test parser can be initialized."""
        parser = DocumentParser()
        assert parser is not None
        assert parser.llm_router is not None

    def test_parse_simple_document(self):
        """Test parsing a simple document structure."""
        # Create a minimal RawDocument
        paragraphs = [
            ParagraphData(
                text="1.TEST TEMPLE",
                style_name="Normal",
                paragraph_index=0,
            ),
            ParagraphData(
                text="History :",
                style_name="Normal",
                paragraph_index=1,
            ),
            ParagraphData(
                text="This is the temple history.",
                style_name="Normal",
                paragraph_index=2,
            ),
            ParagraphData(
                text="CASES",
                style_name="Normal",
                paragraph_index=3,
            ),
            ParagraphData(
                text="WP(C) 12345/2020 - DISPOSED",
                style_name="Normal",
                paragraph_index=4,
            ),
            ParagraphData(
                text="BENCH : SINGLE",
                style_name="Normal",
                paragraph_index=5,
            ),
            ParagraphData(
                text="CORAM : JUSTICE TEST",
                style_name="Normal",
                paragraph_index=6,
            ),
            ParagraphData(
                text="COURT : THE HIGH COURT OF KERALA",
                style_name="Normal",
                paragraph_index=7,
            ),
            ParagraphData(
                text="This is the case description.",
                style_name="Normal",
                paragraph_index=8,
            ),
        ]

        raw_doc = RawDocument(
            doc_hash="a" * 64,
            filename="test.docx",
            paragraphs=paragraphs,
            raw_text="\n".join(p.text for p in paragraphs),
            content_type=ContentType.PARAGRAPH_BASED,
            trace_id="test-trace-id",
        )

        parser = DocumentParser()
        result = parser.parse(raw_doc)

        # Verify structure
        assert result is not None
        assert result.total_temples() == 1
        assert result.total_cases() == 1

        # Verify temple record
        temple = result.records[0]
        assert temple.serial == 1
        assert "TEST TEMPLE" in temple.temple_name
        assert temple.history is not None
        assert "temple history" in temple.history

        # Verify case record
        case = temple.cases[0]
        assert "12345" in case.case_number
        assert case.status == "DISPOSED"
        assert case.bench == "SINGLE"
        assert case.coram is not None
        assert "JUSTICE TEST" in case.coram

    def test_parse_multiple_temples(self):
        """Test parsing document with multiple temples."""
        paragraphs = [
            ParagraphData(text="1.FIRST TEMPLE", style_name="Normal", paragraph_index=0),
            ParagraphData(text="History :", style_name="Normal", paragraph_index=1),
            ParagraphData(text="First history.", style_name="Normal", paragraph_index=2),
            ParagraphData(text="CASES", style_name="Normal", paragraph_index=3),
            ParagraphData(text="WP(C) 111/2020 - PENDING", style_name="Normal", paragraph_index=4),
            ParagraphData(text="BENCH : SINGLE", style_name="Normal", paragraph_index=5),
            ParagraphData(text="2.SECOND TEMPLE", style_name="Normal", paragraph_index=6),
            ParagraphData(text="History :", style_name="Normal", paragraph_index=7),
            ParagraphData(text="Second history.", style_name="Normal", paragraph_index=8),
            ParagraphData(text="CASES", style_name="Normal", paragraph_index=9),
            ParagraphData(text="WP(C) 222/2021 - DISPOSED", style_name="Normal", paragraph_index=10),
            ParagraphData(text="BENCH : DIVISION", style_name="Normal", paragraph_index=11),
        ]

        raw_doc = RawDocument(
            doc_hash="b" * 64,
            filename="test2.docx",
            paragraphs=paragraphs,
            raw_text="\n".join(p.text for p in paragraphs),
            content_type=ContentType.PARAGRAPH_BASED,
            trace_id="test-trace-id-2",
        )

        parser = DocumentParser()
        result = parser.parse(raw_doc)

        assert result.total_temples() == 2
        assert result.total_cases() == 2

        # Verify first temple
        assert result.records[0].serial == 1
        assert "FIRST TEMPLE" in result.records[0].temple_name
        assert result.records[0].cases[0].status == "PENDING"

        # Verify second temple
        assert result.records[1].serial == 2
        assert "SECOND TEMPLE" in result.records[1].temple_name
        assert result.records[1].cases[0].status == "DISPOSED"

    def test_parse_multiple_cases_per_temple(self):
        """Test parsing temple with multiple cases."""
        paragraphs = [
            ParagraphData(text="1.MULTI CASE TEMPLE", style_name="Normal", paragraph_index=0),
            ParagraphData(text="History :", style_name="Normal", paragraph_index=1),
            ParagraphData(text="Temple history.", style_name="Normal", paragraph_index=2),
            ParagraphData(text="CASES", style_name="Normal", paragraph_index=3),
            ParagraphData(text="WP(C) 111/2020 - PENDING", style_name="Normal", paragraph_index=4),
            ParagraphData(text="BENCH : SINGLE", style_name="Normal", paragraph_index=5),
            ParagraphData(text="First case description.", style_name="Normal", paragraph_index=6),
            ParagraphData(text="WP(C) 222/2021 - DISPOSED", style_name="Normal", paragraph_index=7),
            ParagraphData(text="BENCH : DIVISION", style_name="Normal", paragraph_index=8),
            ParagraphData(text="Second case description.", style_name="Normal", paragraph_index=9),
            ParagraphData(text="DBP 333/2022 - PENDING", style_name="Normal", paragraph_index=10),
            ParagraphData(text="BENCH : SINGLE", style_name="Normal", paragraph_index=11),
        ]

        raw_doc = RawDocument(
            doc_hash="c" * 64,
            filename="test3.docx",
            paragraphs=paragraphs,
            raw_text="\n".join(p.text for p in paragraphs),
            content_type=ContentType.PARAGRAPH_BASED,
            trace_id="test-trace-id-3",
        )

        parser = DocumentParser()
        result = parser.parse(raw_doc)

        assert result.total_temples() == 1
        assert result.total_cases() == 3

        temple = result.records[0]
        assert len(temple.cases) == 3

        # Verify each case
        assert "111" in temple.cases[0].case_number
        assert temple.cases[0].status == "PENDING"

        assert "222" in temple.cases[1].case_number
        assert temple.cases[1].status == "DISPOSED"

        assert "333" in temple.cases[2].case_number
        assert temple.cases[2].status == "PENDING"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
