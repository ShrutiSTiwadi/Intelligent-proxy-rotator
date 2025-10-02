import React from 'react';
import { useQuery } from 'react-query';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  CircularProgress,
  Alert,
  Chip,
  LinearProgress,
  IconButton,
  Tooltip
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  TrendingUp as TrendingUpIcon,
  Speed as SpeedIcon,
  Security as SecurityIcon,
  Storage as StorageIcon
} from '@mui/icons-material';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  Legend
} from 'recharts';

import { apiUtils } from '../services/api';
import StatusIndicator from './common/StatusIndicator';
import MetricCard from './common/MetricCard';

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8'];

function Dashboard() {
  // Fetch dashboard data
  const { data: poolSummary, isLoading, error, refetch } = useQuery(
    'pool-summary',
    apiUtils.getPoolSummary,
    {
      refetchInterval: 30000, // Refresh every 30 seconds
      refetchIntervalInBackground: true,
    }
  );

  if (isLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
      </Box>
    );
  }

  if (error) {
    return (
      <Alert 
        severity="error" 
        action={
          <IconButton color="inherit" size="small" onClick={() => refetch()}>
            <RefreshIcon />
          </IconButton>
        }
      >
        Failed to load dashboard data: {error.message}
      </Alert>
    );
  }

  const { overview, performance, health } = poolSummary;

  // Prepare chart data
  const statusData = [
    { name: 'Active', value: overview.active_proxies, color: '#4caf50' },
    { name: 'Inactive', value: overview.inactive_proxies, color: '#ff9800' },
    { name: 'Banned', value: overview.banned_proxies, color: '#f44336' },
    { name: 'Checking', value: overview.checking_proxies, color: '#2196f3' },
  ].filter(item => item.value > 0);

  const performanceData = performance.performance_distribution;
  const performanceChartData = Object.entries(performanceData).map(([key, value]) => ({
    name: key.replace(/[()]/g, '').split(' ')[0],
    value,
    fullName: key
  }));

  const latencyData = performance.latency_distribution;
  const latencyChartData = Object.entries(latencyData).map(([key, value]) => ({
    name: key.replace(/[()]/g, '').split(' ')[0],
    value,
    fullName: key
  }));

  const healthScore = overview.healthy_proxies / overview.total_proxies * 100;
  const avgSuccessRate = (overview.average_success_rate * 100).toFixed(1);

  return (
    <Box>
      {/* Header with refresh button */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1" fontWeight={600}>
          Dashboard Overview
        </Typography>
        <Tooltip title="Refresh Data">
          <IconButton onClick={() => refetch()} color="primary">
            <RefreshIcon />
          </IconButton>
        </Tooltip>
      </Box>

      {/* Key Metrics Cards */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard
            title="Total Proxies"
            value={overview.total_proxies}
            icon={<StorageIcon />}
            color="primary"
            subtitle={`${overview.healthy_proxies} healthy`}
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard
            title="Success Rate"
            value={`${avgSuccessRate}%`}
            icon={<TrendingUpIcon />}
            color="success"
            subtitle="Average across all proxies"
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard
            title="Avg Latency"
            value={`${overview.average_latency.toFixed(0)}ms`}
            icon={<SpeedIcon />}
            color="info"
            subtitle="Response time"
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard
            title="Health Score"
            value={`${healthScore.toFixed(0)}%`}
            icon={<SecurityIcon />}
            color={healthScore >= 80 ? "success" : healthScore >= 60 ? "warning" : "error"}
            subtitle="Pool reliability"
          />
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        {/* Proxy Status Distribution */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Proxy Status Distribution
              </Typography>
              <Box height={300}>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={statusData}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={100}
                      paddingAngle={5}
                      dataKey="value"
                    >
                      {statusData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <RechartsTooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
              </Box>
              
              {/* Status chips */}
              <Box display="flex" flexWrap="wrap" gap={1} mt={2}>
                {statusData.map((status, index) => (
                  <Chip
                    key={status.name}
                    label={`${status.name}: ${status.value}`}
                    size="small"
                    sx={{ 
                      backgroundColor: status.color + '20',
                      color: status.color,
                      border: `1px solid ${status.color}30`
                    }}
                  />
                ))}
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Performance Distribution */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Performance Distribution
              </Typography>
              <Box height={300}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={performanceChartData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <RechartsTooltip 
                      formatter={(value, name, props) => [value, props.payload.fullName]}
                    />
                    <Bar dataKey="value" fill="#8884d8" />
                  </BarChart>
                </ResponsiveContainer>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Top Performers */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Top Performers
              </Typography>
              <Box>
                {performance.top_performers.slice(0, 5).map((proxy, index) => (
                  <Box key={proxy.proxy_id} mb={2}>
                    <Box display="flex" justifyContent="space-between" alignItems="center" mb={1}>
                      <Typography variant="body2" fontWeight={500}>
                        #{index + 1} {proxy.host}:{proxy.port}
                      </Typography>
                      <Chip 
                        label={`Score: ${proxy.score.toFixed(2)}`} 
                        size="small" 
                        color="success"
                        variant="outlined"
                      />
                    </Box>
                    <LinearProgress
                      variant="determinate"
                      value={proxy.score * 100}
                      sx={{
                        height: 8,
                        borderRadius: 4,
                        backgroundColor: 'grey.200',
                        '& .MuiLinearProgress-bar': {
                          borderRadius: 4,
                        },
                      }}
                    />
                    <Box display="flex" justifyContent="space-between" mt={1}>
                      <Typography variant="caption" color="text.secondary">
                        Success: {(proxy.success_rate * 100).toFixed(1)}%
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        Latency: {proxy.latency_ms.toFixed(0)}ms
                      </Typography>
                    </Box>
                  </Box>
                ))}
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Latency Distribution */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Latency Distribution
              </Typography>
              <Box height={300}>
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={latencyChartData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <RechartsTooltip 
                      formatter={(value, name, props) => [value, props.payload.fullName]}
                    />
                    <Area
                      type="monotone"
                      dataKey="value"
                      stroke="#8884d8"
                      fill="#8884d8"
                      fillOpacity={0.6}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Health Overview */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Health Overview
              </Typography>
              
              <Grid container spacing={3}>
                <Grid item xs={12} md={3}>
                  <Box textAlign="center">
                    <Typography variant="h4" color="success.main" fontWeight={600}>
                      {health.health_summary.healthy}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Healthy Proxies
                    </Typography>
                  </Box>
                </Grid>
                
                <Grid item xs={12} md={3}>
                  <Box textAlign="center">
                    <Typography variant="h4" color="warning.main" fontWeight={600}>
                      {health.health_summary.unhealthy}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Unhealthy Proxies
                    </Typography>
                  </Box>
                </Grid>
                
                <Grid item xs={12} md={3}>
                  <Box textAlign="center">
                    <Typography variant="h4" color="error.main" fontWeight={600}>
                      {health.health_summary.banned}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Banned Proxies
                    </Typography>
                  </Box>
                </Grid>
                
                <Grid item xs={12} md={3}>
                  <Box textAlign="center">
                    <Typography variant="h4" color="info.main" fontWeight={600}>
                      {health.ban_detection_stats.average_ban_score.toFixed(2)}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Avg Ban Score
                    </Typography>
                  </Box>
                </Grid>
              </Grid>

              {/* Recent Failures */}
              {health.recent_failures.length > 0 && (
                <Box mt={3}>
                  <Typography variant="subtitle1" fontWeight={600} mb={2}>
                    Recent Failures
                  </Typography>
                  <Box display="flex" flexWrap="wrap" gap={1}>
                    {health.recent_failures.slice(0, 10).map((failure) => (
                      <Chip
                        key={failure.proxy_id}
                        label={`${failure.host}:${failure.port} (${failure.consecutive_failures})`}
                        size="small"
                        color="error"
                        variant="outlined"
                      />
                    ))}
                  </Box>
                </Box>
              )}
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}

export default Dashboard;