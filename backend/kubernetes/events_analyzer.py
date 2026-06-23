"""
events_analyzer.py
------------------
Reads and summarizes Kubernetes cluster events.

Kubernetes events are the closest thing to a built-in audit log:
they record scheduler decisions, kubelet actions, and controller activity.

Responsibilities:
- Fetch all Warning-type events (or all events and filter).
- Detect key failure signals: FailedScheduling, BackOff, FailedMount, etc.
- Return summarized, deduplicated findings.
"""

import json
from typing import Dict, List, Any, Optional
from collections import defaultdict

from loguru import logger
from kubernetes.kubectl_executor import run_kubectl


# ---------------------------------------------------------------------------
# Event reasons we care about
# ---------------------------------------------------------------------------

CRITICAL_REASONS = {
    "FailedScheduling",
    "FailedMount",
    "FailedPull",
    "ErrImagePull",
    "BackOff",
    "Unhealthy",
    "OOMKilling",
    "NodeNotReady",
    "Evicted",
    "FailedCreate",
    "FailedAttachVolume",
    "FailedMapVolume",
    "NetworkNotReady",
    "DNSConfigForming",
    "FailedPreStopHook",
    "Killing",
    "Preempted",
}

WARNING_TYPE = "Warning"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _summarize_event(event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Extract the fields we care about from a raw Kubernetes event object.
    Returns None for Normal events with non-critical reasons (to reduce noise).
    """
    event_type: str = event.get("type", "Normal")
    reason: str = event.get("reason", "")
    message: str = event.get("message", "")
    count: int = event.get("count", 1)

    metadata = event.get("metadata", {})
    name: str = metadata.get("name", "")
    namespace: str = metadata.get("namespace", "")

    involved_object = event.get("involvedObject", {})
    obj_kind: str = involved_object.get("kind", "")
    obj_name: str = involved_object.get("name", "")

    last_timestamp: str = (
        event.get("lastTimestamp")
        or event.get("eventTime")
        or ""
    )

    # Only keep Warning events OR Normal events with a critical reason
    if event_type != WARNING_TYPE and reason not in CRITICAL_REASONS:
        return None

    return {
        "type": event_type,
        "reason": reason,
        "message": message[:500],   # cap length
        "count": count,
        "namespace": namespace,
        "event_name": name,
        "involved_object_kind": obj_kind,
        "involved_object_name": obj_name,
        "last_timestamp": last_timestamp,
        "is_critical": reason in CRITICAL_REASONS,
    }


def _group_by_reason(events: List[Dict[str, Any]]) -> Dict[str, List[Dict]]:
    """Group summarized events by their reason for easier reading."""
    grouped: Dict[str, List[Dict]] = defaultdict(list)
    for ev in events:
        grouped[ev["reason"]].append(ev)
    return dict(grouped)


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def analyze_events(namespace: Optional[str] = None, context: Optional[str] = None) -> Dict[str, Any]:
    """
    Fetch and analyze Kubernetes events cluster-wide or in a specific namespace.

    Parameters
    ----------
    namespace:
        Target namespace. Pass None to check all namespaces.

    Returns
    -------
    dict with shape:
    {
        "total_events_fetched": int,
        "warning_count": int,
        "critical_count": int,
        "events": [ {...}, ... ],          # filtered & summarized
        "by_reason": { "BackOff": [...] }, # grouped for easy scanning
        "has_critical_events": bool,
        "error": str | None
    }
    """
    logger.info(f"Analyzing events | namespace={namespace or 'all'} | context={context or 'current'}")

    args = ["get", "events", "-o", "json", "--sort-by=.lastTimestamp"]
    if namespace:
        args += ["-n", namespace]
    else:
        args += ["-A"]

    result = run_kubectl(args, context=context)

    if not result.success:
        logger.warning(f"Event analysis failed: {result.error_message}")
        return {
            "total_events_fetched": 0,
            "warning_count": 0,
            "critical_count": 0,
            "events": [],
            "by_reason": {},
            "has_critical_events": False,
            "error": result.error_message,
        }

    try:
        data: Dict = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        logger.error(f"Failed to parse events JSON: {exc}")
        return {
            "total_events_fetched": 0,
            "warning_count": 0,
            "critical_count": 0,
            "events": [],
            "by_reason": {},
            "has_critical_events": False,
            "error": f"Failed to parse kubectl output: {exc}",
        }

    raw_events: List[Dict] = data.get("items", [])
    summarized: List[Dict] = []

    for ev in raw_events:
        summary = _summarize_event(ev)
        if summary:
            summarized.append(summary)

    warning_count = sum(1 for e in summarized if e["type"] == WARNING_TYPE)
    critical_count = sum(1 for e in summarized if e["is_critical"])
    by_reason = _group_by_reason(summarized)

    logger.info(
        f"Event analysis complete | total_raw={len(raw_events)} "
        f"warning={warning_count} critical={critical_count}"
    )

    return {
        "total_events_fetched": len(raw_events),
        "warning_count": warning_count,
        "critical_count": critical_count,
        "events": summarized,
        "by_reason": by_reason,
        "has_critical_events": critical_count > 0,
        "error": None,
    }
