import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { getAgentsStatus } from '../utils/api';

const AGENT_INFO = {
  planner: { color: '#bc8cff', icon: '◈', desc: 'Task decomposition' },
  research: { color: '#58a6ff', icon: '⬡', desc: 'Info retrieval' },
  code: { color: '#3fb950', icon: '⟨/⟩', desc: 'Code generation' },
  data: { color: '#ffa657', icon: '≋', desc: 'Data analysis' },
  execution: { color: '#f85149', icon: '▶', desc: 'Tool execution' },
};

function StatCard({ label, value, sub, color }) {
  return (
    <div className="card" style={{ padding: 20 }}>
      <div style={{ fontSize: 11, color: 'var(--text-2)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 8 }}>{label}</div>
      <div style={{ fontSize: 28, fontWeight: 700, color: color || 'var(--text)', fontFamily: 'var(--font-mono)', lineHeight: 1 }}>{value}</div>
      {sub && <div style={{ fontSize: 11, color: 'var(--text-3)', marginTop: 4 }}>{sub}</div>}
    </div>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  const [agentStatus, setAgentStatus] = useState({});
  const [loading, setLoading] = useState(true);
  const [lastRefresh, setLastRefresh] = useState(null);

  const fetchStatus = async () => {
    setLoading(true);
    try {
      const data = await getAgentsStatus();
      setAgentStatus(data);
      setLastRefresh(new Date());
    } catch (e) {
      console.error(e);
    }
    setLoading(false);
  };

  useEffect(() => { fetchStatus(); const t = setInterval(fetchStatus, 30000); return () => clearInterval(t); }, []);

  const agentNames = ['planner', 'research', 'code', 'data', 'execution'];
  const healthy = agentNames.filter(name => agentStatus[name]?.status === 'healthy').length;
  const total = agentNames.length;

  return (
    <div style={{ padding: 32, maxWidth: 1100, margin: '0 auto' }}>
      {/* Header */}
      <div className="flex justify-between items-center" style={{ marginBottom: 32 }}>
        <div>
          <h1 style={{ fontSize: 22, fontWeight: 700, marginBottom: 4 }}>
            Welcome back, {user?.username} 👋
          </h1>
          <p style={{ color: 'var(--text-2)', fontSize: 13 }}>Multi-Agent AI Platform · Real-time dashboard</p>
        </div>
        <div className="flex gap-2">
          <button onClick={fetchStatus} className="btn btn-secondary btn-sm" disabled={loading}>
            {loading ? <div className="spinner" style={{ width: 12, height: 12 }} /> : '↻'} Refresh
          </button>
          <Link to="/orchestrator" className="btn btn-primary btn-sm">
            ◎ New Query
          </Link>
        </div>
      </div>

      {/* Stats */}
      <div className="grid-2" style={{ marginBottom: 24 }}>
        <StatCard label="Active Agents" value={`${healthy}/${total}`} sub="agents running" color={healthy === total ? 'var(--green)' : 'var(--yellow)'} />
        <StatCard label="Platform Status" value={healthy === total ? 'Nominal' : 'Degraded'} sub="system health" color={healthy === total ? 'var(--green)' : 'var(--yellow)'} />
        <StatCard label="Architecture" value="A2A" sub="agent-to-agent protocol" color="var(--accent)" />
        <StatCard label="LLM Backend" value={agentStatus.llm_provider ? agentStatus.llm_provider.charAt(0).toUpperCase() + agentStatus.llm_provider.slice(1).toLowerCase() : 'Ollama'} sub={agentStatus.llm_provider === 'groq' ? 'cloud inference' : 'local inference'} color="var(--purple)" />
      </div>

      {/* Agent Grid */}
      <div style={{ marginBottom: 24 }}>
        <div className="flex justify-between items-center" style={{ marginBottom: 16 }}>
          <h2 style={{ fontSize: 15, fontWeight: 600 }}>Agent Status</h2>
          {lastRefresh && <span style={{ fontSize: 11, color: 'var(--text-3)' }}>Last updated {lastRefresh.toLocaleTimeString()}</span>}
        </div>

        <div className="grid-3" style={{ gap: 12 }}>
          {Object.entries(AGENT_INFO).map(([name, info]) => {
            const status = agentStatus[name];
            const isHealthy = status?.status === 'healthy';
            const isDegraded = status?.status === 'degraded';
            const isDown = !status || status.status === 'unreachable';

            return (
              <Link key={name} to={`/agent/${name}`} style={{ textDecoration: 'none' }}>
                <div className="card fade-in" style={{
                  padding: 16, cursor: 'pointer',
                  transition: 'all 0.15s ease',
                  borderColor: isHealthy ? 'var(--border)' : isDown ? 'rgba(248,81,73,0.3)' : 'rgba(210,153,34,0.3)',
                }}>
                  <div className="flex justify-between items-center" style={{ marginBottom: 12 }}>
                    <div style={{
                      width: 36, height: 36,
                      background: `${info.color}18`,
                      borderRadius: 10,
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: 16,
                      color: info.color,
                      fontFamily: 'var(--font-mono)',
                    }}>
                      {info.icon}
                    </div>
                    <div className="flex items-center gap-1">
                      <div className="pulse-dot" style={{
                        background: isHealthy ? 'var(--green)' : isDown ? 'var(--red)' : 'var(--yellow)',
                      }} />
                      <span style={{
                        fontSize: 10, fontWeight: 600,
                        color: isHealthy ? 'var(--green)' : isDown ? 'var(--red)' : 'var(--yellow)',
                      }}>
                        {isHealthy ? 'ONLINE' : isDown ? 'OFFLINE' : 'DEGRADED'}
                      </span>
                    </div>
                  </div>
                  <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 2, textTransform: 'capitalize' }}>{name} Agent</div>
                  <div style={{ fontSize: 11, color: 'var(--text-2)' }}>{info.desc}</div>
                  {status?.llm !== undefined && (
                    <div style={{ marginTop: 8, fontSize: 10, color: status.llm ? 'var(--green)' : 'var(--red)' }}>
                      {status.llm ? '✓ LLM connected' : '✗ LLM disconnected'}
                    </div>
                  )}
                </div>
              </Link>
            );
          })}
        </div>
      </div>

      {/* Quick links */}
      <div className="card" style={{ padding: 20 }}>
        <h2 style={{ fontSize: 14, fontWeight: 600, marginBottom: 16 }}>Quick Actions</h2>
        <div className="flex gap-3" style={{ flexWrap: 'wrap' }}>
          <Link to="/orchestrator" className="btn btn-secondary" style={{ fontSize: 12 }}>◎ Ask Orchestrator</Link>
          <Link to="/marketplace" className="btn btn-secondary" style={{ fontSize: 12 }}>◈ Browse Agents</Link>
          <Link to="/agent/research" className="btn btn-secondary" style={{ fontSize: 12 }}>⬡ Try Research</Link>
          <Link to="/agent/code" className="btn btn-secondary" style={{ fontSize: 12 }}>⟨/⟩ Try Code Agent</Link>
        </div>
      </div>
    </div>
  );
}
