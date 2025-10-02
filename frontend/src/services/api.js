/**
 * API service for communicating with the Intelligent Proxy Rotator backend
 */

import axios from 'axios';
import { toast } from 'react-toastify';

// Create axios instance with default configuration
const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for adding auth headers if needed
api.interceptors.request.use(
  (config) => {
    // Add API key if available
    const apiKey = localStorage.getItem('api_key');
    if (apiKey) {
      config.headers['X-API-Key'] = apiKey;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.message || error.message || 'An error occurred';
    
    // Don't show toast for 404s (they're often expected)
    if (error.response?.status !== 404) {
      toast.error(message);
    }
    
    return Promise.reject(error);
  }
);

// Proxy Management API
export const proxyApi = {
  // Get all proxies with optional filtering
  getProxies: (params = {}) => 
    api.get('/proxies', { params }),
  
  // Get specific proxy by ID
  getProxy: (proxyId) => 
    api.get(`/proxies/${proxyId}`),
  
  // Create new proxy
  createProxy: (proxyData) => 
    api.post('/proxies', proxyData),
  
  // Update proxy
  updateProxy: (proxyId, updateData) => 
    api.put(`/proxies/${proxyId}`, updateData),
  
  // Delete proxy
  deleteProxy: (proxyId) => 
    api.delete(`/proxies/${proxyId}`),
  
  // Trigger health check
  healthCheck: (proxyId, testUrl = null) => 
    api.post(`/proxies/${proxyId}/health-check`, { test_url: testUrl }),
  
  // Get proxy metrics
  getMetrics: (proxyId) => 
    api.get(`/proxies/${proxyId}/metrics`),
  
  // Get top performing proxies
  getTopProxies: (count = 10) => 
    api.get(`/proxies/top/${count}`),
};

// Routing API
export const routingApi = {
  // Route single request through proxy
  routeRequest: (routeData) => 
    api.post('/routing/route', routeData),
  
  // Route multiple requests
  routeBulk: (bulkData) => 
    api.post('/routing/route/bulk', bulkData),
  
  // Health check for routing service
  healthCheck: () => 
    api.get('/routing/health-check'),
};

// Statistics API
export const statsApi = {
  // Get overview statistics
  getOverview: () => 
    api.get('/stats/overview'),
  
  // Get performance statistics
  getPerformance: (topCount = 10) => 
    api.get('/stats/performance', { params: { top_count: topCount } }),
  
  // Get health statistics
  getHealth: () => 
    api.get('/stats/health'),
  
  // Get system-wide statistics
  getSystem: () => 
    api.get('/stats/system'),
  
  // Get performance trends
  getTrends: (hours = 24) => 
    api.get('/stats/trends', { params: { hours } }),
  
  // Export statistics
  exportStats: (format = 'json') => 
    api.get('/stats/export', { params: { format } }),
};

// Utility functions for common operations
export const apiUtils = {
  // Test proxy connectivity
  testProxy: async (proxyData, testUrl = 'https://httpbin.org/ip') => {
    try {
      const response = await routingApi.routeRequest({
        url: testUrl,
        method: 'GET',
        selection_method: 'best',
        context: { test_mode: true }
      });
      return response.data;
    } catch (error) {
      throw error;
    }
  },
  
  // Batch health check for multiple proxies
  batchHealthCheck: async (proxyIds) => {
    const promises = proxyIds.map(id => 
      proxyApi.healthCheck(id).catch(error => ({ id, error }))
    );
    return Promise.allSettled(promises);
  },
  
  // Get proxy pool summary
  getPoolSummary: async () => {
    try {
      const [overview, performance, health] = await Promise.all([
        statsApi.getOverview(),
        statsApi.getPerformance(5),
        statsApi.getHealth()
      ]);
      
      return {
        overview: overview.data,
        performance: performance.data,
        health: health.data
      };
    } catch (error) {
      throw error;
    }
  },
  
  // Format proxy for display
  formatProxy: (proxy) => ({
    ...proxy,
    url: `${proxy.protocol}://${proxy.host}:${proxy.port}`,
    statusColor: getStatusColor(proxy.status),
    scoreGrade: getScoreGrade(proxy.score),
    lastCheckAgo: proxy.metrics.last_check 
      ? formatTimeAgo(new Date(proxy.metrics.last_check))
      : 'Never'
  }),
};

// Helper functions
const getStatusColor = (status) => {
  const colors = {
    active: 'success',
    inactive: 'warning',
    banned: 'error',
    checking: 'info',
    unknown: 'default'
  };
  return colors[status] || 'default';
};

const getScoreGrade = (score) => {
  if (score >= 0.9) return 'A';
  if (score >= 0.8) return 'B';
  if (score >= 0.7) return 'C';
  if (score >= 0.6) return 'D';
  return 'F';
};

const formatTimeAgo = (date) => {
  const now = new Date();
  const diffMs = now - date;
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMins / 60);
  const diffDays = Math.floor(diffHours / 24);
  
  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  return `${diffDays}d ago`;
};

export default api;