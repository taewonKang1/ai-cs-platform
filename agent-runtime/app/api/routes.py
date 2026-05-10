"""
API routes for Agent Runtime
"""
from fastapi import APIRouter

from app.api.v1 import agents, health

router = APIRouter()

# Include versioned routers
router.include_router(health.router, tags=["health"])
router.include_router(agents.router, prefix="/agents", tags=["agents"])