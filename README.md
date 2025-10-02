# Intelligent Proxy Rotator

A comprehensive proxy management system with health monitoring, dynamic scoring, and intelligent routing capabilities.

## Features

- **Async Proxy Health Monitoring**: Multi-threaded health checks with concurrency control
- **Dynamic Proxy Scoring**: Real-time scoring based on latency, success rate, and ban detection
- **API Gateway**: FastAPI backend with secure proxy routing logic
- **Ban Detection**: Advanced HTTP response parsing for ban and CAPTCHA detection
- **Real-time Dashboard**: React frontend for proxy status visualization
- **Automated Testing**: Comprehensive test suite for validation and integration

## Project Structure

```
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── core/           # Core functionality
│   │   ├── api/            # API endpoints
│   │   ├── models/         # Data models
│   │   └── services/       # Business logic
│   ├── tests/              # Backend tests
│   └── requirements.txt    # Python dependencies
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── services/       # API services
│   │   └── utils/          # Utilities
│   ├── public/
│   └── package.json        # Node.js dependencies
├── scripts/                # Utility scripts
└── docker-compose.yml      # Docker configuration
```

## Quick Start

1. **Backend Setup**:
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

2. **Frontend Setup**:
   ```bash
   cd frontend
   npm install
   npm start
   ```

3. **Run Tests**:
   ```bash
   pytest backend/tests/
   npm test --prefix frontend
   ```

## API Endpoints

- `GET /api/v1/proxies` - Get all proxies with status
- `POST /api/v1/proxies` - Add new proxy
- `GET /api/v1/proxies/{proxy_id}/health` - Check proxy health
- `POST /api/v1/route` - Route request through optimal proxy
- `GET /api/v1/stats` - Get proxy pool statistics

## Configuration

Environment variables:
- `PROXY_POOL_SIZE`: Maximum number of proxies to maintain
- `HEALTH_CHECK_INTERVAL`: Health check frequency in seconds
- `MAX_CONCURRENT_CHECKS`: Maximum concurrent health checks
- `BAN_DETECTION_THRESHOLD`: Threshold for ban detection scoring