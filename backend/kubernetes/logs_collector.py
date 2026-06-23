"""
logs_collector.py
-----------------
Fetches and filters logs for unhealthy pods.

Responsibilities:
- Pull the last N lines of logs for each problematic pod.
- Filter lines that are likely to contain actionable failure signals.
- Keep output concise — never return thousands of raw log lines.

Filters are intentionally broad so we catch the most common failure patterns
seen in real Kubernetes incidents.
"""

import re
from typing import Dict, List, Any, Optional

from loguru import logger
from kubernetes.kubectl_executor import run_kubectl


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Max log lines to request from kubectl (keeps requests fast)
MAX_LOG_LINES = 100

# Regex patterns that indicate a meaningful failure in a log line
FAILURE_PATTERNS = [
    re.compile(r"exception", re.IGNORECASE),
    re.compile(r"error", re.IGNORECASE),
    re.compile(r"fatal", re.IGNORECASE),
    re.compile(r"panic", re.IGNORECASE),
    re.compile(r"traceback", re.IGNORECASE),
    re.compile(r"connection refused", re.IGNORECASE),
    re.compile(r"connection timed? ?out", re.IGNORECASE),
    re.compile(r"no such host", re.IGNORECASE),
    re.compile(r"dial tcp", re.IGNORECASE),
    re.compile(r"env.*not (set|found)", re.IGNORECASE),
    re.compile(r"missing.*environment", re.IGNORECASE),
    re.compile(r"failed to (start|connect|load|open|bind)", re.IGNORECASE),
    re.compile(r"oom", re.IGNORECASE),
    re.compile(r"killed", re.IGNORECASE),
    re.compile(r"crash", re.IGNORECASE),
    re.compile(r"signal: (terminated|killed|aborted)", re.IGNORECASE),
    re.compile(r"exit status [1-9]", re.IGNORECASE),
    re.compile(r"cannot (find|open|read|write)", re.IGNORECASE),
    re.compile(r"permission denied", re.IGNORECASE),
    re.compile(r"exec format error", re.IGNORECASE),
    re.compile(r"image.*not.*found", re.IGNORECASE),
    re.compile(r"pull.*image", re.IGNORECASE),
]

# How many filtered lines to keep per pod (cap output size)
MAX_FILTERED_LINES = 30


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _filter_log_lines(raw_log: str) -> List[str]:
    """Return only lines that match at least one failure pattern."""
    filtered: List[str] = []
    for line in raw_log.splitlines():
        line_stripped = line.strip()
        if not line_stripped:
            continue
        for pattern in FAILURE_PATTERNS:
            if pattern.search(line_stripped):
                filtered.append(line_stripped)
                break  # avoid duplicating the same line for multiple matches
    return filtered[:MAX_FILTERED_LINES]


def _fetch_pod_logs(
    name: str,
    namespace: str,
    previous: bool = False,
    context: Optional[str] = None,
) -> str:
    """
    Run kubectl logs for a single pod.

    Tries --previous first for crashed pods, falls back to current logs.
    """
    args = [
        "logs",
        name,
        "-n", namespace,
        f"--tail={MAX_LOG_LINES}",
    ]
    if previous:
        args.append("--previous")

    result = run_kubectl(args, context=context)
    if result.success and result.stdout.strip():
        return result.stdout

    # If --previous failed (e.g. pod is Pending), return the error message
    if not result.success:
        return result.error_message or result.stderr

    return ""


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def collect_logs(
    problematic_pods: List[Dict[str, Any]],
    context: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Collect and filter logs for a list of problematic pods.

    Parameters
    ----------
    problematic_pods:
        List of pod dicts as returned by pod_inspector.inspect_pods()
        Each must have keys: "name", "namespace", "status".

    Returns
    -------
    dict with shape:
    {
        "pods_inspected": int,
        "logs": {
            "<namespace>/<pod-name>": {
                "raw_lines_fetched": int,
                "filtered_lines": [ str, ... ],
                "has_failures": bool,
                "status": str,
                "error": str | None
            },
            ...
        },
        "error": str | None
    }
    """
    logger.info(f"Collecting logs for {len(problematic_pods)} problematic pod(s)")

    pod_logs: Dict[str, Any] = {}

    for pod in problematic_pods:
        name: str = pod.get("name", "unknown")
        namespace: str = pod.get("namespace", "default")
        status: str = pod.get("status", "Unknown")
        key = f"{namespace}/{name}"

        logger.debug(f"Fetching logs for pod {key} [status={status}]")

        # For crashed/restarting pods, grab the previous container's logs
        # which often contain the crash reason
        is_crashed = status in ("CrashLoopBackOff", "Error", "OOMKilled")

        raw_log = ""
        fetch_error: Optional[str] = None

        if is_crashed:
            # Try previous container first
            raw_log = _fetch_pod_logs(name, namespace, previous=True, context=context)
            if not raw_log:
                # Fall back to current container
                raw_log = _fetch_pod_logs(name, namespace, previous=False, context=context)
        else:
            raw_log = _fetch_pod_logs(name, namespace, previous=False, context=context)

        # If we got an error message back instead of logs
        if not raw_log or raw_log.startswith("Command") or "error" in raw_log.lower()[:50]:
            fetch_error = raw_log or "No logs available"
            raw_log = ""

        filtered = _filter_log_lines(raw_log) if raw_log else []

        pod_logs[key] = {
            "raw_lines_fetched": len(raw_log.splitlines()) if raw_log else 0,
            "filtered_lines": filtered,
            "has_failures": len(filtered) > 0,
            "status": status,
            "error": fetch_error,
        }

        logger.debug(
            f"Logs for {key}: fetched={pod_logs[key]['raw_lines_fetched']} "
            f"filtered={len(filtered)}"
        )

    logger.info(f"Log collection complete for {len(pod_logs)} pod(s)")

    return {
        "pods_inspected": len(pod_logs),
        "logs": pod_logs,
        "error": None,
    }
