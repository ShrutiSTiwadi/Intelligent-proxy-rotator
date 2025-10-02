import React, { useState } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  TextField,
  Button,
  Grid,
  Switch,
  FormControlLabel,
  Divider,
  Alert,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Chip,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction
} from '@mui/material';
import {
  ExpandMore as ExpandMoreIcon,
  Save as SaveIcon,
  Restore as RestoreIcon,
  Add as AddIcon,
  Delete as DeleteIcon,
  Security as SecurityIcon,
  Speed as SpeedIcon,
  Storage as StorageIcon,
  Notifications as NotificationsIcon
} from '@mui/icons-material';
import { toast } from 'react-toastify';

function Settings() {
  const [settings, setSettings] = useState({
    // Pool Configuration
    maxPoolSize: 1000,
    maxConcurrentChecks: 50,
    healthCheckInterval: 30,
    proxyTimeout: 10,
    
    // Ban Detection
    banDetectionThreshold: 0.7,
    maxConsecutiveFailures: 5,
    circuitBreakerThreshold: 10,
    
    // Performance
    minSuccessRate: 0.7,
    maxLatency: 5000,
    enableAdaptiveScoring: true,
    enableLoadBalancing: true,
    
    // Security
    enableApiKey: false,
    apiKey: '',
    rateLimitRequests: 100,
    rateLimitWindow: 60,
    
    // Monitoring
    enableMetrics: true,
    enableLogging: true,
    logLevel: 'INFO',
    enableNotifications: true,
    
    // Test URLs
    testUrls: [
      'https://httpbin.org/ip',
      'https://httpbin.org/headers',
      'https://www.google.com',
      'https://api.github.com'
    ],
    
    // User Agents
    userAgents: [
      'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
      'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
      'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    ]
  });

  const [showAddUrlDialog, setShowAddUrlDialog] = useState(false);
  const [showAddUserAgentDialog, setShowAddUserAgentDialog] = useState(false);
  const [newUrl, setNewUrl] = useState('');
  const [newUserAgent, setNewUserAgent] = useState('');
  const [hasChanges, setHasChanges] = useState(false);

  const handleSettingChange = (key, value) => {
    setSettings(prev => ({
      ...prev,
      [key]: value
    }));
    setHasChanges(true);
  };

  const handleSaveSettings = () => {
    // In a real app, this would make an API call to save settings
    toast.success('Settings saved successfully');
    setHasChanges(false);
  };

  const handleResetSettings = () => {
    if (window.confirm('Are you sure you want to reset all settings to defaults?')) {
      // Reset to default values
      setSettings({
        maxPoolSize: 1000,
        maxConcurrentChecks: 50,
        healthCheckInterval: 30,
        proxyTimeout: 10,
        banDetectionThreshold: 0.7,
        maxConsecutiveFailures: 5,
        circuitBreakerThreshold: 10,
        minSuccessRate: 0.7,
        maxLatency: 5000,
        enableAdaptiveScoring: true,
        enableLoadBalancing: true,
        enableApiKey: false,
        apiKey: '',
        rateLimitRequests: 100,
        rateLimitWindow: 60,
        enableMetrics: true,
        enableLogging: true,
        logLevel: 'INFO',
        enableNotifications: true,
        testUrls: [
          'https://httpbin.org/ip',
          'https://httpbin.org/headers',
          'https://www.google.com',
          'https://api.github.com'
        ],
        userAgents: [
          'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
          'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
          'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        ]
      });
      setHasChanges(true);
      toast.info('Settings reset to defaults');
    }
  };

  const handleAddUrl = () => {
    if (newUrl.trim()) {
      setSettings(prev => ({
        ...prev,
        testUrls: [...prev.testUrls, newUrl.trim()]
      }));
      setNewUrl('');
      setShowAddUrlDialog(false);
      setHasChanges(true);
    }
  };

  const handleRemoveUrl = (index) => {
    setSettings(prev => ({
      ...prev,
      testUrls: prev.testUrls.filter((_, i) => i !== index)
    }));
    setHasChanges(true);
  };

  const handleAddUserAgent = () => {
    if (newUserAgent.trim()) {
      setSettings(prev => ({
        ...prev,
        userAgents: [...prev.userAgents, newUserAgent.trim()]
      }));
      setNewUserAgent('');
      setShowAddUserAgentDialog(false);
      setHasChanges(true);
    }
  };

  const handleRemoveUserAgent = (index) => {
    setSettings(prev => ({
      ...prev,
      userAgents: prev.userAgents.filter((_, i) => i !== index)
    }));
    setHasChanges(true);
  };

  return (
    <Box>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1" fontWeight={600}>
          System Settings
        </Typography>
        
        <Box display="flex" gap={2}>
          <Button
            variant="outlined"
            startIcon={<RestoreIcon />}
            onClick={handleResetSettings}
          >
            Reset to Defaults
          </Button>
          
          <Button
            variant="contained"
            startIcon={<SaveIcon />}
            onClick={handleSaveSettings}
            disabled={!hasChanges}
          >
            Save Settings
          </Button>
        </Box>
      </Box>

      {hasChanges && (
        <Alert severity="warning" sx={{ mb: 3 }}>
          You have unsaved changes. Don't forget to save your settings.
        </Alert>
      )}

      {/* Settings Sections */}
      <Grid container spacing={3}>
        {/* Proxy Pool Configuration */}
        <Grid item xs={12}>
          <Accordion defaultExpanded>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Box display="flex" alignItems="center" gap={2}>
                <StorageIcon color="primary" />
                <Typography variant="h6" fontWeight={600}>
                  Proxy Pool Configuration
                </Typography>
              </Box>
            </AccordionSummary>
            <AccordionDetails>
              <Grid container spacing={3}>
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Maximum Pool Size"
                    type="number"
                    value={settings.maxPoolSize}
                    onChange={(e) => handleSettingChange('maxPoolSize', parseInt(e.target.value))}
                    inputProps={{ min: 1, max: 10000 }}
                    helperText="Maximum number of proxies in the pool"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Max Concurrent Health Checks"
                    type="number"
                    value={settings.maxConcurrentChecks}
                    onChange={(e) => handleSettingChange('maxConcurrentChecks', parseInt(e.target.value))}
                    inputProps={{ min: 1, max: 200 }}
                    helperText="Number of simultaneous health checks"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Health Check Interval (seconds)"
                    type="number"
                    value={settings.healthCheckInterval}
                    onChange={(e) => handleSettingChange('healthCheckInterval', parseInt(e.target.value))}
                    inputProps={{ min: 5, max: 3600 }}
                    helperText="How often to check proxy health"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Proxy Timeout (seconds)"
                    type="number"
                    value={settings.proxyTimeout}
                    onChange={(e) => handleSettingChange('proxyTimeout', parseInt(e.target.value))}
                    inputProps={{ min: 1, max: 300 }}
                    helperText="Request timeout for proxy operations"
                  />
                </Grid>
              </Grid>
            </AccordionDetails>
          </Accordion>
        </Grid>

        {/* Ban Detection & Security */}
        <Grid item xs={12}>
          <Accordion>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Box display="flex" alignItems="center" gap={2}>
                <SecurityIcon color="primary" />
                <Typography variant="h6" fontWeight={600}>
                  Ban Detection & Security
                </Typography>
              </Box>
            </AccordionSummary>
            <AccordionDetails>
              <Grid container spacing={3}>
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Ban Detection Threshold"
                    type="number"
                    value={settings.banDetectionThreshold}
                    onChange={(e) => handleSettingChange('banDetectionThreshold', parseFloat(e.target.value))}
                    inputProps={{ min: 0, max: 1, step: 0.1 }}
                    helperText="Threshold for ban detection (0.0 - 1.0)"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Max Consecutive Failures"
                    type="number"
                    value={settings.maxConsecutiveFailures}
                    onChange={(e) => handleSettingChange('maxConsecutiveFailures', parseInt(e.target.value))}
                    inputProps={{ min: 1, max: 50 }}
                    helperText="Failures before marking proxy as inactive"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Circuit Breaker Threshold"
                    type="number"
                    value={settings.circuitBreakerThreshold}
                    onChange={(e) => handleSettingChange('circuitBreakerThreshold', parseInt(e.target.value))}
                    inputProps={{ min: 1, max: 100 }}
                    helperText="Failures to trigger circuit breaker"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={settings.enableApiKey}
                        onChange={(e) => handleSettingChange('enableApiKey', e.target.checked)}
                      />
                    }
                    label="Enable API Key Authentication"
                  />
                </Grid>
                
                {settings.enableApiKey && (
                  <Grid item xs={12}>
                    <TextField
                      fullWidth
                      label="API Key"
                      type="password"
                      value={settings.apiKey}
                      onChange={(e) => handleSettingChange('apiKey', e.target.value)}
                      helperText="API key for accessing the service"
                    />
                  </Grid>
                )}
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Rate Limit (requests)"
                    type="number"
                    value={settings.rateLimitRequests}
                    onChange={(e) => handleSettingChange('rateLimitRequests', parseInt(e.target.value))}
                    inputProps={{ min: 1, max: 10000 }}
                    helperText="Max requests per time window"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Rate Limit Window (seconds)"
                    type="number"
                    value={settings.rateLimitWindow}
                    onChange={(e) => handleSettingChange('rateLimitWindow', parseInt(e.target.value))}
                    inputProps={{ min: 1, max: 3600 }}
                    helperText="Time window for rate limiting"
                  />
                </Grid>
              </Grid>
            </AccordionDetails>
          </Accordion>
        </Grid>

        {/* Performance Settings */}
        <Grid item xs={12}>
          <Accordion>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Box display="flex" alignItems="center" gap={2}>
                <SpeedIcon color="primary" />
                <Typography variant="h6" fontWeight={600}>
                  Performance Settings
                </Typography>
              </Box>
            </AccordionSummary>
            <AccordionDetails>
              <Grid container spacing={3}>
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Minimum Success Rate"
                    type="number"
                    value={settings.minSuccessRate}
                    onChange={(e) => handleSettingChange('minSuccessRate', parseFloat(e.target.value))}
                    inputProps={{ min: 0, max: 1, step: 0.1 }}
                    helperText="Minimum success rate for healthy proxies"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Maximum Latency (ms)"
                    type="number"
                    value={settings.maxLatency}
                    onChange={(e) => handleSettingChange('maxLatency', parseInt(e.target.value))}
                    inputProps={{ min: 100, max: 30000 }}
                    helperText="Maximum acceptable latency"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={settings.enableAdaptiveScoring}
                        onChange={(e) => handleSettingChange('enableAdaptiveScoring', e.target.checked)}
                      />
                    }
                    label="Enable Adaptive Scoring"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={settings.enableLoadBalancing}
                        onChange={(e) => handleSettingChange('enableLoadBalancing', e.target.checked)}
                      />
                    }
                    label="Enable Load Balancing"
                  />
                </Grid>
              </Grid>
            </AccordionDetails>
          </Accordion>
        </Grid>

        {/* Monitoring & Logging */}
        <Grid item xs={12}>
          <Accordion>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Box display="flex" alignItems="center" gap={2}>
                <NotificationsIcon color="primary" />
                <Typography variant="h6" fontWeight={600}>
                  Monitoring & Logging
                </Typography>
              </Box>
            </AccordionSummary>
            <AccordionDetails>
              <Grid container spacing={3}>
                <Grid item xs={12} md={4}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={settings.enableMetrics}
                        onChange={(e) => handleSettingChange('enableMetrics', e.target.checked)}
                      />
                    }
                    label="Enable Metrics Collection"
                  />
                </Grid>
                
                <Grid item xs={12} md={4}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={settings.enableLogging}
                        onChange={(e) => handleSettingChange('enableLogging', e.target.checked)}
                      />
                    }
                    label="Enable Logging"
                  />
                </Grid>
                
                <Grid item xs={12} md={4}>
                  <FormControlLabel
                    control={
                      <Switch
                        checked={settings.enableNotifications}
                        onChange={(e) => handleSettingChange('enableNotifications', e.target.checked)}
                      />
                    }
                    label="Enable Notifications"
                  />
                </Grid>
                
                <Grid item xs={12} md={6}>
                  <TextField
                    fullWidth
                    label="Log Level"
                    select
                    value={settings.logLevel}
                    onChange={(e) => handleSettingChange('logLevel', e.target.value)}
                    SelectProps={{ native: true }}
                  >
                    <option value="DEBUG">DEBUG</option>
                    <option value="INFO">INFO</option>
                    <option value="WARNING">WARNING</option>
                    <option value="ERROR">ERROR</option>
                  </TextField>
                </Grid>
              </Grid>
            </AccordionDetails>
          </Accordion>
        </Grid>

        {/* Test URLs */}
        <Grid item xs={12}>
          <Accordion>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Typography variant="h6" fontWeight={600}>
                Test URLs
              </Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
                <Typography variant="body2" color="text.secondary">
                  URLs used for proxy health checking
                </Typography>
                <Button
                  startIcon={<AddIcon />}
                  onClick={() => setShowAddUrlDialog(true)}
                  size="small"
                >
                  Add URL
                </Button>
              </Box>
              
              <List>
                {settings.testUrls.map((url, index) => (
                  <ListItem key={index} divider>
                    <ListItemText primary={url} />
                    <ListItemSecondaryAction>
                      <IconButton
                        edge="end"
                        onClick={() => handleRemoveUrl(index)}
                        disabled={settings.testUrls.length <= 1}
                      >
                        <DeleteIcon />
                      </IconButton>
                    </ListItemSecondaryAction>
                  </ListItem>
                ))}
              </List>
            </AccordionDetails>
          </Accordion>
        </Grid>

        {/* User Agents */}
        <Grid item xs={12}>
          <Accordion>
            <AccordionSummary expandIcon={<ExpandMoreIcon />}>
              <Typography variant="h6" fontWeight={600}>
                User Agents
              </Typography>
            </AccordionSummary>
            <AccordionDetails>
              <Box display="flex" justifyContent="space-between" alignItems="center" mb={2}>
                <Typography variant="body2" color="text.secondary">
                  User agents rotated during health checks
                </Typography>
                <Button
                  startIcon={<AddIcon />}
                  onClick={() => setShowAddUserAgentDialog(true)}
                  size="small"
                >
                  Add User Agent
                </Button>
              </Box>
              
              <List>
                {settings.userAgents.map((userAgent, index) => (
                  <ListItem key={index} divider>
                    <ListItemText 
                      primary={userAgent}
                      primaryTypographyProps={{ 
                        noWrap: true,
                        style: { fontSize: '0.875rem' }
                      }}
                    />
                    <ListItemSecondaryAction>
                      <IconButton
                        edge="end"
                        onClick={() => handleRemoveUserAgent(index)}
                        disabled={settings.userAgents.length <= 1}
                      >
                        <DeleteIcon />
                      </IconButton>
                    </ListItemSecondaryAction>
                  </ListItem>
                ))}
              </List>
            </AccordionDetails>
          </Accordion>
        </Grid>
      </Grid>

      {/* Add URL Dialog */}
      <Dialog open={showAddUrlDialog} onClose={() => setShowAddUrlDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Add Test URL</DialogTitle>
        <DialogContent>
          <TextField
            fullWidth
            label="URL"
            value={newUrl}
            onChange={(e) => setNewUrl(e.target.value)}
            placeholder="https://example.com"
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowAddUrlDialog(false)}>Cancel</Button>
          <Button onClick={handleAddUrl} variant="contained" disabled={!newUrl.trim()}>
            Add
          </Button>
        </DialogActions>
      </Dialog>

      {/* Add User Agent Dialog */}
      <Dialog open={showAddUserAgentDialog} onClose={() => setShowAddUserAgentDialog(false)} maxWidth="md" fullWidth>
        <DialogTitle>Add User Agent</DialogTitle>
        <DialogContent>
          <TextField
            fullWidth
            label="User Agent"
            multiline
            rows={3}
            value={newUserAgent}
            onChange={(e) => setNewUserAgent(e.target.value)}
            placeholder="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36..."
            sx={{ mt: 1 }}
          />
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowAddUserAgentDialog(false)}>Cancel</Button>
          <Button onClick={handleAddUserAgent} variant="contained" disabled={!newUserAgent.trim()}>
            Add
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

export default Settings;