import React from 'react';
import { Box, Chip, Tooltip } from '@mui/material';

const statusConfig = {
  active: {
    label: 'Active',
    color: 'success',
    bgColor: '#e8f5e8',
    textColor: '#2e7d32',
    description: 'Proxy is healthy and operational'
  },
  inactive: {
    label: 'Inactive',
    color: 'warning',
    bgColor: '#fff3e0',
    textColor: '#f57c00',
    description: 'Proxy is not responding or has issues'
  },
  banned: {
    label: 'Banned',
    color: 'error',
    bgColor: '#ffebee',
    textColor: '#d32f2f',
    description: 'Proxy has been blocked or banned'
  },
  checking: {
    label: 'Checking',
    color: 'info',
    bgColor: '#e3f2fd',
    textColor: '#1976d2',
    description: 'Health check in progress'
  },
  unknown: {
    label: 'Unknown',
    color: 'default',
    bgColor: '#f5f5f5',
    textColor: '#757575',
    description: 'Proxy status has not been determined'
  },
  timeout: {
    label: 'Timeout',
    color: 'error',
    bgColor: '#ffebee',
    textColor: '#d32f2f',
    description: 'Proxy failed to respond within timeout period'
  }
};

function StatusIndicator({ 
  status, 
  showTooltip = true, 
  variant = 'filled',
  size = 'small',
  showIcon = false 
}) {
  const config = statusConfig[status] || statusConfig.unknown;
  
  const chipElement = (
    <Chip
      label={config.label}
      color={config.color}
      variant={variant}
      size={size}
      sx={{
        fontWeight: 500,
        ...(variant === 'filled' && {
          backgroundColor: config.bgColor,
          color: config.textColor,
          '& .MuiChip-label': {
            color: config.textColor
          }
        })
      }}
      icon={showIcon ? getStatusIcon(status) : undefined}
    />
  );

  if (showTooltip) {
    return (
      <Tooltip title={config.description} placement="top">
        {chipElement}
      </Tooltip>
    );
  }

  return chipElement;
}

function getStatusIcon(status) {
  // You can add icons here if needed
  const iconMap = {
    active: '●',
    inactive: '○',
    banned: '✕',
    checking: '⟳',
    unknown: '?',
    timeout: '⏱'
  };
  
  return (
    <Box component="span" sx={{ fontSize: '0.8rem' }}>
      {iconMap[status] || iconMap.unknown}
    </Box>
  );
}

export default StatusIndicator;