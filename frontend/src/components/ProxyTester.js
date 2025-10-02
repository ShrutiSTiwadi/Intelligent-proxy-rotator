import React, { useState } from 'react';
import { useMutation } from 'react-query';
import {
  Box,
  Card,
  CardContent,
  Typography,
  TextField,
  Button,
  Grid,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Alert,
  CircularProgress,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Chip,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  IconButton,
  Tooltip,
  Switch,
  FormControlLabel
} from '@mui/material';
import {
  ExpandMore as ExpandMoreIcon,
  PlayArrow as PlayIcon,
  Stop as StopIcon,
  Clear as ClearIcon,
  ContentCopy as CopyIcon
} from '@mui/icons-material';
import { toast } from 'react-toastify';

import { routingApi } from '../services/api';

const testUrls = [
  'https://httpbin.org/ip',
  'https://httpbin.org/headers',
  'https://httpbin.org/user-agent',
  'https://api.github.com',
  'https://www.google.com',
  'https://jsonplaceholder.typicode.com/posts/1'
];

const httpMethods = ['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'];

const selectionMethods = [
  { value: 'best', label: 'Best Proxy' },
  { value: 'weighted_random', label: 'Weighted Random' },
  { value: 'round_robin', label: 'Round Robin' }
];

function ProxyTester() {
  const [testConfig, setTestConfig] = useState({
    url: 'https://httpbin.org/ip',
    method: 'GET',
    headers: '{}',
    data: '',
    jsonData: '{}',
    timeout: 30,
    followRedirects: true,
    selectionMethod: 'best',
    context: '{}'
  });

  const [bulkTestConfig, setBulkTestConfig] = useState({
    urls: 'https://httpbin.org/ip\nhttps://httpbin.org/headers\nhttps://api.github.com',
    maxConcurrent: 5,
    method: 'GET',
    selectionMethod: 'best'
  });

  const [testResults, setTestResults] = useState([]);
  const [bulkResults, setBulkResults] = useState(null);

  // Single request mutation
  const singleTestMutation = useMutation(routingApi.routeRequest, {
    onSuccess: (response) => {
      const result = {
        id: Date.now(),
        timestamp: new Date().toISOString(),
        config: { ...testConfig },
        result: response.data,
        type: 'single'
      };
      setTestResults(prev => [result, ...prev.slice(0, 19)]); // Keep last 20 results
      toast.success('Test completed successfully');
    },
    onError: (error) => {
      const result = {
        id: Date.now(),
        timestamp: new Date().toISOString(),
        config: { ...testConfig },
        result: {
          success: false,
          error: error.response?.data?.message || error.message,
          response_time_ms: 0
        },
        type: 'single'
      };
      setTestResults(prev => [result, ...prev.slice(0, 19)]);
      toast.error('Test failed');
    }
  });

  // Bulk request mutation
  const bulkTestMutation = useMutation(routingApi.routeBulk, {
    onSuccess: (response) => {
      setBulkResults({
        timestamp: new Date().toISOString(),
        config: { ...bulkTestConfig },
        result: response.data
      });
      toast.success('Bulk test completed');
    },
    onError: (error) => {
      setBulkResults({
        timestamp: new Date().toISOString(),
        config: { ...bulkTestConfig },
        result: {
          responses: [],
          summary: {
            total_requests: 0,
            successful_requests: 0,
            failed_requests: 0,
            success_rate: 0
          },
          error: error.response?.data?.message || error.message
        }
      });
      toast.error('Bulk test failed');
    }
  });

  const handleSingleTest = () => {
    try {
      const headers = testConfig.headers ? JSON.parse(testConfig.headers) : {};
      const context = testConfig.context ? JSON.parse(testConfig.context) : {};
      const jsonData = testConfig.jsonData && testConfig.method !== 'GET' ? JSON.parse(testConfig.jsonData) : null;

      singleTestMutation.mutate({
        url: testConfig.url,
        method: testConfig.method,
        headers,
        data: testConfig.data || undefined,
        json_data: jsonData,
        timeout: testConfig.timeout,
        follow_redirects: testConfig.followRedirects,
        selection_method: testConfig.selectionMethod,
        context
      });
    } catch (error) {
      toast.error('Invalid JSON in headers, context, or JSON data');
    }
  };

  const handleBulkTest = () => {
    const urls = bulkTestConfig.urls.split('\n').filter(url => url.trim());
    
    if (urls.length === 0) {
      toast.error('Please provide at least one URL');
      return;
    }

    const requests = urls.map(url => ({
      url: url.trim(),
      method: bulkTestConfig.method,
      selection_method: bulkTestConfig.selectionMethod,
      context: { bulk_test: true }
    }));

    bulkTestMutation.mutate({
      requests,
      max_concurrent: bulkTestConfig.maxConcurrent
    });
  };

  const clearResults = () => {
    setTestResults([]);
    setBulkResults(null);
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text).then(() => {
      toast.success('Copied to clipboard');
    });
  };

  const formatJson = (obj) => {
    return JSON.stringify(obj, null, 2);
  };

  return (
    <Box>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1" fontWeight={600}>
          Proxy Tester
        </Typography>
        
        <Button
          variant="outlined"
          startIcon={<ClearIcon />}
          onClick={clearResults}
          disabled={testResults.length === 0 && !bulkResults}
        >
          Clear Results
        </Button>
      </Box>

      <Grid container spacing={3}>
        {/* Single Request Testing */}
        <Grid item xs={12} lg={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Single Request Test
              </Typography>
              
              <Grid container spacing={2}>
                <Grid item xs={12}>
                  <FormControl fullWidth>
                    <InputLabel>Test URL</InputLabel>
                    <Select
                      value={testConfig.url}
                      label="Test URL"
                      onChange={(e) => setTestConfig({ ...testConfig, url: e.target.value })}
                    >
                      {testUrls.map(url => (
                        <MenuItem key={url} value={url}>{url}</MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                </Grid>

                <Grid item xs={12} md={6}>
                  <FormControl fullWidth>
                    <InputLabel>HTTP Method</InputLabel>
                    <Select
                      value={testConfig.method}
                      label="HTTP Method"
                      onChange={(e) => setTestConfig({ ...testConfig, method: e.target.value })}
                    >
                      {httpMethods.map(method => (
                        <MenuItem key={method} value={method}>{method}</MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                </Grid>

                <Grid item xs={12} md={6}>
                  <FormControl fullWidth>
                    <InputLabel>Selection Method</InputLabel>
                    <Select
                      value={testConfig.selectionMethod}
                      label="Selection Method"
                      onChange={(e) => setTestConfig({ ...testConfig, selectionMethod: e.target.value })}
                    >
                      {selectionMethods.map(method => (
                        <MenuItem key={method.value} value={method.value}>
                          {method.label}
                        </MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                </Grid>

                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Timeout (seconds)"
                    type="number"
                    value={testConfig.timeout}
                    onChange={(e) => setTestConfig({ ...testConfig, timeout: parseInt(e.target.value) })}
                    inputProps={{ min: 1, max: 300 }}
                  />
                </Grid>

                <Grid item xs={12} md={6}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={testConfig.followRedirects}
                        onChange={(e) => setTestConfig({ ...testConfig, followRedirects: e.target.checked })}
                      />
                    }
                    label="Follow Redirects"
                  />
                </Grid>

                {/* Advanced Options */}
                <Grid item xs={12}>
                  <Accordion>
                    <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                      <Typography>Advanced Options</Typography>
                    </AccordionSummary>
                    <AccordionDetails>
                      <Grid container spacing={2}>
                        <Grid item xs={12}>
                          <TextField
                            fullWidth
                            label="Headers (JSON)"
                            multiline
                            rows={3}
                            value={testConfig.headers}
                            onChange={(e) => setTestConfig({ ...testConfig, headers: e.target.value })}
                            placeholder='{"User-Agent": "Custom Agent"}'
                          />
                        </Grid>

                        {testConfig.method !== 'GET' && (
                          <>
                            <Grid item xs={12}>
                              <TextField
                                fullWidth
                                label="Request Body (Text)"
                                multiline
                                rows={3}
                                value={testConfig.data}
                                onChange={(e) => setTestConfig({ ...testConfig, data: e.target.value })}
                              />
                            </Grid>

                            <Grid item xs={12}>
                              <TextField
                                fullWidth
                                label="JSON Data"
                                multiline
                                rows={3}
                                value={testConfig.jsonData}
                                onChange={(e) => setTestConfig({ ...testConfig, jsonData: e.target.value })}
                                placeholder='{"key": "value"}'
                              />
                            </Grid>
                          </>
                        )}

                        <Grid item xs={12}>
                          <TextField
                            fullWidth
                            label="Context (JSON)"
                            multiline
                            rows={2}
                            value={testConfig.context}
                            onChange={(e) => setTestConfig({ ...testConfig, context: e.target.value })}
                            placeholder='{"domain": "example.com"}'
                          />
                        </Grid>
                      </Grid>
                    </AccordionDetails>
                  </Accordion>
                </Grid>

                <Grid item xs={12}>
                  <Button
                    fullWidth
                    variant="contained"
                    size="large"
                    startIcon={singleTestMutation.isLoading ? <CircularProgress size={20} /> : <PlayIcon />}
                    onClick={handleSingleTest}
                    disabled={singleTestMutation.isLoading}
                  >
                    {singleTestMutation.isLoading ? 'Testing...' : 'Run Test'}
                  </Button>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>

        {/* Bulk Testing */}
        <Grid item xs={12} lg={6}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom fontWeight={600}>
                Bulk Request Test
              </Typography>
              
              <Grid container spacing={2}>
                <Grid item xs={12}>
                  <TextField
                    fullWidth
                    label="URLs (one per line)"
                    multiline
                    rows={6}
                    value={bulkTestConfig.urls}
                    onChange={(e) => setBulkTestConfig({ ...bulkTestConfig, urls: e.target.value })}
                    placeholder="https://httpbin.org/ip&#10;https://httpbin.org/headers&#10;https://api.github.com"
                  />
                </Grid>

                <Grid item xs={12} md={4}>
                  <FormControl fullWidth>
                    <InputLabel>Method</InputLabel>
                    <Select
                      value={bulkTestConfig.method}
                      label="Method"
                      onChange={(e) => setBulkTestConfig({ ...bulkTestConfig, method: e.target.value })}
                    >
                      {httpMethods.slice(0, 4).map(method => (
                        <MenuItem key={method} value={method}>{method}</MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                </Grid>

                <Grid item xs={12} md={4}>
                  <TextField
                    fullWidth
                    label="Max Concurrent"
                    type="number"
                    value={bulkTestConfig.maxConcurrent}
                    onChange={(e) => setBulkTestConfig({ ...bulkTestConfig, maxConcurrent: parseInt(e.target.value) })}
                    inputProps={{ min: 1, max: 50 }}
                  />
                </Grid>

                <Grid item xs={12} md={4}>
                  <FormControl fullWidth>
                    <InputLabel>Selection</InputLabel>
                    <Select
                      value={bulkTestConfig.selectionMethod}
                      label="Selection"
                      onChange={(e) => setBulkTestConfig({ ...bulkTestConfig, selectionMethod: e.target.value })}
                    >
                      {selectionMethods.map(method => (
                        <MenuItem key={method.value} value={method.value}>
                          {method.label}
                        </MenuItem>
                      ))}
                    </Select>
                  </FormControl>
                </Grid>

                <Grid item xs={12}>
                  <Button
                    fullWidth
                    variant="contained"
                    size="large"
                    startIcon={bulkTestMutation.isLoading ? <CircularProgress size={20} /> : <PlayIcon />}
                    onClick={handleBulkTest}
                    disabled={bulkTestMutation.isLoading}
                  >
                    {bulkTestMutation.isLoading ? 'Running Bulk Test...' : 'Run Bulk Test'}
                  </Button>
                </Grid>
              </Grid>
            </CardContent>
          </Card>
        </Grid>

        {/* Bulk Test Results */}
        {bulkResults && (
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom fontWeight={600}>
                  Bulk Test Results
                </Typography>
                
                {bulkResults.result.error ? (
                  <Alert severity="error" sx={{ mb: 2 }}>
                    {bulkResults.result.error}
                  </Alert>
                ) : (
                  <>
                    {/* Summary */}
                    <Grid container spacing={2} mb={3}>
                      <Grid item xs={6} md={3}>
                        <Box textAlign="center">
                          <Typography variant="h4" color="primary.main">
                            {bulkResults.result.summary.total_requests}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            Total Requests
                          </Typography>
                        </Box>
                      </Grid>
                      
                      <Grid item xs={6} md={3}>
                        <Box textAlign="center">
                          <Typography variant="h4" color="success.main">
                            {bulkResults.result.summary.successful_requests}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            Successful
                          </Typography>
                        </Box>
                      </Grid>
                      
                      <Grid item xs={6} md={3}>
                        <Box textAlign="center">
                          <Typography variant="h4" color="error.main">
                            {bulkResults.result.summary.failed_requests}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            Failed
                          </Typography>
                        </Box>
                      </Grid>
                      
                      <Grid item xs={6} md={3}>
                        <Box textAlign="center">
                          <Typography variant="h4" color="info.main">
                            {(bulkResults.result.summary.success_rate * 100).toFixed(1)}%
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            Success Rate
                          </Typography>
                        </Box>
                      </Grid>
                    </Grid>

                    {/* Individual Results */}
                    <TableContainer component={Paper}>
                      <Table>
                        <TableHead>
                          <TableRow>
                            <TableCell>URL</TableCell>
                            <TableCell>Status</TableCell>
                            <TableCell>Response Time</TableCell>
                            <TableCell>Proxy Used</TableCell>
                            <TableCell>Ban Detected</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {bulkResults.result.responses.map((response, index) => (
                            <TableRow key={index}>
                              <TableCell>
                                <Typography variant="body2" noWrap>
                                  {bulkTestConfig.urls.split('\n')[index]?.trim()}
                                </Typography>
                              </TableCell>
                              <TableCell>
                                <Chip
                                  label={response.success ? 'Success' : 'Failed'}
                                  color={response.success ? 'success' : 'error'}
                                  size="small"
                                />
                              </TableCell>
                              <TableCell>
                                <Typography variant="body2">
                                  {response.response_time_ms.toFixed(0)}ms
                                </Typography>
                              </TableCell>
                              <TableCell>
                                <Typography variant="body2">
                                  {response.proxy_used || 'N/A'}
                                </Typography>
                              </TableCell>
                              <TableCell>
                                <Chip
                                  label={response.ban_detected ? 'Yes' : 'No'}
                                  color={response.ban_detected ? 'error' : 'success'}
                                  size="small"
                                  variant="outlined"
                                />
                              </TableCell>
                            </TableRow>
                          ))}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  </>
                )}
              </CardContent>
            </Card>
          </Grid>
        )}

        {/* Recent Test Results */}
        {testResults.length > 0 && (
          <Grid item xs={12}>
            <Card>
              <CardContent>
                <Typography variant="h6" gutterBottom fontWeight={600}>
                  Recent Test Results
                </Typography>
                
                <TableContainer>
                  <Table>
                    <TableHead>
                      <TableRow>
                        <TableCell>Time</TableCell>
                        <TableCell>URL</TableCell>
                        <TableCell>Method</TableCell>
                        <TableCell>Status</TableCell>
                        <TableCell>Response Time</TableCell>
                        <TableCell>Proxy</TableCell>
                        <TableCell>Actions</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {testResults.map((result) => (
                        <TableRow key={result.id}>
                          <TableCell>
                            <Typography variant="body2">
                              {new Date(result.timestamp).toLocaleTimeString()}
                            </Typography>
                          </TableCell>
                          <TableCell>
                            <Typography variant="body2" noWrap>
                              {result.config.url}
                            </Typography>
                          </TableCell>
                          <TableCell>
                            <Chip label={result.config.method} size="small" variant="outlined" />
                          </TableCell>
                          <TableCell>
                            <Chip
                              label={result.result.success ? 'Success' : 'Failed'}
                              color={result.result.success ? 'success' : 'error'}
                              size="small"
                            />
                          </TableCell>
                          <TableCell>
                            <Typography variant="body2">
                              {result.result.response_time_ms?.toFixed(0) || 0}ms
                            </Typography>
                          </TableCell>
                          <TableCell>
                            <Typography variant="body2">
                              {result.result.proxy_used || 'N/A'}
                            </Typography>
                          </TableCell>
                          <TableCell>
                            <Tooltip title="Copy Response">
                              <IconButton
                                size="small"
                                onClick={() => copyToClipboard(formatJson(result.result))}
                              >
                                <CopyIcon fontSize="small" />
                              </IconButton>
                            </Tooltip>
                          </TableCell>
                        </TableRow>
                      ))}
                    </TableBody>
                  </Table>
                </TableContainer>
              </CardContent>
            </Card>
          </Grid>
        )}
      </Grid>
    </Box>
  );
}

export default ProxyTester;