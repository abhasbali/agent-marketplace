# Frontend API Key Integration Guide

This guide explains how the API key system is integrated into the React frontend.

## 📋 Overview

The frontend now includes complete API key management functionality allowing users to:
- Purchase API keys for agents from the Marketplace
- View and manage their API keys
- Revoke keys when no longer needed
- Copy keys for use in local scripts/applications

## 🏗️ Architecture

### Context: AuthContext
Enhanced with API key management functions:
- `buyAgent(agentName, expiresInDays)` - Purchase API key
- `getMyApiKeys()` - Fetch user's API keys
- `revokeKey(keyId)` - Revoke specific key
- `apiKeys` - State array of user's keys

### Pages

#### 1. **MarketplacePage** (`src/pages/MarketplacePage.jsx`)
- Displays all available agents
- "🔑 Buy API Key" button on each agent card
- Triggers purchase flow with confirmation
- Shows API key in modal on successful purchase

#### 2. **MyKeysPage** (`src/pages/MyKeysPage.jsx`)
- Lists all user's active API keys
- Shows key metadata:
  - Agent name (with color badge)
  - Created date
  - Expiration date
  - Usage count & last used date
- Revoke button with confirmation
- Empty state with link to Marketplace

### Components

#### **ApiKeyModal** (`src/components/ApiKeyModal.jsx`)
Modal displayed after successful key purchase:
- Shows the API key (one-time display)
- Copy button with visual feedback
- Usage example with curl
- Environment variable tip
- Links to documentation

### Utilities

#### **api.js** - New Functions
```javascript
getMarketplace()          // GET /agents/marketplace
buyAgent(name, days)      // POST /agents/buy
getMyApiKeys()            // GET /agents/my-keys
revokeApiKey(keyId)       // POST /agents/revoke-key
```

## 🔄 User Workflow

```
1. User logs in
   ↓
2. Views Marketplace
   ↓
3. Clicks "🔑 Buy API Key" on agent
   ↓
4. Key generated on backend
   ↓
5. ApiKeyModal displays sk-... key
   ↓
6. User copies key
   ↓
7. User goes to "My Keys" to manage keys
   ↓
8. Can view/revoke keys anytime
```

## 📍 Navigation Changes

**Layout.jsx** sidebar updated:
```javascript
const NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: '⬡' },
  { to: '/marketplace', label: 'Marketplace', icon: '◈' },
  { to: '/my-keys', label: 'My Keys', icon: '🔑' },  // NEW
  { to: '/orchestrator', label: 'Orchestrator', icon: '◎' },
];
```

## 🚀 Routes Added

**App.jsx** new route:
```javascript
<Route path="my-keys" element={<MyKeysPage />} />
```

Full route tree:
```
/login                  - LoginPage
/dashboard              - DashboardPage
/marketplace            - MarketplacePage (with buy button)
/my-keys               - MyKeysPage (new)
/orchestrator          - OrchestratorPage
/agent/:name           - AgentDetailPage
```

## 💾 State Management

### AuthContext State
```javascript
{
  user: { username, role },
  token: "eyJ...",
  apiKeys: [
    {
      key_id: "abc123",
      agent_name: "code",
      created_at: "2024-01-15",
      expires_at: "2024-04-15",
      status: "active",
      usage_count: 5,
      last_used: "2024-01-20"
    },
    // ...more keys
  ],
  buyAgent,      // function
  loadMyApiKeys, // function
  revokeKey      // function
}
```

## 🔐 Security Features

1. **One-Time Display**: API key only shown in modal after purchase
2. **Client-Side Validation**: Keys not stored in localStorage
3. **HTTPS Ready**: All API calls use Bearer token auth
4. **Revocation**: Keys can be immediately revoked
5. **Expiration**: Keys auto-expire after period (default 90 days)

## 📝 API Integration Points

### Authentication
All requests include Bearer token in header:
```javascript
Authorization: Bearer <access_token>
```

### Key Management Endpoints
```
GET  /agents/marketplace              - List available agents
POST /agents/buy                       - Generate new API key
GET  /agents/my-keys                   - List user's keys
POST /agents/revoke-key                - Revoke specific key
```

### Response Formats

**Buy Agent Response:**
```json
{
  "key_id": "abc123...",
  "api_key": "sk-abc123...",
  "agent_name": "code",
  "created_at": "2024-01-15T10:30:00",
  "expires_at": "2024-04-15T10:30:00",
  "message": "Save this key securely..."
}
```

**My Keys Response:**
```json
[
  {
    "key_id": "abc123...",
    "agent_name": "code",
    "created_at": "2024-01-15T10:30:00",
    "expires_at": "2024-04-15T10:30:00",
    "status": "active",
    "usage_count": 5,
    "last_used": "2024-01-20T14:22:00"
  }
]
```

## 🎨 UI Components

### Agent Card (Marketplace)
- Updated with "🔑 Buy API Key" button
- Maintains existing "Try" and "Docs" buttons
- Handles loading/error states during purchase

### API Key Row (My Keys)
```
Agent Name | Created Date | Expires | Usage Count | Revoke
code       | Jan 15, 2024 | Apr 15  | 5 calls ✓   | ✕
```

### Modals
1. **ApiKeyModal** - Shows key after purchase
   - Copy button
   - Usage examples
   - Documentation link

2. **Confirmation Dialog** - Before revoking key
   - "Are you sure?"
   - Cancel/Confirm options

## 🔄 Data Flow Diagram

```
User Login
    ↓
loadMyApiKeys() 
(useEffect)
    ↓
setApiKeys([...])
    ↓
Marketplace Renders ← Button to Buy
    ↓
handleBuyClick()
    ↓
buyAgent(agentName)
    ↓
POST /agents/buy
    ↓
setApiKey() + setShowApiModal(true)
    ↓
ApiKeyModal Displays
    ↓
User Copies Key
    ↓
Navigate to My Keys
    ↓
MyKeysPage Renders
    ↓
Shows All User's Keys
```

## 🐛 Error Handling

### Buy Agent Errors
- Network error: "Failed to generate API key"
- Server error: Error message from backend
- Validation error: Agent name validation

### Revoke Key Errors
- Confirmation dialog prevents accidental revocation
- Error message displays if revocation fails
- Auto-retry logic not implemented (user must try again)

### Loading States
- Marina page shows skeleton while loading
- My Keys page shows "Loading..." text
- Revoke button disabled during revocation

## 📚 Integration Checklist

- [x] AuthContext updated with API key functions
- [x] api.js utilities added for API key endpoints
- [x] MarketplacePage "Buy" button integrated
- [x] ApiKeyModal component created
- [x] MyKeysPage component created
- [x] Layout navigation updated with "My Keys"
- [x] App.jsx routes updated
- [x] Error handling implemented
- [x] Loading states handled
- [x] Confirmation dialogs for destructive actions
- [x] Documentation files created

## 🚀 Deployment Notes

### Environment Variables
No new environment variables required - uses existing `VITE_API_URL` (default: `http://localhost:8000`)

### Browser Support
- All modern browsers (Chrome, Firefox, Safari, Edge)
- localStorage required for session persistence
- sessionStorage used for temporary state
- No external dependencies added

### Performance
- API keys loaded once on login
- Minimal re-renders with proper state management
- Modal is conditional rendered (not in DOM when closed)
- Lazy loading of pages via React Router

## 🔗 Related Documentation

- [API_KEY_GUIDE.md](API_KEY_GUIDE.md) - User guide for API keys
- [API_KEY_QUICK_REFERENCE.md](API_KEY_QUICK_REFERENCE.md) - Quick start
- [API_KEY_IMPLEMENTATION.md](API_KEY_IMPLEMENTATION.md) - Backend implementation
- [PUBLIC_API.md](PUBLIC_API.md) - General API documentation

## ❓ FAQ

**Q: Where can users view their API key after purchase?**
A: In the ApiKeyModal that appears after successful purchase. It's shown once, and they can copy it.

**Q: Can users view an API key they already have?**
A: No - by design, users can only see the actual key once (in the modal after purchase). They can see key metadata (agent, dates, usage) in My Keys page.

**Q: What happens if a key expires?**
A: It shows as "Expired" in the My Keys page and becomes unusable. Users must purchase a new key.

**Q: Can users change the expiration date?**
A: Currently no - expiration is set at purchase time. Future enhancement could allow extension.

**Q: Is there a key usage limit?**
A: Currently tracked but not enforced. Backend can add rate limiting in future.

## 📞 Support

For issues or questions about the API key system:
1. Check [API_KEY_GUIDE.md](API_KEY_GUIDE.md) for user documentation
2. Review [API_KEY_IMPLEMENTATION.md](API_KEY_IMPLEMENTATION.md) for technical details
3. Check browser console for JavaScript errors
4. Test backend endpoint directly: `curl http://localhost:8000/agents/my-keys -H "Authorization: Bearer <token>"`
