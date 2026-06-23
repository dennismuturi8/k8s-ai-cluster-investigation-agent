"""
kubectl_executor.py
-------------------
A safe, reusable wrapper for running kubectl commands via Python subprocess.

Design goals:
- Never raise unhandled exceptions — always return a structured result.
- Capture stdout, stderr, exit code, and execution time.
- Support timeout so the investigation never hangs indefinitely.
- Log every command at DEBUG level; errors at WARNING level.
"""

import subprocess
import shutil
import time
from typing import List, Optional
from dataclasses import dataclass, field

from loguru import logger


# ---------------------------------------------------------------------------
# Data model for kubectl command results
# ---------------------------------------------------------------------------

@dataclass
class KubectlResult:
    """Structured output from a single kubectl invocation."""

    command: str               # Full command string (for logging / debugging)
    success: bool              # True when exit code == 0
    stdout: str                # Raw stdout text
    stderr: str                # Raw stderr text (non-empty on errors/warnings)
    exit_code: int             # Process exit code
    duration_ms: float         # Wall-clock time in milliseconds
    error_message: str = ""    # Human-readable error summary (populated on failure)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

_KUBECTL_AVAILABLE: Optional[bool] = None  # cached check


def _kubectl_exists() -> bool:
    """Return True if kubectl is on PATH. Cached after first check."""
    global _KUBECTL_AVAILABLE
    if _KUBECTL_AVAILABLE is None:
        _KUBECTL_AVAILABLE = shutil.which("kubectl") is not None
        if not _KUBECTL_AVAILABLE:
            logger.warning(
                "kubectl not found on PATH. "
                "All kubectl commands will return a not-available error."
            )
    return _KUBECTL_AVAILABLE


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def run_kubectl(
    args: List[str],
    timeout_seconds: int = 30,
    kubeconfig: Optional[str] = None,
    context: Optional[str] = None,
) -> KubectlResult:
    """
    Execute a kubectl command and return a KubectlResult.

    Parameters
    ----------
    args:
        List of arguments *after* 'kubectl'.
        Example: ["get", "pods", "-A", "-o", "json"]
    timeout_seconds:
        Maximum seconds to wait before terminating the command (default 30).
    kubeconfig:
        Optional path to a kubeconfig file. When supplied, sets --kubeconfig flag.
    context:
        Optional kubeconfig context name. When supplied, sets --context flag.
        Use this to target a specific cluster without switching the active context.

    Returns
    -------
    KubectlResult
        Always returns a result — never raises.

    Usage
    -----
    >>> result = run_kubectl(["get", "pods", "-A"])
    >>> if result.success:
    ...     print(result.stdout)
    """
    # Build the full command list
    cmd: List[str] = ["kubectl"]
    if kubeconfig:
        cmd += ["--kubeconfig", kubeconfig]
    if context:
        cmd += ["--context", context]
    cmd += args

    command_str = " ".join(cmd)
    logger.debug(f"Running kubectl command: {command_str}")

    # Guard: kubectl must be available
    if not _kubectl_exists():
        return KubectlResult(
            command=command_str,
            success=False,
            stdout="",
            stderr="kubectl not found on PATH",
            exit_code=-1,
            duration_ms=0.0,
            error_message=(
                "kubectl is not installed or not available on PATH. "
                "Please install kubectl and make sure it is accessible."
            ),
        )

    # Execute
    start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_seconds,
        )
        duration_ms = (time.monotonic() - start) * 1000
        success = proc.returncode == 0

        if not success:
            logger.warning(
                f"kubectl command failed [exit={proc.returncode}]: {command_str} | "
                f"stderr: {proc.stderr.strip()[:300]}"
            )

        return KubectlResult(
            command=command_str,
            success=success,
            stdout=proc.stdout,
            stderr=proc.stderr,
            exit_code=proc.returncode,
            duration_ms=duration_ms,
            error_message=proc.stderr.strip() if not success else "",
        )

    except subprocess.TimeoutExpired:
        duration_ms = (time.monotonic() - start) * 1000
        logger.error(f"kubectl command timed out after {timeout_seconds}s: {command_str}")
        return KubectlResult(
            command=command_str,
            success=False,
            stdout="",
            stderr="",
            exit_code=-1,
            duration_ms=duration_ms,
            error_message=f"Command timed out after {timeout_seconds} seconds.",
        )

    except Exception as exc:
        duration_ms = (time.monotonic() - start) * 1000
        logger.error(f"Unexpected error running kubectl: {command_str} | {exc}")
        return KubectlResult(
            command=command_str,
            success=False,
            stdout="",
            stderr=str(exc),
            exit_code=-1,
            duration_ms=duration_ms,
            error_message=f"Unexpected error: {exc}",
        )
