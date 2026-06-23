"""
response_parser.py
------------------
Parses the LLM's plain-text response into a structured diagnosis dict.

The LLM is instructed to respond using labelled sections (ROOT_CAUSE:,
EXPLANATION:, etc.).  This parser extracts each section by scanning for
the known labels.

Design goals:
- Resilient: never crashes on malformed LLM output.
- Simple: no regex magic where simple string scanning works.
- Beginner-friendly: every step is easy to follow.
"""

import re
from typing import Dict, Any, List

from loguru import logger


# ---------------------------------------------------------------------------
# Section labels that the LLM is instructed to include (see SYSTEM_PROMPT)
# ---------------------------------------------------------------------------

SECTION_LABELS = [
    "ROOT_CAUSE",
    "EXPLANATION",
    "SUGGESTED_FIX",
    "KUBECTL_COMMANDS",
    "PREVENTION",
    "CONFIDENCE",
    "CONFIDENCE_REASON",
]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _extract_sections(text: str) -> Dict[str, str]:
    """
    Split the LLM response into a {label: content} dict.

    Strategy:
    1. Scan line-by-line for lines that start with a known label followed by
       a colon (e.g. ``ROOT_CAUSE: ...``).
    2. Everything between one label and the next becomes that section's content.
    """
    sections: Dict[str, str] = {}
    current_label: str = ""
    current_lines: List[str] = []

    for line in text.splitlines():
        # Check if this line starts a new section
        matched_label = None
        for label in SECTION_LABELS:
            # Match "LABEL:" at the start of a line (case-insensitive)
            if re.match(rf"^\s*{label}\s*:", line, re.IGNORECASE):
                matched_label = label
                break

        if matched_label:
            # Save the previous section
            if current_label:
                sections[current_label] = "\n".join(current_lines).strip()
            # Start a new section — grab inline content after the colon
            current_label = matched_label
            inline = re.sub(rf"^\s*{matched_label}\s*:\s*", "", line, flags=re.IGNORECASE)
            current_lines = [inline] if inline.strip() else []
        else:
            if current_label:
                current_lines.append(line)

    # Save the last section
    if current_label:
        sections[current_label] = "\n".join(current_lines).strip()

    return sections


def _parse_confidence(raw: str) -> int:
    """
    Extract an integer 0-100 from the confidence string.

    The LLM is asked for a plain integer, but it sometimes adds text like
    "92%" or "Confidence: 85". We grab the first number we find.
    """
    numbers = re.findall(r"\d+", raw)
    if not numbers:
        return 50  # default when parsing fails

    value = int(numbers[0])
    # Clamp to valid range
    return max(0, min(100, value))


def _parse_kubectl_commands(raw: str) -> List[str]:
    """
    Split the KUBECTL_COMMANDS section into a list of individual commands.
    Filters out blank lines and lines that are clearly not kubectl commands.
    """
    commands: List[str] = []
    for line in raw.splitlines():
        line = line.strip()
        # Keep lines that look like actual kubectl invocations
        if line and (line.startswith("kubectl") or line.startswith("#")):
            commands.append(line)
    return commands


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def parse_llm_response(raw_text: str) -> Dict[str, Any]:
    """
    Parse the raw LLM output into a structured diagnosis dictionary.

    Parameters
    ----------
    raw_text:
        The plain-text response from the LLM.

    Returns
    -------
    dict with keys:
        root_cause          str   — one-sentence root cause
        explanation         str   — 2-4 sentence explanation
        fix                 str   — step-by-step fix description
        kubectl_commands    list  — list of runnable kubectl strings
        prevention          str   — prevention recommendation
        confidence          int   — 0-100 confidence score
        confidence_reason   str   — why this confidence was assigned
        raw_response        str   — original LLM text (for debugging)
    """
    if not raw_text or not raw_text.strip():
        logger.warning("LLM returned empty response — using fallback diagnosis")
        return _fallback_diagnosis("LLM returned an empty response.")

    logger.debug(f"Parsing LLM response ({len(raw_text)} chars)")

    try:
        sections = _extract_sections(raw_text)

        root_cause = sections.get("ROOT_CAUSE", "").strip()
        explanation = sections.get("EXPLANATION", "").strip()
        fix = sections.get("SUGGESTED_FIX", "").strip()
        kubectl_raw = sections.get("KUBECTL_COMMANDS", "").strip()
        prevention = sections.get("PREVENTION", "").strip()
        confidence_raw = sections.get("CONFIDENCE", "50").strip()
        confidence_reason = sections.get("CONFIDENCE_REASON", "").strip()

        kubectl_commands = _parse_kubectl_commands(kubectl_raw)
        confidence = _parse_confidence(confidence_raw)

        # Validate we got something useful
        if not root_cause:
            logger.warning(
                "LLM response did not contain a ROOT_CAUSE section. "
                "Storing raw response."
            )
            root_cause = (
                "Could not extract root cause from LLM response. "
                "See raw_response for full output."
            )

        result = {
            "root_cause": root_cause,
            "explanation": explanation,
            "fix": fix,
            "kubectl_commands": kubectl_commands,
            "prevention": prevention,
            "confidence": confidence,
            "confidence_reason": confidence_reason,
            "raw_response": raw_text,
        }

        logger.info(
            f"Response parsed | root_cause_len={len(root_cause)} "
            f"confidence={confidence}% "
            f"kubectl_commands={len(kubectl_commands)}"
        )
        return result

    except Exception as exc:
        logger.error(f"Failed to parse LLM response: {exc}", exc_info=True)
        return _fallback_diagnosis(
            f"Response parsing failed: {exc}",
            raw_response=raw_text,
        )


def _fallback_diagnosis(reason: str, raw_response: str = "") -> Dict[str, Any]:
    """Return a safe fallback when parsing fails completely."""
    return {
        "root_cause": f"Diagnosis unavailable: {reason}",
        "explanation": (
            "The AI agent was unable to produce a structured diagnosis. "
            "This could be due to an LLM configuration issue, an empty response, "
            "or a parsing error. Check the raw_response field for details."
        ),
        "fix": "Check backend logs for more information.",
        "kubectl_commands": [],
        "prevention": "",
        "confidence": 0,
        "confidence_reason": "Confidence is 0 because diagnosis failed.",
        "raw_response": raw_response,
    }
