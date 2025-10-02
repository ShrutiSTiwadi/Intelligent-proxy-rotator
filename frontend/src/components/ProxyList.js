import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import {
  Box,
  Card,
  CardContent,
  Typography,
  Button,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Chip,
  Alert,
  CircularProgress,
  Tooltip,
  Grid,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TablePagination,
  TableSortLabel,
  Toolbar,
  InputAdornment,
  Menu,
  ListItemIcon,
  ListItemText
} from '@mui/material';
import {
  Add as AddIcon,
  Refresh as RefreshIcon,
  Delete as DeleteIcon,
  Edit as EditIcon,
  PlayArrow as TestIcon,
  Search as SearchIcon,
  FilterList as FilterIcon,
  MoreVert as MoreVertIcon,
  Speed as SpeedIcon,
  Security as SecurityIcon
} from '@mui/icons-material';
import { toast } from 'react-toastify';

import { proxyApi, apiUtils } from '../services/api';
import StatusIndicator from './common/StatusIndicator';

const protocolOptions = [
  { value: 'http', label: 'HTTP' },
  { value: 'https', label: 'HTTPS' },
  { value: 'socks4', label: 'SOCKS4' },
  { value: 'socks5', label: 'SOCKS5' }
];

function ProxyList() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(0);
  const [rowsPerPage, setRowsPerPage] = useState(25);
  const [orderBy, setOrderBy] = useState('score');
  const [order, setOrder] = useState('desc');
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [minScoreFilter, setMinScoreFilter] = useState('');
  const [showAddDialog, setShowAddDialog] = useState(false);
  const [showEditDialog, setShowEditDialog] = useState(false);
  const [selectedProxy, setSelectedProxy] = useState(null);
  const [anchorEl, setAnchorEl] = useState(null);
  const [menuProxyId, setMenuProxyId] = useState(null);

  // Form state for add/edit proxy
  const [formData, setFormData] = useState({
    host: '',
    port: '',
    protocol: 'http',
    username: '',
    password: '',
    tags: {}
  });

  // Fetch proxies with filters
  const { 
    data: proxiesResponse, 
    isLoading, 
    error, 
    refetch 
  } = useQuery(
    ['proxies', { page, rowsPerPage, statusFilter, minScoreFilter, searchQuery }],
    () => proxyApi.getProxies({
      page: page + 1,
      page_size: rowsPerPage,
      status: statusFilter || undefined,
      min_score: minScoreFilter || undefined
    }),
    {
      refetchInterval: 30000, // Auto-refresh every 30 seconds
      keepPreviousData: true
    }
  );

  // Mutations
  const createProxyMutation = useMutation(proxyApi.createProxy, {
    onSuccess: () => {
      queryClient.invalidateQueries('proxies');
      setShowAddDialog(false);
      resetForm();
      toast.success('Proxy added successfully');
    },
    onError: (error) => {
      toast.error(`Failed to add proxy: ${error.response?.data?.message || error.message}`);
    }
  });

  const updateProxyMutation = useMutation(
    ({ id, data }) => proxyApi.updateProxy(id, data),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('proxies');
        setShowEditDialog(false);
        resetForm();
        toast.success('Proxy updated successfully');
      },
      onError: (error) => {
        toast.error(`Failed to update proxy: ${error.response?.data?.message || error.message}`);
      }
    }
  );

  const deleteProxyMutation = useMutation(proxyApi.deleteProxy, {
    onSuccess: () => {
      queryClient.invalidateQueries('proxies');
      toast.success('Proxy deleted successfully');
    },
    onError: (error) => {
      toast.error(`Failed to delete proxy: ${error.response?.data?.message || error.message}`);
    }
  });

  const healthCheckMutation = useMutation(
    ({ proxyId, testUrl }) => proxyApi.healthCheck(proxyId, testUrl),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('proxies');
        toast.success('Health check completed');
      },
      onError: (error) => {
        toast.error(`Health check failed: ${error.response?.data?.message || error.message}`);
      }
    }
  );

  // Helper functions
  const resetForm = () => {
    setFormData({
      host: '',
      port: '',
      protocol: 'http',
      username: '',
      password: '',
      tags: {}
    });
    setSelectedProxy(null);
  };

  const handleAddProxy = () => {
    createProxyMutation.mutate({
      ...formData,
      port: parseInt(formData.port)
    });
  };

  const handleEditProxy = () => {
    updateProxyMutation.mutate({
      id: selectedProxy.id,
      data: {
        username: formData.username || null,
        password: formData.password || null,
        tags: formData.tags
      }
    });
  };

  const handleDeleteProxy = (proxyId) => {
    if (window.confirm('Are you sure you want to delete this proxy?')) {
      deleteProxyMutation.mutate(proxyId);
    }
    handleMenuClose();
  };

  const handleHealthCheck = (proxyId) => {
    healthCheckMutation.mutate({ proxyId });
    handleMenuClose();
  };

  const handleMenuOpen = (event, proxyId) => {
    setAnchorEl(event.currentTarget);
    setMenuProxyId(proxyId);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
    setMenuProxyId(null);
  };

  const handleSort = (property) => {
    const isAsc = orderBy === property && order === 'asc';
    setOrder(isAsc ? 'desc' : 'asc');
    setOrderBy(property);
  };

  const openEditDialog = (proxy) => {
    setSelectedProxy(proxy);
    setFormData({
      host: proxy.host,
      port: proxy.port.toString(),
      protocol: proxy.protocol,
      username: proxy.username || '',
      password: '', // Don't pre-fill password for security
      tags: proxy.tags || {}
    });
    setShowEditDialog(true);
    handleMenuClose();
  };

  // Filter and sort proxies
  const filteredProxies = React.useMemo(() => {
    if (!proxiesResponse?.proxies) return [];
    
    let filtered = proxiesResponse.proxies;
    
    // Apply search filter
    if (searchQuery) {
      filtered = filtered.filter(proxy => 
        proxy.host.toLowerCase().includes(searchQuery.toLowerCase()) ||
        proxy.port.toString().includes(searchQuery) ||
        proxy.id.toLowerCase().includes(searchQuery.toLowerCase())
      );
    }
    
    // Sort proxies
    filtered.sort((a, b) => {
      let aValue = a[orderBy];
      let bValue = b[orderBy];
      
      if (orderBy === 'score') {
        aValue = a.score;
        bValue = b.score;
      } else if (orderBy === 'latency') {
        aValue = a.metrics?.latency_ms || 0;
        bValue = b.metrics?.latency_ms || 0;
      } else if (orderBy === 'success_rate') {
        aValue = a.metrics?.success_rate || 0;
        bValue = b.metrics?.success_rate || 0;
      }
      
      if (order === 'asc') {
        return aValue < bValue ? -1 : aValue > bValue ? 1 : 0;
      } else {
        return aValue > bValue ? -1 : aValue < bValue ? 1 : 0;
      }
    });
    
    return filtered;
  }, [proxiesResponse?.proxies, searchQuery, orderBy, order]);

  if (error) {
    return (
      <Alert severity="error" sx={{ mb: 2 }}>
        Failed to load proxies: {error.message}
      </Alert>
    );
  }

  return (
    <Box>
      {/* Header */}
      <Box display="flex" justifyContent="space-between" alignItems="center" mb={3}>
        <Typography variant="h4" component="h1" fontWeight={600}>
          Proxy Pool Management
        </Typography>
        <Box display="flex" gap={1}>
          <Button
            variant="outlined"
            startIcon={<RefreshIcon />}
            onClick={() => refetch()}
            disabled={isLoading}
          >
            Refresh
          </Button>
          <Button
            variant="contained"
            startIcon={<AddIcon />}
            onClick={() => setShowAddDialog(true)}
          >
            Add Proxy
          </Button>
        </Box>
      </Box>

      {/* Filters and Search */}
      <Card sx={{ mb: 3 }}>
        <CardContent>
          <Grid container spacing={2} alignItems="center">
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                placeholder="Search proxies..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                InputProps={{
                  startAdornment: (
                    <InputAdornment position="start">
                      <SearchIcon />
                    </InputAdornment>
                  ),
                }}
              />
            </Grid>
            
            <Grid item xs={12} md={3}>
              <FormControl fullWidth>
                <InputLabel>Status Filter</InputLabel>
                <Select
                  value={statusFilter}
                  label="Status Filter"
                  onChange={(e) => setStatusFilter(e.target.value)}
                >
                  <MenuItem value="">All Statuses</MenuItem>
                  <MenuItem value="active">Active</MenuItem>
                  <MenuItem value="inactive">Inactive</MenuItem>
                  <MenuItem value="banned">Banned</MenuItem>
                  <MenuItem value="checking">Checking</MenuItem>
                </Select>
              </FormControl>
            </Grid>
            
            <Grid item xs={12} md={3}>
              <TextField
                fullWidth
                label="Min Score"
                type="number"
                value={minScoreFilter}
                onChange={(e) => setMinScoreFilter(e.target.value)}
                inputProps={{ min: 0, max: 1, step: 0.1 }}
              />
            </Grid>
            
            <Grid item xs={12} md={2}>
              <Typography variant="body2" color="text.secondary">
                {filteredProxies.length} of {proxiesResponse?.total || 0} proxies
              </Typography>
            </Grid>
          </Grid>
        </CardContent>
      </Card>

      {/* Proxies Table */}
      <Card>
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>
                  <TableSortLabel
                    active={orderBy === 'host'}
                    direction={orderBy === 'host' ? order : 'asc'}
                    onClick={() => handleSort('host')}
                  >
                    Proxy
                  </TableSortLabel>
                </TableCell>
                <TableCell>Status</TableCell>
                <TableCell>
                  <TableSortLabel
                    active={orderBy === 'score'}
                    direction={orderBy === 'score' ? order : 'asc'}
                    onClick={() => handleSort('score')}
                  >
                    Score
                  </TableSortLabel>
                </TableCell>
                <TableCell>
                  <TableSortLabel
                    active={orderBy === 'latency'}
                    direction={orderBy === 'latency' ? order : 'asc'}
                    onClick={() => handleSort('latency')}
                  >
                    Latency
                  </TableSortLabel>
                </TableCell>
                <TableCell>
                  <TableSortLabel
                    active={orderBy === 'success_rate'}
                    direction={orderBy === 'success_rate' ? order : 'asc'}
                    onClick={() => handleSort('success_rate')}
                  >
                    Success Rate
                  </TableSortLabel>
                </TableCell>
                <TableCell>Requests</TableCell>
                <TableCell>Last Check</TableCell>
                <TableCell>Actions</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {isLoading ? (
                <TableRow>
                  <TableCell colSpan={8} align="center">
                    <CircularProgress />
                  </TableCell>
                </TableRow>
              ) : filteredProxies.length === 0 ? (
                <TableRow>
                  <TableCell colSpan={8} align="center">
                    <Typography color="text.secondary">
                      No proxies found
                    </Typography>
                  </TableCell>
                </TableRow>
              ) : (
                filteredProxies
                  .slice(page * rowsPerPage, page * rowsPerPage + rowsPerPage)
                  .map((proxy) => (
                    <TableRow key={proxy.id} hover>
                      <TableCell>
                        <Box>
                          <Typography variant="body2" fontWeight={500}>
                            {proxy.host}:{proxy.port}
                          </Typography>
                          <Typography variant="caption" color="text.secondary">
                            {proxy.protocol.toUpperCase()}
                          </Typography>
                        </Box>
                      </TableCell>
                      
                      <TableCell>
                        <StatusIndicator status={proxy.status} />
                      </TableCell>
                      
                      <TableCell>
                        <Box display="flex" alignItems="center" gap={1}>
                          <Typography variant="body2" fontWeight={500}>
                            {proxy.score.toFixed(2)}
                          </Typography>
                          <Chip
                            label={apiUtils.formatProxy(proxy).scoreGrade}
                            size="small"
                            color={
                              proxy.score >= 0.8 ? 'success' :
                              proxy.score >= 0.6 ? 'warning' : 'error'
                            }
                            variant="outlined"
                          />
                        </Box>
                      </TableCell>
                      
                      <TableCell>
                        <Typography variant="body2">
                          {proxy.metrics.latency_ms.toFixed(0)}ms
                        </Typography>
                      </TableCell>
                      
                      <TableCell>
                        <Typography variant="body2">
                          {(proxy.metrics.success_rate * 100).toFixed(1)}%
                        </Typography>
                      </TableCell>
                      
                      <TableCell>
                        <Typography variant="body2">
                          {proxy.metrics.total_requests}
                        </Typography>
                        <Typography variant="caption" color="text.secondary">
                          ({proxy.metrics.successful_requests}✓ / {proxy.metrics.failed_requests}✗)
                        </Typography>
                      </TableCell>
                      
                      <TableCell>
                        <Typography variant="body2" color="text.secondary">
                          {proxy.metrics.last_check 
                            ? apiUtils.formatProxy(proxy).lastCheckAgo
                            : 'Never'
                          }
                        </Typography>
                      </TableCell>
                      
                      <TableCell>
                        <IconButton
                          size="small"
                          onClick={(e) => handleMenuOpen(e, proxy.id)}
                        >
                          <MoreVertIcon />
                        </IconButton>
                      </TableCell>
                    </TableRow>
                  ))
              )}
            </TableBody>
          </Table>
        </TableContainer>
        
        <TablePagination
          rowsPerPageOptions={[10, 25, 50, 100]}
          component="div"
          count={filteredProxies.length}
          rowsPerPage={rowsPerPage}
          page={page}
          onPageChange={(_, newPage) => setPage(newPage)}
          onRowsPerPageChange={(e) => {
            setRowsPerPage(parseInt(e.target.value, 10));
            setPage(0);
          }}
        />
      </Card>

      {/* Context Menu */}
      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleMenuClose}
      >
        <MenuItem onClick={() => handleHealthCheck(menuProxyId)}>
          <ListItemIcon>
            <SpeedIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>Health Check</ListItemText>
        </MenuItem>
        
        <MenuItem onClick={() => {
          const proxy = filteredProxies.find(p => p.id === menuProxyId);
          openEditDialog(proxy);
        }}>
          <ListItemIcon>
            <EditIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>Edit</ListItemText>
        </MenuItem>
        
        <MenuItem onClick={() => handleDeleteProxy(menuProxyId)}>
          <ListItemIcon>
            <DeleteIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>Delete</ListItemText>
        </MenuItem>
      </Menu>

      {/* Add Proxy Dialog */}
      <Dialog open={showAddDialog} onClose={() => setShowAddDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Add New Proxy</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12} md={8}>
              <TextField
                fullWidth
                label="Host/IP Address"
                value={formData.host}
                onChange={(e) => setFormData({ ...formData, host: e.target.value })}
                required
              />
            </Grid>
            
            <Grid item xs={12} md={4}>
              <TextField
                fullWidth
                label="Port"
                type="number"
                value={formData.port}
                onChange={(e) => setFormData({ ...formData, port: e.target.value })}
                required
                inputProps={{ min: 1, max: 65535 }}
              />
            </Grid>
            
            <Grid item xs={12}>
              <FormControl fullWidth>
                <InputLabel>Protocol</InputLabel>
                <Select
                  value={formData.protocol}
                  label="Protocol"
                  onChange={(e) => setFormData({ ...formData, protocol: e.target.value })}
                >
                  {protocolOptions.map(option => (
                    <MenuItem key={option.value} value={option.value}>
                      {option.label}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            </Grid>
            
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Username (Optional)"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
              />
            </Grid>
            
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Password (Optional)"
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowAddDialog(false)}>Cancel</Button>
          <Button
            onClick={handleAddProxy}
            variant="contained"
            disabled={!formData.host || !formData.port || createProxyMutation.isLoading}
          >
            {createProxyMutation.isLoading ? <CircularProgress size={20} /> : 'Add Proxy'}
          </Button>
        </DialogActions>
      </Dialog>

      {/* Edit Proxy Dialog */}
      <Dialog open={showEditDialog} onClose={() => setShowEditDialog(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Edit Proxy</DialogTitle>
        <DialogContent>
          <Grid container spacing={2} sx={{ mt: 1 }}>
            <Grid item xs={12}>
              <TextField
                fullWidth
                label="Host:Port"
                value={`${formData.host}:${formData.port}`}
                disabled
                helperText="Host and port cannot be changed"
              />
            </Grid>
            
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Username"
                value={formData.username}
                onChange={(e) => setFormData({ ...formData, username: e.target.value })}
              />
            </Grid>
            
            <Grid item xs={12} md={6}>
              <TextField
                fullWidth
                label="Password"
                type="password"
                value={formData.password}
                onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                helperText="Leave empty to keep current password"
              />
            </Grid>
          </Grid>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setShowEditDialog(false)}>Cancel</Button>
          <Button
            onClick={handleEditProxy}
            variant="contained"
            disabled={updateProxyMutation.isLoading}
          >
            {updateProxyMutation.isLoading ? <CircularProgress size={20} /> : 'Update Proxy'}
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
}

export default ProxyList;