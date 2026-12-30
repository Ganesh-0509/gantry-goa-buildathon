# AgentGuard Troubleshooting Guide

Common issues and solutions for AgentGuard setup and operation.

---

## 🔧 Installation Issues

### Issue: `pip install -r requirements.txt` fails

**Symptoms:**
```
ERROR: Could not find a version that satisfies the requirement...
```

**Solutions:**

1. **Check Python version:**
```bash
python --version  # Should be 3.11+
```

2. **Upgrade pip:**
```bash
python -m pip install --upgrade pip
```

3. **Install dependencies one by one:**
```bash
cd backend
pip install fastapi uvicorn anthropic pydantic python-dotenv pdfplumber pytest httpx
```

4. **Use virtual environment:**
```bash
python -m venv venv
.\venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

---

### Issue: `npm install` fails

**Symptoms:**
```
npm ERR! code ERESOLVE
npm ERR! ERESOLVE unable to resolve dependency tree
```

**Solutions:**

1. **Check Node version:**
```bash
node --version  # Should be 18+
```

2. **Clear npm cache:**
```bash
npm cache clean --force
rm -rf node_modules package-lock.json
npm install
```

3. **Use --legacy-peer-deps:**
```bash
npm install --legacy-peer-deps
```

---

## 🚀 Startup Issues

### Issue: Backend won't start

**Symptoms:**
```
ImportError: No module named 'fastapi'
```

**Solutions:**

1. **Activate virtual environment:**
```bash
cd backend
.\venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac
```

2. **Reinstall dependencies:**
```bash
pip install -r requirements.txt
```

3. **Check Python path:**
```bash
python -c "import sys; print(sys.executable)"
# Should point to venv if using one
```

---

### Issue: Frontend won't start

**Symptoms:**
```
Error: Cannot find module 'vite'
```

**Solutions:**

1. **Reinstall node_modules:**
```bash
cd frontend
rm -rf node_modules
npm install
```

2. **Check package.json exists:**
```bash
ls package.json  # Should exist in frontend/
```

3. **Try different port:**
```typescript
// frontend/vite.config.ts
server: {
  port: 3000,  // Change from 5173
  proxy: {
    '/api': 'http://localhost:8000'
  }
}
```

---

### Issue: Port already in use

**Symptoms:**
```
ERROR: [Errno 48] Address already in use
```

**Solutions:**

1. **Find and kill process (Backend - port 8000):**
```bash
# Windows
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Linux/Mac
lsof -ti:8000 | xargs kill -9
```

2. **Use different port:**
```bash
# Backend
uvicorn main:app --reload --port 8001

# Frontend - edit vite.config.ts
server: { port: 3000 }
```

---

## 🔌 API Connection Issues

### Issue: Frontend can't connect to backend

**Symptoms:**
- Frontend shows "Loading..." forever
- Console shows: `net::ERR_CONNECTION_REFUSED`

**Solutions:**

1. **Check backend is running:**
```bash
curl http://localhost:8000/
# Should return: {"service":"AgentGuard API",...}
```

2. **Check CORS configuration:**
```python
# backend/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Match frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

3. **Check proxy configuration:**
```typescript
// frontend/vite.config.ts
export default defineConfig({
  server: {
    proxy: {
      '/api': 'http://localhost:8000'  // Must match backend URL
    }
  }
})
```

4. **Test API directly:**
```bash
curl http://localhost:8000/executions
# Should return array of executions
```

---

### Issue: API requests timeout

**Symptoms:**
```
TimeoutError: Request timed out after 30000ms
```

**Solutions:**

1. **Increase timeout:**
```python
# In your code
response = requests.post(
    "http://localhost:8000/execute",
    json=payload,
    timeout=120  # Increase from 30
)
```

2. **Check if Layer 2 is slow:**
```bash
# Check if ANTHROPIC_API_KEY is set
cat backend/.env

# If not needed, disable Layer 2
# (Layer 1 is much faster)
```

3. **Check database writes:**
```bash
# SQLite database might be locked
cd backend
ls -la agentguard.db
# If too large, delete and recreate:
rm agentguard.db
python -c "from database import Database; Database('agentguard.db').create_tables()"
```

---

## 🧪 Testing Issues

### Issue: Tests fail with "No module named..."

**Symptoms:**
```
ImportError: No module named 'worker'
```

**Solutions:**

1. **Run tests from backend directory:**
```bash
cd backend  # Important!
pytest -v
```

2. **Add backend to PYTHONPATH:**
```bash
export PYTHONPATH="${PYTHONPATH}:$(pwd)/backend"
pytest backend/test_*.py
```

---

### Issue: Tests skipped (need ANTHROPIC_API_KEY)

**Symptoms:**
```
test_repair.py::test_repair_loop_triggered_on_failure SKIPPED (API key...)
```

**Solution:**

This is **expected behavior**. 3 tests require a real Anthropic API key:
- `test_repair_loop_triggered_on_failure`
- `test_adversarial_audit_catches_semantic_error`
- `test_adversarial_audit_passes_valid_output`

To run them:
```bash
# backend/.env
ANTHROPIC_API_KEY=sk-ant-...
```

**Without API key:** 16/19 tests should pass ✅

---

### Issue: test-system.py fails

**Symptoms:**
```
Backend not running! Start it with: python -m uvicorn main:app --reload
```

**Solution:**

The system test requires the backend to be running:

**Terminal 1:**
```bash
cd backend
python -m uvicorn main:app --reload
```

**Terminal 2:**
```bash
python test-system.py
```

---

## 📊 Database Issues

### Issue: Database locked

**Symptoms:**
```
sqlite3.OperationalError: database is locked
```

**Solutions:**

1. **Close other connections:**
```bash
# Stop all backend processes
# Delete database and recreate
cd backend
rm agentguard.db
python -c "from database import Database; Database('agentguard.db').create_tables()"
```

2. **Use timeout:**
```python
# backend/database.py
conn = sqlite3.connect('agentguard.db', timeout=10.0)
```

---

### Issue: Can't see executions in database

**Symptoms:**
- API returns empty array `[]`
- Dashboard shows "No executions found"

**Solutions:**

1. **Check database file exists:**
```bash
cd backend
ls -la agentguard.db
```

2. **Query database directly:**
```bash
sqlite3 agentguard.db "SELECT COUNT(*) FROM execution_traces;"
```

3. **Execute a test task:**
```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -d '{"task":"email_extraction","file_path":"../demo_data/sample_resume.pdf"}'
```

4. **Check permissions:**
```bash
ls -la agentguard.db
# Should be readable/writable by user running uvicorn
```

---

## 🎨 Frontend Issues

### Issue: Dashboard shows blank page

**Symptoms:**
- White/black screen
- No errors in console

**Solutions:**

1. **Check React errors:**
```bash
# Open browser console (F12)
# Look for errors in Console tab
```

2. **Check build:**
```bash
cd frontend
npm run build
npm run preview  # Test production build
```

3. **Clear browser cache:**
```
Ctrl+Shift+R  # Windows/Linux
Cmd+Shift+R   # Mac
```

---

### Issue: Graph not rendering

**Symptoms:**
- Table shows but graph is empty
- Console: `Cannot find module 'reactflow'`

**Solutions:**

1. **Check ReactFlow installation:**
```bash
cd frontend
npm install reactflow@latest
```

2. **Check imports:**
```typescript
// frontend/src/components/ExecutionGraph.tsx
import ReactFlow from 'reactflow'
import 'reactflow/dist/style.css'  // Important!
```

3. **Check graph container size:**
```css
/* Must have explicit height */
.graph-container {
  height: 400px;
  width: 100%;
}
```

---

## 🔐 API Key Issues

### Issue: Anthropic API calls fail

**Symptoms:**
```
anthropic.APIError: Invalid API key
```

**Solutions:**

1. **Check .env file:**
```bash
cat backend/.env
# Should show: ANTHROPIC_API_KEY=sk-ant-...
```

2. **Restart backend after adding key:**
```bash
# Kill uvicorn (Ctrl+C)
# Restart
python -m uvicorn main:app --reload
```

3. **Test API key:**
```bash
curl https://api.anthropic.com/v1/messages \
  -H "x-api-key: YOUR_KEY" \
  -H "content-type: application/json" \
  -d '{"model":"claude-3-haiku-20240307","messages":[{"role":"user","content":"Hi"}],"max_tokens":10}'
```

---

### Issue: API key not being read

**Symptoms:**
- .env file exists
- Tests still skip

**Solutions:**

1. **Check file location:**
```bash
# .env MUST be in backend/ directory
ls backend/.env
```

2. **Check file format:**
```bash
# No spaces around =
# No quotes needed
ANTHROPIC_API_KEY=sk-ant-api03-xxx
```

3. **Load manually in test:**
```python
# At top of test file
from dotenv import load_dotenv
load_dotenv()
```

---

## 🚢 Deployment Issues

### Issue: Docker build fails

**Symptoms:**
```
ERROR [backend 3/4] RUN pip install -r requirements.txt
```

**Solutions:**

1. **Check Dockerfile:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

2. **Build with no cache:**
```bash
docker build --no-cache -t agentguard-backend ./backend
```

---

### Issue: Vercel deployment fails

**Symptoms:**
```
Error: Build failed
```

**Solutions:**

1. **Check build command:**
```json
// package.json
"scripts": {
  "build": "vite build",
  "preview": "vite preview"
}
```

2. **Check environment variables:**
```bash
# In Vercel dashboard
VITE_API_URL=https://your-backend.railway.app
```

---

## 📱 Browser Compatibility

### Supported Browsers
- ✅ Chrome 90+
- ✅ Firefox 88+
- ✅ Safari 14+
- ✅ Edge 90+

### Issue: Dashboard doesn't work in older browsers

**Solution:** Upgrade browser or add polyfills:
```bash
npm install --save-dev @babel/preset-env
```

---

## 🆘 Still Having Issues?

### 1. Enable Debug Logging

**Backend:**
```python
# backend/main.py
import logging
logging.basicConfig(level=logging.DEBUG)
```

**Frontend:**
```bash
# Check browser console (F12)
```

### 2. Check Logs

```bash
# Backend logs
python -m uvicorn main:app --reload --log-level debug

# Frontend logs
npm run dev -- --debug
```

### 3. Run Full Diagnostic

```bash
# Check everything
python test-system.py

# Check backend only
cd backend && pytest -v

# Check API endpoints
curl http://localhost:8000/
curl http://localhost:8000/executions
```

### 4. Clean Restart

```bash
# Backend
cd backend
rm -rf __pycache__ venv *.db
python -m venv venv
source venv/bin/activate  # or .\venv\Scripts\activate on Windows
pip install -r requirements.txt
python -m uvicorn main:app --reload

# Frontend
cd frontend
rm -rf node_modules .vite dist
npm install
npm run dev
```

### 5. Get Help

- 📚 Check docs: `README.md`, `QUICKSTART.md`, `INTEGRATION.md`
- 🐛 GitHub Issues: Create detailed issue with:
  - OS and versions (Python, Node)
  - Error messages (full stack trace)
  - Steps to reproduce
- 💬 Discussion: Ask in GitHub Discussions
- 📧 Email: support@agentguard.dev

---

## ✅ Quick Diagnostic Checklist

Run this checklist to identify issues:

```bash
# System requirements
python --version  # 3.11+?
node --version    # 18+?
npm --version     # 9+?

# Backend
cd backend
ls requirements.txt  # Exists?
pip list | grep fastapi  # Installed?
python -c "import main"  # Imports work?

# Frontend
cd ../frontend
ls package.json  # Exists?
ls node_modules  # Exists?
npm list react   # Installed?

# Services
curl http://localhost:8000/  # Backend running?
curl http://localhost:5173/  # Frontend running?

# Database
cd backend
ls agentguard.db  # Exists?
sqlite3 agentguard.db "SELECT COUNT(*) FROM execution_traces;"  # Works?

# Tests
cd backend
pytest -v  # 16/19 passing?
cd ..
python test-system.py  # All pass?
```

---

**🛡️ AgentGuard** - If this guide didn't help, please open an issue!
