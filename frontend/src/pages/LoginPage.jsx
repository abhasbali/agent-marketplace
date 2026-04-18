import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function LoginPage() {
  const { login, signup, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const [isSignup, setIsSignup] = useState(false);
  const [form, setForm] = useState({ username: '', password: '', email: '' });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  if (isAuthenticated) { navigate('/dashboard'); return null; }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    
    // Client-side validation
    if (!form.username || form.username.length < 3) {
      setError('Username must be at least 3 characters');
      return;
    }
    if (!form.password || form.password.length < 8) {
      setError('Password must be at least 8 characters');
      return;
    }
    if (isSignup && !form.email) {
      setError('Email is required');
      return;
    }
    if (isSignup && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
      setError('Please enter a valid email');
      return;
    }

    setLoading(true);
    
    if (isSignup) {
      const result = await signup(form.username, form.password, form.email);
      if (result.success) {
        // Auto-login after signup
        const loginResult = await login(form.username, form.password);
        if (loginResult.success) {
          navigate('/dashboard');
        } else {
          setError(loginResult.error || 'Login failed after signup');
        }
      } else {
        setError(result.error || 'Signup failed');
      }
    } else {
      const result = await login(form.username, form.password);
      if (result.success) {
        navigate('/dashboard');
      } else {
        setError(result.error || 'Login failed');
      }
    }
    setLoading(false);
  };

  return (
    <div style={{
      minHeight: '100vh',
      background: 'var(--bg)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: 24,
      backgroundImage: `
        radial-gradient(ellipse at 20% 50%, rgba(31,111,235,0.08) 0%, transparent 60%),
        radial-gradient(ellipse at 80% 20%, rgba(188,140,255,0.06) 0%, transparent 50%)
      `,
    }}>
      <div className="fade-in" style={{ width: '100%', maxWidth: 400 }}>
        {/* Logo */}
        <div style={{ textAlign: 'center', marginBottom: 40 }}>
          <div style={{
            width: 56, height: 56,
            background: 'linear-gradient(135deg, #1f6feb, #bc8cff)',
            borderRadius: 16,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 28, fontWeight: 700, color: 'white',
            margin: '0 auto 16px',
            boxShadow: '0 0 40px rgba(31,111,235,0.3)',
          }}>A</div>
          <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 6 }}>AgentOS</h1>
          <p style={{ color: 'var(--text-2)', fontSize: 14 }}>Multi-Agent AI Platform</p>
        </div>

        {/* Form */}
        <div className="card" style={{ padding: 32 }}>
          <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 24 }}>
            {isSignup ? 'Create Account' : 'Sign in to continue'}
          </h2>

          <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            <div>
              <label style={{ display: 'block', fontSize: 12, color: 'var(--text-2)', marginBottom: 6, fontWeight: 500 }}>
                Username
              </label>
              <input
                type="text"
                placeholder={isSignup ? "newuser" : "admin"}
                value={form.username}
                onChange={e => setForm(f => ({ ...f, username: e.target.value }))}
                required
                autoFocus
              />
            </div>

            {isSignup && (
              <div>
                <label style={{ display: 'block', fontSize: 12, color: 'var(--text-2)', marginBottom: 6, fontWeight: 500 }}>
                  Email
                </label>
                <input
                  type="email"
                  placeholder="user@example.com"
                  value={form.email}
                  onChange={e => setForm(f => ({ ...f, email: e.target.value }))}
                  required
                />
              </div>
            )}

            <div>
              <label style={{ display: 'block', fontSize: 12, color: 'var(--text-2)', marginBottom: 6, fontWeight: 500 }}>
                Password
              </label>
              <input
                type="password"
                placeholder="••••••••"
                value={form.password}
                onChange={e => setForm(f => ({ ...f, password: e.target.value }))}
                required
              />
              {isSignup && (
                <div style={{ fontSize: 11, color: 'var(--text-3)', marginTop: 6 }}>
                  ✓ Min 8 characters
                </div>
              )}
            </div>

            {error && (
              <div style={{
                background: 'rgba(248,81,73,0.1)',
                border: '1px solid rgba(248,81,73,0.3)',
                borderRadius: 'var(--radius)',
                padding: '10px 14px',
                color: '#f85149',
                fontSize: 13,
              }}>
                ✗ {error}
              </div>
            )}

            <button type="submit" className="btn btn-primary" disabled={loading} style={{ width: '100%', justifyContent: 'center', padding: '10px 20px', marginTop: 4 }}>
              {loading ? <><div className="spinner" />&nbsp;{isSignup ? 'Creating account...' : 'Signing in...'}</> : (isSignup ? 'Create Account' : 'Sign in')}
            </button>
          </form>

          {/* Toggle signup/login */}
          <div style={{ marginTop: 20, paddingTop: 20, borderTop: '1px solid var(--border)', textAlign: 'center' }}>
            <p style={{ fontSize: 13, color: 'var(--text-2)', marginBottom: 8 }}>
              {isSignup ? 'Already have an account?' : "Don't have an account?"}
            </p>
            <button
              onClick={() => {
                setIsSignup(!isSignup);
                setForm({ username: '', password: '', email: '' });
                setError('');
              }}
              style={{
                background: 'none',
                border: 'none',
                color: 'var(--accent)',
                cursor: 'pointer',
                textDecoration: 'underline',
                fontSize: 13,
                fontWeight: 600,
                padding: 0,
              }}
            >
              {isSignup ? 'Sign in instead' : 'Sign up now'}
            </button>
          </div>
        </div>

        {/* Demo credentials */}
        {!isSignup && (
          <div style={{
            marginTop: 16,
            padding: '12px 16px',
            background: 'rgba(88,166,255,0.05)',
            border: '1px solid rgba(88,166,255,0.15)',
            borderRadius: 'var(--radius)',
            fontSize: 12,
            color: 'var(--text-2)',
          }}>
            <div style={{ fontWeight: 600, color: 'var(--accent)', marginBottom: 6 }}>Demo Credentials</div>
            <div style={{ fontFamily: 'var(--font-mono)' }}>admin / Admin@1234!</div>
            <div style={{ fontFamily: 'var(--font-mono)' }}>user1 / User@1234!</div>
          </div>
        )}
      </div>
    </div>
  );
}
