"""
API routes for intelligent proxy routing and request forwarding.
"""

import asyncio
import logging
import time
from typing import Dict, Any, Optional, List
from urllib.parse import urljoin, urlparse

import aiohttp
from fastapi import APIRouter, HTTPException, Depends, Request, Body, Query
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field, validator

from ..core.proxy_manager import ProxyManager
from ..models.proxy import Proxy


logger = logging.getLogger(__name__)

router = APIRouter()


# Request/Response Models
class RouteRequest(BaseModel):
    """Request model for proxy routing."""
    url: str = Field(..., description="Target URL to route through proxy")
    method: str = Field(default="GET", description="HTTP method")
    headers: Dict[str, str] = Field(default_factory=dict, description="Request headers")
    data: Optional[str] = Field(default=None, description="Request body data")
    json_data: Optional[Dict[str, Any]] = Field(default=None, description="JSON request data")
    params: Dict[str, str] = Field(default_factory=dict, description="URL parameters")
    timeout: int = Field(default=30, ge=1, le=300, description="Request timeout in seconds")
    follow_redirects: bool = Field(default=True, description="Follow HTTP redirects")
    selection_method: str = Field(default="best", description="Proxy selection method")
    context: Dict[str, Any] = Field(default_factory=dict, description="Additional context for proxy selection")
    
    @validator('url')
    def validate_url(cls, v):
        """Validate URL format."""
        parsed = urlparse(v)
        if not parsed.scheme or not parsed.netloc:
            raise ValueError("Invalid URL format")
        return v
    
    @validator('method')
    def validate_method(cls, v):
        """Validate HTTP method."""
        allowed_methods = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS']
        if v.upper() not in allowed_methods:
            raise ValueError(f"Method must be one of: {allowed_methods}")
        return v.upper()
    
    @validator('selection_method')
    def validate_selection_method(cls, v):
        """Validate proxy selection method."""
        allowed_methods = ['best', 'weighted_random', 'round_robin']
        if v not in allowed_methods:
            raise ValueError(f"Selection method must be one of: {allowed_methods}")
        return v


class RouteResponse(BaseModel):
    """Response model for proxy routing."""
    success: bool
    status_code: Optional[int] = None
    headers: Dict[str, str] = Field(default_factory=dict)
    content: Optional[str] = None
    proxy_used: Optional[str] = None
    proxy_score: Optional[float] = None
    response_time_ms: float
    error: Optional[str] = None
    ban_detected: bool = False


class BulkRouteRequest(BaseModel):
    """Request model for bulk proxy routing."""
    requests: List[RouteRequest] = Field(..., min_items=1, max_items=100, description="List of requests to route")
    max_concurrent: int = Field(default=10, ge=1, le=50, description="Maximum concurrent requests")


# Dependency to get proxy manager
async def get_proxy_manager() -> ProxyManager:
    """Dependency injection for proxy manager."""
    pass


@router.post("/route", response_model=RouteResponse)
async def route_request(
    request: RouteRequest,
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """
    Route a single HTTP request through an optimal proxy.
    
    The system automatically selects the best proxy based on:
    - Current proxy health and performance scores
    - Ban detection and avoidance
    - Request-specific context (domain, method, etc.)
    - Load balancing across healthy proxies
    """
    start_time = time.time()
    
    try:
        # Select optimal proxy
        selected_proxy = await proxy_manager.select_proxy(
            method=request.selection_method,
            context=request.context,
            exclude_ids=[]
        )
        
        if not selected_proxy:
            raise HTTPException(
                status_code=503,
                detail="No healthy proxies available"
            )
        
        # Perform the proxied request
        response_data = await _perform_proxied_request(
            request, selected_proxy, proxy_manager
        )
        
        response_time_ms = (time.time() - start_time) * 1000
        response_data.response_time_ms = response_time_ms
        response_data.proxy_used = f"{selected_proxy.host}:{selected_proxy.port}"
        response_data.proxy_score = selected_proxy.score
        
        logger.info(
            f"Routed request to {request.url} via proxy {selected_proxy.id} "
            f"in {response_time_ms:.1f}ms"
        )
        
        return response_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error routing request: {str(e)}")
        response_time_ms = (time.time() - start_time) * 1000
        return RouteResponse(
            success=False,
            error=str(e),
            response_time_ms=response_time_ms
        )


@router.post("/route/bulk")
async def route_requests_bulk(
    bulk_request: BulkRouteRequest,
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """
    Route multiple HTTP requests concurrently through optimal proxies.
    
    This endpoint allows batch processing of multiple requests with
    automatic load balancing across available proxies.
    """
    start_time = time.time()
    
    try:
        # Create semaphore for concurrency control
        semaphore = asyncio.Semaphore(bulk_request.max_concurrent)
        
        # Create tasks for all requests
        tasks = []
        for i, req in enumerate(bulk_request.requests):
            task = asyncio.create_task(
                _route_single_with_semaphore(req, proxy_manager, semaphore, i)
            )
            tasks.append(task)
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        responses = []
        successful_count = 0
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                responses.append(RouteResponse(
                    success=False,
                    error=str(result),
                    response_time_ms=0
                ))
            else:
                responses.append(result)
                if result.success:
                    successful_count += 1
        
        total_time_ms = (time.time() - start_time) * 1000
        
        return {
            "responses": responses,
            "summary": {
                "total_requests": len(bulk_request.requests),
                "successful_requests": successful_count,
                "failed_requests": len(bulk_request.requests) - successful_count,
                "success_rate": successful_count / len(bulk_request.requests),
                "total_time_ms": total_time_ms,
                "average_time_per_request_ms": total_time_ms / len(bulk_request.requests)
            }
        }
        
    except Exception as e:
        logger.error(f"Error in bulk routing: {str(e)}")
        raise HTTPException(status_code=500, detail="Bulk routing failed")


@router.get("/route/stream")
async def route_streaming_request(
    url: str = Query(..., description="Target URL"),
    method: str = Query(default="GET", description="HTTP method"),
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """
    Route a streaming request through a proxy.
    
    This endpoint supports streaming responses for large files or
    real-time data feeds.
    """
    try:
        # Select optimal proxy
        selected_proxy = await proxy_manager.select_proxy(
            method="best",
            context={"streaming": True}
        )
        
        if not selected_proxy:
            raise HTTPException(
                status_code=503,
                detail="No healthy proxies available"
            )
        
        # Create streaming response
        return StreamingResponse(
            _stream_proxied_response(url, method, selected_proxy, proxy_manager),
            media_type="application/octet-stream"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in streaming route: {str(e)}")
        raise HTTPException(status_code=500, detail="Streaming route failed")


async def _perform_proxied_request(
    request: RouteRequest,
    proxy: Proxy,
    proxy_manager: ProxyManager
) -> RouteResponse:
    """Perform HTTP request through specified proxy."""
    start_time = time.time()
    
    try:
        # Prepare request data
        request_data = None
        if request.json_data:
            request_data = request.json_data
        elif request.data:
            request_data = request.data
        
        # Create aiohttp session with proxy
        timeout = aiohttp.ClientTimeout(total=request.timeout)
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.request(
                method=request.method,
                url=request.url,
                headers=request.headers,
                params=request.params,
                json=request_data if isinstance(request_data, dict) else None,
                data=request_data if isinstance(request_data, str) else None,
                proxy=proxy.url,
                allow_redirects=request.follow_redirects,
                ssl=False
            ) as response:
                # Read response content
                content = await response.text()
                
                # Check for ban detection
                ban_detected = proxy_manager.health_checker.response_parser.detect_ban(
                    content, dict(response.headers), response.status
                )
                
                # Update proxy metrics
                latency_ms = (time.time() - start_time) * 1000
                success = 200 <= response.status < 400 and not ban_detected
                proxy.update_metrics(success, latency_ms, ban_detected)
                
                return RouteResponse(
                    success=success,
                    status_code=response.status,
                    headers=dict(response.headers),
                    content=content,
                    ban_detected=ban_detected,
                    response_time_ms=latency_ms
                )
                
    except asyncio.TimeoutError:
        latency_ms = (time.time() - start_time) * 1000
        proxy.update_metrics(False, latency_ms)
        return RouteResponse(
            success=False,
            error="Request timeout",
            response_time_ms=latency_ms
        )
    except aiohttp.ClientError as e:
        latency_ms = (time.time() - start_time) * 1000
        proxy.update_metrics(False, latency_ms)
        return RouteResponse(
            success=False,
            error=f"Client error: {str(e)}",
            response_time_ms=latency_ms
        )
    except Exception as e:
        latency_ms = (time.time() - start_time) * 1000
        proxy.update_metrics(False, latency_ms)
        return RouteResponse(
            success=False,
            error=f"Unexpected error: {str(e)}",
            response_time_ms=latency_ms
        )


async def _route_single_with_semaphore(
    request: RouteRequest,
    proxy_manager: ProxyManager,
    semaphore: asyncio.Semaphore,
    request_index: int
) -> RouteResponse:
    """Route single request with concurrency control."""
    async with semaphore:
        try:
            # Add request index to context for better proxy selection
            request.context = request.context or {}
            request.context['request_index'] = request_index
            
            # Select proxy
            selected_proxy = await proxy_manager.select_proxy(
                method=request.selection_method,
                context=request.context
            )
            
            if not selected_proxy:
                return RouteResponse(
                    success=False,
                    error="No healthy proxies available",
                    response_time_ms=0
                )
            
            # Perform request
            response_data = await _perform_proxied_request(
                request, selected_proxy, proxy_manager
            )
            
            response_data.proxy_used = f"{selected_proxy.host}:{selected_proxy.port}"
            response_data.proxy_score = selected_proxy.score
            
            return response_data
            
        except Exception as e:
            return RouteResponse(
                success=False,
                error=str(e),
                response_time_ms=0
            )


async def _stream_proxied_response(
    url: str,
    method: str,
    proxy: Proxy,
    proxy_manager: ProxyManager
):
    """Stream response through proxy."""
    try:
        timeout = aiohttp.ClientTimeout(total=300)  # 5 minutes for streaming
        
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.request(
                method=method,
                url=url,
                proxy=proxy.url,
                ssl=False
            ) as response:
                async for chunk in response.content.iter_chunked(8192):
                    yield chunk
                    
    except Exception as e:
        logger.error(f"Error in streaming response: {str(e)}")
        # Update proxy metrics on error
        proxy.update_metrics(False, 30000)  # Assume 30s timeout
        raise


@router.get("/health-check")
async def routing_health_check(
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """Health check endpoint for the routing service."""
    try:
        stats = proxy_manager.get_pool_stats()
        
        return {
            "status": "healthy",
            "service": "Proxy Routing Service",
            "proxy_pool": {
                "total_proxies": stats.total_proxies,
                "active_proxies": stats.active_proxies,
                "healthy_proxies": len([
                    p for p in proxy_manager.list_proxies() if p.is_healthy
                ])
            },
            "routing_ready": stats.active_proxies > 0
        }
        
    except Exception as e:
        logger.error(f"Routing health check failed: {str(e)}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }