import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { getAgentCards } from '../utils/api';
import { useAuth } from '../context/AuthContext';
import ApiKeyModal from '../components/ApiKeyModal';

const AGENT_COLORS = {
  'Planner Agent': '#bc8cff',
  'Research Agent': '#58a6ff',
  'Code Agent': '#3fb950',
  'Data Agent': '#ffa657',
  'Execution Agent': '#f85149',
};

const AGENT_ICONS = {
  'Planner Agent': '◈',
  'Research Agent': '⬡',
  'Code Agent': '⟨/⟩',
  'Data Agent': '≋',
  'Execution Agent': '▶',
};

const AGENT_SLUGS = {
  'Planner Agent': 'planner',
  'Research Agent': 'research',
  'Code Agent': 'code',
  'Data Agent': 'data',
  'Execution Agent': 'execution',
};

function AgentCard({ agent, onBuyClick }) {
  const color = AGENT_COLORS[agent.name] || 'var(--accent)';
  const icon = AGENT_ICONS[agent.name] || '◎';
  const slug = AGENT_SLUGS[agent.name] || agent.name?.toLowerCase().split(' ')[0];

  return (
    <div className="card fade-in" style={{
      display: 'flex', flexDirection: 'column',
      transition: 'border-color 0.15s',
    }}>
      {/* Header */}
      <div style={{ display: 'flex', gap: 14, alignItems: 'flex-start', marginBottom: 14 }}>
        <div style={{
          width: 44, height: 44, flexShrink: 0,
          background: `${color}18`,
          border: `1px solid ${color}30`,
          borderRadius: 12,
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 18, color,
          fontFamily: 'var(--font-mono)',
        }}>
          {icon}
        </div>
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: 15, marginBottom: 2 }}>{agent.name}</div>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            {agent.auth_required && <span className="badge badge-yellow">Auth Required</span>}
            <span className="badge badge-green">{agent.status || 'active'}</span>
            <span className="badge badge-blue">{agent.version || '1.0.0'}</span>
          </div>
        </div>
      </div>

      {/* Description */}
      <p style={{ fontSize: 13, color: 'var(--text-2)', lineHeight: 1.6, marginBottom: 14 }}>
        {agent.description}
      </p>

      {/* Tools */}
      <div style={{ marginBottom: 14 }}>
        <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-3)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 8 }}>Tools</div>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
          {(agent.tools || []).map(tool => (
            <span key={tool} style={{
              fontSize: 11,
              padding: '2px 8px',
              background: 'var(--bg-3)',
              border: '1px solid var(--border)',
              borderRadius: 4,
              color: 'var(--text-2)',
              fontFamily: 'var(--font-mono)',
            }}>
              {tool}
            </span>
          ))}
        </div>
      </div>

      {/* Capabilities */}
      {agent.capabilities?.length > 0 && (
        <div style={{ marginBottom: 14 }}>
          <div style={{ fontSize: 11, fontWeight: 600, color: 'var(--text-3)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 8 }}>Capabilities</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
            {agent.capabilities.map(cap => (
              <span key={cap} className="badge badge-purple">{cap}</span>
            ))}
          </div>
        </div>
      )}

      {/* Endpoint */}
      <div style={{
        fontFamily: 'var(--font-mono)', fontSize: 11,
        color: 'var(--text-3)', padding: '8px 10px',
        background: 'var(--bg)', borderRadius: 6,
        border: '1px solid var(--border)',
        marginBottom: 16, marginTop: 'auto',
      }}>
        POST {agent.endpoint}/run
      </div>

      {/* Actions */}
      <div style={{ display: 'flex', gap: 8 }}>
        <button
          onClick={() => onBuyClick(slug)}
          className="btn btn-primary btn-sm"
          style={{ flex: 1, justifyContent: 'center' }}
        >
          🔑 Buy API Key
        </button>
        <Link to={`/agent/${slug}`} className="btn btn-secondary btn-sm">
          Try
        </Link>
      </div>
    </div>
  );
}

function SkeletonCard() {
  return (
    <div className="card" style={{ opacity: 0.5 }}>
      {[44, 12, 80, 60, 40].map((w, i) => (
        <div key={i} style={{
          height: i === 0 ? 44 : 14,
          width: `${w}%`,
          background: 'var(--bg-3)',
          borderRadius: 6,
          marginBottom: 12,
          animation: 'pulse 1.5s ease-in-out infinite',
        }} />
      ))}
    </div>
  );
}

export default function MarketplacePage() {
  const [cards, setCards] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [showApiModal, setShowApiModal] = useState(false);
  const [apiKey, setApiKey] = useState('');
  const [selectedAgent, setSelectedAgent] = useState('');
  const [buyLoading, setBuyLoading] = useState(false);
  const [error, setError] = useState('');
  const { buyAgent } = useAuth();

  useEffect(() => {
    (async () => {
      try {
        const data = await getAgentCards();
        setCards(data);
      } catch (e) {
        console.error(e);
      }
      setLoading(false);
    })();
  }, []);

  const filtered = cards.filter(c =>
    !search ||
    c.name?.toLowerCase().includes(search.toLowerCase()) ||
    c.description?.toLowerCase().includes(search.toLowerCase()) ||
    c.tools?.some(t => t.includes(search.toLowerCase()))
  );

  const handleBuyClick = async (agentName) => {
    setSelectedAgent(agentName);
    setBuyLoading(true);
    setError('');
    try {
      const result = await buyAgent(agentName);
      if (result.success) {
        setApiKey(result.data.api_key);
        setShowApiModal(true);
      } else {
        setError(result.error || 'Failed to generate API key');
      }
    } catch (err) {
      setError(err.message || 'Failed to generate API key');
    } finally {
      setBuyLoading(false);
    }
  };

  return (
    <div style={{ padding: 32, maxWidth: 1100, margin: '0 auto' }}>
      {/* Header */}
      <div style={{ marginBottom: 32 }}>
        <h1 style={{ fontSize: 22, fontWeight: 700, marginBottom: 6 }}>Agent Marketplace</h1>
        <p style={{ color: 'var(--text-2)', fontSize: 13 }}>
          Discover and interact with specialized AI agents. Buy API keys for programmatic access.
        </p>
      </div>

      {/* Search */}
      <div style={{ marginBottom: 24, maxWidth: 400 }}>
        <input
          type="text"
          placeholder="Search agents, tools, capabilities..."
          value={search}
          onChange={e => setSearch(e.target.value)}
        />
      </div>

      {/* Error Message */}
      {error && (
        <div style={{
          background: '#f85149' + '18',
          border: '1px solid #f85149' + '30',
          borderRadius: 8,
          padding: 12,
          marginBottom: 24,
          fontSize: 12,
          color: '#f85149',
        }}>
          ✗ {error}
        </div>
      )}

      {/* Grid */}
      {loading ? (
        <div className="grid-3">
          {[...Array(5)].map((_, i) => <SkeletonCard key={i} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div style={{ textAlign: 'center', padding: 80, color: 'var(--text-2)' }}>
          No agents found matching "{search}"
        </div>
      ) : (
        <div className="grid-3">
          {filtered.map((card, i) => (
            <AgentCard
              key={i}
              agent={card}
              onBuyClick={handleBuyClick}
            />
          ))}
        </div>
      )}

      {/* API Key Modal */}
      <ApiKeyModal
        isOpen={showApiModal}
        onClose={() => setShowApiModal(false)}
        apiKey={apiKey}
        agentName={selectedAgent}
      />
    </div>
  );
}
