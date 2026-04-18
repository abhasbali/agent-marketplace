import React, { useState } from 'react';

export default function ApiKeyModal({ isOpen, onClose, apiKey, agentName }) {
  const [copied, setCopied] = useState(false);

  if (!isOpen || !apiKey) return null;

  const handleCopy = () => {
    navigator.clipboard.writeText(apiKey);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div style={{
      position: 'fixed', inset: 0,
      background: 'rgba(0,0,0,0.7)',
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      zIndex: 1000,
    }} onClick={onClose}>
      <div style={{
        background: 'var(--bg)',
        border: '1px solid var(--border)',
        borderRadius: 12,
        padding: 32,
        maxWidth: 500,
        width: '90%',
        boxShadow: '0 20px 60px rgba(0,0,0,0.3)',
      }} onClick={e => e.stopPropagation()}>
        {/* Header */}
        <div style={{ marginBottom: 24 }}>
          <h2 style={{ fontSize: 20, fontWeight: 700, marginBottom: 8 }}>
            ✓ API Key Generated
          </h2>
          <p style={{ fontSize: 13, color: 'var(--text-2)', lineHeight: 1.6 }}>
            Your API key for the <strong>{agentName}</strong> agent has been created successfully.
          </p>
        </div>

        {/* Warning */}
        <div style={{
          background: '#f85149' + '18',
          border: '1px solid #f85149' + '30',
          borderRadius: 8,
          padding: 12,
          marginBottom: 24,
          fontSize: 12,
          color: '#f85149',
          lineHeight: 1.5,
        }}>
          ⚠️ <strong>Save this key securely.</strong> You won't be able to see it again.
        </div>

        {/* API Key Display */}
        <div style={{ marginBottom: 24 }}>
          <div style={{
            fontSize: 11,
            fontWeight: 600,
            color: 'var(--text-3)',
            textTransform: 'uppercase',
            letterSpacing: '0.5px',
            marginBottom: 8,
          }}>API Key</div>
          <div style={{
            display: 'flex',
            gap: 8,
            alignItems: 'center',
          }}>
            <div style={{
              flex: 1,
              fontFamily: 'var(--font-mono)',
              fontSize: 13,
              padding: '10px 12px',
              background: 'var(--bg-3)',
              border: '1px solid var(--border)',
              borderRadius: 6,
              wordBreak: 'break-all',
              color: '#3fb950',
              fontWeight: 600,
            }}>
              {apiKey}
            </div>
            <button
              onClick={handleCopy}
              style={{
                padding: '8px 12px',
                background: copied ? '#3fb950' : 'var(--bg-3)',
                color: copied ? 'white' : 'var(--text)',
                border: `1px solid ${copied ? '#3fb950' : 'var(--border)'}`,
                borderRadius: 6,
                cursor: 'pointer',
                fontSize: 12,
                fontWeight: 600,
                transition: 'all 0.2s',
                whiteSpace: 'nowrap',
              }}
            >
              {copied ? '✓ Copied' : 'Copy'}
            </button>
          </div>
        </div>

        {/* Usage Examples */}
        <div style={{ marginBottom: 24 }}>
          <div style={{
            fontSize: 11,
            fontWeight: 600,
            color: 'var(--text-3)',
            textTransform: 'uppercase',
            letterSpacing: '0.5px',
            marginBottom: 8,
          }}>Usage Example (cURL)</div>
          <div style={{
            fontFamily: 'var(--font-mono)',
            fontSize: 11,
            padding: 12,
            background: 'var(--bg-3)',
            border: '1px solid var(--border)',
            borderRadius: 6,
            color: 'var(--text-2)',
            overflow: 'auto',
            lineHeight: 1.4,
          }}>
            <code>{`curl -X POST http://localhost:${getAgentPort(agentName)}/run \\
  -H "X-API-Key: ${apiKey}" \\
  -H "Content-Type: application/json" \\
  -d '{"task":"Your task here"}'`}</code>
          </div>
        </div>

        {/* Info */}
        <div style={{
          background: 'var(--bg-3)',
          border: '1px solid var(--border)',
          borderRadius: 8,
          padding: 12,
          marginBottom: 24,
          fontSize: 12,
          lineHeight: 1.6,
          color: 'var(--text-2)',
        }}>
          <strong>💡 Tip:</strong> Save this key in your environment variables:<br/>
          <code style={{ fontFamily: 'var(--font-mono)', color: 'var(--text)' }}>
            AGENT_API_KEY={apiKey}
          </code>
        </div>

        {/* Actions */}
        <div style={{ display: 'flex', gap: 12 }}>
          <button
            onClick={onClose}
            className="btn btn-primary"
            style={{ flex: 1, justifyContent: 'center' }}
          >
            Close
          </button>
          <button
            onClick={() => window.open('docs/API_KEY_GUIDE.md', '_blank')}
            className="btn btn-secondary"
            style={{ flex: 1, justifyContent: 'center' }}
          >
            View Docs
          </button>
        </div>
      </div>
    </div>
  );
}

function getAgentPort(agentName) {
  const ports = { planner: 8001, research: 8002, code: 8003, data: 8004, execution: 8005 };
  return ports[agentName.toLowerCase()] || 8001;
}
