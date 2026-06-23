"""
pod_inspector.py
----------------
Inspects pod health across the cluster.

Responsibilities:
- Get pod status across all namespaces (or a specific one).
- Detect unhealthy pods: CrashLoopBackOff, ImagePullBackOff, Pending,
  Error, OOMKilled, ContainerCreating (stuck), etc.
- Return a clean, structured JSON-serialisable dict.
"""

import json
from typing import Dict, List, Any, Optional

from loguru import logger
from kubernetes.kubectl_executor import run_kubectl


# Pod states that indicate a problem
UNHEALTHY_STATES = {
    "CrashLoopBackOff",
    "ImagePullBackOff",
    "ErrImagePull",
    "Error",
    "OOMKilled",
    "Pending",
    "ContainerCreating",
    "Terminating",
    "CreateContainerConfigError",
    "InvalidImageName",
    "RunContainerError",
}


def _parse_pod_status(pod: Dict[str, Any]) -> str:
    """
    Extract the human-readable status reason from a pod object.

    Mimics what `kubectl get pods` shows in the STATUS column:
    - Checks container waiting reasons first (CrashLoopBackOff, etc.)
    - Falls back to pod phase (Running, Pending, Failed, Succeeded)
    """
    # Check container statuses for waiting/terminated reasons
    container_statuses: List[Dict] = (
        pod.get("status", {}).get("containerStatuses", [])
        or pod.get("status", {}).get("initContainerStatuses", [])
    )
    for cs in container_statuses:
        state = cs.get("state", {})

        waiting = state.get("waiting", {})
        if waiting:
            reason = waiting.get("reason", "")
            if reason:
                return reason

        terminated = state.get("terminated", {})
        if terminated:
            reason = terminated.get("reason", "")
            if reason:
                return reason

    # Fall back to pod phase
    phase: str = pod.get("status", {}).get("phase", "Unknown")
    return phase


def _pod_is_healthy(status: str) -> bool:
    """Return True when status indicates the pod is fine."""
    return status not in UNHEALTHY_STATES and status == "Running"


def inspect_pods(namespace: Optional[str] = None, context: Optional[str] = None) -> Dict[str, Any]:
    """
    Inspect pod health cluster-wide (or in a specific namespace).

    Parameters
    ----------
    namespace:
        Target namespace. Pass None or omit to check all namespaces (-A).

    Returns
    -------
    dict with shape:
    {
        "healthy": bool,
        "total_pods": int,
        "healthy_count": int,
        "problematic_count": int,
        "problematic_pods": [ {"name": ..., "namespace": ..., "status": ...}, ... ],
        "all_pods": [ {"name": ..., "namespace": ..., "status": ..., "node": ...}, ... ],
        "error": str | None   # populated when kubectl fails
    }
    """
    logger.info(f"Inspecting pods | namespace={namespace or 'all'} | context={context or 'current'}")

    # Build kubectl args
    args = ["get", "pods", "-o", "json"]
    if namespace:
        args += ["-n", namespace]
    else:
        args += ["-A"]

    result = run_kubectl(args, context=context)

    # Handle kubectl failure
    if not result.success:
        logger.warning(f"Pod inspection failed: {result.error_message}")
        return {
            "healthy": False,
            "total_pods": 0,
            "healthy_count": 0,
            "problematic_count": 0,
            "problematic_pods": [],
            "all_pods": [],
            "error": result.error_message,
        }

    # Parse JSON output
    try:
        data: Dict = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        logger.error(f"Failed to parse pod JSON output: {exc}")
        return {
            "healthy": False,
            "total_pods": 0,
            "healthy_count": 0,
            "problematic_count": 0,
            "problematic_pods": [],
            "all_pods": [],
            "error": f"Failed to parse kubectl output: {exc}",
        }

    pods: List[Dict] = data.get("items", [])
    all_pods: List[Dict] = []
    problematic_pods: List[Dict] = []

    for pod in pods:
        metadata = pod.get("metadata", {})
        name = metadata.get("name", "unknown")
        ns = metadata.get("namespace", "unknown")
        node = pod.get("spec", {}).get("nodeName", "unscheduled")
        status = _parse_pod_status(pod)

        pod_summary = {
            "name": name,
            "namespace": ns,
            "status": status,
            "node": node,
        }
        all_pods.append(pod_summary)

        if not _pod_is_healthy(status):
            problematic_pods.append({
                "name": name,
                "namespace": ns,
                "status": status,
            })
            logger.debug(f"Problematic pod detected: {ns}/{name} [{status}]")

    healthy = len(problematic_pods) == 0
    logger.info(
        f"Pod inspection complete | total={len(all_pods)} "
        f"problematic={len(problematic_pods)}"
    )

    return {
        "healthy": healthy,
        "total_pods": len(all_pods),
        "healthy_count": len(all_pods) - len(problematic_pods),
        "problematic_count": len(problematic_pods),
        "problematic_pods": problematic_pods,
        "all_pods": all_pods,
        "error": None,
    }
