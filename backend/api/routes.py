"""
API routes - all application endpoints are registered here.
"""

from fastapi import APIRouter
from api.health import router as health_router
from api.investigate import router as investigate_router
from api.clusters import router as clusters_router

router = APIRouter()

# Health check
router.include_router(health_router, tags=["Health"])

# Cluster discovery
router.include_router(clusters_router, tags=["Clusters"])

# Kubernetes investigation
router.include_router(investigate_router, tags=["Investigation"])
