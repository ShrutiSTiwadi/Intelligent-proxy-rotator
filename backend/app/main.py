"""
FastAPI main application with proxy routing and management endpoints.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from .core.proxy_manager import ProxyManager
from .api import proxy_routes, routing_routes, stats_routes
from .core.config import get_settings


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global proxy manager instance
proxy_manager: ProxyManager = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    global proxy_manager
    
    # Startup
    logger.info("Starting Intelligent Proxy Rotator API")
    settings = get_settings()
    
    # Initialize proxy manager
    proxy_manager = ProxyManager(
        max_concurrent_checks=settings.MAX_CONCURRENT_CHECKS,
        health_check_interval=settings.HEALTH_CHECK_INTERVAL,
        max_pool_size=settings.MAX_POOL_SIZE
    )
    
    # Start background monitoring
    await proxy_manager.start_monitoring()
    logger.info("Proxy health monitoring started")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Intelligent Proxy Rotator API")
    if proxy_manager:
        await proxy_manager.stop_monitoring()
    logger.info("Shutdown complete")


# Create FastAPI application
app = FastAPI(
    title="Intelligent Proxy Rotator API",
    description="Advanced proxy management system with health monitoring and intelligent routing",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)


# Dependency to get proxy manager
async def get_proxy_manager() -> ProxyManager:
    """Dependency to get the global proxy manager instance."""
    if proxy_manager is None:
        raise HTTPException(status_code=503, detail="Proxy manager not initialized")
    return proxy_manager


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with consistent error format."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "message": exc.detail,
            "status_code": exc.status_code,
            "path": request.url.path
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions."""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": True,
            "message": "Internal server error",
            "status_code": 500,
            "path": request.url.path
        }
    )


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Intelligent Proxy Rotator API",
        "version": "1.0.0"
    }


# Include API routes
app.include_router(
    proxy_routes.router,
    prefix="/api/v1/proxies",
    tags=["Proxy Management"],
    dependencies=[Depends(get_proxy_manager)]
)

app.include_router(
    routing_routes.router,
    prefix="/api/v1/routing",
    tags=["Proxy Routing"],
    dependencies=[Depends(get_proxy_manager)]
)

app.include_router(
    stats_routes.router,
    prefix="/api/v1/stats",
    tags=["Statistics"],
    dependencies=[Depends(get_proxy_manager)]
)


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )