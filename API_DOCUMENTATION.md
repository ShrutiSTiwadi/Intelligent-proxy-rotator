# Intelligent Proxy Rotator API Documentation

## Overview

The Intelligent Proxy Rotator provides a comprehensive REST API for managing proxy pools, routing requests, and monitoring performance. This documentation covers all available endpoints, request/response formats, and usage examples.

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

The API supports optional API key authentication. Include the API key in the request headers:

```http
X-API-Key: your-api-key-here
```

## Rate Limiting

- Default: 100 requests per minute per IP
- Configurable via environment variables
- Rate limit headers included in responses

## Content Types

- Request: `application/json`
- Response: `application/json`

---

## Proxy Management Endpoints

### List Proxies

**GET** `/proxies/`

Retrieve a paginated list of proxies with optional filtering.

**Query Parameters:**
- `status` (optional): Filter by proxy status (`active`, `inactive`, `banned`, `checking`)
- `min_score` (optional): Minimum score threshold (0.0 to 1.0)
- `page` (optional): Page number (default: 1)
- `page_size` (optional): Items per page (default: 50, max: 1000)

**Response:**
```json
{
  "proxies": [
    {
      "id": "uuid-string",
      "host": "proxy.example.com",
      "port": 8080,
      "protocol": "http",
      "status": "active",
      "score": 0.85,
      "is_healthy": true,
      "metrics": {
        "latency_ms": 150.5,
        "success_rate": 0.95,
        "total_requests": 1000,
        "successful_requests": 950,
        "failed_requests": 50,
        "consecutive_failures": 0,
        "ban_score": 0.1,
        "last_check": "2023-12-01T10:30:00Z"
      },
      "created_at": "2023-12-01T09:00:00Z",
      "updated_at": "2023-12-01T10:30:00Z",
      "tags": {
        "region": "us-east-1",
        "provider": "example"
      }
    }
  ],
  "total": 100,
  "page": 1,
  "page_size": 50
}
```

### Create Proxy

**POST** `/proxies/`

Add a new proxy to the pool.

**Request Body:**
```json
{
  "host": "new-proxy.example.com",
  "port": 8080,
  "protocol": "http",
  "username": "optional-username",
  "password": "optional-password",
  "tags": {
    "region": "us-west-2",
    "provider": "example"
  }
}
```

**Response:** `201 Created`
```json
{
  "id": "new-uuid-string",
  "host": "new-proxy.example.com",
  "port": 8080,
  "protocol": "http",
  "status": "checking",
  "score": 0.5,
  "is_healthy": false,
  "metrics": {...},
  "created_at": "2023-12-01T11:00:00Z",
  "updated_at": "2023-12-01T11:00:00Z",
  "tags": {...}
}
```

### Get Proxy

**GET** `/proxies/{proxy_id}`

Retrieve detailed information about a specific proxy.

**Response:** `200 OK` (same format as proxy object above)

### Update Proxy

**PUT** `/proxies/{proxy_id}`

Update proxy configuration (username, password, tags only).

**Request Body:**
```json
{
  "username": "new-username",
  "password": "new-password",
  "tags": {
    "region": "us-central-1"
  }
}
```

**Response:** `200 OK` (updated proxy object)

### Delete Proxy

**DELETE** `/proxies/{proxy_id}`

Remove a proxy from the pool.

**Response:** `204 No Content`

### Trigger Health Check

**POST** `/proxies/{proxy_id}/health-check`

Manually trigger a health check for a specific proxy.

**Query Parameters:**
- `test_url` (optional): Custom URL to test against

**Response:**
```json
{
  "proxy_id": "uuid-string",
  "health_check_success": true,
  "status": "active",
  "score": 0.87,
  "latency_ms": 145.2,
  "last_check": "2023-12-01T11:15:00Z"
}
```

### Get Proxy Metrics

**GET** `/proxies/{proxy_id}/metrics`

Get detailed metrics for a specific proxy.

**Response:**
```json
{
  "proxy_id": "uuid-string",
  "metrics": {
    "latency_ms": 150.5,
    "success_rate": 0.95,
    "total_requests": 1000,
    "successful_requests": 950,
    "failed_requests": 50,
    "consecutive_failures": 0,
    "ban_score": 0.1,
    "last_check": "2023-12-01T10:30:00Z"
  },
  "performance": {
    "score": 0.85,
    "is_healthy": true,
    "status": "active"
  },
  "usage": {
    "last_used": "2023-12-01T10:25:00Z",
    "created_at": "2023-12-01T09:00:00Z",
    "updated_at": "2023-12-01T10:30:00Z"
  }
}
```

### Get Top Proxies

**GET** `/proxies/top/{count}`

Get the top performing proxies.

**Path Parameters:**
- `count`: Number of top proxies to return (1-100)

**Response:**
```json
{
  "top_proxies": [
    {
      "proxy": {...},
      "score": 0.95
    }
  ],
  "count": 10
}
```

---

## Proxy Routing Endpoints

### Route Single Request

**POST** `/routing/route`

Route a single HTTP request through an optimal proxy.

**Request Body:**
```json
{
  "url": "https://api.example.com/data",
  "method": "GET",
  "headers": {
    "User-Agent": "MyApp/1.0",
    "Accept": "application/json"
  },
  "data": "optional-request-body",
  "json_data": {
    "key": "value"
  },
  "params": {
    "query": "param"
  },
  "timeout": 30,
  "follow_redirects": true,
  "selection_method": "best",
  "context": {
    "domain": "api.example.com",
    "request_type": "GET"
  }
}
```

**Response:**
```json
{
  "success": true,
  "status_code": 200,
  "headers": {
    "content-type": "application/json",
    "server": "nginx/1.18.0"
  },
  "content": "{\"data\": \"response\"}",
  "proxy_used": "proxy.example.com:8080",
  "proxy_score": 0.85,
  "response_time_ms": 245.7,
  "ban_detected": false
}
```

### Route Bulk Requests

**POST** `/routing/route/bulk`

Route multiple HTTP requests concurrently.

**Request Body:**
```json
{
  "requests": [
    {
      "url": "https://api.example.com/endpoint1",
      "method": "GET"
    },
    {
      "url": "https://api.example.com/endpoint2",
      "method": "POST",
      "json_data": {"key": "value"}
    }
  ],
  "max_concurrent": 5
}
```

**Response:**
```json
{
  "responses": [
    {
      "success": true,
      "status_code": 200,
      "content": "...",
      "proxy_used": "proxy1.example.com:8080",
      "response_time_ms": 150.0
    },
    {
      "success": false,
      "error": "Connection timeout",
      "response_time_ms": 30000.0
    }
  ],
  "summary": {
    "total_requests": 2,
    "successful_requests": 1,
    "failed_requests": 1,
    "success_rate": 0.5,
    "total_time_ms": 1500.0,
    "average_time_per_request_ms": 750.0
  }
}
```

### Streaming Route

**GET** `/routing/route/stream`

Route a streaming request through a proxy.

**Query Parameters:**
- `url`: Target URL for streaming
- `method`: HTTP method (default: GET)

**Response:** Streaming response with appropriate content-type

### Routing Health Check

**GET** `/routing/health-check`

Check the health of the routing service.

**Response:**
```json
{
  "status": "healthy",
  "service": "Proxy Routing Service",
  "proxy_pool": {
    "total_proxies": 100,
    "active_proxies": 85,
    "healthy_proxies": 80
  },
  "routing_ready": true
}
```

---

## Statistics Endpoints

### Overview Statistics

**GET** `/stats/overview`

Get overview statistics for the proxy pool.

**Response:**
```json
{
  "total_proxies": 100,
  "active_proxies": 85,
  "inactive_proxies": 10,
  "banned_proxies": 5,
  "checking_proxies": 2,
  "healthy_proxies": 80,
  "average_latency": 175.5,
  "average_success_rate": 0.87,
  "total_requests": 50000,
  "last_updated": "2023-12-01T11:30:00Z"
}
```

### Performance Statistics

**GET** `/stats/performance`

Get detailed performance statistics.

**Query Parameters:**
- `top_count` (optional): Number of top/worst performers to return (default: 10)

**Response:**
```json
{
  "top_performers": [
    {
      "proxy_id": "uuid",
      "host": "proxy1.example.com",
      "port": 8080,
      "score": 0.95,
      "success_rate": 0.98,
      "latency_ms": 85.0,
      "total_requests": 5000
    }
  ],
  "worst_performers": [...],
  "performance_distribution": {
    "excellent (0.9-1.0)": 20,
    "good (0.7-0.9)": 45,
    "average (0.5-0.7)": 25,
    "poor (0.3-0.5)": 8,
    "very_poor (0.0-0.3)": 2
  },
  "latency_distribution": {
    "fast (<100ms)": 30,
    "good (100-300ms)": 50,
    "average (300-500ms)": 15,
    "slow (500-1000ms)": 4,
    "very_slow (>1000ms)": 1
  }
}
```

### Health Statistics

**GET** `/stats/health`

Get health-related statistics.

**Response:**
```json
{
  "health_summary": {
    "healthy": 80,
    "unhealthy": 15,
    "banned": 5,
    "never_tested": 0
  },
  "recent_failures": [
    {
      "proxy_id": "uuid",
      "host": "failing-proxy.example.com",
      "port": 8080,
      "consecutive_failures": 3,
      "last_check": "2023-12-01T11:25:00Z",
      "status": "inactive"
    }
  ],
  "ban_detection_stats": {
    "total_proxies_with_ban_score": 85,
    "high_ban_risk_proxies": 5,
    "medium_ban_risk_proxies": 15,
    "low_ban_risk_proxies": 65,
    "average_ban_score": 0.15
  },
  "circuit_breaker_stats": {
    "currently_checking": 2,
    "circuit_breakers_open": 3,
    "max_concurrent_checks": 50,
    "total_proxies_tracked": 100
  }
}
```

### System Statistics

**GET** `/stats/system`

Get comprehensive system-wide statistics.

**Response:** Combined response including proxy_pool, performance, health, and monitoring data.

### Performance Trends

**GET** `/stats/trends`

Get performance trend data.

**Query Parameters:**
- `hours` (optional): Hours of trend data to include (default: 24, max: 168)

**Response:**
```json
{
  "time_period_hours": 24,
  "current_metrics": {
    "total_proxies": 100,
    "healthy_proxies": 85,
    "average_success_rate": 0.87,
    "average_latency": 175.5
  },
  "trend_note": "Historical trend data would be available with proper time-series storage implementation"
}
```

### Export Statistics

**GET** `/stats/export`

Export statistics in various formats.

**Query Parameters:**
- `format`: Export format (`json` or `csv`)

**Response:** Exported data in requested format

---

## Error Responses

All endpoints return consistent error responses:

```json
{
  "error": true,
  "message": "Detailed error message",
  "status_code": 400,
  "path": "/api/v1/proxies/"
}
```

### Common HTTP Status Codes

- `200 OK`: Success
- `201 Created`: Resource created successfully
- `204 No Content`: Success with no response body
- `400 Bad Request`: Invalid request data
- `401 Unauthorized`: Authentication required
- `403 Forbidden`: Access denied
- `404 Not Found`: Resource not found
- `422 Unprocessable Entity`: Validation error
- `429 Too Many Requests`: Rate limit exceeded
- `500 Internal Server Error`: Server error
- `503 Service Unavailable`: Service temporarily unavailable

---

## WebSocket Endpoints (Future Enhancement)

### Real-time Updates

**WebSocket** `/ws/updates`

Receive real-time updates about proxy status changes, health check results, and pool statistics.

**Message Format:**
```json
{
  "type": "proxy_status_change",
  "data": {
    "proxy_id": "uuid",
    "old_status": "active",
    "new_status": "inactive",
    "timestamp": "2023-12-01T11:30:00Z"
  }
}
```

---

## SDK Examples

### Python SDK Example

```python
import requests

class ProxyRotatorClient:
    def __init__(self, base_url="http://localhost:8000/api/v1", api_key=None):
        self.base_url = base_url
        self.headers = {"X-API-Key": api_key} if api_key else {}
    
    def list_proxies(self, status=None, min_score=None):
        params = {}
        if status:
            params["status"] = status
        if min_score:
            params["min_score"] = min_score
        
        response = requests.get(
            f"{self.base_url}/proxies/",
            headers=self.headers,
            params=params
        )
        return response.json()
    
    def route_request(self, url, method="GET", **kwargs):
        data = {"url": url, "method": method, **kwargs}
        response = requests.post(
            f"{self.base_url}/routing/route",
            headers=self.headers,
            json=data
        )
        return response.json()

# Usage
client = ProxyRotatorClient(api_key="your-api-key")
proxies = client.list_proxies(status="active", min_score=0.8)
result = client.route_request("https://api.example.com/data")
```

### JavaScript SDK Example

```javascript
class ProxyRotatorClient {
    constructor(baseUrl = 'http://localhost:8000/api/v1', apiKey = null) {
        this.baseUrl = baseUrl;
        this.headers = apiKey ? { 'X-API-Key': apiKey } : {};
    }
    
    async listProxies(options = {}) {
        const params = new URLSearchParams(options);
        const response = await fetch(`${this.baseUrl}/proxies/?${params}`, {
            headers: this.headers
        });
        return response.json();
    }
    
    async routeRequest(url, options = {}) {
        const data = { url, method: 'GET', ...options };
        const response = await fetch(`${this.baseUrl}/routing/route`, {
            method: 'POST',
            headers: { ...this.headers, 'Content-Type': 'application/json' },
            body: JSON.stringify(data)
        });
        return response.json();
    }
}

// Usage
const client = new ProxyRotatorClient('http://localhost:8000/api/v1', 'your-api-key');
const proxies = await client.listProxies({ status: 'active', min_score: 0.8 });
const result = await client.routeRequest('https://api.example.com/data');
```

---

## Rate Limiting

The API implements rate limiting to prevent abuse:

- **Default Limits**: 100 requests per minute per IP address
- **Headers**: Rate limit information is included in response headers:
  - `X-RateLimit-Limit`: Maximum requests allowed
  - `X-RateLimit-Remaining`: Requests remaining in current window
  - `X-RateLimit-Reset`: Time when the rate limit resets

**Example Response Headers:**
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1701423600
```

---

## Monitoring and Metrics

The API exposes metrics for monitoring:

- **Prometheus Metrics**: Available at `/metrics` endpoint
- **Health Checks**: Available at `/health` endpoint
- **Custom Metrics**: Proxy pool size, success rates, latency percentiles

---

## Best Practices

1. **Error Handling**: Always check the `error` field in responses
2. **Rate Limiting**: Implement exponential backoff for rate-limited requests
3. **Health Monitoring**: Regularly check proxy health and remove unhealthy proxies
4. **Context Usage**: Provide context for better proxy selection
5. **Bulk Operations**: Use bulk endpoints for multiple operations
6. **Caching**: Cache proxy lists and statistics when appropriate

---

This documentation provides a comprehensive guide to using the Intelligent Proxy Rotator API. For additional support or feature requests, please refer to the project repository.