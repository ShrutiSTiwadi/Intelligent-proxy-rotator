"""
Integration tests for API endpoints.
"""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch
import json

from app.main import app
from app.models.proxy import Proxy, ProxyStatus, ProxyProtocol


class TestProxyEndpoints:
    """Test proxy management API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    @pytest.fixture
    def mock_proxy_manager(self):
        """Mock proxy manager for testing."""
        with patch('app.main.proxy_manager') as mock_manager:
            yield mock_manager
    
    def test_health_check(self, client):
        """Test the health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "service" in data
        assert "version" in data
    
    def test_list_proxies(self, client, mock_proxy_manager, sample_proxies):
        """Test listing proxies."""
        mock_proxy_manager.list_proxies.return_value = sample_proxies
        
        response = client.get("/api/v1/proxies/")
        assert response.status_code == 200
        
        data = response.json()
        assert "proxies" in data
        assert "total" in data
        assert "page" in data
        assert "page_size" in data
        assert len(data["proxies"]) <= len(sample_proxies)
    
    def test_list_proxies_with_filters(self, client, mock_proxy_manager, sample_proxies):
        """Test listing proxies with filters."""
        # Filter active proxies only
        active_proxies = [p for p in sample_proxies if p.status == ProxyStatus.ACTIVE]
        mock_proxy_manager.list_proxies.return_value = active_proxies
        
        response = client.get("/api/v1/proxies/?status=active&min_score=0.5")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["proxies"]) == len(active_proxies)
    
    def test_create_proxy(self, client, mock_proxy_manager):
        """Test creating a new proxy."""
        mock_proxy_manager.add_proxy = AsyncMock(return_value=True)
        
        proxy_data = {
            "host": "new-proxy.example.com",
            "port": 8080,
            "protocol": "http",
            "username": "user",
            "password": "pass",
            "tags": {"env": "test"}
        }
        
        response = client.post("/api/v1/proxies/", json=proxy_data)
        assert response.status_code == 201
        
        data = response.json()
        assert data["host"] == proxy_data["host"]
        assert data["port"] == proxy_data["port"]
        assert data["protocol"] == proxy_data["protocol"]
    
    def test_create_proxy_validation_error(self, client, mock_proxy_manager):
        """Test proxy creation with validation errors."""
        # Invalid port
        proxy_data = {
            "host": "proxy.example.com",
            "port": 70000,  # Invalid port
            "protocol": "http"
        }
        
        response = client.post("/api/v1/proxies/", json=proxy_data)
        assert response.status_code == 422  # Validation error
    
    def test_get_proxy(self, client, mock_proxy_manager, sample_proxy):
        """Test getting a specific proxy."""
        mock_proxy_manager.get_proxy.return_value = sample_proxy
        
        response = client.get(f"/api/v1/proxies/{sample_proxy.id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == sample_proxy.id
        assert data["host"] == sample_proxy.host
        assert data["port"] == sample_proxy.port
    
    def test_get_proxy_not_found(self, client, mock_proxy_manager):
        """Test getting a non-existent proxy."""
        mock_proxy_manager.get_proxy.return_value = None
        
        response = client.get("/api/v1/proxies/nonexistent")
        assert response.status_code == 404
    
    def test_update_proxy(self, client, mock_proxy_manager, sample_proxy):
        """Test updating a proxy."""
        mock_proxy_manager.get_proxy.return_value = sample_proxy
        
        update_data = {
            "username": "newuser",
            "password": "newpass",
            "tags": {"env": "production"}
        }
        
        response = client.put(f"/api/v1/proxies/{sample_proxy.id}", json=update_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == sample_proxy.id
    
    def test_delete_proxy(self, client, mock_proxy_manager):
        """Test deleting a proxy."""
        mock_proxy_manager.remove_proxy = AsyncMock(return_value=True)
        
        response = client.delete("/api/v1/proxies/test-proxy-id")
        assert response.status_code == 204
    
    def test_delete_proxy_not_found(self, client, mock_proxy_manager):
        """Test deleting a non-existent proxy."""
        mock_proxy_manager.remove_proxy = AsyncMock(return_value=False)
        
        response = client.delete("/api/v1/proxies/nonexistent")
        assert response.status_code == 404
    
    def test_trigger_health_check(self, client, mock_proxy_manager, sample_proxy):
        """Test triggering a health check."""
        mock_proxy_manager.get_proxy.return_value = sample_proxy
        mock_proxy_manager.health_checker.check_proxy_health = AsyncMock(return_value=True)
        
        response = client.post(f"/api/v1/proxies/{sample_proxy.id}/health-check")
        assert response.status_code == 200
        
        data = response.json()
        assert data["proxy_id"] == sample_proxy.id
        assert data["health_check_success"] == True
    
    def test_get_proxy_metrics(self, client, mock_proxy_manager, sample_proxy):
        """Test getting proxy metrics."""
        mock_proxy_manager.get_proxy.return_value = sample_proxy
        
        response = client.get(f"/api/v1/proxies/{sample_proxy.id}/metrics")
        assert response.status_code == 200
        
        data = response.json()
        assert "proxy_id" in data
        assert "metrics" in data
        assert "performance" in data
        assert "usage" in data
    
    def test_get_top_proxies(self, client, mock_proxy_manager, sample_proxies):
        """Test getting top performing proxies."""
        top_proxies = [(proxy, proxy.score) for proxy in sample_proxies[:3]]
        mock_proxy_manager.get_top_proxies.return_value = top_proxies
        
        response = client.get("/api/v1/proxies/top/3")
        assert response.status_code == 200
        
        data = response.json()
        assert "top_proxies" in data
        assert "count" in data
        assert len(data["top_proxies"]) == 3


class TestRoutingEndpoints:
    """Test proxy routing API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    @pytest.fixture
    def mock_proxy_manager(self):
        """Mock proxy manager for testing."""
        with patch('app.main.proxy_manager') as mock_manager:
            yield mock_manager
    
    def test_route_request(self, client, mock_proxy_manager, sample_proxy):
        """Test routing a single request."""
        mock_proxy_manager.select_proxy = AsyncMock(return_value=sample_proxy)
        
        route_data = {
            "url": "https://httpbin.org/ip",
            "method": "GET",
            "selection_method": "best"
        }
        
        with patch('app.api.routing_routes._perform_proxied_request') as mock_perform:
            mock_perform.return_value = {
                "success": True,
                "status_code": 200,
                "content": '{"ip": "127.0.0.1"}',
                "response_time_ms": 150.0
            }
            
            response = client.post("/api/v1/routing/route", json=route_data)
            assert response.status_code == 200
            
            data = response.json()
            assert data["success"] == True
            assert data["status_code"] == 200
            assert "proxy_used" in data
            assert "response_time_ms" in data
    
    def test_route_request_no_proxies(self, client, mock_proxy_manager):
        """Test routing when no proxies are available."""
        mock_proxy_manager.select_proxy = AsyncMock(return_value=None)
        
        route_data = {
            "url": "https://httpbin.org/ip",
            "method": "GET"
        }
        
        response = client.post("/api/v1/routing/route", json=route_data)
        assert response.status_code == 503  # Service Unavailable
    
    def test_route_request_validation_error(self, client):
        """Test routing with invalid request data."""
        route_data = {
            "url": "invalid-url",  # Invalid URL
            "method": "GET"
        }
        
        response = client.post("/api/v1/routing/route", json=route_data)
        assert response.status_code == 422  # Validation error
    
    def test_bulk_route_requests(self, client, mock_proxy_manager, sample_proxy):
        """Test bulk routing requests."""
        mock_proxy_manager.select_proxy = AsyncMock(return_value=sample_proxy)
        
        bulk_data = {
            "requests": [
                {"url": "https://httpbin.org/ip", "method": "GET"},
                {"url": "https://httpbin.org/headers", "method": "GET"}
            ],
            "max_concurrent": 2
        }
        
        with patch('app.api.routing_routes._perform_proxied_request') as mock_perform:
            mock_perform.return_value = {
                "success": True,
                "status_code": 200,
                "content": "{}",
                "response_time_ms": 100.0
            }
            
            response = client.post("/api/v1/routing/route/bulk", json=bulk_data)
            assert response.status_code == 200
            
            data = response.json()
            assert "responses" in data
            assert "summary" in data
            assert len(data["responses"]) == 2
            assert data["summary"]["total_requests"] == 2
    
    def test_routing_health_check(self, client, mock_proxy_manager):
        """Test routing service health check."""
        mock_stats = type('MockStats', (), {
            'total_proxies': 10,
            'active_proxies': 8,
        })()
        mock_proxy_manager.get_pool_stats.return_value = mock_stats
        mock_proxy_manager.list_proxies.return_value = [type('MockProxy', (), {'is_healthy': True})() for _ in range(5)]
        
        response = client.get("/api/v1/routing/health-check")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "proxy_pool" in data
        assert data["routing_ready"] == True


class TestStatsEndpoints:
    """Test statistics API endpoints."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    @pytest.fixture
    def mock_proxy_manager(self):
        """Mock proxy manager for testing."""
        with patch('app.main.proxy_manager') as mock_manager:
            yield mock_manager
    
    def test_get_overview_stats(self, client, mock_proxy_manager):
        """Test getting overview statistics."""
        mock_stats = type('MockStats', (), {
            'total_proxies': 100,
            'active_proxies': 80,
            'inactive_proxies': 15,
            'banned_proxies': 5,
            'average_latency': 150.0,
            'average_success_rate': 0.85,
            'total_requests': 50000,
            'last_updated': '2023-01-01T00:00:00'
        })()
        
        mock_proxy_manager.get_pool_stats.return_value = mock_stats
        mock_proxy_manager.list_proxies.return_value = []
        
        response = client.get("/api/v1/stats/overview")
        assert response.status_code == 200
        
        data = response.json()
        assert data["total_proxies"] == 100
        assert data["active_proxies"] == 80
        assert data["average_latency"] == 150.0
        assert data["average_success_rate"] == 0.85
    
    def test_get_performance_stats(self, client, mock_proxy_manager, sample_proxies):
        """Test getting performance statistics."""
        top_proxies = [(proxy, proxy.score) for proxy in sample_proxies[:2]]
        mock_proxy_manager.get_top_proxies.return_value = top_proxies
        mock_proxy_manager.list_proxies.return_value = sample_proxies
        
        response = client.get("/api/v1/stats/performance")
        assert response.status_code == 200
        
        data = response.json()
        assert "top_performers" in data
        assert "worst_performers" in data
        assert "performance_distribution" in data
        assert "latency_distribution" in data
    
    def test_get_health_stats(self, client, mock_proxy_manager, sample_proxies):
        """Test getting health statistics."""
        mock_proxy_manager.list_proxies.return_value = sample_proxies
        mock_proxy_manager.health_checker.get_stats.return_value = {
            "currently_checking": 2,
            "circuit_breakers_open": 1,
            "max_concurrent_checks": 10,
            "total_proxies_tracked": len(sample_proxies)
        }
        
        response = client.get("/api/v1/stats/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "health_summary" in data
        assert "recent_failures" in data
        assert "ban_detection_stats" in data
        assert "circuit_breaker_stats" in data
    
    def test_get_system_stats(self, client, mock_proxy_manager, sample_proxies):
        """Test getting system-wide statistics."""
        # Mock all the required components
        mock_stats = type('MockStats', (), {
            'total_proxies': len(sample_proxies),
            'active_proxies': 2,
            'inactive_proxies': 1,
            'banned_proxies': 1,
            'average_latency': 200.0,
            'average_success_rate': 0.75,
            'total_requests': 1000,
            'last_updated': '2023-01-01T00:00:00'
        })()
        
        mock_proxy_manager.get_pool_stats.return_value = mock_stats
        mock_proxy_manager.list_proxies.return_value = sample_proxies
        mock_proxy_manager.get_top_proxies.return_value = [(sample_proxies[0], 0.9)]
        mock_proxy_manager.health_checker.get_stats.return_value = {
            "currently_checking": 0,
            "circuit_breakers_open": 0,
            "max_concurrent_checks": 10,
            "total_proxies_tracked": len(sample_proxies)
        }
        
        response = client.get("/api/v1/stats/system")
        assert response.status_code == 200
        
        data = response.json()
        assert "proxy_pool" in data
        assert "performance" in data
        assert "health" in data
        assert "monitoring" in data
    
    def test_export_stats_json(self, client, mock_proxy_manager, sample_proxies):
        """Test exporting statistics in JSON format."""
        mock_proxy_manager.list_proxies.return_value = sample_proxies
        
        response = client.get("/api/v1/stats/export?format=json")
        assert response.status_code == 200
        
        data = response.json()
        assert data["format"] == "json"
        assert "exported_at" in data
        assert "total_proxies" in data
        assert "data" in data
        assert len(data["data"]) == len(sample_proxies)
    
    def test_export_stats_csv(self, client, mock_proxy_manager, sample_proxies):
        """Test exporting statistics in CSV format."""
        mock_proxy_manager.list_proxies.return_value = sample_proxies
        
        response = client.get("/api/v1/stats/export?format=csv")
        assert response.status_code == 200
        
        data = response.json()
        assert data["format"] == "csv"
        assert "data" in data
        assert isinstance(data["data"], str)
        assert "id,host,port" in data["data"]  # CSV header


class TestErrorHandling:
    """Test API error handling."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    def test_404_error_handling(self, client):
        """Test 404 error handling."""
        response = client.get("/api/v1/nonexistent")
        assert response.status_code == 404
    
    def test_validation_error_handling(self, client):
        """Test validation error handling."""
        # Send invalid JSON
        response = client.post("/api/v1/proxies/", json={"port": "invalid"})
        assert response.status_code == 422
        
        data = response.json()
        assert "detail" in data
    
    def test_method_not_allowed(self, client):
        """Test method not allowed error."""
        response = client.patch("/api/v1/proxies/")  # PATCH not allowed
        assert response.status_code == 405
    
    @patch('app.main.proxy_manager', None)
    def test_service_unavailable(self, client):
        """Test service unavailable when proxy manager is not initialized."""
        response = client.get("/api/v1/proxies/")
        assert response.status_code == 503