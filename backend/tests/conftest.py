"""
Pytest configuration and fixtures for the Intelligent Proxy Rotator tests.
"""

import asyncio
import pytest
import pytest_asyncio
from datetime import datetime
from typing import List, AsyncGenerator
from unittest.mock import Mock, AsyncMock

from app.models.proxy import Proxy, ProxyProtocol, ProxyStatus
from app.core.proxy_manager import ProxyManager
from app.core.health_checker import ProxyHealthChecker
from app.core.response_parser import ResponseParser


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def sample_proxy():
    """Create a sample proxy for testing."""
    return Proxy(
        host="127.0.0.1",
        port=8080,
        protocol=ProxyProtocol.HTTP,
        username="testuser",
        password="testpass",
        tags={"environment": "test", "region": "us-east-1"}
    )


@pytest.fixture
def sample_proxies() -> List[Proxy]:
    """Create a list of sample proxies for testing."""
    proxies = []
    
    # High-performance proxy
    proxy1 = Proxy(
        host="proxy1.example.com",
        port=8080,
        protocol=ProxyProtocol.HTTP
    )
    proxy1.status = ProxyStatus.ACTIVE
    proxy1.metrics.latency_ms = 50.0
    proxy1.metrics.success_rate = 0.95
    proxy1.metrics.total_requests = 1000
    proxy1.metrics.successful_requests = 950
    proxy1.metrics.failed_requests = 50
    proxy1.metrics.ban_score = 0.1
    proxies.append(proxy1)
    
    # Medium-performance proxy
    proxy2 = Proxy(
        host="proxy2.example.com",
        port=8080,
        protocol=ProxyProtocol.HTTPS
    )
    proxy2.status = ProxyStatus.ACTIVE
    proxy2.metrics.latency_ms = 150.0
    proxy2.metrics.success_rate = 0.80
    proxy2.metrics.total_requests = 500
    proxy2.metrics.successful_requests = 400
    proxy2.metrics.failed_requests = 100
    proxy2.metrics.ban_score = 0.3
    proxies.append(proxy2)
    
    # Low-performance proxy
    proxy3 = Proxy(
        host="proxy3.example.com",
        port=8080,
        protocol=ProxyProtocol.SOCKS5
    )
    proxy3.status = ProxyStatus.INACTIVE
    proxy3.metrics.latency_ms = 500.0
    proxy3.metrics.success_rate = 0.60
    proxy3.metrics.total_requests = 200
    proxy3.metrics.successful_requests = 120
    proxy3.metrics.failed_requests = 80
    proxy3.metrics.consecutive_failures = 3
    proxy3.metrics.ban_score = 0.6
    proxies.append(proxy3)
    
    # Banned proxy
    proxy4 = Proxy(
        host="proxy4.example.com",
        port=8080,
        protocol=ProxyProtocol.HTTP
    )
    proxy4.status = ProxyStatus.BANNED
    proxy4.metrics.latency_ms = 1000.0
    proxy4.metrics.success_rate = 0.20
    proxy4.metrics.total_requests = 100
    proxy4.metrics.successful_requests = 20
    proxy4.metrics.failed_requests = 80
    proxy4.metrics.consecutive_failures = 10
    proxy4.metrics.ban_score = 0.9
    proxies.append(proxy4)
    
    return proxies


@pytest.fixture
def response_parser():
    """Create a ResponseParser instance for testing."""
    return ResponseParser()


@pytest_asyncio.fixture
async def health_checker():
    """Create a ProxyHealthChecker instance for testing."""
    return ProxyHealthChecker(
        max_concurrent_checks=5,
        timeout_seconds=5,
        check_interval=10
    )


@pytest_asyncio.fixture
async def proxy_manager():
    """Create a ProxyManager instance for testing."""
    manager = ProxyManager(
        max_concurrent_checks=5,
        health_check_interval=10,
        max_pool_size=100
    )
    yield manager
    # Cleanup
    await manager.stop_monitoring()


@pytest.fixture
def mock_aiohttp_response():
    """Create a mock aiohttp response for testing."""
    mock_response = Mock()
    mock_response.status = 200
    mock_response.headers = {"Content-Type": "application/json"}
    mock_response.text = AsyncMock(return_value='{"ip": "127.0.0.1"}')
    return mock_response


@pytest.fixture
def mock_aiohttp_session():
    """Create a mock aiohttp session for testing."""
    mock_session = Mock()
    mock_response = mock_aiohttp_response()
    mock_session.request.return_value.__aenter__.return_value = mock_response
    mock_session.request.return_value.__aexit__.return_value = None
    return mock_session


@pytest.fixture
def ban_response_content():
    """Sample HTML content that should trigger ban detection."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Access Denied</title>
    </head>
    <body>
        <h1>Access Denied</h1>
        <p>Your IP address has been blocked due to suspicious activity.</p>
        <p>Too many requests detected from your location.</p>
    </body>
    </html>
    """


@pytest.fixture
def captcha_response_content():
    """Sample HTML content with CAPTCHA that should trigger detection."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Security Check</title>
        <script src="https://www.google.com/recaptcha/api.js"></script>
    </head>
    <body>
        <h1>Please verify you are human</h1>
        <div class="g-recaptcha" data-sitekey="test-key"></div>
        <script>
            grecaptcha.render('recaptcha', {
                'sitekey': 'test-key'
            });
        </script>
    </body>
    </html>
    """


@pytest.fixture
def cloudflare_challenge_content():
    """Sample Cloudflare challenge content."""
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Just a moment...</title>
    </head>
    <body>
        <div id="cf-wrapper">
            <div class="cf-browser-verification cf-im-under-attack">
                <h1>Checking your browser before accessing the website.</h1>
                <p>This process is automatic. Your browser will redirect to your requested content shortly.</p>
                <p>Please allow up to 5 seconds...</p>
            </div>
        </div>
        <script>
            setTimeout(function(){
                document.getElementById('jschl_vc').value = '12345';
                document.getElementById('challenge-form').submit();
            }, 4000);
        </script>
    </body>
    </html>
    """


@pytest.fixture
def valid_response_content():
    """Sample valid response content that should not trigger ban detection."""
    return """
    {
        "ip": "203.0.113.1",
        "origin": "203.0.113.1",
        "headers": {
            "User-Agent": "Mozilla/5.0 (compatible; test-agent)",
            "Accept": "application/json"
        }
    }
    """


# Test data generators
@pytest.fixture
def performance_test_data():
    """Generate data for performance testing."""
    return {
        "proxy_counts": [10, 50, 100, 500],
        "concurrent_requests": [5, 10, 25, 50],
        "request_batches": [10, 50, 100, 200]
    }


@pytest.fixture
def stress_test_urls():
    """URLs for stress testing proxy routing."""
    return [
        "https://httpbin.org/ip",
        "https://httpbin.org/headers",
        "https://httpbin.org/user-agent",
        "https://httpbin.org/get",
        "https://jsonplaceholder.typicode.com/posts/1",
        "https://api.github.com/users/octocat",
        "https://httpbin.org/delay/1",
        "https://httpbin.org/status/200",
        "https://httpbin.org/json",
        "https://httpbin.org/uuid"
    ]


# Async context managers for testing
@pytest_asyncio.fixture
async def populated_proxy_manager(proxy_manager, sample_proxies):
    """Create a proxy manager populated with test proxies."""
    for proxy in sample_proxies:
        await proxy_manager.add_proxy(proxy)
    yield proxy_manager


# Mock external services
@pytest.fixture
def mock_external_service():
    """Mock external service responses for testing."""
    class MockService:
        def __init__(self):
            self.responses = {
                "https://httpbin.org/ip": {"ip": "203.0.113.1"},
                "https://httpbin.org/headers": {"headers": {"User-Agent": "test"}},
                "https://api.github.com": {"message": "API rate limit exceeded"},
                "https://www.google.com": "<html><body>Google</body></html>"
            }
            self.call_count = 0
            self.errors = []
        
        async def get(self, url, **kwargs):
            self.call_count += 1
            if url in self.responses:
                return MockResponse(200, self.responses[url])
            else:
                return MockResponse(404, {"error": "Not found"})
        
        def add_error(self, url, error_type="timeout"):
            self.errors.append({"url": url, "type": error_type})
    
    return MockService()


class MockResponse:
    """Mock HTTP response for testing."""
    def __init__(self, status_code, data):
        self.status = status_code
        self.data = data
        self.headers = {"Content-Type": "application/json"}
    
    async def text(self):
        if isinstance(self.data, dict):
            import json
            return json.dumps(self.data)
        return str(self.data)
    
    async def json(self):
        return self.data if isinstance(self.data, dict) else {"data": self.data}


# Database fixtures (if using a database)
@pytest.fixture
def test_database():
    """Set up test database if needed."""
    # This would set up a test database connection
    # For now, we'll use in-memory storage
    return {"proxies": {}, "stats": {}, "logs": []}


# Configuration fixtures
@pytest.fixture
def test_settings():
    """Test configuration settings."""
    return {
        "MAX_POOL_SIZE": 100,
        "MAX_CONCURRENT_CHECKS": 10,
        "HEALTH_CHECK_INTERVAL": 5,
        "PROXY_TIMEOUT": 5,
        "BAN_DETECTION_THRESHOLD": 0.5,
        "TEST_URLS": [
            "https://httpbin.org/ip",
            "https://httpbin.org/headers"
        ],
        "USER_AGENTS": [
            "Mozilla/5.0 (compatible; test-agent)"
        ]
    }


# Cleanup fixtures
@pytest.fixture(autouse=True)
async def cleanup_after_test():
    """Cleanup after each test."""
    yield
    # Perform any necessary cleanup
    # This runs after each test automatically