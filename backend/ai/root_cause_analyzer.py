"""
root_cause_analyzer.py
-----------------------
The top-level AI agent orchestrator.

Wires together:
  prompt_builder  →  llm_client  →  response_parser

Flow:
  1. Receive the investigation payload (from kubernetes investigation layer).
  2. Build a structured prompt via prompt_builder.
  3. Call OpenRouter via llm_client.
  4. Parse the response via response_parser.
  5. Return a clean diagnosis dict.

This is the only module the rest of the application needs to import
when it wants AI-powered root cause analysis.
"""

import time
from typing import Any, Dict, Optional

from loguru import logger

from ai.prompt_builder import SYSTEM_PROMPT, build_investigation_prompt
from ai.llm_client import call_openrouter
from ai.response_parser import parse_llm_response


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

async def analyze_investigation(
    investigation: Dict[str, Any],
    namespace: Optional[str] = None,
    context: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run the full AI reasoning pipeline on a Kubernetes investigation payload.

    Parameters
    ----------
    investigation:
        Structured evidence dict returned by ``run_investigation()``.
        Expected keys: pods, logs, events, deployments, network, summary.
    namespace:
        Namespace that was investigated (used for prompt context).

    Returns
    -------
    dict with keys:
        root_cause          str   — one-sentence root cause
        explanation         str   — detailed explanation
        fix                 str   — step-by-step fix
        kubectl_commands    list  — runnable kubectl commands
        prevention          str   — prevention recommendation
        confidence          int   — 0-100 confidence score
        confidence_reason   str   — explanation of confidence
        raw_response        str   — raw LLM text (debugging)
        ai_duration_seconds float — time spent waiting for LLM
        error               str|None — populated if AI call failed

    Notes
    -----
    This function is async so it can be awaited from FastAPI route handlers.
    The actual HTTP call to OpenRouter is synchronous (HTTPX sync client)
    and is run in a thread pool via asyncio.to_thread to avoid blocking the
    event loop.
    """
    import asyncio

    logger.info("=== AI Agent: starting root cause analysis ===")
    start = time.monotonic()

    # ------------------------------------------------------------------
    # Step 1: Build the prompt
    # ------------------------------------------------------------------
    try:
        user_prompt = build_investigation_prompt(investigation, namespace=namespace)
        logger.debug(f"Prompt built | length={len(user_prompt)} chars")
    except Exception as exc:
        logger.error(f"Prompt builder failed: {exc}", exc_info=True)
        return _error_diagnosis(
            f"Failed to build prompt: {exc}",
            duration=time.monotonic() - start,
        )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]

    # ------------------------------------------------------------------
    # Step 2: Call the LLM (in a thread to avoid blocking the event loop)
    # ------------------------------------------------------------------
    try:
        logger.info("Sending prompt to OpenRouter...")
        raw_response: str = await asyncio.to_thread(call_openrouter, messages)
        logger.info(
            f"LLM response received | length={len(raw_response)} chars"
        )
    except RuntimeError as exc:
        # Known, human-readable errors from llm_client
        logger.error(f"LLM call failed: {exc}")
        return _error_diagnosis(str(exc), duration=time.monotonic() - start)
    except Exception as exc:
        logger.error(f"Unexpected LLM error: {exc}", exc_info=True)
        return _error_diagnosis(
            f"Unexpected error during LLM call: {exc}",
            duration=time.monotonic() - start,
        )

    # ------------------------------------------------------------------
    # Step 3: Parse the structured response
    # ------------------------------------------------------------------
    try:
        diagnosis = parse_llm_response(raw_response)
    except Exception as exc:
        logger.error(f"Response parser failed: {exc}", exc_info=True)
        diagnosis = {
            "root_cause": "Response parsing failed.",
            "explanation": str(exc),
            "fix": "Check backend logs.",
            "kubectl_commands": [],
            "prevention": "",
            "confidence": 0,
            "confidence_reason": "Parsing error.",
            "raw_response": raw_response,
        }

    # ------------------------------------------------------------------
    # Attach timing metadata and return
    # ------------------------------------------------------------------
    ai_duration = round(time.monotonic() - start, 2)
    diagnosis["ai_duration_seconds"] = ai_duration
    diagnosis["error"] = None

    logger.info(
        f"=== AI Agent complete | "
        f"confidence={diagnosis.get('confidence')}% | "
        f"duration={ai_duration}s ==="
    )

    return diagnosis


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _error_diagnosis(reason: str, duration: float = 0.0) -> Dict[str, Any]:
    """
    Build a safe error diagnosis when the AI pipeline fails entirely.
    This ensures the API always returns a consistent shape.
    """
    return {
        "root_cause": f"AI analysis failed: {reason}",
        "explanation": (
            "The AI agent encountered an error and could not produce a diagnosis. "
            "This is usually due to a missing API key, network issues, or an "
            "unexpected LLM response format. "
            "The Kubernetes investigation data is still available in the "
            "'investigation' field of the response."
        ),
        "fix": "Check the backend logs and ensure OPENROUTER_API_KEY is set correctly.",
        "kubectl_commands": [],
        "prevention": "",
        "confidence": 0,
        "confidence_reason": "AI analysis did not complete.",
        "raw_response": "",
        "ai_duration_seconds": round(duration, 2),
        "error": reason,
    }
