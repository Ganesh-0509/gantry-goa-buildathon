# AgentGuard Quick Start Guide

🚀 **Get AgentGuard running in 5 minutes**

## Prerequisites

- Python 3.11+ installed
- Node.js 18+ installed
- Git installed

## Option 1: Automated Start (Recommended)

### Windows
```bash
# Double-click or run:
start-all.bat
```

This will open two terminal windows:
- Backend on http://localhost:8000
- Frontend on http://localhost:5173

### Manual Start

**Terminal 1 - Backend:**
```bash
cd backend
python -m uvicorn main:app --reload
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

## Option 2: Test First, Then Run

### 1. Install Backend Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Install Frontend Dependencies
```bash
cd frontend
npm install
```

### 3. Run System Test
```bash
cd ..
cd backend && pytest -v
```

This will:
- ✅ Check if backend is running
- ✅ Test task execution
- ✅ Test API endpoints
- ✅ Verify database writes
- ✅ Check frontend (optional)

### 4. Start Services
```bash
# Terminal 1
cd backend
python -m uvicorn main:app --reload

# Terminal 2  
cd frontend
npm run dev
```

## What You'll See

### Backend (http://localhost:8000)
- API documentation at http://localhost:8000/docs
- Health check at http://localhost:8000/
- WebSocket endpoint at ws://localhost:8000/ws/{execution_id}

### Frontend (http://localhost:5173)
- 🔄 Real-time verification flow graph
- 📊 Execution history table
- 🎨 High-contrast, projector-ready UI
- ⚡ Status badges (VERIFIED, REPAIRED, FAILED)

## Test the System

### Via Frontend
1. Open http://localhost:5173
2. View the demo executions
3. See the verification flow graph

### Via API
```bash
# Test health
curl http://localhost:8000/

# View executions
curl http://localhost:8000/executions

# Execute a task (PowerShell)
$body = @{
    task = "email_extraction"
    file_path = "demo_data/sample_resume.pdf"
} | ConvertTo-Json

Invoke-WebRequest -Uri http://localhost:8000/execute -Method POST -Body $body -ContentType "application/json"
```

### Via Python Script
```bash
cd backend && pytest -v
```

## Troubleshooting

### Backend won't start
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

### Frontend won't start
```bash
cd frontend
npm install
npm run dev
```

### Port already in use
- Backend: Change port in `backend/main.py` (line 182)
- Frontend: Change port in `frontend/vite.config.ts` (line 7)

### Tests show warnings
- **"3 skipped (need ANTHROPIC_API_KEY)"** - Expected! Layer 2 tests need API key
- **"Frontend not running"** - That's okay, it's optional for backend tests

## Optional: Add Anthropic API Key

For full Layer 2 (adversarial) verification:

1. Get API key from https://console.anthropic.com/
2. Create `backend/.env`:
```bash
ANTHROPIC_API_KEY=your_key_here
```
3. Restart backend

## What's Next?

### For Development
- Run tests: `cd backend && pytest -v`
- View logs: Check both terminal windows
- Debug: Use FastAPI docs at http://localhost:8000/docs

### For Demo/Presentation
1. ✅ System is running
2. 📸 Take screenshots (see `docs/SCREENSHOT_GUIDE.md`)
3. 🎥 Record demo video (see `docs/SCREENSHOT_GUIDE.md`)
4. 📊 Create PPT slides
5. 🎤 Practice pitch

## Architecture Overview

```
┌─────────────────────────────────────────────┐
│  Frontend (React + Vite)                    │
│  - ExecutionGraph (React Flow)              │
│  - ExecutionList (Table)                    │
│  - WebSocket updates                        │
└─────────────────┬───────────────────────────┘
                  │ HTTP + WebSocket
┌─────────────────▼───────────────────────────┐
│  Backend (FastAPI)                          │
│  - POST /execute                            │
│  - GET /executions                          │
│  - GET /executions/{id}                     │
│  - WebSocket /ws/{id}                       │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│  Verification Pipeline                      │
│  1. Worker Agent (PDF → Emails)             │
│  2. Layer 1: Deterministic Verifier         │
│  3. Layer 2: Adversarial Auditor (Claude)   │
│  4. Self-Repair Loop (if needed)            │
│  5. Database Logging                        │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│  SQLite Database                            │
│  - execution_traces table                   │
│  - Full audit trail                         │
└─────────────────────────────────────────────┘
```

## Key Features

✅ **2-Layer Verification**
- Layer 1: Fast, deterministic (100-500ms, $0)
- Layer 2: Semantic, adversarial (2-5s, ~$0.003)

✅ **Self-Repair Loop**
- Automatic retry with exact error feedback
- Max 1 repair attempt
- Full traceability

✅ **Production Ready**
- 16/19 tests passing (3 need API key)
- Error handling and graceful degradation
- Fallback demo data for frontend

✅ **Professional UI**
- High-contrast dark theme
- Projector-optimized colors
- Real-time updates (WebSocket ready)

## Support

- 📚 Full docs: `README-IMPLEMENTATION.md`
- 🏗️ Architecture: `PRODUCT.md`
- 🎨 Design system: `frontend/src/index.css`
- 🧪 Tests: `backend/test_*.py`

## License

MIT - Built for Goa Buildathon 2027
