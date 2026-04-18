import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { api } from '../utils/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem('access_token'));
  const [loading, setLoading] = useState(false);
  const [apiKeys, setApiKeys] = useState([]);

  const login = useCallback(async (username, password) => {
    setLoading(true);
    try {
      const data = await api.post('/auth/login', { username, password });
      localStorage.setItem('access_token', data.access_token);
      setToken(data.access_token);
      setUser({ username: data.username, role: data.role });
      return { success: true };
    } catch (err) {
      return { success: false, error: err.message };
    } finally {
      setLoading(false);
    }
  }, []);

  const signup = useCallback(async (username, password, email) => {
    setLoading(true);
    try {
      const data = await api.post('/auth/register', { username, password, email });
      return { success: true, data };
    } catch (err) {
      return { success: false, error: err.message };
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(async () => {
    try { await api.post('/auth/logout', {}); } catch {}
    localStorage.removeItem('access_token');
    setToken(null);
    setUser(null);
    setApiKeys([]);
  }, []);

  const refreshToken = useCallback(async () => {
    try {
      const data = await api.post('/auth/refresh', {});
      localStorage.setItem('access_token', data.access_token);
      setToken(data.access_token);
      setUser({ username: data.username, role: data.role });
      return true;
    } catch {
      logout();
      return false;
    }
  }, [logout]);

  // API Key Management
  const buyAgent = useCallback(async (agentName, expiresInDays = 90) => {
    try {
      const data = await api.post('/agents/buy', { agent_name: agentName, expires_in_days: expiresInDays });
      return { success: true, data };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }, []);

  const loadMyApiKeys = useCallback(async () => {
    try {
      const data = await api.get('/agents/my-keys');
      setApiKeys(Array.isArray(data) ? data : data.keys || []);
      return { success: true };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }, []);

  const revokeKey = useCallback(async (keyId) => {
    try {
      await api.post('/agents/revoke-key', { key_id: keyId });
      setApiKeys(prev => prev.filter(k => k.key_id !== keyId));
      return { success: true };
    } catch (err) {
      return { success: false, error: err.message };
    }
  }, []);

  // Load API keys when user logs in
  useEffect(() => {
    if (token && user) {
      loadMyApiKeys();
    }
  }, [token, user, loadMyApiKeys]);

  // Decode user from token on mount
  useEffect(() => {
    if (token && !user) {
      try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        if (payload.exp * 1000 > Date.now()) {
          setUser({ username: payload.sub, role: payload.role });
        } else {
          refreshToken();
        }
      } catch {
        logout();
      }
    }
  }, [token, user, logout, refreshToken]);

  return (
    <AuthContext.Provider value={{
      user, token, loading, login, logout, refreshToken, signup, isAuthenticated: !!user,
      apiKeys, buyAgent, loadMyApiKeys, revokeKey
    }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
};
