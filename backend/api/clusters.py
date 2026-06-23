"""
clusters.py
-----------
GET /clusters endpoint.

Returns all kubeconfig contexts available on the backend machine.
The frontend uses this to let the user pick which cluster to investigate.

Uses `kubectl config get-contexts` (tabular) to capture context name,
cluster name, and auth-info, giving richer display info in the UI.
"""

from fastapi import APIRouter
from typing import List, Optional
from pydantic import BaseModel

from kubernetes.kubectl_executor import run_kubectl
from loguru import logger

router = APIRouter()


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------

class ClusterContext(BaseModel):
    name: str          # context name (key used in --context flag)
    cluster: str       # cluster name from kubeconfig
    user: str          # auth-info / user name
    is_current: bool   # True when this is the active context


class ClustersResponse(BaseModel):
    contexts: List[ClusterContext]
    current_context: Optional[str]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_current_context() -> Optional[str]:
    """Return the active kubeconfig context name, or None on failure."""
    result = run_kubectl(["config", "current-context"])
    if result.success:
        return result.stdout.strip()
    return None


def _list_contexts() -> List[ClusterContext]:
    """
    Parse all kubeconfig contexts via kubectl config get-contexts (tabular).

    Tabular output format (columns may be separated by 2+ spaces):
        CURRENT   NAME                  CLUSTER               AUTHINFO              NAMESPACE
        *         kind-mycluster        kind-mycluster        kind-mycluster
                  minikube              minikube              minikube              default

    Returns a list of ClusterContext objects.
    """
    current = _get_current_context()

    result = run_kubectl(["config", "get-contexts", "--no-headers"])

    if not result.success or not result.stdout.strip():
        logger.warning(f"Could not list kubeconfig contexts: {result.error_message}")
        # Fallback: try -o name for just context names
        result2 = run_kubectl(["config", "get-contexts", "-o", "name"])
        if result2.success and result2.stdout.strip():
            names = [n.strip() for n in result2.stdout.strip().splitlines() if n.strip()]
            return [
                ClusterContext(
                    name=n,
                    cluster=n,
                    user="",
                    is_current=(n == current),
                )
                for n in names
            ]
        # Last resort fallback
        if current:
            return [ClusterContext(name=current, cluster=current, user="", is_current=True)]
        return []

    contexts: List[ClusterContext] = []
    for line in result.stdout.strip().splitlines():
        if not line.strip():
            continue

        # Strip leading '*' (current marker) and split on 2+ spaces
        is_current_line = line.startswith("*")
        stripped = line.lstrip("* ").rstrip()

        # Split by 2 or more spaces to handle names with single spaces
        import re
        parts = re.split(r"\s{2,}", stripped)

        # parts = [name, cluster, authinfo, (namespace)?]
        if len(parts) < 1:
            continue

        ctx_name = parts[0].strip()
        cluster_name = parts[1].strip() if len(parts) > 1 else ctx_name
        user_name = parts[2].strip() if len(parts) > 2 else ""

        if not ctx_name:
            continue

        is_curr = is_current_line or (ctx_name == current)

        contexts.append(ClusterContext(
            name=ctx_name,
            cluster=cluster_name,
            user=user_name,
            is_current=is_curr,
        ))

    # Ensure exactly one entry is flagged as current
    if current and not any(c.is_current for c in contexts):
        for c in contexts:
            if c.name == current:
                c.is_current = True
                break

    logger.info(f"Found {len(contexts)} kubeconfig context(s) | current={current}")
    return contexts


# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------

@router.get(
    "/clusters",
    response_model=ClustersResponse,
    summary="List available Kubernetes clusters from local kubeconfig",
    description=(
        "Reads the local kubeconfig file and returns all available contexts. "
        "The frontend uses this to display a cluster selector before triggering "
        "an investigation. The current active context is flagged with is_current=true."
    ),
    tags=["Clusters"],
)
async def list_clusters() -> ClustersResponse:
    """List all kubeconfig contexts available on the backend machine."""
    logger.info("GET /clusters — listing kubeconfig contexts")
    contexts = _list_contexts()
    current = next((c.name for c in contexts if c.is_current), None)

    return ClustersResponse(
        contexts=contexts,
        current_context=current,
    )
