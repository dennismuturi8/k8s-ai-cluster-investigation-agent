"""
Pydantic data models - shared request/response schemas.

Phase 1 models are preserved unchanged.
Phase 2 adds the InvestigationRequest and InvestigateResponse for POST /investigate.
Phase 3 adds DiagnosisResult and DiagnoseResponse for the AI reasoning layer.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# ---------------------------------------------------------------------------
# Phase 1 models (kept for compatibility)
# ---------------------------------------------------------------------------

class InvestigationRequest(BaseModel):
    """Request model for triggering a cluster investigation."""
    namespace: Optional[str] = Field(
        default=None,
        description=(
            "Kubernetes namespace to investigate. "
            "Leave empty to investigate all namespaces."
        ),
    )
    cluster_name: Optional[str] = Field(
        default=None,
        description="Optional cluster name label for identification.",
    )
    context: Optional[str] = Field(
        default=None,
        description=(
            "Kubeconfig context name to use for this investigation. "
            "Leave empty to use the current active context."
        ),
    )


class InvestigationResult(BaseModel):
    """Result model returned after an investigation completes (future AI phase)."""
    investigation_id: str
    status: str  # "pending" | "running" | "complete" | "failed"
    namespace: Optional[str]
    started_at: datetime
    completed_at: Optional[datetime] = None
    root_cause: Optional[str] = None
    suggested_fixes: Optional[List[str]] = None
    raw_data: Optional[dict] = None


# ---------------------------------------------------------------------------
# Phase 2 models — Kubernetes evidence response
# ---------------------------------------------------------------------------

class InvestigateSummary(BaseModel):
    """High-level summary derived from all investigation components."""
    healthy: bool
    issues_found: int
    components_with_errors: List[str]


class InvestigateResponse(BaseModel):
    """
    Response model for POST /investigate.

    Contains the full structured evidence payload from the Kubernetes
    investigation layer. The AI reasoning phase will later add
    root_cause and suggested_fixes on top of this.
    """
    status: str = Field(
        description="'success' or 'error'",
        examples=["success"],
    )
    investigation: Dict[str, Any] = Field(
        description="Full structured evidence from all inspection components.",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "investigation": {
                    "namespace": None,
                    "duration_seconds": 3.14,
                    "pods": {
                        "healthy": False,
                        "total_pods": 10,
                        "problematic_count": 2,
                        "problematic_pods": [
                            {
                                "name": "payment-service-xyz",
                                "namespace": "default",
                                "status": "CrashLoopBackOff",
                            }
                        ],
                    },
                    "logs": {},
                    "events": {},
                    "deployments": {},
                    "network": {},
                    "summary": {
                        "healthy": False,
                        "issues_found": 3,
                        "components_with_errors": [],
                    },
                },
            }
        }


# ---------------------------------------------------------------------------
# Phase 3 models — AI diagnosis layer
# ---------------------------------------------------------------------------

class DiagnosisResult(BaseModel):
    """
    Structured AI diagnosis produced by the root cause analyser.

    Every field maps directly to a section in the LLM's response.
    """
    root_cause: str = Field(
        description="One-sentence root cause of the failure.",
        examples=["DATABASE_URL environment variable is missing."],
    )
    explanation: str = Field(
        description="2-4 sentence explanation of what is happening and why.",
        default="",
    )
    fix: str = Field(
        description="Step-by-step remediation instructions.",
        default="",
    )
    kubectl_commands: List[str] = Field(
        description="Runnable kubectl commands to apply the fix.",
        default_factory=list,
        examples=[["kubectl edit deployment payment-service -n default"]],
    )
    prevention: str = Field(
        description="Recommendation to prevent this issue in future.",
        default="",
    )
    confidence: int = Field(
        description="AI confidence score 0-100.",
        ge=0,
        le=100,
        examples=[92],
    )
    confidence_reason: str = Field(
        description="One sentence explaining the confidence level.",
        default="",
    )
    ai_duration_seconds: float = Field(
        description="Time taken by the AI reasoning step in seconds.",
        default=0.0,
    )
    error: Optional[str] = Field(
        description="Set when AI analysis failed; null on success.",
        default=None,
    )


class DiagnoseResponse(BaseModel):
    """
    Full response for POST /investigate after AI integration (Phase 3).

    Contains both the raw Kubernetes evidence *and* the AI diagnosis,
    so callers can inspect the evidence that informed the diagnosis.
    """
    status: str = Field(
        description="'success' or 'error'",
        examples=["success"],
    )
    diagnosis: DiagnosisResult = Field(
        description="AI-generated root cause analysis and fix recommendation.",
    )
    investigation: Dict[str, Any] = Field(
        description="Raw structured evidence from the Kubernetes investigation layer.",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "status": "success",
                "diagnosis": {
                    "root_cause": "DATABASE_URL environment variable is missing.",
                    "explanation": (
                        "The payment-service pod is crashing on startup because it "
                        "cannot find the DATABASE_URL environment variable. "
                        "The application exits immediately with a configuration error, "
                        "causing Kubernetes to restart it in a CrashLoopBackOff cycle."
                    ),
                    "fix": (
                        "1. Edit the deployment to add the missing environment variable.\n"
                        "2. Apply the change and verify the pod restarts cleanly."
                    ),
                    "kubectl_commands": [
                        "kubectl edit deployment payment-service -n default",
                        "kubectl rollout status deployment/payment-service -n default",
                    ],
                    "prevention": (
                        "Use a Kubernetes Secret to store DATABASE_URL and mount it "
                        "as an environment variable via envFrom."
                    ),
                    "confidence": 92,
                    "confidence_reason": (
                        "High confidence: pod logs clearly show a missing env var error "
                        "and the CrashLoopBackOff pattern is consistent with startup failure."
                    ),
                    "ai_duration_seconds": 4.2,
                    "error": None,
                },
                "investigation": {
                    "namespace": None,
                    "duration_seconds": 3.1,
                    "summary": {"healthy": False, "issues_found": 2},
                },
            }
        }
