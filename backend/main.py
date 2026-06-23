"""
AI Kubernetes Troubleshooting Agent - FastAPI Backend
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import sys

from core.config import settings
from api.routes import router

# Configure loguru
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO",
)

app = FastAPI(
    title="AI Kubernetes Troubleshooting Agent",
    description="On-demand AI-powered Kubernetes cluster investigation and root cause analysis",
    version="0.1.0",
)

# CORS Middleware
# In development we allow all origins so any browser IP works.
# In production set ALLOWED_ORIGINS and ENVIRONMENT=production.
_cors_origins = (
    ["*"]
    if settings.ENVIRONMENT == "development"
    else settings.ALLOWED_ORIGINS
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=_cors_origins != ["*"],  # credentials + wildcard is illegal
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(router)


@app.on_event("startup")
async def on_startup():
    logger.info("AI Kubernetes Agent backend starting up...")
    logger.info(f"Environment: {settings.ENVIRONMENT}")


@app.on_event("shutdown")
async def on_shutdown():
    logger.info("AI Kubernetes Agent backend shutting down...")
