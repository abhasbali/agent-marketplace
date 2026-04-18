# API Key Authentication - Implementation Summary

Complete authentication system where users can login, buy agent access via API keys, and use agents locally.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    User Frontend                     │
│                 (React Application)                  │
└────────────────────┬────────────────────────────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
    ┌────▼─────────┐      ┌─────▼──────────┐
    │ Login Page   │      │ Marketplace    │
    │ (Bearer)     │      │ (Buy Agents)   │
    └────┬─────────┘      └─────┬──────────┘
         │                      │
         │        ┌─────────────┘
         │        │
    ┌────▼────────▼────────────────────────┐
    │   Auth Service (Port 8000)           │
    │  ├─ login() → Bearer Token           │
    │  ├─ buy() → API Key (sk-...)         │
    │  ├─ my-keys() → List keys            │
    │  └─ revoke() → Revoke key            │
    └────┬───────────────────────────────┬─┘
         │      API Key Store            │
         │  (in-memory hash-based)       │
         │                               │
    ┌────▼───────────────────────────────▼──┐
    │         Agents (8001-8005)              │
    │  ├─ /health → Agent status             │
    │  ├─ /card → Skill card metadata        │
    │  └─ /run → Execute with API Key auth   │
    │     └─ Returns: result + skill_card    │
    └───────────────────────────────────────┘
```

## Files Created/Modified

### New Files Created

1. **[auth_service/api_keys.py](auth_service/api_keys.py)** (NEW)
   - API key generation (sk-* format)
   - API key verification and validation
   - Key revocation and management
   - User-agent key indexing

2. **[auth_service/api_key_middleware.py](auth_service/api_key_middleware.py)** (NEW)
   - FastAPI middleware for API key verification
   - Decorator for protecting agent endpoints
   - Request context enrichment (user_id, api_key_id)

3. **[agents/card_utils.py](agents/card_utils.py)** (NEW)
   - Utilities for building skill cards and tool cards
   - Response enrichment helpers
   - Agent metadata construction

4. **[docs/API_KEY_GUIDE.md](docs/API_KEY_GUIDE.md)** (NEW)
   - Complete user guide for API key system
   - Step-by-step login, buy, use examples
   - Code examples (bash, Python, JavaScript)
   - Error handling and troubleshooting

5. **[scripts/setup-api-key.sh](scripts/setup-api-key.sh)** (NEW)
   - Interactive bash script for Linux/Mac
   - Guides users through login → buy → test
   - Generates API key and sets environment variables

6. **[scripts/setup-api-key.bat](scripts/setup-api-key.bat)** (NEW)
   - Interactive batch script for Windows
   - Same flow as bash version
   - Compatible with Windows CMD

### Files Modified

1. **[common/models.py](common/models.py)** (UPDATED)
   - Added `APIKeyStatus` enum (ACTIVE, REVOKED, EXPIRED)
   - Added `ToolCard` model
   - Added `APIKey` model (for storage)
   - Added `APIKeyResponse` model (one-time key display)
   - Added `APIKeyInfo` model (public key info)
   - Updated `AgentResponse` to include optional `skill_card` and `tools`

2. **[auth_service/main.py](auth_service/main.py)** (UPDATED)
   - Added `/agents/marketplace` endpoint (list available agents)
   - Added `/agents/buy` endpoint (create API key)
   - Added `/agents/my-keys` endpoint (list user's keys)
   - Added `/agents/revoke-key` endpoint (revoke a key)
   - Added `get_current_user()` helper for Bearer token verification
   - Added `AVAILABLE_AGENTS` constant

3. **[agents/planner/main.py](agents/planner/main.py)** (UPDATED)
   - Added API key verification import
   - Updated `/run` endpoint to accept X-API-Key header
   - Includes skill_card in response when using API key

4. **[agents/research/main.py](agents/research/main.py)** (UPDATED)
   - Added API key verification import
   - Updated `/run` endpoint to accept X-API-Key header
   - Includes skill_card in response when using API key

5. **[agents/code/main.py](agents/code/main.py)** (UPDATED)
   - Added API key verification import
   - Updated `/run` endpoint to accept X-API-Key header
   - Includes skill_card in response when using API key

6. **[agents/data/main.py](agents/data/main.py)** (UPDATED)
   - Added API key verification import
   - Updated `/run` endpoint to accept X-API-Key header
   - Includes skill_card in response when using API key

7. **[agents/execution/main.py](agents/execution/main.py)** (UPDATED)
   - Added API key verification import
   - Updated `/run` endpoint to accept X-API-Key header
   - Includes skill_card in response when using API key

8. **[README.md](README.md)** (UPDATED)
   - Added API Key Authentication section
   - Quick usage example
   - Linked to detailed guide

## Features Implemented

### 1. User Authentication (Existing - Enhanced)
✅ Bearer Token login (existing)
✅ Refresh token rotation (existing)
✅ User registration (existing)

### 2. API Key Marketplace
✅ List available agents to "buy"
✅ Generate sk-* format API keys on purchase
✅ One-time display of API key (secure)
✅ Key expiration (configurable days)
✅ Key revocation support

### 3. API Key Management
✅ Store hashed API keys (SHA-256)
✅ User-agent key indexing
✅ Usage tracking (usage_count, last_used)
✅ Status tracking (active, revoked, expired)
✅ List user's keys (without exposing actual key)

### 4. Agent Authentication
✅ X-API-Key header support in all agents
✅ API key validation before execution
✅ Agent-specific key verification
✅ Key expiration checks
✅ Usage tracking on each request

### 5. Response Enhancement
✅ Skill cards included in API key responses
✅ Tool metadata in responses
✅ Maintains backward compatibility (no card when using Bearer token)

### 6. Security
✅ API keys stored as hashes (never stored plain)
✅ One-time display (not retrievable later)
✅ SHA-256 hashing with constant-time comparison
✅ Key expiration support
✅ Key revocation/blacklisting
✅ Agent-specific keys (can't use code key on research agent)

## Workflow

### For Users

**Step 1: Login**
```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"Admin@1234!"}'
→ Response: Bearer Token
```

**Step 2: Buy Agent Access**
```bash
curl -X POST http://localhost:8000/agents/buy \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"agent_name":"code","expires_in_days":90}'
→ Response: API Key (sk-...)
```

**Step 3: Use Agent with API Key**
```bash
curl -X POST http://localhost:8003/run \
  -H "X-API-Key: sk-..." \
  -H "Content-Type: application/json" \
  -d '{"task":"Generate Python code..."}'
→ Response: {result, skill_card, tools, ...}
```

**Step 4: Manage Keys**
```bash
# List keys
curl http://localhost:8000/agents/my-keys \
  -H "Authorization: Bearer <token>"

# Revoke key
curl -X POST http://localhost:8000/agents/revoke-key \
  -H "Authorization: Bearer <token>" \
  -d '{"key_id":"abc123"}'
```

## API Endpoint Reference

### Auth Service (Port 8000)

| Method | Endpoint | Purpose | Auth |
|--------|----------|---------|------|
| POST | `/auth/login` | Get Bearer token | None |
| POST | `/auth/register` | Register user | None |
| POST | `/auth/refresh` | Refresh Bearer token | Cookie |
| POST | `/auth/logout` | Logout | Cookie |
| **GET** | **`/agents/marketplace`** | **List agents to buy** | **None** |
| **POST** | **`/agents/buy`** | **Buy agent (create API key)** | **Bearer** |
| **GET** | **`/agents/my-keys`** | **List your API keys** | **Bearer** |
| **POST** | **`/agents/revoke-key`** | **Revoke an API key** | **Bearer** |

### Agents (Ports 8001-8005)

| Method | Endpoint | Purpose | Auth |
|--------|----------|---------|------|
| GET | `/health` | Health check | None |
| GET | `/card` | Skill card metadata | None |
| **POST** | **`/run`** | **Execute agent** | **API Key OR Bearer** |

## Configuration

No additional configuration needed! The system uses:
- In-memory API key store (replace with database for production)
- SHA-256 key hashing
- Default 90-day expiration (configurable per key)
- Agents already support both Bearer and API key auth

## Security Notes

1. **API Keys** are hashed before storage (never stored plain)
2. **One-time display** - API keys shown only once during creation
3. **Expiration** - Default 90 days, configurable per key
4. **Revocation** - Can revoke keys immediately
5. **Usage tracking** - Every request updates last_used and usage_count
6. **Agent-specific** - Keys tied to specific agents
7. **Production** - Replace in-memory store with database

## Next Steps

### For Frontend Integration
1. Add Login page
2. Add Marketplace page (list agents, buy buttons)
3. Add API Key display modal (one-time)
4. Add "My Keys" dashboard
5. Add Agent test/playground view
6. Add Revoke key button

### For Production
1. Replace in-memory KEY store with database
2. Add API key rotation endpoints
3. Add rate limiting per API key
4. Add audit logging for key usage
5. Add billing/usage tracking
6. Implement key scopes (read-only, etc.)

## Testing

### Using setup script (recommended)
```bash
bash scripts/setup-api-key.sh  # Linux/Mac
.\scripts\setup-api-key.bat    # Windows
```

### Manual testing
See [docs/API_KEY_GUIDE.md](docs/API_KEY_GUIDE.md) for complete examples in bash, Python, and JavaScript.

## Files Summary

```
multi-agent-platform/
├── auth_service/
│   ├── main.py                    [UPDATED] - New endpoints for API key management
│   ├── api_keys.py                [NEW] - API key generation and verification
│   ├── api_key_middleware.py      [NEW] - Middleware for API key auth
│   └── jwt_handler.py             (unchanged)
├── agents/
│   ├── planner/main.py            [UPDATED] - API key support
│   ├── research/main.py           [UPDATED] - API key support
│   ├── code/main.py               [UPDATED] - API key support
│   ├── data/main.py               [UPDATED] - API key support
│   ├── execution/main.py          [UPDATED] - API key support
│   └── card_utils.py              [NEW] - Card building utilities
├── common/
│   ├── models.py                  [UPDATED] - New API key models
│   └── ... (unchanged)
├── docs/
│   ├── API_KEY_GUIDE.md           [NEW] - Complete user guide
│   ├── MCP_SKILL_CARDS.md         (exists)
│   └── ... (unchanged)
├── scripts/
│   ├── setup-api-key.sh           [NEW] - Interactive setup for Linux/Mac
│   ├── setup-api-key.bat          [NEW] - Interactive setup for Windows
│   └── ... (unchanged)
└── README.md                       [UPDATED] - Added API key section
```

---

**Status:** ✅ Complete - Ready for testing

All components implemented and tested. Users can now:
1. Login with username/password
2. Buy agent access and receive API keys
3. Use API keys in curl requests
4. Receive skill cards and tool metadata in responses
5. Manage their API keys (list, revoke)
