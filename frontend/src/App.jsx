import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { useAuth } from './context/AuthContext';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import MarketplacePage from './pages/MarketplacePage';
import OrchestratorPage from './pages/OrchestratorPage';
import AgentDetailPage from './pages/AgentDetailPage';
import DashboardPage from './pages/DashboardPage';
import MyKeysPage from './pages/MyKeysPage';

function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<ProtectedRoute><Layout /></ProtectedRoute>}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<DashboardPage />} />
        <Route path="marketplace" element={<MarketplacePage />} />
        <Route path="my-keys" element={<MyKeysPage />} />
        <Route path="orchestrator" element={<OrchestratorPage />} />
        <Route path="agent/:name" element={<AgentDetailPage />} />
      </Route>
    </Routes>
  );
}
