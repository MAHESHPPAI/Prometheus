"""
Document Parser for the Parsing Layer (Part 2).

Implements hybrid parsing strategy:
1. Rule-based extraction using regex patterns (primary)
2. LLM fallback for ambiguous content (secondary)
3. Confidence scoring based on extraction method
"""

from typing import List, Optional, Tuple

from core.logging import get_logger
from core.models import (
    ExtractionSource,
    ParsedCase,
    RawDocument,
    RawRecordList,
    TempleRecord,
)
from parsing import patterns
from parsing.llm_router import LLMRouter

logger = get_logger(__name__)


class DocumentParser:
    """
    Parses RawDocument objects into structured RawRecordList.
    
    Implements the Parsing Layer (Part 2) of the architecture:
    - Detects temple record boundaries
    - Extracts history sections
    - Identifies and parses individual cases
    - Uses LLM fallback for ambiguous content
    """

    def __init__(self, llm_router: Optional[LLMRouter] = None) -> None:
        """
        Initialize document parser.

        Args:
            llm_router: LLM router instance. If None, creates new one.
        """
        self.llm_router = llm_router or LLMRouter()

    def parse(self, raw_document: RawDocument) -> RawRecordList:
        """
        Parse raw document into structured records.

        Args:
            raw_document: RawDocument from ingestion layer

        Returns:
            RawRecordList with parsed temple records
        """
        trace_id = raw_document.trace_id
        logger_ctx = logger.bind(
            trace_id=trace_id,
            stage="parsing",
            doc_hash=raw_document.doc_hash[:16] + "...",
        )

        logger_ctx.info(
            "parsing_started",
            num_paragraphs=len(raw_document.paragraphs),
        )

        # Extract temple records
        temple_records = self._extract_temple_records(raw_document)

        logger_ctx.info(
            "parsing_completed",
            num_temples=len(temple_records),
            total_cases=sum(len(t.cases) for t in temple_records),
        )

        # Create RawRecordList
        raw_record_list = RawRecordList(
            records=temple_records,
            source_doc_hash=raw_document.doc_hash,
            trace_id=trace_id,
            metadata={
                "source_filename": raw_document.filename,
                "num_temples": len(temple_records),
                "total_cases": sum(len(t.cases) for t in temple_records),
                "llm_enabled": self.llm_router.is_enabled(),
            },
        )

        return raw_record_list

    def _extract_temple_records(
        self, raw_document: RawDocument
    ) -> List[TempleRecord]:
        """
        Extract all temple records from document.

        Args:
            raw_document: RawDocument object

        Returns:
            List of TempleRecord objects
        """
        paragraphs = raw_document.paragraphs
        trace_id = raw_document.trace_id

        temple_records = []
        i = 0

        while i < len(paragraphs):
            para = paragraphs[i]

            # Check if this is a temple boundary
            match = patterns.TEMPLE_HEADER_PATTERN.match(para.text)
            if match:
                serial = int(match.group(1))
                temple_name = match.group(2).strip()

                logger.info(
                    "temple_boundary_detected",
                    trace_id=trace_id,
                    serial=serial,
                    temple_name=temple_name,
                    paragraph_index=i,
                )

                # Extract temple block (history + cases)
                temple_record, next_index = self._extract_temple_block(
                    paragraphs=paragraphs,
                    start_index=i,
                    serial=serial,
                    temple_name=temple_name,
                    trace_id=trace_id,
                )

                temple_records.append(temple_record)
                i = next_index
            else:
                i += 1

        return temple_records

    def _extract_temple_block(
        self,
        paragraphs: List,
        start_index: int,
        serial: int,
        temple_name: str,
        trace_id: str,
    ) -> Tuple[TempleRecord, int]:
        """
        Extract a complete temple block (history + cases).

        Args:
            paragraphs: List of all paragraphs
            start_index: Index where temple block starts
            serial: Temple serial number
            temple_name: Temple name
            trace_id: Trace ID

        Returns:
            Tuple of (TempleRecord, next_index)
        """
        logger_ctx = logger.bind(
            trace_id=trace_id,
            temple_serial=serial,
            temple_name=temple_name,
        )

        # Find history section
        history, history_end_index = self._extract_history(
            paragraphs, start_index + 1, trace_id
        )

        logger_ctx.info(
            "history_extracted",
            history_length=len(history) if history else 0,
            history_end_index=history_end_index,
        )

        # Find cases section
        cases, cases_end_index = self._extract_cases(
            paragraphs, history_end_index, trace_id
        )

        logger_ctx.info(
            "cases_extracted",
            num_cases=len(cases),
            cases_end_index=cases_end_index,
        )

        temple_record = TempleRecord(
            serial=serial,
            temple_name=temple_name,
            history=history,
            cases=cases,
        )

        return temple_record, cases_end_index

    def _extract_history(
        self, paragraphs: List, start_index: int, trace_id: str
    ) -> Tuple[Optional[str], int]:
        """
        Extract history section.

        Args:
            paragraphs: List of all paragraphs
            start_index: Index to start searching
            trace_id: Trace ID

        Returns:
            Tuple of (history_text, next_index)
        """
        history_parts = []
        i = start_index

        # Look for "History :" marker
        while i < len(paragraphs):
            para = paragraphs[i]

            if patterns.HISTORY_MARKER_PATTERN.match(para.text):
                # Found history marker, collect paragraphs until CASES marker
                i += 1
                while i < len(paragraphs):
                    para = paragraphs[i]

                    # Stop at CASES marker or next temple boundary
                    if patterns.CASES_MARKER_PATTERN.match(para.text):
                        break
                    if patterns.TEMPLE_HEADER_PATTERN.match(para.text):
                        break
                    if patterns.is_case_boundary(para.text):
                        break

                    history_parts.append(para.text)
                    i += 1

                break

            # Stop if we hit CASES or next temple
            if patterns.CASES_MARKER_PATTERN.match(para.text):
                break
            if patterns.is_case_boundary(para.text):
                break
            if i > start_index and patterns.TEMPLE_HEADER_PATTERN.match(para.text):
                break

            i += 1

        if history_parts:
            history = " ".join(history_parts).strip()
            return history, i
        else:
            return None, start_index

    def _extract_cases(
        self, paragraphs: List, start_index: int, trace_id: str
    ) -> Tuple[List[ParsedCase], int]:
        """
        Extract all cases from the cases section.

        Args:
            paragraphs: List of all paragraphs
            start_index: Index to start searching
            trace_id: Trace ID

        Returns:
            Tuple of (list of ParsedCase, next_index)
        """
        cases = []
        i = start_index

        # Skip to CASES marker if present
        while i < len(paragraphs):
            para = paragraphs[i]
            if patterns.CASES_MARKER_PATTERN.match(para.text):
                i += 1
                break
            if patterns.is_case_boundary(para.text):
                break
            i += 1

        # Extract individual cases
        while i < len(paragraphs):
            para = paragraphs[i]

            # Stop at next temple boundary
            if patterns.TEMPLE_HEADER_PATTERN.match(para.text):
                break

            # Check if this is a case boundary
            if patterns.is_case_boundary(para.text):
                case, next_index = self._extract_single_case(
                    paragraphs, i, trace_id
                )
                if case:
                    cases.append(case)
                i = next_index
            else:
                i += 1

        return cases, i

    def _extract_single_case(
        self, paragraphs: List, start_index: int, trace_id: str
    ) -> Tuple[Optional[ParsedCase], int]:
        """
        Extract a single case block.

        Args:
            paragraphs: List of all paragraphs
            start_index: Index where case starts
            trace_id: Trace ID

        Returns:
            Tuple of (ParsedCase or None, next_index)
        """
        # Collect all paragraphs for this case
        case_paragraphs = []
        i = start_index

        # First paragraph should contain case number
        case_paragraphs.append(paragraphs[i])
        i += 1

        # Collect paragraphs until next case or temple boundary
        while i < len(paragraphs):
            para = paragraphs[i]

            # Stop at next case or temple
            if patterns.is_case_boundary(para.text):
                break
            if patterns.TEMPLE_HEADER_PATTERN.match(para.text):
                break

            case_paragraphs.append(para)
            i += 1

        # Parse case using rule-based extraction
        case = self._parse_case_block(case_paragraphs, trace_id)

        return case, i

    def _parse_case_block(
        self, case_paragraphs: List, trace_id: str
    ) -> Optional[ParsedCase]:
        """
        Parse a case block using rule-based extraction + LLM fallback.

        Args:
            case_paragraphs: List of paragraphs for this case
            trace_id: Trace ID

        Returns:
            ParsedCase or None if parsing fails
        """
        if not case_paragraphs:
            return None

        # Combine all text for pattern matching
        full_text = "\n".join(p.text for p in case_paragraphs)

        # Extract fields using rule-based patterns
        case_number = patterns.extract_case_number(full_text)
        if not case_number:
            logger.warning(
                "case_number_not_found",
                trace_id=trace_id,
                first_para=case_paragraphs[0].text[:100],
            )
            return None

        status = patterns.extract_status(full_text)
        bench = patterns.extract_bench_type(full_text)
        coram = patterns.extract_coram(full_text)
        court = patterns.extract_court(full_text)
        petitioner = patterns.extract_petitioner(full_text)

        # Extract property details
        property_extent = None
        survey_numbers = None
        village = None
        district = None

        extent_match = patterns.PROPERTY_EXTENT_PATTERN.search(full_text)
        if extent_match:
            property_extent = extent_match.group(1).strip()

        survey_match = patterns.SURVEY_NUMBER_PATTERN.search(full_text)
        if survey_match:
            survey_numbers = survey_match.group(1).strip()

        village_match = patterns.VILLAGE_PATTERN.search(full_text)
        if village_match:
            village = village_match.group(1).strip()

        district_match = patterns.DISTRICT_PATTERN.search(full_text)
        if district_match:
            district = district_match.group(1).strip()

        # Build description from remaining paragraphs
        description_parts = []
        for para in case_paragraphs[1:]:  # Skip first para (has case number)
            # Skip paragraphs that only contain metadata
            if not any(
                [
                    patterns.BENCH_PATTERN.search(para.text),
                    patterns.CORAM_PATTERN.search(para.text),
                    patterns.COURT_PATTERN.search(para.text),
                ]
            ):
                description_parts.append(para.text)

        description = " ".join(description_parts).strip() if description_parts else None

        # Truncate description if too long
        if description and len(description) > 1000:
            description = description[:1000] + "..."

        # Determine confidence and source
        # HIGH confidence if all key fields extracted by rules
        key_fields_found = all([case_number, status != "UNKNOWN", bench != "UNKNOWN"])

        if key_fields_found:
            confidence = 1.0
            source = ExtractionSource.RULE_BASED
        else:
            # Try LLM fallback for missing fields
            if self.llm_router.is_enabled():
                logger.info(
                    "attempting_llm_fallback",
                    trace_id=trace_id,
                    case_number=case_number,
                )

                # Get context paragraphs
                # (In a real implementation, we'd pass the actual paragraph indices)
                llm_result = self.llm_router.extract_fields(
                    target_paragraph=full_text[:500],  # Limit size
                    context_before=[],
                    context_after=[],
                    trace_id=trace_id,
                )

                # Merge LLM results with rule-based results
                if llm_result.get("status") and status == "UNKNOWN":
                    status = llm_result["status"]
                if llm_result.get("bench") and bench == "UNKNOWN":
                    bench = llm_result["bench"]
                if llm_result.get("coram") and not coram:
                    coram = llm_result["coram"]
                if llm_result.get("petitioner") and not petitioner:
                    petitioner = llm_result["petitioner"]

                confidence = 0.7  # MEDIUM confidence
                source = ExtractionSource.LLM
            else:
                confidence = 0.5  # LOW confidence, no LLM available
                source = ExtractionSource.RULE_BASED

        # Create ParsedCase
        parsed_case = ParsedCase(
            case_number=case_number,
            status=status,
            bench=bench,
            coram=coram,
            court=court,
            description=description,
            petitioner=petitioner,
            property_extent=property_extent,
            survey_numbers=survey_numbers,
            village=village,
            district=district,
            confidence=confidence,
            source=source,
        )

        logger.info(
            "case_parsed",
            trace_id=trace_id,
            case_number=case_number,
            status=status,
            confidence=confidence,
            source=source,
        )

        return parsed_case
