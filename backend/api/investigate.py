"""
investigate.py
--------------
FastAPI route handler for POST /investigate.

Phase 3 flow:
  1. Accept an optional namespace + kubeconfig context in the request body.
  2. Run the full Kubernetes investigation (evidence collection).
  3. Send the investigation payload to the AI agent.
  4. Return both the raw investigation evidence AND the AI diagnosis.

Error handling:
  - kubectl not found          → 422 with friendly message
  - Cluster unreachable        → 503 with helpful checklist
  - Investigation failure      → 500 with clean detail
  - AI failure (non-fatal)     → returns partial diagnosis with error field set
"""

from fastapi import APIRouter, HTTPException
from loguru import logger

from models.investigation import InvestigationRequest, DiagnoseResponse, DiagnosisResult
from services.investigation import run_investigation
from ai.root_cause_analyzer import analyze_investigation

router = APIRouter()

# ── Unreachable cluster error patterns ──────────────────────────────────────
_UNREACHABLE_PATTERNS = [
    "connection refused",
    "no such host",
    "dial tcp",
    "i/o timeout",
    "context deadline exceeded",
    "unable to connect",
    "server is currently unable",
    "was refused",
    "network is unreachable",
    "certificate signed by unknown authority",
]

_KUBECTL_MISSING_PATTERNS = [
    "kubectl not found",
    "kubectl is not installed",
    "not available on path",
]


def _classify_kubectl_error(message: str) -> str | None:
    """
    Return a user-friendly error string if the message matches a known
    kubectl / cluster failure pattern, otherwise return None.
    """
    lower = message.lower()

    for pattern in _KUBECTL_MISSING_PATTERNS:
        if pattern in lower:
            return (
                "kubectl is not available on the backend machine. "
                "Please install kubectl and make sure it is on the PATH."
            )

    for pattern in _UNREACHABLE_PATTERNS:
        if pattern in lower:
            return (
                "Unable to connect to the Kubernetes cluster.\n\n"
                "Please verify:\n"
                "  • kubeconfig path is correct\n"
                "  • The selected cluster is running and reachable\n"
                "  • kubectl has the necessary permissions (try: kubectl cluster-info)"
            )

    return None


@router.post(
    "/investigate",
    response_model=DiagnoseResponse,
    summary="Trigger a Kubernetes cluster investigation with AI diagnosis",
    description=(
        "Runs the full Kubernetes investigation pipeline (pod inspection, "
        "log collection, event analysis, deployment health, network inspection), "
        "then passes the collected evidence to the AI agent for root cause analysis "
        "and fix recommendations. Returns structured evidence + AI diagnosis."
    ),
)
async def investigate(request: InvestigationRequest) -> DiagnoseResponse:
    """
    Trigger a cluster investigation and AI-powered root cause analysis.

    - **namespace**: Kubernetes namespace to investigate (leave empty for all).
    - **cluster_name**: Optional label for identification.
    - **context**: kubeconfig context name to use (leave empty for active context).
    """
    namespace = request.namespace or None  # treat empty string as None (all namespaces)
    context = request.context or None      # kubeconfig context; None = current active

    logger.info(
        f"POST /investigate | namespace={namespace or 'all'} "
        f"cluster={request.cluster_name or 'unspecified'} "
        f"context={context or 'current'}"
    )

    # ------------------------------------------------------------------
    # Step 1: Kubernetes investigation (evidence collection)
    # ------------------------------------------------------------------
    try:
        logger.info("Phase 1: Running Kubernetes investigation...")
        investigation_data = await run_investigation(namespace=namespace, context=context)
    except Exception as exc:
        exc_str = str(exc)
        logger.error(f"Kubernetes investigation failed: {exc}", exc_info=True)

        # Check for known kubectl / cluster errors and return friendly messages
        friendly = _classify_kubectl_error(exc_str)
        if friendly:
            # 503 = service (cluster) unreachable; 422 = kubectl not found
            if "not available" in exc_str.lower() or "not installed" in exc_str.lower():
                raise HTTPException(status_code=422, detail=friendly)
            raise HTTPException(status_code=503, detail=friendly)

        raise HTTPException(
            status_code=500,
            detail=f"Kubernetes investigation failed: {exc}",
        )

    # ------------------------------------------------------------------
    # Step 2: AI reasoning (root cause analysis)
    # ------------------------------------------------------------------
    try:
        logger.info("Phase 2: Running AI root cause analysis...")
        diagnosis_data = await analyze_investigation(
            investigation=investigation_data,
            namespace=namespace,
            context=context,
        )
    except Exception as exc:
        # AI failures are non-fatal — we still return the investigation data
        logger.error(f"AI analysis failed unexpectedly: {exc}", exc_info=True)
        diagnosis_data = {
            "root_cause": f"AI analysis failed: {exc}",
            "explanation": "Check backend logs for details.",
            "fix": "",
            "kubectl_commands": [],
            "prevention": "",
            "confidence": 0,
            "confidence_reason": "AI analysis did not complete.",
            "ai_duration_seconds": 0.0,
            "error": str(exc),
        }

    # ------------------------------------------------------------------
    # Build and return the response
    # ------------------------------------------------------------------
    diagnosis = DiagnosisResult(**diagnosis_data)

    logger.info(
        f"POST /investigate complete | "
        f"confidence={diagnosis.confidence}% | "
        f"root_cause_preview={diagnosis.root_cause[:80]!r}"
    )

    return DiagnoseResponse(
        status="success",
        diagnosis=diagnosis,
        investigation=investigation_data,
    )
