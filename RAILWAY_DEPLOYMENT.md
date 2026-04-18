# Deploy to Railway (5 minutes)

Railway is the fastest way to deploy. No AWS account needed, no complex setup.

---

## 📋 Prerequisites

1. **GitHub Account** (free)
2. **Railway Account** (free tier available)
3. **Groq API Key** (free LLM - faster than Ollama)

---

## 🚀 Step 1: Get Groq API Key (1 minute)

1. Go to: https://console.groq.com/keys
2. Sign up / Log in
3. Copy your API key
4. Save it safely

**Why Groq instead of Ollama?**
- ✅ No GPU needed
- ✅ Free tier with fast responses
- ✅ No local model downloads
- ✅ Railway-friendly

---

## 🔧 Step 2: Prepare Your Code (1 minute)

### Update `.env` file for Railway:

```env
# LLM Configuration - Use Groq instead of Ollama
LLM_PROVIDER=groq
GROQ_API_KEY=your-groq-api-key-here

# Server config
PYTHONUNBUFFERED=1
PYTHONDONTWRITEBYTECODE=1

# Auth
JWT_SECRET=your-secret-key-here
API_KEY_DB_PATH=/tmp/api_keys.db

# Database
DATABASE_URL=sqlite:////tmp/agents.db

# Frontend
VITE_API_BASE_URL=https://your-railway-url.up.railway.app
```

### Modify `common/llm.py` to support Groq:

If not already done, ensure your LLM module can handle Groq API calls. Railway will set `LLM_PROVIDER=groq`.

---

## 🌐 Step 3: Push to GitHub (2 minutes)

```bash
# From your project root
git init
git add .
git commit -m "Ready for Railway deployment"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/multi-agent-platform.git
git push -u origin main
```

---

## 🚂 Step 4: Deploy to Railway (1 minute)

1. **Go to**: https://railway.app
2. **Sign up** with GitHub (connects automatically)
3. **Click** "New Project" → "Deploy from GitHub"
4. **Select** your `multi-agent-platform` repository
5. **Configure services:**

### Option A: Single Service (Simplest)
Deploy just the **Orchestrator** (port 8010):

```
Service: orchestrator
Dockerfile: Dockerfile
Start Command: python -m uvicorn orchestrator.main:app --host 0.0.0.0 --port $PORT
Environment Variables:
  - PORT=8080 (Railway assigns this)
  - LLM_PROVIDER=groq
  - GROQ_API_KEY=xxx
  - JWT_SECRET=xxx
```

### Option B: Multiple Services (Full Setup)
Create separate services for each agent:

1. **Auth Service**
   - Start: `python -m uvicorn auth_service.main:app --host 0.0.0.0 --port $PORT`

2. **Planner Agent**
   - Start: `python -m uvicorn agents.planner.main:app --host 0.0.0.0 --port $PORT`

3. **Code Agent**
   - Start: `python -m uvicorn agents.code.main:app --host 0.0.0.0 --port $PORT`

4. **React Frontend**
   - Build: `npm install && npm run build`
   - Start: `npm run preview` or use Nginx

---

## 🔌 Step 5: Configure Environment Variables

In Railway dashboard:

1. Click your **Project**
2. Go to **Variables**
3. Add all variables from your `.env`:

```
LLM_PROVIDER=groq
GROQ_API_KEY=gsk_xxx
JWT_SECRET=your-secret-key
API_KEY_DB_PATH=/tmp/api_keys.db
DATABASE_URL=sqlite:////tmp/agents.db
VITE_API_BASE_URL=https://your-project.up.railway.app
```

---

## ✅ Step 6: Deploy

1. Click **Deploy**
2. Wait 2-3 minutes
3. Get your public URL from Railway dashboard
4. Test it:

```bash
# Get your Railway URL from dashboard
RAILWAY_URL=https://your-project.up.railway.app

# Test auth service
curl $RAILWAY_URL/health

# Test agent
curl -X POST $RAILWAY_URL/api/agents/code/run \
  -H "X-API-Key: your-api-key" \
  -d '{"task": "hello world"}'
```

---

## 🛠️ Troubleshooting

### Build fails: "Module not found"
- Ensure `Dockerfile` exists in root
- Check `requirements.txt` is in root
- Verify all imports are correct

### Port issues
- Railway automatically sets `$PORT` environment variable
- Update `--port 8010` → `--port $PORT` in start commands

### Slow response times
- Switch to Groq API (instant)
- Increase Railway plan to better CPU

### Database errors
- Use `/tmp/` for SQLite (temporary storage, resets on redeploy)
- For persistence, add Railway PostgreSQL database

---

## 💰 Pricing

**Railway Free Tier:**
- $5 free credit/month
- Perfect for testing
- Deploys automatically on GitHub push

**Paid:**
- Pay-as-you-go: ~$0.05 per hour per service
- Much cheaper than EC2

---

## 🚀 Next Steps

1. ✅ Get Groq API key
2. ✅ Update `.env`
3. ✅ Push to GitHub
4. ✅ Deploy to Railway
5. ✅ Test your endpoints

**Questions?** Railway has excellent docs: https://docs.railway.app/

---

## Optional: Database Persistence

To keep data between deployments, add PostgreSQL:

1. In Railway dashboard: **+ New** → **Add Database** → **PostgreSQL**
2. Copy `DATABASE_URL` from Postgres service
3. Paste into your project **Variables**
4. Update code to use PostgreSQL instead of SQLite

---

## Optional: Custom Domain

1. Go to your project **Settings**
2. Add custom domain (e.g., `api.yourcompany.com`)
3. Update DNS records
4. Railway handles SSL automatically ✅

---

That's it! Your app is now deployed and scales automatically. 🎉
