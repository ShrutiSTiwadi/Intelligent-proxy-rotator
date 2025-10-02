import React from 'react';
import {
  Card,
  CardContent,
  Typography,
  Box,
  Avatar,
  useTheme
} from '@mui/material';

function MetricCard({ 
  title, 
  value, 
  subtitle, 
  icon, 
  color = 'primary',
  trend = null,
  onClick = null
}) {
  const theme = useTheme();
  
  const colorMap = {
    primary: theme.palette.primary.main,
    success: theme.palette.success.main,
    warning: theme.palette.warning.main,
    error: theme.palette.error.main,
    info: theme.palette.info.main,
    secondary: theme.palette.secondary.main,
  };

  const selectedColor = colorMap[color] || colorMap.primary;

  return (
    <Card 
      sx={{ 
        height: '100%',
        cursor: onClick ? 'pointer' : 'default',
        transition: 'all 0.2s',
        '&:hover': onClick ? {
          transform: 'translateY(-2px)',
          boxShadow: theme.shadows[4]
        } : {}
      }}
      onClick={onClick}
    >
      <CardContent>
        <Box display="flex" alignItems="center" justifyContent="space-between">
          <Box flex={1}>
            <Typography 
              color="text.secondary" 
              gutterBottom 
              variant="body2"
              sx={{ fontWeight: 500 }}
            >
              {title}
            </Typography>
            
            <Typography 
              variant="h4" 
              component="div"
              sx={{ 
                fontWeight: 700,
                color: selectedColor,
                lineHeight: 1.2,
                mb: 1
              }}
            >
              {value}
            </Typography>
            
            {subtitle && (
              <Typography 
                variant="body2" 
                color="text.secondary"
                sx={{ fontSize: '0.875rem' }}
              >
                {subtitle}
              </Typography>
            )}
            
            {trend && (
              <Box display="flex" alignItems="center" mt={1}>
                <Typography
                  variant="body2"
                  sx={{
                    color: trend.direction === 'up' ? 'success.main' : 
                           trend.direction === 'down' ? 'error.main' : 'text.secondary',
                    fontWeight: 500,
                    fontSize: '0.8rem'
                  }}
                >
                  {trend.direction === 'up' ? '↗' : trend.direction === 'down' ? '↘' : '→'} 
                  {trend.value} {trend.period}
                </Typography>
              </Box>
            )}
          </Box>
          
          {icon && (
            <Avatar
              sx={{
                bgcolor: selectedColor + '15',
                color: selectedColor,
                width: 56,
                height: 56,
                ml: 2
              }}
            >
              {icon}
            </Avatar>
          )}
        </Box>
      </CardContent>
    </Card>
  );
}

export default MetricCard;