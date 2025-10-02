"""
API routes for proxy pool statistics and monitoring.
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from collections import defaultdict

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from ..core.proxy_manager import ProxyManager
from ..models.proxy import ProxyStatus, ProxyPoolStats


logger = logging.getLogger(__name__)

router = APIRouter()


# Response Models
class ProxyStatsResponse(BaseModel):
    """Response model for proxy statistics."""
    total_proxies: int
    active_proxies: int
    inactive_proxies: int
    banned_proxies: int
    checking_proxies: int
    healthy_proxies: int
    average_latency: float
    average_success_rate: float
    total_requests: int
    last_updated: datetime


class ProxyPerformanceResponse(BaseModel):
    """Response model for proxy performance metrics."""
    top_performers: List[Dict[str, Any]]
    worst_performers: List[Dict[str, Any]]
    performance_distribution: Dict[str, int]
    latency_distribution: Dict[str, int]


class ProxyHealthResponse(BaseModel):
    """Response model for proxy health overview."""
    health_summary: Dict[str, int]
    recent_failures: List[Dict[str, Any]]
    ban_detection_stats: Dict[str, Any]
    circuit_breaker_stats: Dict[str, Any]


class SystemStatsResponse(BaseModel):
    """Response model for system-wide statistics."""
    proxy_pool: ProxyStatsResponse
    performance: ProxyPerformanceResponse
    health: ProxyHealthResponse
    monitoring: Dict[str, Any]


# Dependency to get proxy manager
async def get_proxy_manager() -> ProxyManager:
    """Dependency injection for proxy manager."""
    pass


@router.get("/overview", response_model=ProxyStatsResponse)
async def get_proxy_stats_overview(
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """
    Get overview statistics for the proxy pool.
    
    Returns comprehensive metrics including:
    - Total proxy counts by status
    - Average performance metrics
    - Pool health indicators
    """
    try:
        # Get pool statistics
        pool_stats = proxy_manager.get_pool_stats()
        
        # Get additional metrics
        proxies = proxy_manager.list_proxies()
        healthy_count = len([p for p in proxies if p.is_healthy])
        checking_count = len([p for p in proxies if p.status == ProxyStatus.CHECKING])
        
        return ProxyStatsResponse(
            total_proxies=pool_stats.total_proxies,
            active_proxies=pool_stats.active_proxies,
            inactive_proxies=pool_stats.inactive_proxies,
            banned_proxies=pool_stats.banned_proxies,
            checking_proxies=checking_count,
            healthy_proxies=healthy_count,
            average_latency=pool_stats.average_latency,
            average_success_rate=pool_stats.average_success_rate,
            total_requests=pool_stats.total_requests,
            last_updated=pool_stats.last_updated
        )
        
    except Exception as e:
        logger.error(f"Error getting proxy stats overview: {str(e)}")
        raise


@router.get("/performance", response_model=ProxyPerformanceResponse)
async def get_performance_stats(
    proxy_manager: ProxyManager = Depends(get_proxy_manager),
    top_count: int = Query(default=10, ge=1, le=50, description="Number of top/worst performers to return")
):
    """
    Get detailed performance statistics for proxies.
    
    Returns:
    - Top and worst performing proxies
    - Performance score distribution
    - Latency distribution
    """
    try:
        proxies = proxy_manager.list_proxies()
        
        # Get top performers
        top_proxies = proxy_manager.get_top_proxies(top_count)
        top_performers = [
            {
                "proxy_id": proxy.id,
                "host": proxy.host,
                "port": proxy.port,
                "score": score,
                "success_rate": proxy.metrics.success_rate,
                "latency_ms": proxy.metrics.latency_ms,
                "total_requests": proxy.metrics.total_requests
            }
            for proxy, score in top_proxies
        ]
        
        # Get worst performers (lowest scores)
        all_scored = [(p, p.score) for p in proxies if p.metrics.total_requests > 0]
        all_scored.sort(key=lambda x: x[1])  # Sort by score ascending
        worst_performers = [
            {
                "proxy_id": proxy.id,
                "host": proxy.host,
                "port": proxy.port,
                "score": score,
                "success_rate": proxy.metrics.success_rate,
                "latency_ms": proxy.metrics.latency_ms,
                "consecutive_failures": proxy.metrics.consecutive_failures
            }
            for proxy, score in all_scored[:top_count]
        ]
        
        # Performance score distribution
        score_ranges = {
            "excellent (0.9-1.0)": 0,
            "good (0.7-0.9)": 0,
            "average (0.5-0.7)": 0,
            "poor (0.3-0.5)": 0,
            "very_poor (0.0-0.3)": 0
        }
        
        for proxy in proxies:
            score = proxy.score
            if score >= 0.9:
                score_ranges["excellent (0.9-1.0)"] += 1
            elif score >= 0.7:
                score_ranges["good (0.7-0.9)"] += 1
            elif score >= 0.5:
                score_ranges["average (0.5-0.7)"] += 1
            elif score >= 0.3:
                score_ranges["poor (0.3-0.5)"] += 1
            else:
                score_ranges["very_poor (0.0-0.3)"] += 1
        
        # Latency distribution
        latency_ranges = {
            "fast (<100ms)": 0,
            "good (100-300ms)": 0,
            "average (300-500ms)": 0,
            "slow (500-1000ms)": 0,
            "very_slow (>1000ms)": 0
        }
        
        for proxy in proxies:
            if proxy.metrics.latency_ms == 0:
                continue
            
            latency = proxy.metrics.latency_ms
            if latency < 100:
                latency_ranges["fast (<100ms)"] += 1
            elif latency < 300:
                latency_ranges["good (100-300ms)"] += 1
            elif latency < 500:
                latency_ranges["average (300-500ms)"] += 1
            elif latency < 1000:
                latency_ranges["slow (500-1000ms)"] += 1
            else:
                latency_ranges["very_slow (>1000ms)"] += 1
        
        return ProxyPerformanceResponse(
            top_performers=top_performers,
            worst_performers=worst_performers,
            performance_distribution=score_ranges,
            latency_distribution=latency_ranges
        )
        
    except Exception as e:
        logger.error(f"Error getting performance stats: {str(e)}")
        raise


@router.get("/health", response_model=ProxyHealthResponse)
async def get_health_stats(
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """
    Get detailed health statistics for the proxy pool.
    
    Returns:
    - Health status summary
    - Recent failure information
    - Ban detection statistics
    - Circuit breaker status
    """
    try:
        proxies = proxy_manager.list_proxies()
        
        # Health summary
        health_summary = {
            "healthy": len([p for p in proxies if p.is_healthy]),
            "unhealthy": len([p for p in proxies if not p.is_healthy and p.status != ProxyStatus.BANNED]),
            "banned": len([p for p in proxies if p.status == ProxyStatus.BANNED]),
            "never_tested": len([p for p in proxies if p.metrics.total_requests == 0])
        }
        
        # Recent failures (proxies with consecutive failures)
        recent_failures = []
        for proxy in proxies:
            if proxy.metrics.consecutive_failures > 0:
                recent_failures.append({
                    "proxy_id": proxy.id,
                    "host": proxy.host,
                    "port": proxy.port,
                    "consecutive_failures": proxy.metrics.consecutive_failures,
                    "last_check": proxy.metrics.last_check.isoformat() if proxy.metrics.last_check else None,
                    "status": proxy.status.value
                })
        
        # Sort by consecutive failures (worst first)
        recent_failures.sort(key=lambda x: x["consecutive_failures"], reverse=True)
        recent_failures = recent_failures[:20]  # Limit to top 20
        
        # Ban detection statistics
        ban_scores = [p.metrics.ban_score for p in proxies]
        ban_detection_stats = {
            "total_proxies_with_ban_score": len([s for s in ban_scores if s > 0]),
            "high_ban_risk_proxies": len([s for s in ban_scores if s >= 0.7]),
            "medium_ban_risk_proxies": len([s for s in ban_scores if 0.3 <= s < 0.7]),
            "low_ban_risk_proxies": len([s for s in ban_scores if 0 < s < 0.3]),
            "average_ban_score": sum(ban_scores) / len(ban_scores) if ban_scores else 0
        }
        
        # Circuit breaker statistics (from health checker)
        health_checker_stats = proxy_manager.health_checker.get_stats()
        circuit_breaker_stats = {
            "currently_checking": health_checker_stats.get("currently_checking", 0),
            "circuit_breakers_open": health_checker_stats.get("circuit_breakers_open", 0),
            "max_concurrent_checks": health_checker_stats.get("max_concurrent_checks", 0),
            "total_proxies_tracked": health_checker_stats.get("total_proxies_tracked", 0)
        }
        
        return ProxyHealthResponse(
            health_summary=health_summary,
            recent_failures=recent_failures,
            ban_detection_stats=ban_detection_stats,
            circuit_breaker_stats=circuit_breaker_stats
        )
        
    except Exception as e:
        logger.error(f"Error getting health stats: {str(e)}")
        raise


@router.get("/system", response_model=SystemStatsResponse)
async def get_system_stats(
    proxy_manager: ProxyManager = Depends(get_proxy_manager)
):
    """
    Get comprehensive system-wide statistics.
    
    Combines all statistics into a single comprehensive response.
    """
    try:
        # Get all individual stats
        proxy_stats = await get_proxy_stats_overview(proxy_manager)
        performance_stats = await get_performance_stats(proxy_manager)
        health_stats = await get_health_stats(proxy_manager)
        
        # Get monitoring stats
        monitoring_stats = {
            "health_checker": proxy_manager.health_checker.get_stats(),
            "uptime_seconds": (datetime.utcnow() - datetime.utcnow()).total_seconds(),  # Placeholder
            "memory_usage": "N/A",  # Could add memory monitoring
            "active_connections": "N/A"  # Could add connection monitoring
        }
        
        return SystemStatsResponse(
            proxy_pool=proxy_stats,
            performance=performance_stats,
            health=health_stats,
            monitoring=monitoring_stats
        )
        
    except Exception as e:
        logger.error(f"Error getting system stats: {str(e)}")
        raise


@router.get("/trends")
async def get_performance_trends(
    proxy_manager: ProxyManager = Depends(get_proxy_manager),
    hours: int = Query(default=24, ge=1, le=168, description="Hours of trend data to include")
):
    """
    Get performance trend data for the specified time period.
    
    Note: This is a placeholder implementation. In a production system,
    you would store historical metrics in a time-series database.
    """
    try:
        proxies = proxy_manager.list_proxies()
        
        # Placeholder trend data (in production, this would come from historical storage)
        trends = {
            "time_period_hours": hours,
            "current_metrics": {
                "total_proxies": len(proxies),
                "healthy_proxies": len([p for p in proxies if p.is_healthy]),
                "average_success_rate": sum(p.metrics.success_rate for p in proxies) / len(proxies) if proxies else 0,
                "average_latency": sum(p.metrics.latency_ms for p in proxies if p.metrics.latency_ms > 0) / len([p for p in proxies if p.metrics.latency_ms > 0]) if proxies else 0
            },
            "trend_note": "Historical trend data would be available with proper time-series storage implementation"
        }
        
        return trends
        
    except Exception as e:
        logger.error(f"Error getting performance trends: {str(e)}")
        raise


@router.get("/export")
async def export_stats(
    proxy_manager: ProxyManager = Depends(get_proxy_manager),
    format: str = Query(default="json", regex="^(json|csv)$", description="Export format")
):
    """
    Export proxy statistics in various formats.
    
    Supports JSON and CSV export formats for external analysis.
    """
    try:
        proxies = proxy_manager.list_proxies()
        
        if format == "json":
            export_data = []
            for proxy in proxies:
                export_data.append({
                    "id": proxy.id,
                    "host": proxy.host,
                    "port": proxy.port,
                    "protocol": proxy.protocol.value,
                    "status": proxy.status.value,
                    "score": proxy.score,
                    "is_healthy": proxy.is_healthy,
                    "latency_ms": proxy.metrics.latency_ms,
                    "success_rate": proxy.metrics.success_rate,
                    "total_requests": proxy.metrics.total_requests,
                    "successful_requests": proxy.metrics.successful_requests,
                    "failed_requests": proxy.metrics.failed_requests,
                    "consecutive_failures": proxy.metrics.consecutive_failures,
                    "ban_score": proxy.metrics.ban_score,
                    "last_check": proxy.metrics.last_check.isoformat() if proxy.metrics.last_check else None,
                    "created_at": proxy.created_at.isoformat(),
                    "updated_at": proxy.updated_at.isoformat()
                })
            
            return {
                "format": "json",
                "exported_at": datetime.utcnow().isoformat(),
                "total_proxies": len(export_data),
                "data": export_data
            }
        
        elif format == "csv":
            # For CSV, return a simplified format
            csv_data = []
            csv_data.append("id,host,port,protocol,status,score,is_healthy,latency_ms,success_rate,total_requests")
            
            for proxy in proxies:
                csv_data.append(
                    f"{proxy.id},{proxy.host},{proxy.port},{proxy.protocol.value},"
                    f"{proxy.status.value},{proxy.score:.3f},{proxy.is_healthy},"
                    f"{proxy.metrics.latency_ms:.1f},{proxy.metrics.success_rate:.3f},"
                    f"{proxy.metrics.total_requests}"
                )
            
            return {
                "format": "csv",
                "exported_at": datetime.utcnow().isoformat(),
                "total_proxies": len(proxies),
                "data": "\n".join(csv_data)
            }
            
    except Exception as e:
        logger.error(f"Error exporting stats: {str(e)}")
        raise