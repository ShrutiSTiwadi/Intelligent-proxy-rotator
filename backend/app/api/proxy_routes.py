"""
API routes for proxy management operations.
"""

import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends, Query, Path, Body
from pydantic import BaseModel, Field, validator

from ..models.proxy import Proxy, ProxyStatus, ProxyProtocol
from ..core.proxy_manager import ProxyManager


logger = logging.getLogger(__name__)

router = APIRouter()


# Request/Response Models
class ProxyCreateRequest(BaseModel):
    """Request model for creating a new proxy."""
    host: str = Field(..., description="Proxy host/IP address")
    port: int = Field(..., ge=1, le=65535, description="Proxy port")
    protocol: ProxyProtocol = Field(default=ProxyProtocol.HTTP, description="Proxy protocol")
    username: Optional[str] = Field(default=None, description="Authentication username")
    password: Optional[str] = Field(default=None, description="Authentication password")
    tags: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata tags")
    
    @validator('host')
    def validate_host(cls, v):
        """Validate host format."""
        if not v or not v.strip():
            raise ValueError("Host cannot be empty")
        return v.strip()


class ProxyUpdateRequest(BaseModel):
    """Request model for updating proxy settings."""
    username: Optional[str] = None
    password: Optional[str] = None
    tags: Optional[Dict[str, Any]] = None


class ProxyResponse(BaseModel):
    """Response model for proxy information."""
    id: str
    host: str
    port: int
    protocol: str
    status: str
    score: float
    is_healthy: bool
    metrics: Dict[str, Any]
    created_at: datetime
    updated_at: datetime
    tags: Dict[str, Any]
    
    @classmethod
    def from_proxy(cls, proxy: Proxy) -> "ProxyResponse":
        """Create response from Proxy model."""
        return cls(
            id=proxy.id,
            host=proxy.host,
            port=proxy.port,
            protocol=proxy.protocol.value,
            status=proxy.status.value,
            score=proxy.score,
            is_healthy=proxy.is_healthy,
            metrics={
                "latency_ms": proxy.metrics.latency_ms,
                "success_rate": proxy.metrics.success_rate,
                "total_requests": proxy.metrics.total_requests,
                "successful_requests": proxy.metrics.successful_requests,
                "failed_requests": proxy.metrics.failed_requests,
                "consecutive_failures": proxy.metrics.consecutive_failures,
                "ban_score": proxy.metrics.ban_score,
                "last_check": proxy.metrics.last_check.isoformat() if proxy.metrics.last_check else None
            },
            created_at=proxy.created_at,
            updated_at=proxy.updated_at,
            tags=proxy.tags
        )


class ProxyListResponse(BaseModel):
    """Response model for proxy list."""
    proxies: List[ProxyResponse]
    total: int
    page: int
    page_size: int


# Dependency to get proxy manager
async def get_proxy_manager() -> ProxyManager:
    """Dependency injection for proxy manager."""
    # This will be overridden by the main app dependency
    pass


@router.get("/", response_model=ProxyListResponse)
async def list_proxies(
    proxy_manager: ProxyManager = Depends(get_proxy_manager),
    status: Optional[ProxyStatus] = Query(None, description="Filter by proxy status"),
    min_score: Optional[float] = Query(None, ge=0.0, le=1.0, description="Minimum score threshold"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=1000, description="Items per page")
):
    """
    Get list of proxies with optional filtering and pagination.
    
    - **status**: Filter proxies by status (active, inactive, banned, etc.)
    - **min_score**: Only return proxies with score >= min_score
    - **page**: Page number for pagination
    - **page_size**: Number of items per page
    """
    try:
        # Get filtered proxies
        proxies = proxy_manager.list_proxies(
            status_filter=status,
            min_score=min_score
        )
        
        # Apply pagination
        total = len(proxies)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_proxies = proxies[start_idx:end_idx]
        
        # Convert to response format
        proxy_responses = [ProxyResponse.from_proxy(p) for p in paginated_proxies]
        
        return ProxyListResponse(
            proxies=proxy_responses,
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        logger.error(f"Error listing proxies: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to retrieve proxy list")


@router.post("/", response_model=ProxyResponse, status_code=201)
async def create_proxy(
    request: ProxyCreateRequest,
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """
    Add a new proxy to the pool.
    
    The proxy will undergo an initial health check before being added.
    """
    try:
        # Create proxy instance
        proxy = Proxy(
            host=request.host,
            port=request.port,
            protocol=request.protocol,
            username=request.username,
            password=request.password,
            tags=request.tags
        )
        
        # Add proxy to manager (includes health check)
        success = await proxy_manager.add_proxy(proxy)
        
        if not success:
            raise HTTPException(
                status_code=400, 
                detail="Failed to add proxy (pool full or proxy already exists)"
            )
        
        logger.info(f"Successfully added proxy {proxy.id} ({proxy.host}:{proxy.port})")
        return ProxyResponse.from_proxy(proxy)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating proxy: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create proxy")


@router.get("/{proxy_id}", response_model=ProxyResponse)
async def get_proxy(
    proxy_id: str = Path(..., description="Proxy ID"),
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """Get detailed information about a specific proxy."""
    proxy = proxy_manager.get_proxy(proxy_id)
    
    if not proxy:
        raise HTTPException(status_code=404, detail="Proxy not found")
    
    return ProxyResponse.from_proxy(proxy)


@router.put("/{proxy_id}", response_model=ProxyResponse)
async def update_proxy(
    proxy_id: str = Path(..., description="Proxy ID"),
    request: ProxyUpdateRequest = Body(...),
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """Update proxy configuration."""
    proxy = proxy_manager.get_proxy(proxy_id)
    
    if not proxy:
        raise HTTPException(status_code=404, detail="Proxy not found")
    
    try:
        # Update proxy fields
        if request.username is not None:
            proxy.username = request.username
        if request.password is not None:
            proxy.password = request.password
        if request.tags is not None:
            proxy.tags.update(request.tags)
        
        proxy.updated_at = datetime.utcnow()
        
        logger.info(f"Updated proxy {proxy_id}")
        return ProxyResponse.from_proxy(proxy)
        
    except Exception as e:
        logger.error(f"Error updating proxy {proxy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to update proxy")


@router.delete("/{proxy_id}", status_code=204)
async def delete_proxy(
    proxy_id: str = Path(..., description="Proxy ID"),
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """Remove a proxy from the pool."""
    success = await proxy_manager.remove_proxy(proxy_id)
    
    if not success:
        raise HTTPException(status_code=404, detail="Proxy not found")
    
    logger.info(f"Deleted proxy {proxy_id}")


@router.post("/{proxy_id}/health-check")
async def trigger_health_check(
    proxy_id: str = Path(..., description="Proxy ID"),
    proxy_manager: ProxyManager = Depends(get_proxy_manager),
    test_url: Optional[str] = Query(None, description="Custom test URL")
):
    """
    Trigger an immediate health check for a specific proxy.
    
    - **test_url**: Optional custom URL to test against
    """
    proxy = proxy_manager.get_proxy(proxy_id)
    
    if not proxy:
        raise HTTPException(status_code=404, detail="Proxy not found")
    
    try:
        # Perform health check
        success = await proxy_manager.health_checker.check_proxy_health(proxy, test_url)
        
        return {
            "proxy_id": proxy_id,
            "health_check_success": success,
            "status": proxy.status.value,
            "score": proxy.score,
            "latency_ms": proxy.metrics.latency_ms,
            "last_check": proxy.metrics.last_check.isoformat() if proxy.metrics.last_check else None
        }
        
    except Exception as e:
        logger.error(f"Error performing health check for proxy {proxy_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Health check failed")


@router.get("/{proxy_id}/metrics")
async def get_proxy_metrics(
    proxy_id: str = Path(..., description="Proxy ID"),
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """Get detailed metrics for a specific proxy."""
    proxy = proxy_manager.get_proxy(proxy_id)
    
    if not proxy:
        raise HTTPException(status_code=404, detail="Proxy not found")
    
    return {
        "proxy_id": proxy_id,
        "metrics": {
            "latency_ms": proxy.metrics.latency_ms,
            "success_rate": proxy.metrics.success_rate,
            "total_requests": proxy.metrics.total_requests,
            "successful_requests": proxy.metrics.successful_requests,
            "failed_requests": proxy.metrics.failed_requests,
            "consecutive_failures": proxy.metrics.consecutive_failures,
            "ban_score": proxy.metrics.ban_score,
            "last_check": proxy.metrics.last_check.isoformat() if proxy.metrics.last_check else None
        },
        "performance": {
            "score": proxy.score,
            "is_healthy": proxy.is_healthy,
            "status": proxy.status.value
        },
        "usage": {
            "last_used": proxy.last_used.isoformat() if hasattr(proxy, 'last_used') and proxy.last_used else None,
            "created_at": proxy.created_at.isoformat(),
            "updated_at": proxy.updated_at.isoformat()
        }
    }


@router.get("/top/{count}")
async def get_top_proxies(
    count: int = Path(..., ge=1, le=100, description="Number of top proxies to return"),
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """Get the top performing proxies."""
    try:
        top_proxies = proxy_manager.get_top_proxies(count)
        
        return {
            "top_proxies": [
                {
                    "proxy": ProxyResponse.from_proxy(proxy).dict(),
                    "score": score
                }
                for proxy, score in top_proxies
            ],
            "count": len(top_proxies)
        }
        
    except Exception as e:
        logger.error(f"Error getting top proxies: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get top proxies")