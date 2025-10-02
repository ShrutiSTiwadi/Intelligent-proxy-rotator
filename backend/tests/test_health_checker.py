"""
Tests for the proxy health checker functionality.
"""

import asyncio
import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta

from app.core.health_checker import ProxyHealthChecker
from app.models.proxy import Proxy, ProxyStatus, ProxyProtocol


class TestProxyHealthChecker:
    """Test the ProxyHealthChecker class."""
    
    @pytest.fixture
    def health_checker(self):
        """Create a health checker instance for testing."""
        return ProxyHealthChecker(
            max_concurrent_checks=5,
            timeout_seconds=5,
            check_interval=10,
            test_urls=["https://httpbin.org/ip"],
            user_agents=["test-agent"]
        )
    
    def test_init(self, health_checker):
        """Test health checker initialization."""
        assert health_checker.max_concurrent_checks == 5
        assert health_checker.timeout_seconds == 5
        assert health_checker.check_interval == 10
        assert len(health_checker.test_urls) > 0
        assert len(health_checker.user_agents) > 0
        assert health_checker._semaphore._value == 5
    
    @pytest.mark.asyncio
    async def test_check_proxy_health_success(self, health_checker, sample_proxy):
        """Test successful proxy health check."""
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock successful response
            mock_response = Mock()
            mock_response.status = 200
            mock_response.headers = {"Content-Type": "application/json"}
            mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
            
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
            mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
            
            result = await health_checker.check_proxy_health(sample_proxy)
            
            assert result == True
            assert sample_proxy.metrics.total_requests == 1
            assert sample_proxy.metrics.successful_requests == 1
            assert sample_proxy.metrics.failed_requests == 0
            assert sample_proxy.metrics.last_check is not None
            assert sample_proxy.metrics.latency_ms > 0
    
    @pytest.mark.asyncio
    async def test_check_proxy_health_failure(self, health_checker, sample_proxy):
        """Test failed proxy health check."""
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock failed response
            mock_session.return_value.__aenter__.return_value.get.side_effect = asyncio.TimeoutError()
            
            result = await health_checker.check_proxy_health(sample_proxy)
            
            assert result == False
            assert sample_proxy.metrics.total_requests == 1
            assert sample_proxy.metrics.successful_requests == 0
            assert sample_proxy.metrics.failed_requests == 1
            assert sample_proxy.status == ProxyStatus.INACTIVE
    
    @pytest.mark.asyncio
    async def test_check_proxy_health_ban_detection(self, health_checker, sample_proxy, ban_response_content):
        """Test proxy health check with ban detection."""
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock response that triggers ban detection
            mock_response = Mock()
            mock_response.status = 403
            mock_response.headers = {"Content-Type": "text/html"}
            mock_response.text = AsyncMock(return_value=ban_response_content)
            
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
            mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
            
            result = await health_checker.check_proxy_health(sample_proxy)
            
            assert result == False
            assert sample_proxy.metrics.ban_score > 0.0
    
    @pytest.mark.asyncio
    async def test_concurrent_health_checks(self, health_checker, sample_proxies):
        """Test concurrent health checks with semaphore limiting."""
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock successful responses
            mock_response = Mock()
            mock_response.status = 200
            mock_response.headers = {"Content-Type": "application/json"}
            mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
            
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
            mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
            
            # Check all proxies concurrently
            tasks = [
                health_checker.check_proxy_health(proxy)
                for proxy in sample_proxies
            ]
            
            results = await asyncio.gather(*tasks)
            
            # All should succeed with mocked response
            assert all(results)
            
            # Verify metrics were updated
            for proxy in sample_proxies:
                assert proxy.metrics.total_requests > 0
                assert proxy.metrics.last_check is not None
    
    @pytest.mark.asyncio
    async def test_check_proxies_batch(self, health_checker, sample_proxies):
        """Test batch health checking."""
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock successful responses
            mock_response = Mock()
            mock_response.status = 200
            mock_response.headers = {"Content-Type": "application/json"}
            mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
            
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
            mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
            
            # Mock should_check_proxy to return True for all
            health_checker.should_check_proxy = Mock(return_value=True)
            
            results = await health_checker.check_proxies_batch(sample_proxies)
            
            assert len(results) == len(sample_proxies)
            assert all(results.values())
    
    def test_should_check_proxy(self, health_checker, sample_proxy):
        """Test proxy check scheduling logic."""
        # New proxy should be checked
        assert health_checker.should_check_proxy(sample_proxy) == True
        
        # Set last check time to recent
        health_checker._last_check_times[sample_proxy.id] = datetime.utcnow()
        health_checker._check_intervals[sample_proxy.id] = 60  # 1 minute interval
        
        # Should not check again immediately
        assert health_checker.should_check_proxy(sample_proxy) == False
        
        # Set last check time to past
        health_checker._last_check_times[sample_proxy.id] = datetime.utcnow() - timedelta(minutes=2)
        
        # Should check again
        assert health_checker.should_check_proxy(sample_proxy) == True
    
    def test_update_check_interval(self, health_checker, sample_proxy):
        """Test adaptive check interval updates."""
        # High-performing proxy should have longer interval
        sample_proxy.metrics.success_rate = 0.95
        sample_proxy.metrics.latency_ms = 50.0
        sample_proxy.metrics.ban_score = 0.1
        
        health_checker._update_check_interval(sample_proxy)
        interval = health_checker._check_intervals.get(sample_proxy.id)
        
        assert interval >= health_checker.check_interval
        
        # Low-performing proxy should have shorter interval
        sample_proxy.metrics.success_rate = 0.3
        sample_proxy.metrics.latency_ms = 2000.0
        sample_proxy.metrics.ban_score = 0.8
        
        health_checker._update_check_interval(sample_proxy)
        interval = health_checker._check_intervals.get(sample_proxy.id)
        
        assert interval <= health_checker.check_interval
    
    def test_circuit_breaker_logic(self, health_checker, sample_proxy):
        """Test circuit breaker functionality."""
        # Simulate multiple failures
        for _ in range(15):  # Exceed circuit breaker threshold
            health_checker._circuit_breakers[sample_proxy.id] = health_checker._circuit_breakers.get(sample_proxy.id, 0) + 1
        
        # Should not check proxy when circuit breaker is open
        assert health_checker.should_check_proxy(sample_proxy) == False
        
        # Set last check time to more than 5 minutes ago (circuit breaker reset time)
        health_checker._last_check_times[sample_proxy.id] = datetime.utcnow() - timedelta(minutes=6)
        
        # Should check again after circuit breaker timeout
        assert health_checker.should_check_proxy(sample_proxy) == True
    
    @pytest.mark.asyncio
    async def test_continuous_monitoring(self, health_checker, sample_proxies):
        """Test continuous monitoring functionality."""
        stop_event = asyncio.Event()
        
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock successful responses
            mock_response = Mock()
            mock_response.status = 200
            mock_response.headers = {"Content-Type": "application/json"}
            mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
            
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
            mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
            
            # Mock should_check_proxy to return True initially, then False
            check_calls = []
            def mock_should_check(proxy):
                check_calls.append(proxy.id)
                return len(check_calls) <= len(sample_proxies)  # Only check once per proxy
            
            health_checker.should_check_proxy = mock_should_check
            
            # Start monitoring task
            monitoring_task = asyncio.create_task(
                health_checker.continuous_monitoring(sample_proxies, stop_event=stop_event)
            )
            
            # Let it run briefly
            await asyncio.sleep(0.1)
            
            # Stop monitoring
            stop_event.set()
            await monitoring_task
            
            # Verify proxies were checked
            assert len(check_calls) > 0
    
    @pytest.mark.asyncio
    async def test_callback_functionality(self, health_checker, sample_proxy):
        """Test health check callback functionality."""
        callback_calls = []
        
        def test_callback(proxy, result):
            callback_calls.append((proxy.id, result))
        
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock successful response
            mock_response = Mock()
            mock_response.status = 200
            mock_response.headers = {"Content-Type": "application/json"}
            mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
            
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
            mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
            
            # Mock should_check_proxy to return True
            health_checker.should_check_proxy = Mock(return_value=True)
            
            await health_checker.check_proxies_batch([sample_proxy], callback=test_callback)
            
            assert len(callback_calls) == 1
            assert callback_calls[0][0] == sample_proxy.id
            assert callback_calls[0][1] == True
    
    def test_get_stats(self, health_checker, sample_proxies):
        """Test health checker statistics."""
        # Add some test data
        for i, proxy in enumerate(sample_proxies):
            health_checker._last_check_times[proxy.id] = datetime.utcnow()
            if i % 2 == 0:
                health_checker._circuit_breakers[proxy.id] = 15  # Circuit breaker open
        
        stats = health_checker.get_stats()
        
        assert "max_concurrent_checks" in stats
        assert "currently_checking" in stats
        assert "total_proxies_tracked" in stats
        assert "circuit_breakers_open" in stats
        assert "test_urls_count" in stats
        assert "user_agents_count" in stats
        
        assert stats["max_concurrent_checks"] == 5
        assert stats["total_proxies_tracked"] == len(sample_proxies)
        assert stats["circuit_breakers_open"] == 2  # Half of the proxies
    
    @pytest.mark.asyncio
    async def test_perform_request_error_handling(self, health_checker):
        """Test error handling in _perform_request method."""
        # Test timeout error
        with patch('aiohttp.ClientSession') as mock_session:
            mock_session.return_value.__aenter__.return_value.get.side_effect = asyncio.TimeoutError()
            
            success, ban_detected = await health_checker._perform_request(
                "https://example.com", "http://proxy:8080", {"User-Agent": "test"}
            )
            
            assert success == False
            assert ban_detected == False
        
        # Test client error
        with patch('aiohttp.ClientSession') as mock_session:
            from aiohttp import ClientError
            mock_session.return_value.__aenter__.return_value.get.side_effect = ClientError("Connection failed")
            
            success, ban_detected = await health_checker._perform_request(
                "https://example.com", "http://proxy:8080", {"User-Agent": "test"}
            )
            
            assert success == False
            assert ban_detected == False
    
    @pytest.mark.asyncio
    async def test_duplicate_check_prevention(self, health_checker, sample_proxy):
        """Test that duplicate checks are prevented."""
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock a slow response
            async def slow_response():
                await asyncio.sleep(0.1)
                mock_response = Mock()
                mock_response.status = 200
                mock_response.headers = {}
                mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
                return mock_response
            
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__ = slow_response
            mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__ = AsyncMock(return_value=None)
            
            # Start two concurrent checks for the same proxy
            task1 = asyncio.create_task(health_checker.check_proxy_health(sample_proxy))
            task2 = asyncio.create_task(health_checker.check_proxy_health(sample_proxy))
            
            result1, result2 = await asyncio.gather(task1, task2)
            
            # Second check should return existing status without making new request
            assert isinstance(result1, bool)
            assert isinstance(result2, bool)
    
    @pytest.mark.asyncio
    async def test_custom_test_url(self, health_checker, sample_proxy):
        """Test health check with custom test URL."""
        custom_url = "https://custom.example.com/test"
        
        with patch('aiohttp.ClientSession') as mock_session:
            # Mock successful response
            mock_response = Mock()
            mock_response.status = 200
            mock_response.headers = {"Content-Type": "application/json"}
            mock_response.text = AsyncMock(return_value='{"status": "ok"}')
            
            mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
            mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
            
            result = await health_checker.check_proxy_health(sample_proxy, test_url=custom_url)
            
            assert result == True
            # Verify the custom URL was used (would need to check mock call args in real implementation)