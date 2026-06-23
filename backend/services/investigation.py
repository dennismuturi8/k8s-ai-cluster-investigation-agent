"""
investigation.py
----------------
Investigation Service — orchestrates the full Kubernetes evidence collection.

Flow:
    1. inspect_pods        — which pods are unhealthy?
    2. collect_logs        — what are the crash logs saying?
    3. analyze_events      — any cluster-level warnings/errors?
    4. inspect_deployments — any rollout failures?
    5. inspect_network     — any service / endpoint problems?

Returns a single structured payload that captures all evidence.
The AI reasoning layer (Phase 3) will consume this payload.
"""

import asyncio
import time
from typing import Optional, Dict, Any

from loguru import logger

from kubernetes.pod_inspector import inspect_pods
from kubernetes.logs_collector import collect_logs
from kubernetes.events_analyzer import analyze_events
from kubernetes.deployment_inspector import inspect_deployments
from kubernetes.network_inspector import inspect_network


async def run_investigation(namespace: Optional[str] = None, context: Optional[str] = None) -> Dict[str, Any]:
    """
    Orchestrate the full Kubernetes investigation workflow.

    This function runs each inspector in sequence.  The ordering is intentional:
    - Pods first  → we need the problematic pod list before we can fetch logs.
    - Logs second → log fetching depends on the pod list.
    - Events / Deployments / Network can be independent but we keep them ordered
      for predictable, easy-to-follow behaviour.

    Parameters
    ----------
    namespace:
        Kubernetes namespace to investigate. Pass None to inspect all namespaces.

    Returns
    -------
    dict with shape:
    {
        "namespace": str | None,
        "duration_seconds": float,
        "pods": { ... },          # from pod_inspector
        "logs": { ... },          # from logs_collector
        "events": { ... },        # from events_analyzer
        "deployments": { ... },   # from deployment_inspector
        "network": { ... },       # from network_inspector
        "summary": {
            "healthy": bool,
            "issues_found": int,
            "components_with_errors": [ str, ... ]
        }
    }
    """
    logger.info(
        f"=== Investigation started | namespace={namespace or 'all'} | context={context or 'current'} ==="
    )
    start = time.monotonic()

    # -----------------------------------------------------------------------
    # Step 1: Pod inspection
    # -----------------------------------------------------------------------
    logger.info("Step 1/5 — Inspecting pods...")
    pods_data = await asyncio.to_thread(inspect_pods, namespace, context)
    problematic_pods = pods_data.get("problematic_pods", [])
    logger.info(
        f"Step 1 done | problematic_pods={len(problematic_pods)}"
    )

    # -----------------------------------------------------------------------
    # Step 2: Log collection (only for problematic pods)
    # -----------------------------------------------------------------------
    logger.info("Step 2/5 — Collecting logs for problematic pods...")
    if problematic_pods:
        logs_data = await asyncio.to_thread(collect_logs, problematic_pods, context)
    else:
        logger.info("No problematic pods — skipping log collection")
        logs_data = {
            "pods_inspected": 0,
            "logs": {},
            "error": None,
        }
    logger.info(f"Step 2 done | pods_with_logs={logs_data.get('pods_inspected', 0)}")

    # -----------------------------------------------------------------------
    # Step 3: Event analysis
    # -----------------------------------------------------------------------
    logger.info("Step 3/5 — Analyzing cluster events...")
    events_data = await asyncio.to_thread(analyze_events, namespace, context)
    logger.info(
        f"Step 3 done | warning={events_data.get('warning_count', 0)} "
        f"critical={events_data.get('critical_count', 0)}"
    )

    # -----------------------------------------------------------------------
    # Step 4: Deployment inspection
    # -----------------------------------------------------------------------
    logger.info("Step 4/5 — Inspecting deployments...")
    deployments_data = await asyncio.to_thread(inspect_deployments, namespace, context)
    logger.info(
        f"Step 4 done | unhealthy_deployments={deployments_data.get('unhealthy_count', 0)}"
    )

    # -----------------------------------------------------------------------
    # Step 5: Network inspection
    # -----------------------------------------------------------------------
    logger.info("Step 5/5 — Inspecting network (services + endpoints)...")
    network_data = await asyncio.to_thread(inspect_network, namespace, context)
    logger.info(
        f"Step 5 done | services_with_issues={network_data.get('services_with_issues', 0)}"
    )

    # -----------------------------------------------------------------------
    # Build summary
    # -----------------------------------------------------------------------
    components_with_errors: list = []
    issues_found = 0

    if pods_data.get("error"):
        components_with_errors.append("pods")
    elif not pods_data.get("healthy", True):
        issues_found += pods_data.get("problematic_count", 0)

    if logs_data.get("error"):
        components_with_errors.append("logs")

    if events_data.get("error"):
        components_with_errors.append("events")
    else:
        issues_found += events_data.get("critical_count", 0)

    if deployments_data.get("error"):
        components_with_errors.append("deployments")
    else:
        issues_found += deployments_data.get("unhealthy_count", 0)

    if network_data.get("error"):
        components_with_errors.append("network")
    else:
        issues_found += network_data.get("services_with_issues", 0)

    overall_healthy = issues_found == 0 and len(components_with_errors) == 0
    duration = round(time.monotonic() - start, 2)

    logger.info(
        f"=== Investigation complete | duration={duration}s | "
        f"issues={issues_found} | healthy={overall_healthy} ==="
    )

    return {
        "namespace": namespace,
        "duration_seconds": duration,
        "pods": pods_data,
        "logs": logs_data,
        "events": events_data,
        "deployments": deployments_data,
        "network": network_data,
        "summary": {
            "healthy": overall_healthy,
            "issues_found": issues_found,
            "components_with_errors": components_with_errors,
        },
    }
