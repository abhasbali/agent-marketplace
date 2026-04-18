import React, { useState, useRef, useEffect } from 'react';
import { queryOrchestrator } from '../utils/api';

const EXAMPLE_QUERIES = [
  'Explain quantum computing and write a Python simulation',
  'Research the latest trends in LLMs and suggest a roadmap',
  'Analyze a sample sales dataset and recommend visualizations',
  'Build a REST API in FastAPI for a todo application',
  'Debug this Python code: def fib(n): return fib(n-1) + fib(n-2)',
];

function StepBadge({ step }) {
  const colors = {
    planner: '#bc8cff',
    research: '#58a6ff',
    code: '#3fb950',
    data: '#ffa657',
    execution: '#f85149',
  };
  const agentName = step.agent?.split(' ')[0].toLowerCase();
  const color = colors[agentName] || 'var(--accent)';

  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: 10,
      padding: '10px 14px',
      background: 'var(--bg-3)',
      border: `1px solid ${step.success ? 'var(--border)' : 'rgba(248,81,73,0.3)'}`,
      borderLeft: `3px solid ${color}`,
      borderRadius: 'var(--radius)',
      fontSize: 12,
    }}>
      <span style={{
        width: 22, height: 22,
        background: `${color}20`,
        borderRadius: '50%',
        display: 'flex', alignItems: 'center', justifyContent: 'center',
        fontSize: 10, fontWeight: 700, color,
        flexShrink: 0,
      }}>{step.step}</span>
      <div style={{ flex: 1 }}>
        <div style={{ fontWeight: 600, color: 'var(--text)', marginBottom: 1 }}>
          {step.agent}
        </div>
        <div style={{ color: 'var(--text-2)', lineHeight: 1.4 }}>{step.task}</div>
      </div>
      <div style={{ textAlign: 'right', flexShrink: 0 }}>
        <div style={{ color: step.success ? 'var(--green)' : 'var(--red)', fontSize: 10, fontWeight: 600 }}>
          {step.success ? '✓ OK' : '✗ FAIL'}
        </div>
        <div style={{ color: 'var(--text-3)', fontSize: 10 }}>
          {step.duration_ms ? `${Math.round(step.duration_ms)}ms` : ''}
        </div>
      </div>
    </div>
  );
}

function ResultPanel({ result }) {
  const [tab, setTab] = useState('answer');

  return (
    <div className="card fade-in" style={{ padding: 0, overflow: 'hidden' }}>
      {/* Tabs */}
      <div style={{
        display: 'flex', borderBottom: '1px solid var(--border)',
        background: 'var(--bg-2)',
      }}>
        {[
          { key: 'answer', label: 'Answer' },
          { key: 'steps', label: `Steps (${result.steps_taken?.length || 0})` },
          { key: 'raw', label: 'Raw JSON' },
        ].map(({ key, label }) => (
          <button key={key} onClick={() => setTab(key)} className="btn btn-ghost" style={{
            borderRadius: 0,
            borderBottom: tab === key ? '2px solid var(--accent)' : '2px solid transparent',
            color: tab === key ? 'var(--text)' : 'var(--text-2)',
            fontSize: 12, padding: '10px 16px',
          }}>
            {label}
          </button>
        ))}
        <div style={{ flex: 1 }} />
        <div style={{ padding: '10px 16px', fontSize: 11, color: 'var(--text-3)', display: 'flex', alignItems: 'center', gap: 6 }}>
          <span style={{ color: result.success ? 'var(--green)' : 'var(--red)', fontWeight: 600 }}>
            {result.success ? '✓' : '✗'}
          </span>
          {Math.round(result.total_duration_ms)}ms
          · Agents: {result.agents_used?.join(', ')}
        </div>
      </div>

      <div style={{ padding: 20 }}>
        {tab === 'answer' && (
          <div>
            <div style={{ fontSize: 14, lineHeight: 1.8, whiteSpace: 'pre-wrap' }}>
              {result.final_answer}
            </div>
          </div>
        )}
        {tab === 'steps' && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            {result.steps_taken?.map((step, i) => <StepBadge key={i} step={step} />)}
          </div>
        )}
        {tab === 'raw' && (
          <pre className="code-block" style={{ fontSize: 11, maxHeight: 400 }}>
            {JSON.stringify(result, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
}

export default function OrchestratorPage() {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [parallel, setParallel] = useState(false);
  const [history, setHistory] = useState([]);
  const textareaRef = useRef(null);

  const handleSubmit = async (e) => {
    e?.preventDefault();
    if (!query.trim() || loading) return;

    setLoading(true);
    setError('');
    setResult(null);

    try {
      const res = await queryOrchestrator(query.trim(), {}, parallel);
      setResult(res);
      setHistory(h => [{ query: query.trim(), timestamp: new Date() }, ...h.slice(0, 9)]);
    } catch (e) {
      setError(e.message);
    }
    setLoading(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) handleSubmit();
  };

  return (
    <div style={{ padding: 32, maxWidth: 900, margin: '0 auto' }}>
      {/* Header */}
      <div style={{ marginBottom: 28 }}>
        <h1 style={{ fontSize: 22, fontWeight: 700, marginBottom: 4 }}>◎ Orchestrator</h1>
        <p style={{ color: 'var(--text-2)', fontSize: 13 }}>
          Central AI brain — decomposes your query and delegates to specialized agents.
        </p>
      </div>

      {/* Input */}
      <form onSubmit={handleSubmit} style={{ marginBottom: 24 }}>
        <div className="card" style={{ padding: 16 }}>
          <textarea
            ref={textareaRef}
            value={query}
            onChange={e => setQuery(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything... e.g. 'Research LLM trends and write a Python script to visualize the data'"
            rows={4}
            style={{ border: 'none', background: 'transparent', resize: 'vertical', outline: 'none', padding: 0 }}
          />
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginTop: 12, paddingTop: 12, borderTop: '1px solid var(--border)' }}>
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12, color: 'var(--text-2)', cursor: 'pointer' }}>
              <input type="checkbox" checked={parallel} onChange={e => setParallel(e.target.checked)} />
              Parallel execution
            </label>
            <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
              <span style={{ fontSize: 11, color: 'var(--text-3)' }}>Ctrl+Enter to submit</span>
              <button type="submit" className="btn btn-primary" disabled={loading || !query.trim()}>
                {loading ? <><div className="spinner" /> Running...</> : '▶ Run Query'}
              </button>
            </div>
          </div>
        </div>
      </form>

      {/* Examples */}
      {!result && !loading && (
        <div style={{ marginBottom: 24 }}>
          <div style={{ fontSize: 11, color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 10 }}>Examples</div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
            {EXAMPLE_QUERIES.map((q, i) => (
              <button key={i} onClick={() => setQuery(q)} className="btn btn-secondary btn-sm" style={{ fontSize: 11 }}>
                {q.length > 50 ? q.slice(0, 50) + '...' : q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Error */}
      {error && (
        <div className="card fade-in" style={{ padding: 16, borderColor: 'rgba(248,81,73,0.3)', marginBottom: 20 }}>
          <div style={{ color: 'var(--red)', fontSize: 13, fontWeight: 600, marginBottom: 4 }}>Error</div>
          <div style={{ color: 'var(--text-2)', fontSize: 13 }}>{error}</div>
        </div>
      )}

      {/* Loading state */}
      {loading && (
        <div className="card fade-in" style={{ padding: 24, textAlign: 'center' }}>
          <div className="spinner" style={{ width: 32, height: 32, margin: '0 auto 16px', borderWidth: 3 }} />
          <div style={{ fontWeight: 600, marginBottom: 6 }}>Orchestrating agents...</div>
          <div style={{ fontSize: 12, color: 'var(--text-2)' }}>Planning → Delegating → Synthesizing</div>
        </div>
      )}

      {/* Result */}
      {result && <ResultPanel result={result} />}

      {/* History */}
      {history.length > 0 && (
        <div style={{ marginTop: 32 }}>
          <div style={{ fontSize: 11, color: 'var(--text-3)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.5px', marginBottom: 10 }}>Recent Queries</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
            {history.map((h, i) => (
              <button key={i} onClick={() => setQuery(h.query)} style={{
                background: 'var(--bg-2)',
                border: '1px solid var(--border)',
                borderRadius: 'var(--radius)',
                padding: '8px 14px',
                color: 'var(--text-2)',
                fontSize: 12,
                textAlign: 'left',
                cursor: 'pointer',
                display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                transition: 'border-color 0.15s',
              }}>
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{h.query}</span>
                <span style={{ flexShrink: 0, marginLeft: 12, color: 'var(--text-3)', fontSize: 10 }}>
                  {h.timestamp.toLocaleTimeString()}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
