"""
llm_client.py
-------------
Thin HTTPX client for calling the OpenRouter Chat Completions API.

Design goals:
- Simple and readable — no magic.
- Reads credentials from environment (OPENROUTER_API_KEY, OPENROUTER_MODEL).
- Handles timeouts, HTTP errors, and network failures gracefully.
- Retries on transient failures (5xx, network timeouts) using tenacity.
- Never exposes the API key in logs or error messages.
"""

import time
from typing import List, Dict, Optional, Any

import httpx
from loguru import logger
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)
import logging

from core.config import settings


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_TIMEOUT_SECONDS = 90       # LLM calls can be slow
MAX_RETRY_ATTEMPTS = 3             # 3 total attempts before giving up
MIN_RETRY_WAIT_SECONDS = 2         # initial back-off
MAX_RETRY_WAIT_SECONDS = 10        # maximum back-off


# ---------------------------------------------------------------------------
# Retry policy
# Retry on:  network errors  OR  5xx HTTP errors (transient server issues)
# Do NOT retry on: 4xx (bad request, auth failure) — those need fixing, not retrying
# ---------------------------------------------------------------------------

class _RetryableError(Exception):
    """Raised internally to trigger a retry."""
    pass


def _make_retry_decorator():
    """Build a tenacity retry decorator with exponential back-off."""
    return retry(
        reraise=True,
        stop=stop_after_attempt(MAX_RETRY_ATTEMPTS),
        wait=wait_exponential(
            multiplier=1,
            min=MIN_RETRY_WAIT_SECONDS,
            max=MAX_RETRY_WAIT_SECONDS,
        ),
        retry=retry_if_exception_type(_RetryableError),
        before_sleep=before_sleep_log(
            logging.getLogger("llm_client"), logging.WARNING
        ),
    )


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def call_openrouter(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    temperature: float = 0.2,
    max_tokens: int = 2000,
) -> str:
    """
    Send a chat completion request to OpenRouter and return the assistant's
    reply as a plain string.

    Parameters
    ----------
    messages:
        List of ``{"role": ..., "content": ...}`` dicts (system + user).
    model:
        OpenRouter model ID to use (e.g. ``"openai/gpt-4o"``).
        Falls back to ``settings.OPENROUTER_MODEL`` when not provided.
    temperature:
        Sampling temperature (0.0 = deterministic, 1.0 = creative).
        Default is 0.2 for reproducible SRE diagnoses.
    max_tokens:
        Maximum tokens in the LLM response.

    Returns
    -------
    str
        The assistant message content.

    Raises
    ------
    RuntimeError
        When the API key is missing, the model returns no content, or all
        retries are exhausted.
    """
    api_key = settings.OPENROUTER_API_KEY
    if not api_key:
        raise RuntimeError(
            "OPENROUTER_API_KEY is not set. "
            "Add it to your .env file before calling the AI agent."
        )

    chosen_model = model or settings.OPENROUTER_MODEL
    logger.info(f"Calling OpenRouter | model={chosen_model} | messages={len(messages)}")

    @_make_retry_decorator()
    def _send_request() -> str:
        start = time.monotonic()
        try:
            with httpx.Client(timeout=DEFAULT_TIMEOUT_SECONDS) as client:
                response = client.post(
                    OPENROUTER_API_URL,
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "https://ai-kubernetes-agent.app",
                        "X-Title": "AI Kubernetes Troubleshooting Agent",
                    },
                    json={
                        "model": chosen_model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                )

            duration_ms = (time.monotonic() - start) * 1000
            logger.debug(
                f"OpenRouter responded | status={response.status_code} "
                f"duration={duration_ms:.0f}ms"
            )

            # 5xx → transient, worth retrying
            if response.status_code >= 500:
                logger.warning(
                    f"OpenRouter returned {response.status_code} — will retry"
                )
                raise _RetryableError(
                    f"OpenRouter server error: {response.status_code}"
                )

            # 4xx → client error, no point retrying
            if response.status_code >= 400:
                body = response.text[:500]
                raise RuntimeError(
                    f"OpenRouter client error {response.status_code}: {body}"
                )

            # Parse JSON
            data: Dict[str, Any] = response.json()
            choices = data.get("choices", [])
            if not choices:
                raise RuntimeError(
                    "OpenRouter returned an empty choices array. "
                    "The model may have refused to respond."
                )

            content: Optional[str] = choices[0].get("message", {}).get("content")
            if not content:
                raise RuntimeError(
                    "OpenRouter response contained no content. "
                    "Check the model ID and your API key quota."
                )

            logger.info(
                f"OpenRouter call successful | "
                f"model={chosen_model} | "
                f"tokens_used={data.get('usage', {}).get('total_tokens', 'unknown')}"
            )
            return content.strip()

        except httpx.TimeoutException:
            duration_ms = (time.monotonic() - start) * 1000
            logger.warning(
                f"OpenRouter request timed out after {duration_ms:.0f}ms — will retry"
            )
            raise _RetryableError("OpenRouter request timed out")

        except httpx.NetworkError as exc:
            logger.warning(f"Network error calling OpenRouter — will retry: {exc}")
            raise _RetryableError(f"Network error: {exc}")

        except _RetryableError:
            raise  # Let tenacity handle it

        except RuntimeError:
            raise  # Non-retryable, bubble up

        except Exception as exc:
            logger.error(f"Unexpected error calling OpenRouter: {exc}", exc_info=True)
            raise RuntimeError(f"Unexpected LLM client error: {exc}") from exc

    return _send_request()
