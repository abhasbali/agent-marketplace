import React, { useState } from 'react';
import { Outlet, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: '⬡' },
  { to: '/marketplace', label: 'Marketplace', icon: '◈' },
  { to: '/my-keys', label: 'My Keys', icon: '🔑' },
  { to: '/orchestrator', label: 'Orchestrator', icon: '◎' },
];

const AGENT_COLORS = {
  planner: '#bc8cff',
  research: '#58a6ff',
  code: '#3fb950',
  data: '#ffa657',
  execution: '#f85149',
};

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div style={{ display: 'flex', height: '100vh', overflow: 'hidden' }}>
      {/* Sidebar */}
      <aside style={{
        width: sidebarOpen ? 220 : 60,
        flexShrink: 0,
        background: 'var(--bg-2)',
        borderRight: '1px solid var(--border)',
        display: 'flex',
        flexDirection: 'column',
        transition: 'width 0.2s ease',
        overflow: 'hidden',
      }}>
        {/* Logo */}
        <div style={{
          padding: '20px 16px',
          borderBottom: '1px solid var(--border)',
          display: 'flex',
          alignItems: 'center',
          gap: 10,
          cursor: 'pointer',
          flexShrink: 0,
        }} onClick={() => setSidebarOpen(o => !o)}>
          <span style={{
            width: 28, height: 28,
            background: 'linear-gradient(135deg, #1f6feb, #bc8cff)',
            borderRadius: 8,
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 14, fontWeight: 700, color: 'white',
            flexShrink: 0,
          }}>A</span>
          {sidebarOpen && (
            <div>
              <div style={{ fontWeight: 700, fontSize: 13, letterSpacing: '0.3px' }}>AgentOS</div>
              <div style={{ fontSize: 10, color: 'var(--text-3)', fontFamily: 'var(--font-mono)' }}>v1.0.0</div>
            </div>
          )}
        </div>

        {/* Nav */}
        <nav style={{ padding: '12px 8px', flex: 1, display: 'flex', flexDirection: 'column', gap: 2 }}>
          {NAV.map(({ to, label, icon }) => (
            <NavLink key={to} to={to} style={({ isActive }) => ({
              display: 'flex', alignItems: 'center', gap: 10,
              padding: '8px 10px', borderRadius: 'var(--radius)',
              color: isActive ? 'var(--text)' : 'var(--text-2)',
              background: isActive ? 'var(--bg-3)' : 'transparent',
              textDecoration: 'none', fontSize: 13, fontWeight: 500,
              transition: 'all 0.15s ease',
              borderLeft: isActive ? '2px solid var(--accent)' : '2px solid transparent',
              paddingLeft: isActive ? 8 : 10,
            })}>
              <span style={{ fontSize: 16, flexShrink: 0 }}>{icon}</span>
              {sidebarOpen && label}
            </NavLink>
          ))}

          {sidebarOpen && (
            <div style={{ marginTop: 16, padding: '0 2px' }}>
              <div style={{ fontSize: 10, color: 'var(--text-3)', fontFamily: 'var(--font-mono)', marginBottom: 8, paddingLeft: 10 }}>AGENTS</div>
              {Object.entries(AGENT_COLORS).map(([name, color]) => (
                <NavLink key={name} to={`/agent/${name}`} style={({ isActive }) => ({
                  display: 'flex', alignItems: 'center', gap: 8,
                  padding: '6px 10px', borderRadius: 'var(--radius)',
                  color: isActive ? 'var(--text)' : 'var(--text-2)',
                  background: isActive ? 'var(--bg-3)' : 'transparent',
                  textDecoration: 'none', fontSize: 12, fontWeight: 500,
                  transition: 'all 0.15s',
                })}>
                  <span style={{ width: 6, height: 6, borderRadius: '50%', background: color, flexShrink: 0 }} />
                  {name.charAt(0).toUpperCase() + name.slice(1)}
                </NavLink>
              ))}
            </div>
          )}
        </nav>

        {/* User */}
        <div style={{
          padding: '12px 8px',
          borderTop: '1px solid var(--border)',
          display: 'flex', alignItems: 'center', gap: 8,
        }}>
          <div style={{
            width: 28, height: 28,
            background: 'var(--bg-4)',
            borderRadius: '50%',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            fontSize: 12, fontWeight: 700, color: 'var(--accent)',
            flexShrink: 0, border: '1px solid var(--border)',
          }}>
            {user?.username?.[0]?.toUpperCase()}
          </div>
          {sidebarOpen && (
            <>
              <div style={{ flex: 1, overflow: 'hidden' }}>
                <div style={{ fontSize: 12, fontWeight: 600, truncate: true }}>{user?.username}</div>
                <div style={{ fontSize: 10, color: 'var(--text-3)' }}>{user?.role}</div>
              </div>
              <button onClick={handleLogout} className="btn btn-ghost btn-sm" title="Logout" style={{ padding: '4px 6px' }}>
                ↪
              </button>
            </>
          )}
        </div>
      </aside>

      {/* Main */}
      <main style={{ flex: 1, overflow: 'auto', background: 'var(--bg)' }}>
        <Outlet />
      </main>
    </div>
  );
}
