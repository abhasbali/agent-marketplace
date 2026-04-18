import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';

const AGENT_COLORS = {
  planner: '#bc8cff',
  research: '#58a6ff',
  code: '#3fb950',
  data: '#ffa657',
  execution: '#f85149',
};

export default function MyKeysPage() {
  const { apiKeys, loadMyApiKeys, revokeKey } = useAuth();
  const [loading, setLoading] = useState(true);
  const [revoking, setRevoking] = useState(new Set());
  const [message, setMessage] = useState('');

  useEffect(() => {
    (async () => {
      await loadMyApiKeys();
      setLoading(false);
    })();
  }, [loadMyApiKeys]);

  const handleRevoke = async (keyId, agentName) => {
    if (!window.confirm(`Are you sure you want to revoke the API key for ${agentName}?`)) {
      return;
    }

    setRevoking(prev => new Set([...prev, keyId]));
    const result = await revokeKey(keyId);
    setRevoking(prev => {
      const next = new Set(prev);
      next.delete(keyId);
      return next;
    });

    if (result.success) {
      setMessage('API key revoked successfully');
      setTimeout(() => setMessage(''), 3000);
    } else {
      setMessage(`Error: ${result.error}`);
    }
  };

  const isExpired = (expiresAt) => {
    if (!expiresAt) return false;
    return new Date(expiresAt) < new Date();
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'Never';
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
    });
  };

  return (
    <div style={{ padding: 32, maxWidth: 1000, margin: '0 auto' }}>
      {/* Header */}
      <div style={{ marginBottom: 32 }}>
        <h1 style={{ fontSize: 22, fontWeight: 700, marginBottom: 6 }}>My API Keys</h1>
        <p style={{ color: 'var(--text-2)', fontSize: 13 }}>
          Manage your API keys for programmatic access to agents. Go to{' '}
          <strong style={{ color: 'var(--text)' }}>Marketplace</strong> to purchase new keys.
        </p>
      </div>

      {/* Message */}
      {message && (
        <div style={{
          background: message.includes('Error') ? '#f85149' + '18' : '#3fb950' + '18',
          border: `1px solid ${message.includes('Error') ? '#f85149' : '#3fb950'}30`,
          borderRadius: 8,
          padding: 12,
          marginBottom: 24,
          fontSize: 12,
          color: message.includes('Error') ? '#f85149' : '#3fb950',
        }}>
          {message.includes('Error') ? '✗' : '✓'} {message}
        </div>
      )}

      {/* Content */}
      {loading ? (
        <div style={{ padding: 40, textAlign: 'center', color: 'var(--text-2)' }}>
          Loading your API keys...
        </div>
      ) : apiKeys.length === 0 ? (
        <div style={{
          background: 'var(--bg-2)',
          border: '1px solid var(--border)',
          borderRadius: 12,
          padding: 40,
          textAlign: 'center',
        }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>🔑</div>
          <h2 style={{ fontSize: 16, fontWeight: 700, marginBottom: 8 }}>No API Keys Yet</h2>
          <p style={{ color: 'var(--text-2)', fontSize: 13, marginBottom: 16 }}>
            You haven't purchased any API keys yet. Visit the Marketplace to buy access to agents.
          </p>
          <a
            href="/marketplace"
            className="btn btn-primary"
            style={{ display: 'inline-block', padding: '8px 16px' }}
          >
            Go to Marketplace
          </a>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {/* Headers */}
          <div style={{
            display: 'grid',
            gridTemplateColumns: '1fr 1fr 1fr 1fr auto',
            gap: 12,
            padding: '12px 16px',
            background: 'var(--bg-2)',
            borderRadius: 8,
            fontSize: 11,
            fontWeight: 600,
            color: 'var(--text-3)',
            textTransform: 'uppercase',
            letterSpacing: '0.5px',
          }}>
            <div>Agent</div>
            <div>Created</div>
            <div>Expires</div>
            <div>Usage</div>
            <div></div>
          </div>

          {/* Keys */}
          {apiKeys.map(key => {
            const expired = isExpired(key.expires_at);
            const color = AGENT_COLORS[key.agent_name] || 'var(--accent)';

            return (
              <div
                key={key.key_id}
                style={{
                  display: 'grid',
                  gridTemplateColumns: '1fr 1fr 1fr 1fr auto',
                  gap: 12,
                  padding: '16px',
                  background: 'var(--bg-2)',
                  border: expired ? '1px solid #f85149' + '40' : '1px solid var(--border)',
                  borderRadius: 8,
                  alignItems: 'center',
                  transition: 'all 0.2s',
                }}
              >
                {/* Agent */}
                <div>
                  <div
                    style={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: 8,
                      padding: '4px 10px',
                      background: `${color}18`,
                      border: `1px solid ${color}30`,
                      borderRadius: 6,
                      fontSize: 12,
                      fontWeight: 600,
                      color,
                    }}
                  >
                    <span
                      style={{
                        width: 6,
                        height: 6,
                        borderRadius: '50%',
                        background: color,
                      }}
                    />
                    {key.agent_name.charAt(0).toUpperCase() + key.agent_name.slice(1)}
                  </div>
                </div>

                {/* Created */}
                <div style={{ fontSize: 12, color: 'var(--text-2)' }}>
                  {formatDate(key.created_at)}
                </div>

                {/* Expires */}
                <div>
                  <div style={{ fontSize: 12, color: expired ? '#f85149' : 'var(--text-2)' }}>
                    {formatDate(key.expires_at)}
                  </div>
                  {expired && (
                    <div style={{ fontSize: 10, color: '#f85149', marginTop: 2 }}>Expired</div>
                  )}
                </div>

                {/* Usage */}
                <div style={{ fontSize: 12, color: 'var(--text-2)' }}>
                  {key.usage_count} calls
                  {key.last_used && (
                    <div style={{ fontSize: 10, color: 'var(--text-3)', marginTop: 2 }}>
                      Last: {formatDate(key.last_used)}
                    </div>
                  )}
                </div>

                {/* Revoke */}
                <button
                  onClick={() => handleRevoke(key.key_id, key.agent_name)}
                  disabled={revoking.has(key.key_id)}
                  className="btn btn-danger btn-sm"
                  style={{
                    opacity: revoking.has(key.key_id) ? 0.6 : 1,
                    cursor: revoking.has(key.key_id) ? 'not-allowed' : 'pointer',
                  }}
                >
                  {revoking.has(key.key_id) ? '...' : '✕'}
                </button>
              </div>
            );
          })}
        </div>
      )}

      {/* Info Box */}
      {apiKeys.length > 0 && (
        <div style={{
          background: 'var(--bg-3)',
          border: '1px solid var(--border)',
          borderRadius: 8,
          padding: 16,
          marginTop: 24,
          fontSize: 12,
          lineHeight: 1.6,
          color: 'var(--text-2)',
        }}>
          <strong>💡 Usage:</strong> Use your API key in requests with the `X-API-Key` header. See the{' '}
          <a href="/docs/API_KEY_GUIDE.md" target="_blank" rel="noreferrer" style={{ color: 'var(--accent)' }}>
            API Key Guide
          </a>{' '}
          for examples.
        </div>
      )}
    </div>
  );
}
