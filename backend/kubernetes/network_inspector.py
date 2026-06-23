"""
network_inspector.py
--------------------
Inspects Kubernetes Services and networking health.

Responsibilities:
- List all Services across the cluster.
- Detect missing endpoints (service has no pods backing it).
- Detect selector mismatches (service selector doesn't match any pod labels).
- Detect services with no ClusterIP (headless without endpoints).
- Flag potential DNS / connectivity issues.
"""

import json
from typing import Dict, List, Any, Optional

from loguru import logger
from kubernetes.kubectl_executor import run_kubectl


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_endpoints(namespace: Optional[str] = None, context: Optional[str] = None) -> Dict[str, Any]:
    """
    Fetch all Endpoints objects.
    Returns a dict keyed by "<namespace>/<name>" → endpoint data.
    """
    args = ["get", "endpoints", "-o", "json"]
    if namespace:
        args += ["-n", namespace]
    else:
        args += ["-A"]

    result = run_kubectl(args, context=context)
    if not result.success:
        logger.warning(f"Failed to fetch endpoints: {result.error_message}")
        return {}

    try:
        data: Dict = json.loads(result.stdout)
    except json.JSONDecodeError:
        return {}

    endpoints: Dict[str, Any] = {}
    for ep in data.get("items", []):
        meta = ep.get("metadata", {})
        key = f"{meta.get('namespace', '')}/{meta.get('name', '')}"
        subsets: List = ep.get("subsets", []) or []
        # subsets is empty when no pods back the service
        has_ready_addresses = any(
            subset.get("addresses") for subset in subsets
        )
        endpoints[key] = {
            "has_endpoints": has_ready_addresses,
            "subsets_count": len(subsets),
        }

    return endpoints


def _summarize_service(svc: Dict[str, Any], endpoints: Dict[str, Any]) -> Dict[str, Any]:
    """Extract key networking data from a raw Service object."""
    metadata = svc.get("metadata", {})
    name: str = metadata.get("name", "unknown")
    namespace: str = metadata.get("namespace", "unknown")
    key = f"{namespace}/{name}"

    spec = svc.get("spec", {})
    svc_type: str = spec.get("type", "ClusterIP")
    cluster_ip: str = spec.get("clusterIP", "")
    selector: Dict = spec.get("selector", {}) or {}
    ports: List[Dict] = spec.get("ports", [])

    # Look up endpoint status
    ep_info = endpoints.get(key, {})
    has_endpoints: bool = ep_info.get("has_endpoints", False)

    # Issues
    issues: List[str] = []

    # Kubernetes system services (kube-dns, etc.) skip validation
    is_system = namespace in ("kube-system", "kube-public", "kube-node-lease")

    if not is_system:
        if not selector:
            # Headless or ExternalName service — may be intentional
            if svc_type not in ("ExternalName", "LoadBalancer"):
                issues.append("No pod selector defined — service may not route to any pods")
        elif not has_endpoints and svc_type != "ExternalName":
            issues.append(
                "Service has a selector but NO ready endpoints — "
                "selector may not match any running pods"
            )

        if cluster_ip == "None" and not has_endpoints:
            issues.append(
                "Headless service (clusterIP=None) has no endpoints"
            )

    port_summaries = [
        {
            "name": p.get("name", ""),
            "protocol": p.get("protocol", "TCP"),
            "port": p.get("port"),
            "target_port": str(p.get("targetPort", "")),
        }
        for p in ports
    ]

    return {
        "name": name,
        "namespace": namespace,
        "type": svc_type,
        "cluster_ip": cluster_ip,
        "selector": selector,
        "ports": port_summaries,
        "has_endpoints": has_endpoints,
        "issues": issues,
        "healthy": len(issues) == 0,
    }


# ---------------------------------------------------------------------------
# Public interface
# ---------------------------------------------------------------------------

def inspect_network(namespace: Optional[str] = None, context: Optional[str] = None) -> Dict[str, Any]:
    """
    Inspect all Kubernetes Services and their endpoint health.

    Parameters
    ----------
    namespace:
        Target namespace. Pass None to check all namespaces.

    Returns
    -------
    dict with shape:
    {
        "total_services": int,
        "services_with_issues": int,
        "problematic_services": [ {...}, ... ],
        "all_services": [ {...}, ... ],
        "error": str | None
    }
    """
    logger.info(f"Inspecting network (services + endpoints) | namespace={namespace or 'all'} | context={context or 'current'}")

    # Fetch endpoints first so we can cross-reference
    endpoints = _get_endpoints(namespace, context=context)

    # Fetch services
    args = ["get", "services", "-o", "json"]
    if namespace:
        args += ["-n", namespace]
    else:
        args += ["-A"]

    result = run_kubectl(args, context=context)

    if not result.success:
        logger.warning(f"Network inspection failed: {result.error_message}")
        return {
            "total_services": 0,
            "services_with_issues": 0,
            "problematic_services": [],
            "all_services": [],
            "error": result.error_message,
        }

    try:
        data: Dict = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        logger.error(f"Failed to parse services JSON: {exc}")
        return {
            "total_services": 0,
            "services_with_issues": 0,
            "problematic_services": [],
            "all_services": [],
            "error": f"Failed to parse kubectl output: {exc}",
        }

    services: List[Dict] = data.get("items", [])
    all_svcs = [_summarize_service(s, endpoints) for s in services]
    problematic = [s for s in all_svcs if not s["healthy"]]

    logger.info(
        f"Network inspection complete | total={len(all_svcs)} "
        f"with_issues={len(problematic)}"
    )

    return {
        "total_services": len(all_svcs),
        "services_with_issues": len(problematic),
        "problematic_services": problematic,
        "all_services": all_svcs,
        "error": None,
    }
