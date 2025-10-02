# Deployment Guide - Intelligent Proxy Rotator

This guide covers various deployment scenarios for the Intelligent Proxy Rotator system, from development to production environments.

## Table of Contents

1. [Quick Start with Docker](#quick-start-with-docker)
2. [Development Setup](#development-setup)
3. [Production Deployment](#production-deployment)
4. [Cloud Deployment](#cloud-deployment)
5. [Monitoring and Logging](#monitoring-and-logging)
6. [Security Considerations](#security-considerations)
7. [Scaling and Performance](#scaling-and-performance)
8. [Troubleshooting](#troubleshooting)

---

## Quick Start with Docker

The fastest way to get the system running is using Docker Compose.

### Prerequisites

- Docker 20.0+
- Docker Compose 2.0+
- 4GB+ RAM
- 10GB+ disk space

### Steps

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd intelligent-proxy-rotator
   ```

2. **Start all services:**
   ```bash
   docker-compose up -d
   ```

3. **Verify deployment:**
   ```bash
   # Check service status
   docker-compose ps
   
   # Check backend health
   curl http://localhost:8000/health
   
   # Access frontend
   open http://localhost:3000
   ```

4. **View logs:**
   ```bash
   docker-compose logs -f backend
   docker-compose logs -f frontend
   ```

### Service URLs

- **Frontend Dashboard**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Grafana Monitoring**: http://localhost:3001 (admin/admin123)
- **Prometheus Metrics**: http://localhost:9090

---

## Development Setup

For active development, you may want to run services locally.

### Backend Development

1. **Setup Python environment:**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start Redis (required):**
   ```bash
   docker run -d -p 6379:6379 redis:7-alpine
   ```

4. **Run the backend:**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

5. **Run tests:**
   ```bash
   python ../scripts/run_tests.py --backend
   ```

### Frontend Development

1. **Setup Node.js environment:**
   ```bash
   cd frontend
   npm install
   ```

2. **Environment variables:**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start development server:**
   ```bash
   npm start
   ```

4. **Run tests:**
   ```bash
   npm test
   ```

### Development Tools

- **API Testing**: Use the included Postman collection or OpenAPI docs
- **Database**: Redis for caching and session storage
- **Hot Reload**: Both backend and frontend support hot reloading
- **Debugging**: VS Code configurations included in `.vscode/`

---

## Production Deployment

### Environment Preparation

1. **System Requirements:**
   - Linux server (Ubuntu 20.04+ or CentOS 8+)
   - 8GB+ RAM
   - 50GB+ SSD storage
   - Docker and Docker Compose

2. **Security Setup:**
   ```bash
   # Create non-root user
   sudo useradd -m -s /bin/bash proxyrotator
   sudo usermod -aG docker proxyrotator
   
   # Setup firewall
   sudo ufw allow 22    # SSH
   sudo ufw allow 80    # HTTP
   sudo ufw allow 443   # HTTPS
   sudo ufw enable
   ```

### Production Configuration

1. **Environment Variables:**
   ```bash
   # Create production environment file
   cat > .env.prod << EOF
   # API Configuration
   API_HOST=0.0.0.0
   API_PORT=8000
   API_WORKERS=4
   
   # Proxy Pool Settings
   MAX_POOL_SIZE=5000
   MAX_CONCURRENT_CHECKS=100
   HEALTH_CHECK_INTERVAL=60
   PROXY_TIMEOUT=30
   
   # Security
   API_KEY_HEADER=X-API-Key
   ALLOWED_API_KEYS=your-secure-api-key-here
   RATE_LIMIT_REQUESTS=1000
   RATE_LIMIT_WINDOW=60
   
   # Database
   REDIS_URL=redis://redis:6379/0
   
   # Monitoring
   ENABLE_METRICS=true
   LOG_LEVEL=INFO
   EOF
   ```

2. **Docker Compose Override:**
   ```yaml
   # docker-compose.prod.yml
   version: '3.8'
   
   services:
     backend:
       environment:
         - LOG_LEVEL=INFO
         - API_WORKERS=4
       deploy:
         resources:
           limits:
             memory: 2G
           reservations:
             memory: 1G
     
     frontend:
       environment:
         - NODE_ENV=production
       deploy:
         resources:
           limits:
             memory: 512M
   
     redis:
       deploy:
         resources:
           limits:
             memory: 1G
       volumes:
         - redis_data:/data
         - ./redis.conf:/usr/local/etc/redis/redis.conf
       command: redis-server /usr/local/etc/redis/redis.conf
   ```

3. **Start Production Services:**
   ```bash
   docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
   ```

### SSL/TLS Setup

1. **Install Certbot:**
   ```bash
   sudo apt install certbot python3-certbot-nginx
   ```

2. **Obtain SSL Certificate:**
   ```bash
   sudo certbot --nginx -d your-domain.com
   ```

3. **Auto-renewal:**
   ```bash
   sudo crontab -e
   # Add: 0 12 * * * /usr/bin/certbot renew --quiet
   ```

### Reverse Proxy Configuration

Create `/etc/nginx/sites-available/proxy-rotator`:

```nginx
server {
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    
    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # API
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # Rate limiting
        limit_req zone=api burst=20 nodelay;
    }
    
    # WebSocket support (future)
    location /ws/ {
        proxy_pass http://localhost:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}

# Rate limiting
http {
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
}
```

---

## Cloud Deployment

### AWS Deployment

#### Using ECS Fargate

1. **Create ECR repositories:**
   ```bash
   aws ecr create-repository --repository-name proxy-rotator-backend
   aws ecr create-repository --repository-name proxy-rotator-frontend
   ```

2. **Build and push images:**
   ```bash
   # Backend
   docker build -t proxy-rotator-backend ./backend
   docker tag proxy-rotator-backend:latest $AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com/proxy-rotator-backend:latest
   docker push $AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com/proxy-rotator-backend:latest
   
   # Frontend
   docker build -t proxy-rotator-frontend ./frontend
   docker tag proxy-rotator-frontend:latest $AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com/proxy-rotator-frontend:latest
   docker push $AWS_ACCOUNT.dkr.ecr.$AWS_REGION.amazonaws.com/proxy-rotator-frontend:latest
   ```

3. **Deploy with CloudFormation:**
   ```yaml
   # cloudformation-template.yml
   AWSTemplateFormatVersion: '2010-09-09'
   Resources:
     ECSCluster:
       Type: AWS::ECS::Cluster
       Properties:
         ClusterName: proxy-rotator-cluster
     
     BackendService:
       Type: AWS::ECS::Service
       Properties:
         Cluster: !Ref ECSCluster
         DesiredCount: 2
         LaunchType: FARGATE
         TaskDefinition: !Ref BackendTaskDefinition
     
     # Add more resources...
   ```

#### Using EKS

1. **Create Kubernetes manifests:**
   ```yaml
   # k8s/backend-deployment.yml
   apiVersion: apps/v1
   kind: Deployment
   metadata:
     name: proxy-rotator-backend
   spec:
     replicas: 3
     selector:
       matchLabels:
         app: proxy-rotator-backend
     template:
       metadata:
         labels:
           app: proxy-rotator-backend
       spec:
         containers:
         - name: backend
           image: your-account.dkr.ecr.region.amazonaws.com/proxy-rotator-backend:latest
           ports:
           - containerPort: 8000
           env:
           - name: REDIS_URL
             value: "redis://redis-service:6379/0"
   ```

2. **Deploy to EKS:**
   ```bash
   kubectl apply -f k8s/
   ```

### Google Cloud Deployment

#### Using Cloud Run

1. **Deploy backend:**
   ```bash
   gcloud run deploy proxy-rotator-backend \
     --image gcr.io/$PROJECT_ID/proxy-rotator-backend \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated
   ```

2. **Deploy frontend:**
   ```bash
   gcloud run deploy proxy-rotator-frontend \
     --image gcr.io/$PROJECT_ID/proxy-rotator-frontend \
     --platform managed \
     --region us-central1 \
     --allow-unauthenticated
   ```

### Azure Deployment

#### Using Container Instances

1. **Create resource group:**
   ```bash
   az group create --name proxy-rotator-rg --location eastus
   ```

2. **Deploy containers:**
   ```bash
   az container create \
     --resource-group proxy-rotator-rg \
     --name proxy-rotator-backend \
     --image your-registry.azurecr.io/proxy-rotator-backend:latest \
     --dns-name-label proxy-rotator-backend \
     --ports 8000
   ```

---

## Monitoring and Logging

### Prometheus Metrics

The system exposes metrics at `/metrics`:

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'proxy-rotator-backend'
    static_configs:
      - targets: ['backend:8000']
    metrics_path: '/metrics'
```

### Grafana Dashboards

Import the included dashboard (`monitoring/grafana/dashboards/proxy-rotator.json`):

1. Access Grafana at http://localhost:3001
2. Login with admin/admin123
3. Import dashboard from JSON

### Log Aggregation

#### Using ELK Stack

1. **Add to docker-compose.yml:**
   ```yaml
   elasticsearch:
     image: docker.elastic.co/elasticsearch/elasticsearch:7.15.0
     environment:
       - discovery.type=single-node
   
   logstash:
     image: docker.elastic.co/logstash/logstash:7.15.0
     volumes:
       - ./logstash.conf:/usr/share/logstash/pipeline/logstash.conf
   
   kibana:
     image: docker.elastic.co/kibana/kibana:7.15.0
     ports:
       - "5601:5601"
   ```

#### Using Fluentd

```yaml
fluentd:
  image: fluent/fluentd:v1.14-1
  volumes:
    - ./fluentd.conf:/fluentd/etc/fluent.conf
    - /var/log:/var/log:ro
```

### Health Checks

Implement comprehensive health checks:

```bash
# Backend health
curl -f http://localhost:8000/health || exit 1

# Frontend health
curl -f http://localhost:3000/health || exit 1

# Database health
redis-cli -h localhost -p 6379 ping || exit 1
```

---

## Security Considerations

### Network Security

1. **Firewall Configuration:**
   ```bash
   # Only allow necessary ports
   sudo ufw allow 22    # SSH
   sudo ufw allow 80    # HTTP
   sudo ufw allow 443   # HTTPS
   sudo ufw deny 8000   # Block direct backend access
   sudo ufw deny 6379   # Block direct Redis access
   ```

2. **Docker Network Isolation:**
   ```yaml
   networks:
     frontend:
       driver: bridge
     backend:
       driver: bridge
       internal: true
   ```

### Application Security

1. **API Key Management:**
   ```bash
   # Generate secure API keys
   openssl rand -hex 32
   
   # Store in environment variables, not in code
   export API_KEY="your-secure-key-here"
   ```

2. **Input Validation:**
   - All inputs are validated using Pydantic models
   - SQL injection protection (not applicable as we use Redis)
   - XSS protection in frontend

3. **Rate Limiting:**
   ```python
   # Configure rate limiting
   RATE_LIMIT_REQUESTS = 100
   RATE_LIMIT_WINDOW = 60
   ```

### Data Security

1. **Encryption at Rest:**
   - Use encrypted storage volumes
   - Encrypt Redis data if containing sensitive information

2. **Encryption in Transit:**
   - Force HTTPS for all communications
   - Use TLS for internal service communication

3. **Secrets Management:**
   ```bash
   # Use Docker secrets
   docker secret create api_key api_key.txt
   ```

---

## Scaling and Performance

### Horizontal Scaling

1. **Backend Scaling:**
   ```yaml
   # docker-compose.yml
   backend:
     deploy:
       replicas: 4
     environment:
       - API_WORKERS=1  # Single worker per container
   ```

2. **Load Balancing:**
   ```nginx
   upstream backend {
       server backend1:8000;
       server backend2:8000;
       server backend3:8000;
       server backend4:8000;
   }
   
   location /api/ {
       proxy_pass http://backend;
   }
   ```

### Database Scaling

1. **Redis Clustering:**
   ```yaml
   redis-cluster:
     image: redis:7-alpine
     command: redis-server --cluster-enabled yes --cluster-config-file nodes.conf
     deploy:
       replicas: 6
   ```

2. **Redis Sentinel:**
   ```yaml
   redis-sentinel:
     image: redis:7-alpine
     command: redis-sentinel /etc/redis/sentinel.conf
   ```

### Performance Optimization

1. **Caching Strategy:**
   - Redis for session storage and rate limiting
   - Application-level caching for proxy metrics
   - CDN for static frontend assets

2. **Database Optimization:**
   ```redis
   # Redis configuration optimizations
   maxmemory 2gb
   maxmemory-policy allkeys-lru
   tcp-keepalive 60
   ```

3. **Connection Pooling:**
   ```python
   # Backend connection pooling
   REDIS_POOL_SIZE = 20
   HTTP_POOL_SIZE = 100
   ```

---

## Troubleshooting

### Common Issues

#### Backend Won't Start

1. **Check logs:**
   ```bash
   docker-compose logs backend
   ```

2. **Common causes:**
   - Port already in use
   - Missing environment variables
   - Database connection issues

3. **Solutions:**
   ```bash
   # Check port usage
   sudo netstat -tlnp | grep 8000
   
   # Verify environment
   docker-compose config
   
   # Test database connection
   redis-cli -h localhost -p 6379 ping
   ```

#### Frontend Build Fails

1. **Check Node.js version:**
   ```bash
   node --version  # Should be 16+
   npm --version
   ```

2. **Clear cache:**
   ```bash
   npm cache clean --force
   rm -rf node_modules package-lock.json
   npm install
   ```

#### High Memory Usage

1. **Monitor resources:**
   ```bash
   docker stats
   ```

2. **Optimize Redis:**
   ```bash
   # Check Redis memory usage
   redis-cli info memory
   
   # Optimize configuration
   redis-cli config set maxmemory 1gb
   redis-cli config set maxmemory-policy allkeys-lru
   ```

#### Proxy Selection Issues

1. **Check proxy pool:**
   ```bash
   curl http://localhost:8000/api/v1/stats/overview
   ```

2. **Verify health checks:**
   ```bash
   curl http://localhost:8000/api/v1/stats/health
   ```

### Performance Issues

1. **High Latency:**
   - Check proxy health scores
   - Verify network connectivity
   - Monitor resource usage

2. **Low Success Rates:**
   - Review ban detection logs
   - Check proxy quality
   - Adjust health check intervals

3. **Memory Leaks:**
   - Monitor container memory usage
   - Check for connection leaks
   - Review garbage collection

### Logging and Debugging

1. **Enable Debug Logging:**
   ```bash
   export LOG_LEVEL=DEBUG
   docker-compose restart backend
   ```

2. **Application Logs:**
   ```bash
   # Backend logs
   docker-compose logs -f backend
   
   # Frontend logs
   docker-compose logs -f frontend
   
   # All logs
   docker-compose logs -f
   ```

3. **System Monitoring:**
   ```bash
   # Resource usage
   htop
   
   # Disk usage
   df -h
   
   # Network connections
   ss -tulpn
   ```

---

## Backup and Recovery

### Data Backup

1. **Redis Backup:**
   ```bash
   # Manual backup
   redis-cli --rdb backup.rdb
   
   # Automated backup
   redis-cli bgsave
   ```

2. **Configuration Backup:**
   ```bash
   # Backup all configuration files
   tar -czf config-backup.tar.gz .env docker-compose.yml nginx/
   ```

### Disaster Recovery

1. **Recovery Plan:**
   - Document all external dependencies
   - Maintain infrastructure as code
   - Test recovery procedures regularly

2. **Recovery Steps:**
   ```bash
   # Restore from backup
   docker-compose down
   docker volume rm proxy-rotator_redis_data
   # Restore Redis data
   docker-compose up -d
   ```

---

This deployment guide provides comprehensive instructions for deploying the Intelligent Proxy Rotator in various environments. Choose the deployment method that best fits your infrastructure and requirements.