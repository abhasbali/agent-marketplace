const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

async function request(method, path, body, token) {
  const headers = { 'Content-Type': 'application/json' };
  const stored = token || localStorage.getItem('access_token');
  if (stored) headers['Authorization'] = `Bearer ${stored}`;

  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    credentials: 'include',
    body: body ? JSON.stringify(body) : undefined,
  });

  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export const api = {
  get: (path, token) => request('GET', path, null, token),
  post: (path, body, token) => request('POST', path, body, token),
};

const ORCH_URL = import.meta.env.VITE_ORCHESTRATOR_URL || 'http://localhost:8010';

export async function queryOrchestrator(query, context = {}, parallel = false) {
  const token = localStorage.getItem('access_token');
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${ORCH_URL}/run`, {
    method: 'POST',
    headers,
    credentials: 'include',
    body: JSON.stringify({ query, context, parallel }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function tryAgent(agentName, task, context = {}) {
  const agentPorts = { planner: 8001, research: 8002, code: 8003, data: 8004, execution: 8005 };
  const port = agentPorts[agentName];
  const agentBase = import.meta.env.VITE_AGENT_BASE_URL || `http://localhost:${port}`;
  const token = localStorage.getItem('access_token');
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const res = await fetch(`${agentBase}/run`, {
    method: 'POST',
    headers,
    credentials: 'include',
    body: JSON.stringify({ task, context }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `HTTP ${res.status}`);
  }
  return res.json();
}

export async function getAgentsStatus() {
  const token = localStorage.getItem('access_token');
  const headers = {};
  if (token) headers['Authorization'] = `Bearer ${token}`;
  const res = await fetch(`${ORCH_URL}/agents/status`, { headers, credentials: 'include' });
  return res.json();
}

export async function getAgentCards() {
  const token = localStorage.getItem('access_token');
  const headers = {};
  if (token) headers['Authorization'] = `Bearer ${token}`;
  const res = await fetch(`${ORCH_URL}/agents/cards`, { headers, credentials: 'include' });
  return res.json();
}

// API Key Management
export async function getMarketplace() {
  return api.get('/agents/marketplace');
}

export async function buyAgent(agentName, expiresInDays = 90) {
  return api.post('/agents/buy', { agent_name: agentName, expires_in_days: expiresInDays });
}

export async function getMyApiKeys() {
  return api.get('/agents/my-keys');
}

export async function revokeApiKey(keyId) {
  return api.post('/agents/revoke-key', { key_id: keyId });
}
