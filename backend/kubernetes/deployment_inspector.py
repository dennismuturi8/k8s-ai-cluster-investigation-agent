"""
deployment_inspector.py
-----------------------
Inspects Kubernetes Deployment health.

Responsibilities:
- Fetch all deployments in a namespace (or cluster-wide).
- Detect rollout failures, unavailable replicas, bad conditions.
- Return structured findings.
"""

import json
from typing import Dict, List, Any, Optional

from loguru import logger
from kubernetes.kubectl_executor import run_kubectl


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _is_deployment_healthy(deployment: Dict[str, Any]) -> bool:
    """
    A deployment is healthy when:
    - desired replicas == ready replicas
    - no unavailable replicas
    - no failed conditions
    """
    spec_replicas: int = deployment.get("spec", {}).get("replicas", 1)
    status = deployment.get("status", {})
    ready_replicas: int = status.get("readyReplicas", 0)
    unavailable_replicas: int = status.get("unavailableReplicas", 0)

    if unavailable_replicas > 0:
        return False
    if ready_replicas < spec_replicas:
        return False

    # Check deployment conditions
    conditions: List[Dict] = status.get("conditions", [])
    for cond in conditions:
        cond_type = cond.get("type", "")
        cond_status = cond.get("status", "True")
        reason = cond.get("reason", "")

        # Available=False is a clear failure signal
        if cond_type == "Available" and cond_status == "False":
            return False
        # Progressing=False means rollout is stuck / deadline exceeded
        if cond_type == "Progressing" and cond_status == "False":
            return False
        if reason == "ProgressDeadlineExceeded":
            return False

    return True


def _summarize_deployment(dep: Dict[str, Any]) -> Dict[str, Any]:
    """Extract key health data from a raw deployment object."""
    metadata = dep.get("metadata", {})
    name: str = metadata.get("name", "unknown")
    namespace: str = metadata.get("namespace", "unknown")

    spec_replicas: int = dep.get("spec", {}).get("replicas", 1)
    status = dep.get("status", {})
    ready_replicas: int = status.get("readyReplicas", 0)
    available_replicas: int = status.get("availableReplicas", 0)
    unavailable_replicas: int = status.get("unavailableReplicas", 0)

    conditions: List[Dict] = status.get("conditions", [])
    condition_summaries = [
        {
            "type": c.get("type", ""),
            "status": c.get("status", ""),
            "reason": c.get("reason", ""),
            "message": c.get("message", "")[:300],
        }
        for c in conditions
    ]

    healthy = _is_deployment_healthy(dep)

    return {
        "name": name,
        "namespace": namespace,
        "desired_replicas": spec_replicas,
        "ready_replicas": ready_replicas,
        "available_replicas": available_replicas,
        "unavailable_replicas": unavailable_replicas,
        "healthy": healthy,
        "conditions": condition_summaries,
    }


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def inspect_deployments(namespace: Optional[str] = None, context: Optional[str] = None) -> Dict[str, Any]:
    """
    Inspect all Kubernetes deployments and their rollout health.

    Parameters
    ----------
    namespace:
        Target namespace. Pass None to check all namespaces.

    Returns
    -------
    dict with shape:
    {
        "total_deployments": int,
        "healthy_count": int,
        "unhealthy_count": int,
        "unhealthy_deployments": [ {...}, ... ],
        "all_deployments": [ {...}, ... ],
        "error": str | None
    }
    """
    logger.info(f"Inspecting deployments | namespace={namespace or 'all'} | context={context or 'current'}")

    args = ["get", "deployments", "-o", "json"]
    if namespace:
        args += ["-n", namespace]
    else:
        args += ["-A"]

    result = run_kubectl(args, context=context)

    if not result.success:
        logger.warning(f"Deployment inspection failed: {result.error_message}")
        return {
            "total_deployments": 0,
            "healthy_count": 0,
            "unhealthy_count": 0,
            "unhealthy_deployments": [],
            "all_deployments": [],
            "error": result.error_message,
        }

    try:
        data: Dict = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        logger.error(f"Failed to parse deployments JSON: {exc}")
        return {
            "total_deployments": 0,
            "healthy_count": 0,
            "unhealthy_count": 0,
            "unhealthy_deployments": [],
            "all_deployments": [],
            "error": f"Failed to parse kubectl output: {exc}",
        }

    deployments: List[Dict] = data.get("items", [])
    all_deps: List[Dict] = [_summarize_deployment(d) for d in deployments]
    unhealthy: List[Dict] = [d for d in all_deps if not d["healthy"]]

    logger.info(
        f"Deployment inspection complete | total={len(all_deps)} "
        f"unhealthy={len(unhealthy)}"
    )

    return {
        "total_deployments": len(all_deps),
        "healthy_count": len(all_deps) - len(unhealthy),
        "unhealthy_count": len(unhealthy),
        "unhealthy_deployments": unhealthy,
        "all_deployments": all_deps,
        "error": None,
    }
