import React, { useState } from 'react';
import { useQuery } from 'react-query';
import {
  Box,
  Grid,
  Card,
  CardContent,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  CircularProgress,
  Alert,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  IconButton,
  Tooltip
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  Download as DownloadIcon,
  TrendingUp as TrendingUpIcon,
  TrendingDown as TrendingDownIcon
} from '@mui/icons-material';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip as RechartsTooltip,
  Legend,
  ResponsiveContainer
} from 'recharts';

import { statsApi } from '../services/api';
import MetricCard from './common/MetricCard';

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884d8', '#82ca9d'];

function Analytics() {
  const [timeRange, setTimeRange] = useState(24);
  const [exportFormat, setExportFormat] = useState('json');

  // Fetch analytics data
  const { data: systemStats, isLoading: systemLoading, error: systemError, refetch: refetchSystem } = useQuery(
    'system-stats',
    statsApi.getSystem,
    { refetchInterval: 60000 }
  );

  const { data: trendsData, isLoading: trendsLoading } = useQuery(
    ['trends', timeRange],
    () => statsApi.getTrends(timeRange),
    { refetchInterval: 300000 } // 5 minutes
  );

  const handleExport = async () => {
    try {
      const response = await statsApi.exportStats(exportFormat);
      const data = response.data;
      
      if (exportFormat === 'json') {
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `proxy-stats-${new Date().toISOString().split('T')[0]}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      } else if (exportFormat === 'csv') {
        const blob = new Blob([data.data], { type: 'text/csv' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `proxy-stats-${new Date().toISOString().split('T')[0]}.csv`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      }
    } catch (error) {
      console.error('Export failed:', error);
    }
  };

  if (systemLoading) {
    return (
      <Box display="flex" justifyContent="center" alignItems="center" minHeight="400px">
        <CircularProgress size={60} />
      </Box>
    );
  }

  if (systemError) {
    return (
      <Alert severity="error" sx={{ mb: 2 }}>
        Failed to load analytics data: {systemError.message}
      </Alert>
    );
  }

  const { proxy_pool, performance, health, monitoring } = systemStats;

  // Prepare chart data
  const performanceData = Object.entries(performance.performance_distribution).map(([key, value]) => ({
    name: key.split(' ')[0],
    value,
    fullName: key
  }));

  const latencyData = Object.entries(performance.latency_distribution).map(([key, value]) => ({
    name: key.split(' ')[0],
    value,
    fullName: key
  }));

  const healthData = [
    { name: 'Healthy', value: health.health_summary.healthy, color: '#4caf50' },
    { name: 'Unhealthy', value: health.health_summary.unhealthy, color: '#ff9800' },
    { name: 'Banned', value: health.health_summary.banned, color: '#f44336' },
    { name: 'Never Tested', value: health.health_summary.never_tested, color: '#9e9e9e' }
  ].filter(item => item.value > 0);

  // Mock trend data (in production this would come from time-series data)
  const mockTrendData = [
    { time: '00:00', healthy: 85, total: 100, avgLatency: 150 },
    { time: '04:00', healthy: 82, total: 100, avgLatency: 165 },
    { time: '08:00', healthy: 88, total: 100, avgLatency: 140 },
    { time: '12:00', healthy: 90, total: 100, avgLatency: 135 },
    { time: '16:00', healthy: 87, total: 100, avgLatency: 155 },
    { time: '20:00', healthy: 89, total: 100, avgLatency: 145 }
  ];

  return (
    <Box>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1" fontWeight={600}>
          Analytics Dashboard
        </Typography>
        
        <Box display="flex" gap={2} alignItems="center">
          <FormControl size="small" sx={{ minWidth: 120 }}>
            <InputLabel>Time Range</InputLabel>
            <Select
              value={timeRange}
              label="Time Range"
              onChange={(e) => setTimeRange(e.target.value)}
            >
              <MenuItem value={1}>1 Hour</MenuItem>
              <MenuItem value={6}>6 Hours</MenuItem>
              <MenuItem value={24}>24 Hours</MenuItem>
              <MenuItem value={168}>7 Days</MenuItem>
            </Select>
          </FormControl>
          
          <FormControl size="small" sx={{ minWidth: 100 }}>
            <InputLabel>Export</InputLabel>
            <Select
              value={exportFormat}
              label="Export"
              onChange={(e) => setExportFormat(e.target.value)}
            >
              <MenuItem value="json">JSON</MenuItem>
              <MenuItem value="csv">CSV</MenuItem>
            </Select>
          </FormControl>
          
          <Tooltip title="Export Data">
            <IconButton onClick={handleExport} color="primary">
              <DownloadIcon />
            </IconButton>
          </Tooltip>
          
          <Tooltip title="Refresh Data">
            <IconButton onClick={() => refetchSystem()} color="primary">
              <RefreshIcon />
            </IconButton>
          </Tooltip>
        </Box>
      </Box>

      {/* Key Performance Indicators */}
      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard
            title="Pool Health"
            value={`${((health.health_summary.healthy / proxy_pool.total_proxies) * 100).toFixed(0)}%`}
            subtitle={`${health.health_summary.healthy}/${proxy_pool.total_proxies} proxies`}
            icon={<TrendingUpIcon />}
            color="success"
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard
            title="Avg Success Rate"
            value={`${(proxy_pool.average_success_rate * 100).toFixed(1)}%`}
            subtitle="Across all proxies"
            icon={<TrendingUpIcon />}
            color="primary"
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard
            title="Avg Latency"
            value={`${proxy_pool.average_latency.toFixed(0)}ms`}
            subtitle="Response time"
            icon={<TrendingDownIcon />}
            color="info"
          />
        </Grid>
        
        <Grid item xs={12} sm={6} md={3}>
          <MetricCard
            title="Total Requests"
            value={proxy_pool.total_requests.toLocaleString()}
            subtitle="All time"
            icon={<TrendingUpIcon />}
            color="secondary"
          />
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        {/* Performance Trends */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Performance Trends ({timeRange}h)
              </Typography>
              <Box height={300}>
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={mockTrendData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="time" />
                    <YAxis yAxisId="left" />
                    <YAxis yAxisId="right" orientation="right" />
                    <RechartsTooltip />
                    <Legend />
                    <Line
                      yAxisId="left"
                      type="monotone"
                      dataKey="healthy"
                      stroke="#8884d8"
                      strokeWidth={2}
                      name="Healthy Proxies"
                    />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="avgLatency"
                      stroke="#82ca9d"
                      strokeWidth={2}
                      name="Avg Latency (ms)"
                    />
                  </LineChart>
                </ResponsiveContainer>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Performance Distribution */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Performance Score Distribution
              </Typography>
              <Box height={300}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={performanceData}>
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

        {/* Health Status Distribution */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Health Status Distribution
              </Typography>
              <Box height={300}>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={healthData}
                      cx="50%"
                      cy="50%"
                      innerRadius={60}
                      outerRadius={100}
                      paddingAngle={5}
                      dataKey="value"
                    >
                      {healthData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <RechartsTooltip />
                    <Legend />
                  </PieChart>
                </ResponsiveContainer>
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
                  <AreaChart data={latencyData}>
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

        {/* Ban Detection Stats */}
        <Grid item xs={12} md={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Ban Detection Statistics
              </Typography>
              
              <Box display="flex" flexDirection="column" gap={2}>
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="body2">High Risk Proxies</Typography>
                  <Chip
                    label={health.ban_detection_stats.high_ban_risk_proxies}
                    color="error"
                    size="small"
                  />
                </Box>
                
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="body2">Medium Risk Proxies</Typography>
                  <Chip
                    label={health.ban_detection_stats.medium_ban_risk_proxies}
                    color="warning"
                    size="small"
                  />
                </Box>
                
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="body2">Low Risk Proxies</Typography>
                  <Chip
                    label={health.ban_detection_stats.low_ban_risk_proxies}
                    color="success"
                    size="small"
                  />
                </Box>
                
                <Box display="flex" justifyContent="space-between" alignItems="center">
                  <Typography variant="body2">Average Ban Score</Typography>
                  <Typography variant="body2" fontWeight={600}>
                    {health.ban_detection_stats.average_ban_score.toFixed(3)}
                  </Typography>
                </Box>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        {/* Top Performers Table */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Top Performing Proxies
              </Typography>
              
              <TableContainer>
                <Table>
                  <TableHead>
                    <TableRow>
                      <TableCell>Rank</TableCell>
                      <TableCell>Proxy</TableCell>
                      <TableCell>Score</TableCell>
                      <TableCell>Success Rate</TableCell>
                      <TableCell>Latency</TableCell>
                      <TableCell>Requests</TableCell>
                    </TableRow>
                  </TableHead>
                  <TableBody>
                    {performance.top_performers.slice(0, 10).map((proxy, index) => (
                      <TableRow key={proxy.proxy_id}>
                        <TableCell>
                          <Chip
                            label={`#${index + 1}`}
                            color={index < 3 ? 'success' : 'default'}
                            size="small"
                          />
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" fontWeight={500}>
                            {proxy.host}:{proxy.port}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2" fontWeight={600}>
                            {proxy.score.toFixed(3)}
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2">
                            {(proxy.success_rate * 100).toFixed(1)}%
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2">
                            {proxy.latency_ms.toFixed(0)}ms
                          </Typography>
                        </TableCell>
                        <TableCell>
                          <Typography variant="body2">
                            {proxy.total_requests.toLocaleString()}
                          </Typography>
                        </TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </TableContainer>
            </CardContent>
          </Card>
        </Grid>

        {/* System Monitoring */}
        <Grid item xs={12}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                System Monitoring
              </Typography>
              
              <Grid container spacing={2}>
                <Grid item xs={12} md={3}>
                  <Box textAlign="center">
                    <Typography variant="h5" color="primary.main" fontWeight={600}>
                      {monitoring.health_checker.currently_checking}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Currently Checking
                    </Typography>
                  </Box>
                </Grid>
                
                <Grid item xs={12} md={3}>
                  <Box textAlign="center">
                    <Typography variant="h5" color="info.main" fontWeight={600}>
                      {monitoring.health_checker.max_concurrent_checks}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Max Concurrent
                    </Typography>
                  </Box>
                </Grid>
                
                <Grid item xs={12} md={3}>
                  <Box textAlign="center">
                    <Typography variant="h5" color="warning.main" fontWeight={600}>
                      {monitoring.health_checker.circuit_breakers_open}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Circuit Breakers Open
                    </Typography>
                  </Box>
                </Grid>
                
                <Grid item xs={12} md={3}>
                  <Box textAlign="center">
                    <Typography variant="h5" color="secondary.main" fontWeight={600}>
                      {monitoring.health_checker.total_proxies_tracked}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      Proxies Tracked
                    </Typography>
                  </Box>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
}

export default Analytics;