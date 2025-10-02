"""
Integration tests for the complete proxy rotation system.
"""

import asyncio
import pytest
from unittest.mock import patch, AsyncMock, Mock
import time

from app.core.proxy_manager import ProxyManager
from app.models.proxy import Proxy, ProxyStatus, ProxyProtocol


class TestProxyManagerIntegration:
    """Test the complete proxy manager integration."""
    
    @pytest.mark.asyncio
    async def test_complete_proxy_lifecycle(self):
        """Test the complete lifecycle of a proxy from addition to removal."""
        manager = ProxyManager(
            max_concurrent_checks=5,
            health_check_interval=1,  # Short interval for testing
            max_pool_size=10
        )
        
        try:
            # Create a test proxy
            proxy = Proxy(
                host="test-proxy.example.com",
                port=8080,
                protocol=ProxyProtocol.HTTP,
                username="testuser",
                password="testpass"
            )
            
            with patch('aiohttp.ClientSession') as mock_session:
                # Mock successful health check
                mock_response = Mock()
                mock_response.status = 200
                mock_response.headers = {"Content-Type": "application/json"}
                mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
                
                mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
                mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
                
                # Add proxy to manager
                success = await manager.add_proxy(proxy)
                assert success == True
                assert proxy.id in manager.proxies
                
                # Verify initial health check was performed
                assert proxy.metrics.total_requests > 0
                assert proxy.status == ProxyStatus.ACTIVE
                
                # Test proxy selection
                selected = await manager.select_proxy(method='best')
                assert selected is not None
                assert selected.id == proxy.id
                
                # Test different selection methods
                selected_random = await manager.select_proxy(method='weighted_random')
                assert selected_random is not None
                
                selected_rr = await manager.select_proxy(method='round_robin')
                assert selected_rr is not None
                
                # Get pool stats
                stats = manager.get_pool_stats()
                assert stats.total_proxies == 1
                assert stats.active_proxies == 1
                
                # Remove proxy
                removed = await manager.remove_proxy(proxy.id)
                assert removed == True
                assert proxy.id not in manager.proxies
                
        finally:
            await manager.stop_monitoring()
    
    @pytest.mark.asyncio
    async def test_multiple_proxies_management(self, sample_proxies):
        """Test managing multiple proxies with different performance levels."""
        manager = ProxyManager(
            max_concurrent_checks=10,
            health_check_interval=1,
            max_pool_size=50
        )
        
        try:
            with patch('aiohttp.ClientSession') as mock_session:
                # Mock different responses for different proxies
                def mock_response_factory(proxy_host):
                    mock_response = Mock()
                    if "proxy1" in proxy_host:
                        mock_response.status = 200
                        mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
                    elif "proxy2" in proxy_host:
                        mock_response.status = 200
                        mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.2"}')
                    elif "proxy3" in proxy_host:
                        mock_response.status = 503
                        mock_response.text = AsyncMock(return_value='Service Unavailable')
                    else:  # proxy4 (banned)
                        mock_response.status = 403
                        mock_response.text = AsyncMock(return_value='Access Denied - IP Blocked')
                    
                    mock_response.headers = {"Content-Type": "application/json"}
                    return mock_response
                
                # Set up mock to return different responses
                async def mock_get(*args, **kwargs):
                    proxy_url = kwargs.get('proxy', '')
                    host = proxy_url.split('://')[1].split(':')[0] if '://' in proxy_url else 'unknown'
                    return mock_response_factory(host)
                
                mock_session.return_value.__aenter__.return_value.get = mock_get
                
                # Add all sample proxies
                for proxy in sample_proxies:
                    success = await manager.add_proxy(proxy)
                    assert success == True
                
                # Wait a moment for health checks to complete
                await asyncio.sleep(0.1)
                
                # Verify proxies were added
                assert len(manager.proxies) == len(sample_proxies)
                
                # Test proxy selection with different methods
                best_proxy = await manager.select_proxy(method='best')
                assert best_proxy is not None
                assert best_proxy.status == ProxyStatus.ACTIVE
                
                # Test context-aware selection
                context = {"domain": "example.com", "request_type": "GET"}
                contextual_proxy = await manager.select_proxy(method='best', context=context)
                assert contextual_proxy is not None
                
                # Test exclusion
                excluded_ids = [best_proxy.id]
                alternative_proxy = await manager.select_proxy(
                    method='best',
                    exclude_ids=excluded_ids
                )
                if alternative_proxy:  # Might be None if only one healthy proxy
                    assert alternative_proxy.id != best_proxy.id
                
                # Get top performers
                top_proxies = manager.get_top_proxies(count=3)
                assert len(top_proxies) <= 3
                assert all(isinstance(item, tuple) and len(item) == 2 for item in top_proxies)
                
                # Test pool statistics
                stats = manager.get_pool_stats()
                assert stats.total_proxies == len(sample_proxies)
                assert stats.active_proxies >= 0
                assert stats.inactive_proxies >= 0
                assert stats.banned_proxies >= 0
                
        finally:
            await manager.stop_monitoring()
    
    @pytest.mark.asyncio
    async def test_health_monitoring_integration(self, sample_proxies):
        """Test integration of health monitoring with proxy management."""
        manager = ProxyManager(
            max_concurrent_checks=5,
            health_check_interval=0.5,  # Very short for testing
            max_pool_size=20
        )
        
        try:
            health_check_results = []
            
            def health_callback(proxy, result):
                health_check_results.append((proxy.id, result))
            
            with patch('aiohttp.ClientSession') as mock_session:
                # Mock responses that change over time
                call_count = 0
                
                def mock_get_with_degradation(*args, **kwargs):
                    nonlocal call_count
                    call_count += 1
                    
                    mock_response = Mock()
                    # First few calls succeed, then start failing
                    if call_count <= 3:
                        mock_response.status = 200
                        mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
                    else:
                        mock_response.status = 503
                        mock_response.text = AsyncMock(return_value='Service Unavailable')
                    
                    mock_response.headers = {"Content-Type": "application/json"}
                    return mock_response
                
                mock_session.return_value.__aenter__.return_value.get = mock_get_with_degradation
                
                # Add proxies
                for proxy in sample_proxies[:2]:  # Just use first 2 for faster testing
                    await manager.add_proxy(proxy)
                
                # Start monitoring with callback
                await manager.start_monitoring()
                
                # Let monitoring run for a short time
                await asyncio.sleep(1.5)
                
                # Stop monitoring
                await manager.stop_monitoring()
                
                # Verify health checks were performed
                assert len(health_check_results) > 0
                
                # Verify proxy statuses were updated
                for proxy in manager.proxies.values():
                    assert proxy.metrics.total_requests > 0
                    assert proxy.metrics.last_check is not None
                
        finally:
            await manager.stop_monitoring()
    
    @pytest.mark.asyncio
    async def test_ban_detection_integration(self):
        """Test integration of ban detection with proxy management."""
        manager = ProxyManager(max_concurrent_checks=5, health_check_interval=10, max_pool_size=10)
        
        try:
            # Create a proxy that will be "banned"
            proxy = Proxy(host="banned-proxy.example.com", port=8080)
            
            with patch('aiohttp.ClientSession') as mock_session:
                # Mock response that triggers ban detection
                mock_response = Mock()
                mock_response.status = 403
                mock_response.headers = {"cf-ray": "123456789"}
                mock_response.text = AsyncMock(return_value="""
                    <html>
                    <head><title>Access Denied</title></head>
                    <body>
                        <h1>Access Denied</h1>
                        <p>Your IP address has been blocked due to suspicious activity.</p>
                    </body>
                    </html>
                """)
                
                mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
                mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
                
                # Add proxy and trigger health check
                await manager.add_proxy(proxy)
                
                # Verify ban was detected
                assert proxy.metrics.ban_score > 0.0
                
                # Trigger multiple health checks to increase ban score
                for _ in range(3):
                    await manager.health_checker.check_proxy_health(proxy)
                
                # Verify proxy is eventually marked as banned
                assert proxy.metrics.ban_score > 0.5
                
                # Verify proxy is not selected for routing
                selected = await manager.select_proxy(method='best')
                # Should be None since our only proxy is banned/unhealthy
                assert selected is None or selected.status != ProxyStatus.BANNED
                
        finally:
            await manager.stop_monitoring()
    
    @pytest.mark.asyncio
    async def test_performance_scoring_integration(self, sample_proxies):
        """Test integration of performance scoring with proxy selection."""
        manager = ProxyManager(max_concurrent_checks=10, health_check_interval=10, max_pool_size=20)
        
        try:
            with patch('aiohttp.ClientSession') as mock_session:
                # Mock responses with different latencies
                def mock_get_with_latency(*args, **kwargs):
                    proxy_url = kwargs.get('proxy', '')
                    
                    mock_response = Mock()
                    mock_response.status = 200
                    mock_response.headers = {"Content-Type": "application/json"}
                    
                    # Simulate different response times
                    if "proxy1" in proxy_url:
                        # Fast proxy
                        mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1", "speed": "fast"}')
                    elif "proxy2" in proxy_url:
                        # Medium proxy
                        mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.2", "speed": "medium"}')
                    else:
                        # Slow proxy
                        mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.3", "speed": "slow"}')
                    
                    return mock_response
                
                mock_session.return_value.__aenter__.return_value.get = mock_get_with_latency
                
                # Add proxies with pre-configured performance metrics
                for i, proxy in enumerate(sample_proxies[:3]):
                    await manager.add_proxy(proxy)
                    
                    # Simulate different performance levels
                    if i == 0:  # Best performer
                        proxy.metrics.success_rate = 0.95
                        proxy.metrics.latency_ms = 50.0
                        proxy.metrics.ban_score = 0.1
                        proxy.status = ProxyStatus.ACTIVE
                    elif i == 1:  # Medium performer
                        proxy.metrics.success_rate = 0.80
                        proxy.metrics.latency_ms = 150.0
                        proxy.metrics.ban_score = 0.3
                        proxy.status = ProxyStatus.ACTIVE
                    else:  # Poor performer
                        proxy.metrics.success_rate = 0.60
                        proxy.metrics.latency_ms = 500.0
                        proxy.metrics.ban_score = 0.6
                        proxy.status = ProxyStatus.INACTIVE
                
                # Test that best proxy is selected
                selected = await manager.select_proxy(method='best')
                assert selected is not None
                assert selected.score >= max(p.score for p in manager.proxies.values() if p.is_healthy)
                
                # Test weighted random selection (should favor better proxies)
                selections = []
                for _ in range(10):
                    proxy = await manager.select_proxy(method='weighted_random')
                    if proxy:
                        selections.append(proxy.id)
                
                # Best proxy should appear more frequently
                if selections:
                    best_proxy_id = max(manager.proxies.values(), key=lambda p: p.score).id
                    best_count = selections.count(best_proxy_id)
                    assert best_count > 0  # Should be selected at least once
                
                # Test context-aware selection
                context = {"request_type": "POST", "domain": "api.example.com"}
                contextual = await manager.select_proxy(method='best', context=context)
                assert contextual is not None
                
        finally:
            await manager.stop_monitoring()
    
    @pytest.mark.asyncio
    async def test_concurrent_operations(self, sample_proxies):
        """Test concurrent operations on the proxy manager."""
        manager = ProxyManager(max_concurrent_checks=20, health_check_interval=5, max_pool_size=50)
        
        try:
            with patch('aiohttp.ClientSession') as mock_session:
                # Mock successful responses
                mock_response = Mock()
                mock_response.status = 200
                mock_response.headers = {"Content-Type": "application/json"}
                mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
                
                mock_session.return_value.__aenter__.return_value.get.return_value.__aenter__.return_value = mock_response
                mock_session.return_value.__aenter__.return_value.get.return_value.__aexit__.return_value = None
                
                # Add proxies concurrently
                add_tasks = [manager.add_proxy(proxy) for proxy in sample_proxies]
                results = await asyncio.gather(*add_tasks)
                
                # All additions should succeed
                assert all(results)
                assert len(manager.proxies) == len(sample_proxies)
                
                # Perform concurrent selections
                selection_tasks = [
                    manager.select_proxy(method='best') for _ in range(10)
                ]
                selections = await asyncio.gather(*selection_tasks)
                
                # All selections should return proxies
                assert all(proxy is not None for proxy in selections)
                
                # Perform concurrent health checks
                health_tasks = [
                    manager.health_checker.check_proxy_health(proxy)
                    for proxy in list(manager.proxies.values())[:3]
                ]
                health_results = await asyncio.gather(*health_tasks)
                
                # Health checks should complete
                assert len(health_results) == 3
                
                # Test concurrent stats gathering
                stats_tasks = [manager.get_pool_stats() for _ in range(5)]
                stats_results = await asyncio.gather(*stats_tasks)
                
                # All stats should be consistent
                assert len(stats_results) == 5
                assert all(stats.total_proxies == len(sample_proxies) for stats in stats_results)
                
        finally:
            await manager.stop_monitoring()
    
    @pytest.mark.asyncio
    async def test_error_recovery(self):
        """Test error recovery and resilience."""
        manager = ProxyManager(max_concurrent_checks=5, health_check_interval=1, max_pool_size=10)
        
        try:
            proxy = Proxy(host="error-prone.example.com", port=8080)
            
            # Test with various error conditions
            error_conditions = [
                asyncio.TimeoutError(),
                ConnectionError("Connection failed"),
                Exception("Unexpected error")
            ]
            
            for error in error_conditions:
                with patch('aiohttp.ClientSession') as mock_session:
                    mock_session.return_value.__aenter__.return_value.get.side_effect = error
                    
                    # Add proxy (should handle errors gracefully)
                    result = await manager.add_proxy(proxy)
                    
                    # Should either succeed with error handling or fail gracefully
                    assert isinstance(result, bool)
                    
                    if result:
                        # If added, proxy should have recorded the failure
                        assert proxy.metrics.total_requests > 0
                        # Remove for next iteration
                        await manager.remove_proxy(proxy.id)
                
                # Reset proxy for next test
                proxy = Proxy(host="error-prone.example.com", port=8080)
            
        finally:
            await manager.stop_monitoring()
    
    @pytest.mark.asyncio
    async def test_resource_cleanup(self, sample_proxies):
        """Test proper resource cleanup."""
        manager = ProxyManager(max_concurrent_checks=5, health_check_interval=0.1, max_pool_size=20)
        
        # Add proxies
        for proxy in sample_proxies[:3]:
            await manager.add_proxy(proxy)
        
        # Start monitoring
        await manager.start_monitoring()
        
        # Let it run briefly
        await asyncio.sleep(0.2)
        
        # Stop monitoring and cleanup
        await manager.stop_monitoring()
        
        # Verify cleanup
        assert manager._monitoring_task is None or manager._monitoring_task.done()
        
        # Manager should still be functional for non-monitoring operations
        stats = manager.get_pool_stats()
        assert stats.total_proxies == 3