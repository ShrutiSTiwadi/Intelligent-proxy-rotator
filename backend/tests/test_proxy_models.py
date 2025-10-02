"""
Tests for proxy data models and validation.
"""

import pytest
from datetime import datetime, timedelta
from pydantic import ValidationError

from app.models.proxy import (
    Proxy, ProxyStatus, ProxyProtocol, ProxyHealthMetrics, ProxyPoolStats
)


class TestProxyHealthMetrics:
    """Test the ProxyHealthMetrics model."""
    
    def test_default_values(self):
        """Test that default values are set correctly."""
        metrics = ProxyHealthMetrics()
        
        assert metrics.latency_ms == 0.0
        assert metrics.success_rate == 0.0
        assert metrics.total_requests == 0
        assert metrics.successful_requests == 0
        assert metrics.failed_requests == 0
        assert metrics.consecutive_failures == 0
        assert metrics.ban_score == 0.0
        assert metrics.last_check is None
    
    def test_success_rate_validation(self):
        """Test that success rate is validated to be between 0 and 1."""
        # Valid success rates
        metrics = ProxyHealthMetrics(success_rate=0.5)
        assert metrics.success_rate == 0.5
        
        metrics = ProxyHealthMetrics(success_rate=0.0)
        assert metrics.success_rate == 0.0
        
        metrics = ProxyHealthMetrics(success_rate=1.0)
        assert metrics.success_rate == 1.0
        
        # Invalid success rates
        with pytest.raises(ValidationError):
            ProxyHealthMetrics(success_rate=-0.1)
        
        with pytest.raises(ValidationError):
            ProxyHealthMetrics(success_rate=1.1)
    
    def test_ban_score_validation(self):
        """Test that ban score is validated to be between 0 and 1."""
        # Valid ban scores
        metrics = ProxyHealthMetrics(ban_score=0.3)
        assert metrics.ban_score == 0.3
        
        # Invalid ban scores
        with pytest.raises(ValidationError):
            ProxyHealthMetrics(ban_score=-0.1)
        
        with pytest.raises(ValidationError):
            ProxyHealthMetrics(ban_score=1.5)
    
    def test_request_count_validation(self):
        """Test that request counts are non-negative."""
        # Valid counts
        metrics = ProxyHealthMetrics(
            total_requests=100,
            successful_requests=80,
            failed_requests=20
        )
        assert metrics.total_requests == 100
        assert metrics.successful_requests == 80
        assert metrics.failed_requests == 20
        
        # Invalid counts
        with pytest.raises(ValidationError):
            ProxyHealthMetrics(total_requests=-1)
        
        with pytest.raises(ValidationError):
            ProxyHealthMetrics(successful_requests=-1)
        
        with pytest.raises(ValidationError):
            ProxyHealthMetrics(failed_requests=-1)


class TestProxy:
    """Test the Proxy model."""
    
    def test_basic_proxy_creation(self):
        """Test creating a basic proxy."""
        proxy = Proxy(host="127.0.0.1", port=8080)
        
        assert proxy.host == "127.0.0.1"
        assert proxy.port == 8080
        assert proxy.protocol == ProxyProtocol.HTTP
        assert proxy.status == ProxyStatus.UNKNOWN
        assert proxy.username is None
        assert proxy.password is None
        assert isinstance(proxy.metrics, ProxyHealthMetrics)
        assert isinstance(proxy.created_at, datetime)
        assert isinstance(proxy.updated_at, datetime)
        assert proxy.tags == {}
    
    def test_proxy_with_authentication(self):
        """Test creating a proxy with authentication."""
        proxy = Proxy(
            host="proxy.example.com",
            port=3128,
            protocol=ProxyProtocol.HTTPS,
            username="user",
            password="pass"
        )
        
        assert proxy.username == "user"
        assert proxy.password == "pass"
        assert proxy.protocol == ProxyProtocol.HTTPS
    
    def test_proxy_url_property(self):
        """Test the proxy URL property generation."""
        # Without authentication
        proxy = Proxy(host="127.0.0.1", port=8080)
        assert proxy.url == "http://127.0.0.1:8080"
        
        # With authentication
        proxy = Proxy(
            host="proxy.example.com",
            port=3128,
            protocol=ProxyProtocol.HTTPS,
            username="user",
            password="pass"
        )
        assert proxy.url == "https://user:pass@proxy.example.com:3128"
        
        # SOCKS5 proxy
        proxy = Proxy(
            host="socks.example.com",
            port=1080,
            protocol=ProxyProtocol.SOCKS5
        )
        assert proxy.url == "socks5://socks.example.com:1080"
    
    def test_proxy_score_calculation(self):
        """Test the proxy score calculation."""
        proxy = Proxy(host="127.0.0.1", port=8080)
        
        # New proxy with no requests should have neutral score
        assert proxy.score == 0.5
        
        # Set up metrics for a high-performing proxy
        proxy.metrics.total_requests = 1000
        proxy.metrics.successful_requests = 950
        proxy.metrics.failed_requests = 50
        proxy.metrics.success_rate = 0.95
        proxy.metrics.latency_ms = 50.0
        proxy.metrics.ban_score = 0.1
        proxy.metrics.consecutive_failures = 0
        
        score = proxy.score
        assert score > 0.8  # Should be a high score
        
        # Test low-performing proxy
        proxy.metrics.success_rate = 0.3
        proxy.metrics.latency_ms = 2000.0
        proxy.metrics.ban_score = 0.8
        proxy.metrics.consecutive_failures = 5
        
        score = proxy.score
        assert score < 0.3  # Should be a low score
    
    def test_banned_proxy_score(self):
        """Test that banned proxies always have zero score."""
        proxy = Proxy(host="127.0.0.1", port=8080)
        proxy.status = ProxyStatus.BANNED
        proxy.metrics.success_rate = 1.0  # Even with perfect metrics
        proxy.metrics.latency_ms = 10.0
        
        assert proxy.score == 0.0
    
    def test_is_healthy_property(self):
        """Test the is_healthy property."""
        proxy = Proxy(host="127.0.0.1", port=8080)
        
        # Initially not healthy (no requests)
        assert not proxy.is_healthy
        
        # Set up healthy proxy
        proxy.status = ProxyStatus.ACTIVE
        proxy.metrics.success_rate = 0.8
        proxy.metrics.consecutive_failures = 0
        proxy.metrics.ban_score = 0.2
        
        assert proxy.is_healthy
        
        # Test unhealthy conditions
        proxy.metrics.success_rate = 0.5  # Below threshold
        assert not proxy.is_healthy
        
        proxy.metrics.success_rate = 0.8
        proxy.metrics.consecutive_failures = 5  # Too many failures
        assert not proxy.is_healthy
        
        proxy.metrics.consecutive_failures = 0
        proxy.metrics.ban_score = 0.8  # High ban score
        assert not proxy.is_healthy
    
    def test_update_metrics(self):
        """Test updating proxy metrics."""
        proxy = Proxy(host="127.0.0.1", port=8080)
        
        # Test successful request
        proxy.update_metrics(success=True, latency_ms=100.0)
        
        assert proxy.metrics.total_requests == 1
        assert proxy.metrics.successful_requests == 1
        assert proxy.metrics.failed_requests == 0
        assert proxy.metrics.success_rate == 1.0
        assert proxy.metrics.latency_ms == 100.0
        assert proxy.metrics.consecutive_failures == 0
        assert proxy.status == ProxyStatus.ACTIVE
        
        # Test failed request
        proxy.update_metrics(success=False, latency_ms=200.0)
        
        assert proxy.metrics.total_requests == 2
        assert proxy.metrics.successful_requests == 1
        assert proxy.metrics.failed_requests == 1
        assert proxy.metrics.success_rate == 0.5
        assert proxy.metrics.consecutive_failures == 1
        
        # Test ban detection
        proxy.update_metrics(success=False, latency_ms=150.0, ban_detected=True)
        
        assert proxy.metrics.ban_score > 0.0
        assert proxy.metrics.consecutive_failures == 2
    
    def test_status_update_based_on_metrics(self):
        """Test that proxy status is updated based on metrics."""
        proxy = Proxy(host="127.0.0.1", port=8080)
        
        # High ban score should set status to BANNED
        proxy.metrics.ban_score = 0.9
        proxy.update_metrics(success=False, latency_ms=100.0)
        assert proxy.status == ProxyStatus.BANNED
        
        # Reset and test consecutive failures
        proxy = Proxy(host="127.0.0.1", port=8080)
        for _ in range(6):  # 6 consecutive failures
            proxy.update_metrics(success=False, latency_ms=100.0)
        assert proxy.status == ProxyStatus.INACTIVE
        
        # Test good performance
        proxy = Proxy(host="127.0.0.1", port=8080)
        for _ in range(10):  # 10 successful requests
            proxy.update_metrics(success=True, latency_ms=50.0)
        assert proxy.status == ProxyStatus.ACTIVE
    
    def test_port_validation(self):
        """Test that port numbers are validated."""
        # Valid ports
        proxy = Proxy(host="127.0.0.1", port=1)
        assert proxy.port == 1
        
        proxy = Proxy(host="127.0.0.1", port=65535)
        assert proxy.port == 65535
        
        # Invalid ports
        with pytest.raises(ValidationError):
            Proxy(host="127.0.0.1", port=0)
        
        with pytest.raises(ValidationError):
            Proxy(host="127.0.0.1", port=65536)
        
        with pytest.raises(ValidationError):
            Proxy(host="127.0.0.1", port=-1)
    
    def test_host_validation(self):
        """Test that host is required."""
        with pytest.raises(ValidationError):
            Proxy(port=8080)  # Missing host
    
    def test_proxy_serialization(self):
        """Test that proxy can be serialized to JSON."""
        proxy = Proxy(
            host="127.0.0.1",
            port=8080,
            protocol=ProxyProtocol.HTTPS,
            username="user",
            password="pass",
            tags={"env": "test"}
        )
        
        # Update some metrics
        proxy.update_metrics(success=True, latency_ms=100.0)
        
        # Serialize to dict
        proxy_dict = proxy.dict()
        
        assert proxy_dict["host"] == "127.0.0.1"
        assert proxy_dict["port"] == 8080
        assert proxy_dict["protocol"] == "https"
        assert proxy_dict["username"] == "user"
        assert proxy_dict["password"] == "pass"
        assert proxy_dict["tags"] == {"env": "test"}
        assert "metrics" in proxy_dict
        assert "created_at" in proxy_dict
        assert "updated_at" in proxy_dict


class TestProxyPoolStats:
    """Test the ProxyPoolStats model."""
    
    def test_default_values(self):
        """Test default values for pool stats."""
        stats = ProxyPoolStats()
        
        assert stats.total_proxies == 0
        assert stats.active_proxies == 0
        assert stats.inactive_proxies == 0
        assert stats.banned_proxies == 0
        assert stats.average_latency == 0.0
        assert stats.average_success_rate == 0.0
        assert stats.total_requests == 0
        assert isinstance(stats.last_updated, datetime)
    
    def test_stats_with_values(self):
        """Test stats with actual values."""
        stats = ProxyPoolStats(
            total_proxies=100,
            active_proxies=80,
            inactive_proxies=15,
            banned_proxies=5,
            average_latency=150.5,
            average_success_rate=0.85,
            total_requests=50000
        )
        
        assert stats.total_proxies == 100
        assert stats.active_proxies == 80
        assert stats.inactive_proxies == 15
        assert stats.banned_proxies == 5
        assert stats.average_latency == 150.5
        assert stats.average_success_rate == 0.85
        assert stats.total_requests == 50000


class TestEnums:
    """Test enum classes."""
    
    def test_proxy_status_enum(self):
        """Test ProxyStatus enum values."""
        assert ProxyStatus.ACTIVE == "active"
        assert ProxyStatus.INACTIVE == "inactive"
        assert ProxyStatus.BANNED == "banned"
        assert ProxyStatus.TIMEOUT == "timeout"
        assert ProxyStatus.CHECKING == "checking"
        assert ProxyStatus.UNKNOWN == "unknown"
    
    def test_proxy_protocol_enum(self):
        """Test ProxyProtocol enum values."""
        assert ProxyProtocol.HTTP == "http"
        assert ProxyProtocol.HTTPS == "https"
        assert ProxyProtocol.SOCKS4 == "socks4"
        assert ProxyProtocol.SOCKS5 == "socks5"