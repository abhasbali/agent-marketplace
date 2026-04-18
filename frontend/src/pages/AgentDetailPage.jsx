import React, { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { tryAgent } from '../utils/api';

const AGENT_META = {
  planner: {
    name: 'Planner Agent', icon: '◈', color: '#bc8cff', port: 8001,
    description: 'Decomposes complex tasks into structured subtasks and assigns them to specialized agents.',
    examples: [
      'Build a full-stack web application',
      'Research and write a report on renewable energy',
      'Analyze sales data and visualize insights',
    ],
    contextFields: [],
  },
  research: {
    name: 'Research Agent', icon: '⬡', color: '#58a6ff', port: 8002,
    description: 'Retrieves and synthesizes information on any topic with confidence levels and key findings.',
    examples: [
      'Explain the history of neural networks',
      'Compare React vs Vue vs Angular',
      'What are the key challenges in AGI research?',
    ],
    contextFields: [{ key: 'tool', label: 'Tool', placeholder: 'summarize, fact_check, compare...' }],
  },
  code: {
    name: 'Code Agent', icon: '⟨/⟩', color: '#3fb950', port: 8003,
    description: 'Generates, debugs, refactors, and reviews production-ready code in any language.',
    examples: [
      'Write a binary search tree in Python',
      'Debug: def fib(n): return fib(n-1) + fib(n-2)',
      'Create a React hook for debouncing',
    ],
    contextFields: [
      { key: 'language', label: 'Language', placeholder: 'python, javascript, rust...' },
      { key: 'action', label: 'Action', placeholder: 'generate, debug, explain, refactor, review' },
      { key: 'existing_code', label: 'Existing Code', placeholder: 'Paste code to debug/refactor...', multiline: true },
    ],
  },
  data: {
    name: 'Data Agent', icon: '≋', color: '#ffa657', port: 8004,
    description: 'Analyzes datasets, generates SQL queries, recommends ML models, and extracts insights.',
    examples: [
      'Analyze user retention data with churn prediction',
      'Write a SQL query to find top 10 customers by revenue',
      'Recommend ML models for sentiment classification',
    ],
    contextFields: [{ key: 'tool', label: 'Tool', placeholder: 'sql_generate, data_analyze, ml_recommend...' }],
  },
  execution: {
    name: 'Execution Agent', icon: '▶', color: '#f85149', port: 8005,
    description: 'Plans and executes tool-based actions, manages workflows and system operations safely.',
    examples: [
      'List all Python files in a directory',
      'Check system disk usage',
      'Design a CI/CD pipeline for a Node.js app',
    ],
    contextFields: [
      { key: 'tool', label: 'Tool', placeholder: 'shell_execute, file_read, http_request...' },
      { key: 'command', label: 'Command', placeholder: 'e.g. ls -la /tmp or echo hello' },
    ],
  },
};

export default function AgentDetailPage() {
  const { name } = useParams();
  const meta = AGENT_META[name];
  const [task, setTask] = useState('');
  const [context, setContext] = useState({});
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [tab, setTab] = useState('formatted');

  if (!meta) return (
    <div style={{ padding: 32 }}>
      <div style={{ color: 'var(--text-2)' }}>Agent "{name}" not found.</div>
      <Link to="/marketplace" className="btn btn-secondary btn-sm" style={{ marginTop: 12 }}>← Back to Marketplace</Link>
    </div>
  );

  const handleRun = async (e) => {
    e?.preventDefault();
    if (!task.trim() || loading) return;
    setLoading(true); setError(''); setResult(null);
    try {
      const res = await tryAgent(name, task.trim(), context);
      setResult(res);
    } catch (e) {
      setError(e.message);
    }
    setLoading(false);
  };

  const handleExample = (ex) => { setTask(ex); setResult(null); setError(''); };

  const renderFormatted = (data) => {
    if (!data || typeof data !== 'object') return <div style={{ whiteSpace: 'pre-wrap', fontSize: 13 }}>{String(data)}</div>;
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
        {Object.entries(data).map(([k, v]) => {
          if (v === null || v === undefined || v === '') return null;
          return (
            <div key={k}>
              <div style={{ fontSize: 10, fontWeight: 700, color: 'var(--text-3)', textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 4 }}>{k.replace(/_/g, ' ')}</div>
              {Array.isArray(v) ? (
                <ul style={{ paddingLeft: 16, display: 'flex', flexDirection: 'column', gap: 3 }}>
                  {v.map((item, i) => (
                    <li key={i} style={{ fontSize: 13, color: 'var(--text-2)' }}>
                      {typeof item === 'object' ? JSON.stringify(item) : String(item)}
                    </li>
                  ))}
                </ul>
              ) : typeof v === 'object' ? (
                <pre className="code-block" style={{ fontSize: 11 }}>{JSON.stringify(v, null, 2)}</pre>
              ) : (
                <div style={{ fontSize: 13, color: 'var(--text-2)', whiteSpace: 'pre-wrap', lineHeight: 1.6 }}>{String(v)}</div>
              )}
            </div>
          );
        })}
      </div>
    );
  };

  return (
    <div style={{ padding: 32, maxWidth: 860, margin: '0 auto' }}>
      {/* Back */}
      <Link to="/marketplace" style={{ fontSize: 12, color: 'var(--text-2)', display: 'inline-flex', alignItems: 'center', gap: 4, marginBottom: 24, textDecoration: 'none' }}>
        ← Marketplace
      </Link>

      {/* Header */}
      <div style={{ display: 'flex', gap: 16, alignItems: 'flex-start', marginBottom: 28 }}>
        <div style={{
          width: 52, height: 52, flexShrink: 0,
          background: `${meta.color}18`, border: `1px solid ${meta.color}30`,
          borderRadius: 14, display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: 22, color: meta.color, fontFamily: 'var(--font-mono)',
        }}>{meta.icon}</div>
        <div>
          <h1 style={{ fontSize: 20, fontWeight: 700, marginBottom: 4 }}>{meta.name}</h1>
          <p style={{ color: 'var(--text-2)', fontSize: 13 }}>{meta.description}</p>
          <div style={{ marginTop: 8, fontSize: 11, fontFamily: 'var(--font-mono)', color: 'var(--text-3)' }}>
            localhost:{meta.port}/run
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24 }}>
        {/* Input form */}
        <div>
          <div className="card" style={{ marginBottom: 0 }}>
            <h2 style={{ fontSize: 13, fontWeight: 600, marginBottom: 14 }}>Try This Agent</h2>
            <form onSubmit={handleRun} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div>
                <label style={{ fontSize: 11, color: 'var(--text-2)', fontWeight: 600, display: 'block', marginBottom: 6 }}>Task *</label>
                <textarea
                  value={task}
                  onChange={e => setTask(e.target.value)}
                  placeholder="Describe what you want this agent to do..."
                  rows={4}
                  style={{ resize: 'vertical' }}
                  required
                />
              </div>

              {meta.contextFields.map(field => (
                <div key={field.key}>
                  <label style={{ fontSize: 11, color: 'var(--text-2)', fontWeight: 600, display: 'block', marginBottom: 6 }}>
                    {field.label}
                  </label>
                  {field.multiline ? (
                    <textarea
                      value={context[field.key] || ''}
                      onChange={e => setContext(c => ({ ...c, [field.key]: e.target.value }))}
                      placeholder={field.placeholder}
                      rows={3}
                      style={{ resize: 'vertical', fontFamily: 'var(--font-mono)', fontSize: 12 }}
                    />
                  ) : (
                    <input
                      type="text"
                      value={context[field.key] || ''}
                      onChange={e => setContext(c => ({ ...c, [field.key]: e.target.value }))}
                      placeholder={field.placeholder}
                    />
                  )}
                </div>
              ))}

              <button type="submit" className="btn btn-primary" disabled={loading || !task.trim()} style={{ justifyContent: 'center' }}>
                {loading ? <><div className="spinner" /> Running...</> : `▶ Run ${meta.name}`}
              </button>
            </form>

            {/* Examples */}
            <div style={{ marginTop: 16, paddingTop: 16, borderTop: '1px solid var(--border)' }}>
              <div style={{ fontSize: 10, color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', marginBottom: 8 }}>Examples</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
                {meta.examples.map((ex, i) => (
                  <button key={i} onClick={() => handleExample(ex)} className="btn btn-ghost btn-sm" style={{ textAlign: 'left', justifyContent: 'flex-start', fontSize: 11 }}>
                    → {ex}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Output */}
        <div>
          {loading && (
            <div className="card" style={{ padding: 40, textAlign: 'center' }}>
              <div className="spinner" style={{ width: 28, height: 28, margin: '0 auto 12px', borderWidth: 3 }} />
              <div style={{ color: 'var(--text-2)', fontSize: 13 }}>Agent processing...</div>
            </div>
          )}

          {error && (
            <div className="card fade-in" style={{ borderColor: 'rgba(248,81,73,0.3)' }}>
              <div style={{ color: 'var(--red)', fontWeight: 600, marginBottom: 4 }}>Error</div>
              <div style={{ fontSize: 13, color: 'var(--text-2)' }}>{error}</div>
            </div>
          )}

          {result && (
            <div className="card fade-in" style={{ padding: 0, overflow: 'hidden' }}>
              {/* Tabs */}
              <div style={{ display: 'flex', borderBottom: '1px solid var(--border)', background: 'var(--bg-2)' }}>
                {['formatted', 'raw'].map(t => (
                  <button key={t} onClick={() => setTab(t)} className="btn btn-ghost" style={{
                    borderRadius: 0,
                    borderBottom: tab === t ? '2px solid var(--accent)' : '2px solid transparent',
                    color: tab === t ? 'var(--text)' : 'var(--text-2)',
                    fontSize: 11, padding: '8px 14px',
                  }}>
                    {t === 'formatted' ? 'Result' : 'JSON'}
                  </button>
                ))}
                <div style={{ flex: 1 }} />
                <div style={{ padding: '8px 14px', fontSize: 10, color: 'var(--text-3)', display: 'flex', alignItems: 'center', gap: 4 }}>
                  <span style={{ color: result.success ? 'var(--green)' : 'var(--red)' }}>
                    {result.success ? '✓' : '✗'}
                  </span>
                  {result.duration_ms ? `${Math.round(result.duration_ms)}ms` : ''}
                </div>
              </div>

              <div style={{ padding: 16, maxHeight: 600, overflowY: 'auto' }}>
                {tab === 'formatted' ? renderFormatted(result.result) : (
                  <pre className="code-block" style={{ fontSize: 11 }}>
                    {JSON.stringify(result, null, 2)}
                  </pre>
                )}
              </div>
            </div>
          )}

          {!loading && !result && !error && (
            <div className="card" style={{ padding: 40, textAlign: 'center', opacity: 0.5 }}>
              <div style={{ fontSize: 32, marginBottom: 12 }}>{meta.icon}</div>
              <div style={{ fontSize: 13, color: 'var(--text-2)' }}>Results will appear here</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
