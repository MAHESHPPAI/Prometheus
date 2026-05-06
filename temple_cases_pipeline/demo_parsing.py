"""
Demo script for the Parsing Layer (Part 2).

This script demonstrates the parsing capabilities with a sample document.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.logging import setup_logging
from core.models import ContentType, ParagraphData, RawDocument
from parsing import DocumentParser


def create_sample_document() -> RawDocument:
    """Create a sample RawDocument for demonstration."""
    paragraphs = [
        # Temple 1
        ParagraphData(
            text="1.VANIYANNUR SHIVA SUBRAMANYA SWAMI TEMPLE",
            style_name="Heading 1",
            paragraph_index=0,
        ),
        ParagraphData(
            text="History :",
            style_name="Normal",
            paragraph_index=1,
        ),
        ParagraphData(
            text="Vaniyanoor Shiva Subramanaiya Swamy Temple situated in Cheriyamundam Village and belongs to the 'Zamorin' of Calicut. The temple is in possession of 1.98 acre of land in Sy.No. 13/15 of Cheriyamundam Village of Malappuram District. The temple was destroyed by Tippu Sultan during his invasion.",
            style_name="Normal",
            paragraph_index=2,
        ),
        ParagraphData(
            text="CASES",
            style_name="Heading 2",
            paragraph_index=3,
        ),
        ParagraphData(
            text="WP(C) 10614/2019- DISPOSED",
            style_name="Normal",
            paragraph_index=4,
        ),
        ParagraphData(
            text="BENCH :  SINGLE",
            style_name="Normal",
            paragraph_index=5,
        ),
        ParagraphData(
            text="CORAM : JUSTICE A.MUHAMED MUSTAQUE",
            style_name="Normal",
            paragraph_index=6,
        ),
        ParagraphData(
            text="COURT : THE HIGH COURT OF KERALA",
            style_name="Normal",
            paragraph_index=7,
        ),
        ParagraphData(
            text="was filed for directing the revenue authorities to issue possession certificate so as to enable the Devaswom to rebuild the temple destroyed by Tippu. This case was disposed of directing the District Collector to enquire with the complaint made by the petitioner. The petitioner is Vaniyannur Shiva Subramaniya Swamy Ksethram Bharath Ksethra Bhoomi Samrakshana Samithi, Reg: No. 11/2017.",
            style_name="Normal",
            paragraph_index=8,
        ),
        ParagraphData(
            text="WP(C)18371/2019- DISPOSED",
            style_name="Normal",
            paragraph_index=9,
        ),
        ParagraphData(
            text="BENCH :  SINGLE",
            style_name="Normal",
            paragraph_index=10,
        ),
        ParagraphData(
            text="CORAM : JUSTICE A.MUHAMED MUSTAQUE",
            style_name="Normal",
            paragraph_index=11,
        ),
        ParagraphData(
            text="COURT : THE HIGH COURT OF KERALA",
            style_name="Normal",
            paragraph_index=12,
        ),
        ParagraphData(
            text="The petitioners approached this Court as the Revenue Authority refused to issue the possession certificate and also challenges the decision of Panchayat issuing stop memo. This case was disposed with a direction to the Tahsildar to take a decision after adverting to the settlement register.",
            style_name="Normal",
            paragraph_index=13,
        ),
        # Temple 2
        ParagraphData(
            text="2.CHERIYAMUNDAM HANUMANKAVU TEMPLE",
            style_name="Heading 1",
            paragraph_index=14,
        ),
        ParagraphData(
            text="HISTORY : The Hanumankavu Temple of Cheriyamundam Devaswom had property having an extent of 22 Cents and in all revenue records the property is recorded as property of Cheriyamundam Devaswom.",
            style_name="Normal",
            paragraph_index=15,
        ),
        ParagraphData(
            text="CASE",
            style_name="Heading 2",
            paragraph_index=16,
        ),
        ParagraphData(
            text="WPC 5213/2019 –DISPOSED",
            style_name="Normal",
            paragraph_index=17,
        ),
        ParagraphData(
            text="BENCH :  SINGLE",
            style_name="Normal",
            paragraph_index=18,
        ),
        ParagraphData(
            text="CORAM: JUSTICE ALEXANDER THOMAS",
            style_name="Normal",
            paragraph_index=19,
        ),
        ParagraphData(
            text="COURT : THE HIGH COURT OF KERALA",
            style_name="Normal",
            paragraph_index=20,
        ),
        ParagraphData(
            text="The case was disposed with an order that status quo as on today shall be maintained by the authorities as regards the mutation of the subject property. The petitioner is Cheriyamundam Hanumankav Temple Committee.",
            style_name="Normal",
            paragraph_index=21,
        ),
    ]

    raw_text = "\n\n".join(p.text for p in paragraphs)

    return RawDocument(
        doc_hash="demo" + "0" * 60,
        filename="demo_document.docx",
        paragraphs=paragraphs,
        raw_text=raw_text,
        content_type=ContentType.PARAGRAPH_BASED,
        trace_id="demo-trace-id",
    )


def main():
    """Run parsing demo."""
    setup_logging()

    print("\n" + "=" * 70)
    print("  PARSING LAYER DEMO")
    print("=" * 70 + "\n")

    # Create sample document
    print("Creating sample document...")
    raw_document = create_sample_document()
    print(f"  Paragraphs: {len(raw_document.paragraphs)}")
    print(f"  Content type: {raw_document.content_type}")

    # Initialize parser
    print("\nInitializing parser...")
    parser = DocumentParser()
    print(f"  LLM enabled: {parser.llm_router.is_enabled()}")

    # Parse document
    print("\nParsing document...")
    result = parser.parse(raw_document)

    # Display results
    print("\n" + "=" * 70)
    print("  PARSING RESULTS")
    print("=" * 70 + "\n")

    print(f"Total temples: {result.total_temples()}")
    print(f"Total cases: {result.total_cases()}")
    print(f"LLM enabled: {result.metadata.get('llm_enabled', False)}")

    # Display each temple
    for temple in result.records:
        print("\n" + "-" * 70)
        print(f"Temple {temple.serial}: {temple.temple_name}")
        print("-" * 70)

        if temple.history:
            print(f"\nHistory:")
            print(f"  {temple.history[:200]}...")

        print(f"\nCases ({len(temple.cases)}):")
        for i, case in enumerate(temple.cases, 1):
            print(f"\n  {i}. {case.case_number}")
            print(f"     Status: {case.status}")
            print(f"     Bench: {case.bench}")
            print(f"     Coram: {case.coram}")
            print(f"     Court: {case.court}")
            print(f"     Confidence: {case.confidence:.2f}")
            print(f"     Source: {case.source}")

            if case.petitioner:
                print(f"     Petitioner: {case.petitioner[:100]}...")

            if case.property_extent:
                print(f"     Property: {case.property_extent}")

            if case.survey_numbers:
                print(f"     Survey Nos: {case.survey_numbers}")

            if case.village:
                print(f"     Village: {case.village}")

            if case.description:
                print(f"     Description: {case.description[:150]}...")

    # Statistics
    print("\n" + "=" * 70)
    print("  STATISTICS")
    print("=" * 70 + "\n")

    rule_based = sum(
        1 for r in result.records for c in r.cases if c.source == "rule_based"
    )
    llm_based = sum(
        1 for r in result.records for c in r.cases if c.source == "llm"
    )

    print(f"Rule-based extractions: {rule_based}")
    print(f"LLM-assisted extractions: {llm_based}")

    avg_confidence = (
        sum(c.confidence for r in result.records for c in r.cases)
        / result.total_cases()
        if result.total_cases() > 0
        else 0
    )
    print(f"Average confidence: {avg_confidence:.2f}")

    print("\n" + "=" * 70)
    print("  DEMO COMPLETE")
    print("=" * 70 + "\n")


if __name__ == "__main__":
    main()
