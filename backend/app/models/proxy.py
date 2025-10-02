"""
Proxy data models and enums for the Intelligent Proxy Rotator system.
"""

from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, validator
import uuid


class ProxyStatus(str, Enum):
    """Enumeration of possible proxy statuses."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    BANNED = "banned"
    TIMEOUT = "timeout"
    CHECKING = "checking"
    UNKNOWN = "unknown"


class ProxyProtocol(str, Enum):
    """Supported proxy protocols."""
    HTTP = "http"
    HTTPS = "https"
    SOCKS4 = "socks4"
    SOCKS5 = "socks5"


class ProxyHealthMetrics(BaseModel):
    """Health metrics for a proxy."""
    latency_ms: float = Field(default=0.0, description="Average latency in milliseconds")
    success_rate: float = Field(default=0.0, ge=0.0, le=1.0, description="Success rate (0.0 to 1.0)")
    total_requests: int = Field(default=0, ge=0, description="Total number of requests made")
    successful_requests: int = Field(default=0, ge=0, description="Number of successful requests")
    failed_requests: int = Field(default=0, ge=0, description="Number of failed requests")
    last_check: Optional[datetime] = Field(default=None, description="Last health check timestamp")
    consecutive_failures: int = Field(default=0, ge=0, description="Number of consecutive failures")
    ban_score: float = Field(default=0.0, ge=0.0, le=1.0, description="Ban detection score (0.0 to 1.0)")
    
    @validator('successful_requests', 'failed_requests')
    def validate_request_counts(cls, v, values):
        """Ensure request counts are consistent."""
        if 'total_requests' in values and v > values['total_requests']:
            raise ValueError("Request count cannot exceed total requests")
        return v


class Proxy(BaseModel):
    """Proxy model with health monitoring capabilities."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique proxy identifier")
    host: str = Field(..., description="Proxy host/IP address")
    port: int = Field(..., ge=1, le=65535, description="Proxy port number")
    protocol: ProxyProtocol = Field(default=ProxyProtocol.HTTP, description="Proxy protocol")
    username: Optional[str] = Field(default=None, description="Authentication username")
    password: Optional[str] = Field(default=None, description="Authentication password")
    status: ProxyStatus = Field(default=ProxyStatus.UNKNOWN, description="Current proxy status")
    metrics: ProxyHealthMetrics = Field(default_factory=ProxyHealthMetrics, description="Health metrics")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    tags: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata tags")
    
    @property
    def url(self) -> str:
        """Generate proxy URL for HTTP clients."""
        auth = ""
        if self.username and self.password:
            auth = f"{self.username}:{self.password}@"
        return f"{self.protocol.value}://{auth}{self.host}:{self.port}"
    
    @property
    def score(self) -> float:
        """
        Calculate overall proxy score based on multiple factors.
        Higher score indicates better proxy performance.
        """
        if self.status == ProxyStatus.BANNED:
            return 0.0
        
        if self.metrics.total_requests == 0:
            return 0.5  # Neutral score for untested proxies
        
        # Base score from success rate (0.0 to 1.0)
        success_score = self.metrics.success_rate
        
        # Latency score (lower latency = higher score)
        # Normalize latency: 0-100ms = 1.0, 100-500ms = 0.8, 500-1000ms = 0.5, >1000ms = 0.2
        if self.metrics.latency_ms <= 100:
            latency_score = 1.0
        elif self.metrics.latency_ms <= 500:
            latency_score = 0.8
        elif self.metrics.latency_ms <= 1000:
            latency_score = 0.5
        else:
            latency_score = 0.2
        
        # Ban score penalty (higher ban score = lower overall score)
        ban_penalty = 1.0 - self.metrics.ban_score
        
        # Consecutive failures penalty
        failure_penalty = max(0.1, 1.0 - (self.metrics.consecutive_failures * 0.1))
        
        # Weighted combination of all factors
        total_score = (
            success_score * 0.4 +      # 40% weight on success rate
            latency_score * 0.3 +      # 30% weight on latency
            ban_penalty * 0.2 +        # 20% weight on ban avoidance
            failure_penalty * 0.1      # 10% weight on failure streak
        )
        
        return min(1.0, max(0.0, total_score))
    
    @property
    def is_healthy(self) -> bool:
        """Determine if proxy is considered healthy."""
        return (
            self.status == ProxyStatus.ACTIVE and
            self.metrics.success_rate >= 0.7 and
            self.metrics.consecutive_failures < 3 and
            self.metrics.ban_score < 0.5
        )
    
    def update_metrics(self, success: bool, latency_ms: float, ban_detected: bool = False):
        """Update proxy metrics after a request."""
        self.metrics.total_requests += 1
        self.updated_at = datetime.utcnow()
        
        if success:
            self.metrics.successful_requests += 1
            self.metrics.consecutive_failures = 0
        else:
            self.metrics.failed_requests += 1
            self.metrics.consecutive_failures += 1
        
        # Update success rate
        self.metrics.success_rate = self.metrics.successful_requests / self.metrics.total_requests
        
        # Update average latency (exponential moving average)
        alpha = 0.3  # Smoothing factor
        if self.metrics.latency_ms == 0:
            self.metrics.latency_ms = latency_ms
        else:
            self.metrics.latency_ms = alpha * latency_ms + (1 - alpha) * self.metrics.latency_ms
        
        # Update ban score if ban detected
        if ban_detected:
            self.metrics.ban_score = min(1.0, self.metrics.ban_score + 0.2)
        else:
            # Gradually decrease ban score over time
            self.metrics.ban_score = max(0.0, self.metrics.ban_score - 0.01)
        
        # Update status based on metrics
        self._update_status()
    
    def _update_status(self):
        """Update proxy status based on current metrics."""
        if self.metrics.ban_score >= 0.8:
            self.status = ProxyStatus.BANNED
        elif self.metrics.consecutive_failures >= 5:
            self.status = ProxyStatus.INACTIVE
        elif self.metrics.success_rate >= 0.7:
            self.status = ProxyStatus.ACTIVE
        else:
            self.status = ProxyStatus.INACTIVE
    
    class Config:
        """Pydantic configuration."""
        use_enum_values = True
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class ProxyPoolStats(BaseModel):
    """Statistics for the entire proxy pool."""
    total_proxies: int = 0
    active_proxies: int = 0
    inactive_proxies: int = 0
    banned_proxies: int = 0
    average_latency: float = 0.0
    average_success_rate: float = 0.0
    total_requests: int = 0
    last_updated: datetime = Field(default_factory=datetime.utcnow)