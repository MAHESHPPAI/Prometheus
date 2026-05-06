"""
LLM Router for the Parsing Layer.

This module handles LLM-based extraction when rule-based patterns fail.
Uses Google Gemini 2.5 Flash for intelligent field extraction.
"""

import json
import os
from typing import Any, Dict, List, Optional

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False
    genai = None

from core.logging import get_logger

logger = get_logger(__name__)

# System prompt for LLM extraction
SYSTEM_PROMPT = """You are an expert legal document parser specializing in Kerala High Court temple property cases.

Your task is to extract structured information from court case descriptions. You will receive:
1. A paragraph or text block from a case description
2. Context paragraphs (before and after) for better understanding

**Document Context:**
- These are temple property dispute cases from Kerala High Court
- Common case types: WP(C), DBP, OP(C), DBA, SLP
- Temples often have encroachment issues on their properties
- Cases involve Devaswom Boards, devotees, and encroachers

**Your Output:**
Return ONLY a JSON object with the following fields (use null for missing fields):

{
  "case_number": "string | null",
  "status": "PENDING | DISPOSED | UNKNOWN",
  "bench": "SINGLE | DIVISION | UNKNOWN",
  "coram": "string | null",
  "court": "string | null",
  "description": "string | null",
  "petitioner": "string | null",
  "property_extent": "string | null",
  "survey_numbers": "string | null",
  "village": "string | null",
  "district": "string | null"
}

**Rules:**
1. Extract only what is explicitly stated in the text
2. Do not infer or make up information
3. Normalize case numbers to format: "TYPE NUMBER/YEAR"
4. Keep descriptions concise (max 500 characters)
5. For coram, include all judge names mentioned
6. Return ONLY valid JSON, no markdown code blocks, no explanations

**Examples:**

Input: "WP(C) 10614/2019- DISPOSED BENCH : SINGLE CORAM : JUSTICE A.MUHAMED MUSTAQUE COURT : THE HIGH COURT OF KERALA"
Output:
{
  "case_number": "WP(C) 10614/2019",
  "status": "DISPOSED",
  "bench": "SINGLE",
  "coram": "JUSTICE A.MUHAMED MUSTAQUE",
  "court": "THE HIGH COURT OF KERALA",
  "description": null,
  "petitioner": null,
  "property_extent": null,
  "survey_numbers": null,
  "village": null,
  "district": null
}

Input: "The petitioner approached the court to restrain the encroachers from making any construction in the temple property having an extent of 1.98 acres situated in Re.Sy.No.13/15 of Cheriyamundam Village"
Output:
{
  "case_number": null,
  "status": "UNKNOWN",
  "bench": "UNKNOWN",
  "coram": null,
  "court": null,
  "description": "Petitioner seeks to restrain encroachers from construction in temple property",
  "petitioner": null,
  "property_extent": "1.98 acres",
  "survey_numbers": "13/15",
  "village": "Cheriyamundam",
  "district": null
}
"""


class LLMRouter:
    """
    Routes ambiguous paragraphs to Gemini LLM for structured extraction.
    Implements cost-effective usage with context-aware prompting.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-2.5-flash-latest",
        max_tokens: int = 1024,
        temperature: float = 0.0,
    ) -> None:
        """
        Initialize LLM router.

        Args:
            api_key: Google API key. If None, reads from GOOGLE_API_KEY env var
            model: Gemini model to use (gemini-2.5-flash-latest recommended)
            max_tokens: Maximum tokens in response
            temperature: Sampling temperature (0.0 for deterministic)
        """
        if not GEMINI_AVAILABLE:
            logger.warning(
                "llm_router_gemini_not_installed",
                message="google-generativeai package not installed. Install with: pip install google-generativeai",
            )
            self.client = None
        else:
            self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
            if not self.api_key:
                logger.warning(
                    "llm_router_no_api_key",
                    message="GOOGLE_API_KEY not set. LLM extraction will be disabled.",
                )
                self.client = None
            else:
                # Configure Gemini
                genai.configure(api_key=self.api_key)
                self.client = genai.GenerativeModel(
                    model_name=model,
                    generation_config={
                        "temperature": temperature,
                        "max_output_tokens": max_tokens,
                    },
                )

        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

        logger.info(
            "llm_router_initialized",
            model=model,
            enabled=self.client is not None,
            gemini_available=GEMINI_AVAILABLE,
        )

    def is_enabled(self) -> bool:
        """Check if LLM router is enabled (API key configured)."""
        return self.client is not None

    def extract_fields(
        self,
        target_paragraph: str,
        context_before: List[str],
        context_after: List[str],
        trace_id: str,
    ) -> Dict[str, Any]:
        """
        Extract structured fields from paragraph using LLM.

        Args:
            target_paragraph: The paragraph to extract from
            context_before: Up to 2 paragraphs before target
            context_after: Up to 2 paragraphs after target
            trace_id: Trace ID for logging

        Returns:
            Dictionary with extracted fields

        Raises:
            Exception: If LLM call fails
        """
        if not self.is_enabled():
            logger.warning(
                "llm_extraction_skipped_no_api_key",
                trace_id=trace_id,
            )
            return self._empty_response()

        logger_ctx = logger.bind(trace_id=trace_id, stage="llm_extraction")

        try:
            # Build prompt with context
            prompt = self._build_prompt(
                target_paragraph, context_before, context_after
            )

            logger_ctx.info(
                "llm_request_started",
                model=self.model,
                target_length=len(target_paragraph),
            )

            # Call Gemini API
            response = self.client.generate_content(prompt)

            # Extract response text
            response_text = response.text

            logger_ctx.info(
                "llm_response_received",
                response_length=len(response_text),
            )

            # Parse JSON response
            try:
                # Clean response - remove markdown code blocks if present
                response_text = response_text.strip()
                if response_text.startswith("```json"):
                    response_text = response_text[7:]
                if response_text.startswith("```"):
                    response_text = response_text[3:]
                if response_text.endswith("```"):
                    response_text = response_text[:-3]
                response_text = response_text.strip()

                extracted_data = json.loads(response_text)
                logger_ctx.info("llm_extraction_successful")
                return extracted_data

            except json.JSONDecodeError as e:
                logger_ctx.error(
                    "llm_response_invalid_json",
                    error=str(e),
                    response=response_text[:200],
                )
                return self._empty_response()

        except Exception as e:
            logger_ctx.error(
                "llm_extraction_failed",
                error=str(e),
                error_type=type(e).__name__,
            )
            # Return empty response on failure
            return self._empty_response()

    def _build_prompt(
        self,
        target: str,
        context_before: List[str],
        context_after: List[str],
    ) -> str:
        """
        Build complete prompt with system instructions and context.

        Args:
            target: Target paragraph
            context_before: Context paragraphs before
            context_after: Context paragraphs after

        Returns:
            Formatted prompt
        """
        parts = [SYSTEM_PROMPT, ""]

        # Add context before
        if context_before:
            parts.append("**Context (before):**")
            for i, para in enumerate(context_before, 1):
                parts.append(f"[{i}] {para}")
            parts.append("")

        # Add target paragraph
        parts.append("**Target paragraph to extract from:**")
        parts.append(target)
        parts.append("")

        # Add context after
        if context_after:
            parts.append("**Context (after):**")
            for i, para in enumerate(context_after, 1):
                parts.append(f"[{i}] {para}")
            parts.append("")

        parts.append("Extract structured information and return JSON only.")

        return "\n".join(parts)

    def _empty_response(self) -> Dict[str, Any]:
        """Return empty response structure."""
        return {
            "case_number": None,
            "status": "UNKNOWN",
            "bench": "UNKNOWN",
            "coram": None,
            "court": None,
            "description": None,
            "petitioner": None,
            "property_extent": None,
            "survey_numbers": None,
            "village": None,
            "district": None,
        }

    def extract_batch(
        self,
        paragraphs: List[Dict[str, Any]],
        trace_id: str,
    ) -> List[Dict[str, Any]]:
        """
        Extract fields from multiple paragraphs (batch processing).

        Args:
            paragraphs: List of paragraph dicts with 'text', 'context_before', 'context_after'
            trace_id: Trace ID for logging

        Returns:
            List of extracted field dictionaries
        """
        results = []

        for i, para_data in enumerate(paragraphs):
            logger.info(
                "llm_batch_processing",
                trace_id=trace_id,
                index=i + 1,
                total=len(paragraphs),
            )

            extracted = self.extract_fields(
                target_paragraph=para_data["text"],
                context_before=para_data.get("context_before", []),
                context_after=para_data.get("context_after", []),
                trace_id=trace_id,
            )

            results.append(extracted)

        return results
