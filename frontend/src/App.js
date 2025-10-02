import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Box } from '@mui/material';

import Layout from './components/Layout';
import Dashboard from './components/Dashboard';
import ProxyList from './components/ProxyList';
import Analytics from './components/Analytics';
import Settings from './components/Settings';
import ProxyTester from './components/ProxyTester';

function App() {
  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <Layout>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/proxies" element={<ProxyList />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/tester" element={<ProxyTester />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </Layout>
    </Box>
  );
}

export default App;