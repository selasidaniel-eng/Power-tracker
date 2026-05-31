"""
Ghana Power Outage Tracker - Backend API
A real-time power outage monitoring system using crowdsourced data
"""

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from contextlib import asynccontextmanager
import asyncio
import logging
from typing import List, Optional

# Import our modules
from .config import settings
from .database import init_db, get_db
from .models import Base
from .routers import (
    reports, divisions, status, subscriptions,
    alerts, maintenance, simulator, admin
)
from .websocket import manager
from .auth import verify_token
from .tasks import start_scheduler

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Ghana Power Outage Tracker...")

    # Initialize database
    init_db()

    # Start background tasks
    scheduler_task = asyncio.create_task(start_scheduler())

    yield

    # Shutdown
    logger.info("Shutting down...")
    scheduler_task.cancel()
    try:
        await scheduler_task
    except asyncio.CancelledError:
        pass

# Create FastAPI app
app = FastAPI(
    title="Ghana Power Outage Tracker API",
    description="Real-time power outage monitoring using crowdsourced data",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer(auto_error=False)

# Include routers
app.include_router(reports.router, prefix="/api/v1", tags=["reports"])
app.include_router(divisions.router, prefix="/api/v1", tags=["divisions"])
app.include_router(status.router, prefix="/api/v1", tags=["status"])
app.include_router(subscriptions.router, prefix="/api/v1", tags=["subscriptions"])
app.include_router(alerts.router, prefix="/api/v1", tags=["alerts"])
app.include_router(maintenance.router, prefix="/api/v1", tags=["maintenance"])
app.include_router(simulator.router, prefix="/api/v1", tags=["simulator"])
app.include_router(admin.router, prefix="/api/v1", tags=["admin"])

@app.get("/")
async def root():
    """API root endpoint"""
    return {
        "message": "Ghana Power Outage Tracker API",
        "version": "1.0.0",
        "docs": "/docs",
        "status": "operational"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}

@app.get("/api/v1/stats")
async def get_stats(db=Depends(get_db)):
    """Get system statistics"""
    # This will be implemented with actual stats
    return {
        "total_reports": 0,
        "active_outages": 0,
        "total_users": 0,
        "divisions_tracked": 0
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )