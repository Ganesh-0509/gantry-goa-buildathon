# AgentGuard Integration Guide

Complete guide for integrating AgentGuard into your existing AI agents.

## 🎯 Integration Patterns

### Pattern 1: Python SDK (Recommended)

```python
from agentguard import AgentGuardClient

# Initialize client
client = AgentGuardClient(
    api_url="http://localhost:8000",
    verification_level="full"  # or "fast" for Layer 1 only
)

# Wrap your agent execution
def process_document(file_path):
    result = client.verify(
        task="email_extraction",
        input={"file_path": file_path}
    )

    if result.verdict == "VERIFIED":
        return result.output
    elif result.verdict == "REPAIRED_VERIFIED":
        # Log warning but proceed
        logger.warning(f"Agent output was repaired: {result.repair_reason}")
        return result.output
    else:
        # Failed verification
        raise VerificationError(f"Agent output failed: {result.errors}")
```

### Pattern 2: REST API

```python
import requests

def verify_agent_output(task_type, file_path):
    response = requests.post(
        "http://localhost:8000/execute",
        json={
            "task": task_type,
            "file_path": file_path
        },
        timeout=60
    )

    if response.status_code == 200:
        result = response.json()
        return result
    else:
        raise Exception(f"Verification failed: {response.text}")

# Use it
result = verify_agent_output("email_extraction", "data/resume.pdf")
print(f"Status: {result['final_verdict']}")
print(f"Cost: ${result['total_cost_usd']:.4f}")
```

### Pattern 3: LangChain Integration

```python
from langchain.agents import AgentExecutor
from agentguard.langchain import AgentGuardCallback

# Add AgentGuard callback to your LangChain agent
agent = AgentExecutor(
    agent=your_agent,
    tools=your_tools,
    callbacks=[
        AgentGuardCallback(
            api_url="http://localhost:8000",
            verification_level="full"
        )
    ]
)

# Every agent execution is automatically verified
result = agent.run("Extract emails from resume.pdf")
# Output is verified before being returned
```

### Pattern 4: LangGraph Integration

```python
from langgraph.graph import StateGraph
from agentguard.langgraph import VerificationNode

# Add verification node to your graph
workflow = StateGraph()

workflow.add_node("worker", worker_agent)
workflow.add_node("verify", VerificationNode(
    api_url="http://localhost:8000",
    layer1=True,
    layer2=True
))

workflow.add_edge("worker", "verify")
workflow.set_entry_point("worker")
workflow.set_finish_point("verify")

app = workflow.compile()

# Run with automatic verification
result = app.invoke({"task": "email_extraction", "file": "resume.pdf"})
```

---

## 🔧 Configuration Options

### Verification Levels

```python
# Fast: Layer 1 only (100-500ms, $0)
client = AgentGuardClient(verification_level="fast")

# Full: Layer 1 + Layer 2 (2-5s, ~$0.003)
client = AgentGuardClient(verification_level="full")

# Custom: Configure layers individually
client = AgentGuardClient(
    layer1_enabled=True,
    layer2_enabled=False,
    repair_enabled=True,
    max_repair_attempts=1
)
```

### Error Handling

```python
from agentguard.exceptions import (
    VerificationError,
    RepairFailedError,
    LayerTimeoutError
)

try:
    result = client.verify(task="email_extraction", input=data)
except VerificationError as e:
    # Verification failed, output is not trustworthy
    logger.error(f"Verification failed: {e.errors}")
    # Fallback to manual review
    queue_for_human_review(data, e.errors)

except RepairFailedError as e:
    # Self-repair attempted but failed
    logger.warning(f"Repair failed after {e.attempts} attempts")
    # Fallback or retry with different approach

except LayerTimeoutError as e:
    # Layer 2 took too long (rare)
    logger.warning(f"Layer 2 timeout, using Layer 1 result")
    # Proceed with Layer 1 verdict only
```

---

## 📊 Monitoring & Observability

### Track Verification Metrics

```python
from agentguard import AgentGuardClient

client = AgentGuardClient(
    api_url="http://localhost:8000",
    metrics_callback=lambda trace: metrics.record(
        "agentguard.verification",
        value=trace.total_latency_ms,
        tags={
            "verdict": trace.final_verdict,
            "task_type": trace.task_type,
            "repair_triggered": trace.repair_triggered
        }
    )
)
```

### Database Queries

```sql
-- Get verification stats for last 24 hours
SELECT
    task_type,
    final_verdict,
    COUNT(*) as count,
    AVG(total_latency_ms) as avg_latency,
    AVG(total_cost_usd) as avg_cost,
    SUM(CASE WHEN repair_triggered = 1 THEN 1 ELSE 0 END) as repairs
FROM execution_traces
WHERE created_at > datetime('now', '-1 day')
GROUP BY task_type, final_verdict;

-- Find executions that required repair
SELECT
    execution_id,
    task_type,
    final_verdict,
    layer1_errors,
    layer2_errors
FROM execution_traces
WHERE repair_triggered = 1
ORDER BY created_at DESC
LIMIT 10;
```

---

## 🚀 Production Deployment

### Docker Compose

```yaml
version: '3.8'

services:
  agentguard-backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - DATABASE_URL=postgresql://user:pass@db:5432/agentguard
    depends_on:
      - db

  agentguard-frontend:
    build: ./frontend
    ports:
      - "5173:5173"
    environment:
      - VITE_API_URL=http://agentguard-backend:8000

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=agentguard
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=pass
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

### Environment Variables

```bash
# Production .env
ANTHROPIC_API_KEY=sk-ant-...
DATABASE_URL=postgresql://user:pass@host:5432/agentguard
REDIS_URL=redis://host:6379/0
LOG_LEVEL=INFO
ENVIRONMENT=production
```

### Scaling Considerations

```python
# Use connection pooling for high throughput
from agentguard import AgentGuardClient
from agentguard.pool import ConnectionPool

pool = ConnectionPool(
    api_url="http://localhost:8000",
    min_connections=10,
    max_connections=100,
    timeout=30
)

client = AgentGuardClient(connection_pool=pool)

# Or use async for concurrent verifications
import asyncio
from agentguard import AsyncAgentGuardClient

async def verify_batch(tasks):
    client = AsyncAgentGuardClient()
    results = await asyncio.gather(*[
        client.verify(task=task["type"], input=task["data"])
        for task in tasks
    ])
    return results
```

---

## 🧪 Testing Integration

### Unit Tests

```python
import pytest
from unittest.mock import patch
from agentguard import AgentGuardClient

@pytest.fixture
def mock_agentguard():
    with patch('agentguard.client.requests.post') as mock:
        mock.return_value.status_code = 200
        mock.return_value.json.return_value = {
            "execution_id": "test-123",
            "final_verdict": "VERIFIED",
            "repair_triggered": False,
            "total_latency_ms": 1000,
            "total_cost_usd": 0.0025
        }
        yield mock

def test_agent_with_verification(mock_agentguard):
    client = AgentGuardClient()
    result = client.verify(task="email_extraction", input={"file": "test.pdf"})

    assert result.verdict == "VERIFIED"
    assert result.cost < 0.01
    assert result.latency < 5000
```

### Integration Tests

```python
import pytest
import requests
from agentguard import AgentGuardClient

@pytest.mark.integration
def test_full_verification_flow():
    """Test actual AgentGuard API (requires running backend)"""
    client = AgentGuardClient(api_url="http://localhost:8000")

    result = client.verify(
        task="email_extraction",
        input={"file_path": "demo_data/sample_resume.pdf"}
    )

    assert result.verdict in ["VERIFIED", "REPAIRED_VERIFIED", "FAILED"]
    assert result.execution_id is not None
    assert result.latency > 0
```

---

## 📈 Performance Optimization

### Caching Layer 1 Results

```python
from functools import lru_cache

@lru_cache(maxsize=1000)
def deterministic_verify(output_hash):
    # Layer 1 is deterministic - cache results by hash
    return layer1_verifier.verify(output)

# Saves 100-500ms on repeated inputs
```

### Batch Processing

```python
# Process multiple tasks in parallel
from concurrent.futures import ThreadPoolExecutor

def verify_batch(tasks):
    with ThreadPoolExecutor(max_workers=10) as executor:
        futures = [
            executor.submit(client.verify, task=t["type"], input=t["data"])
            for t in tasks
        ]
        return [f.result() for f in futures]

# 10x faster than sequential
```

### Cost Optimization

```python
# Use Layer 1 for most cases, Layer 2 for critical paths
def adaptive_verification(task, priority="normal"):
    if priority == "critical":
        level = "full"  # Layer 1 + Layer 2
    else:
        level = "fast"  # Layer 1 only

    return client.verify(
        task=task["type"],
        input=task["data"],
        verification_level=level
    )

# Save 95% on Layer 2 costs
```

---

## 🔐 Security Best Practices

### API Authentication

```python
from agentguard import AgentGuardClient

# Use API key authentication
client = AgentGuardClient(
    api_url="https://agentguard.yourdomain.com",
    api_key=os.getenv("AGENTGUARD_API_KEY")
)
```

### Input Sanitization

```python
# Validate inputs before sending to AgentGuard
def sanitize_input(file_path):
    # Check file exists and is readable
    if not os.path.exists(file_path):
        raise ValueError(f"File not found: {file_path}")

    # Check file size (prevent DoS)
    size = os.path.getsize(file_path)
    if size > 10 * 1024 * 1024:  # 10MB max
        raise ValueError(f"File too large: {size} bytes")

    # Check file type
    if not file_path.endswith(('.pdf', '.txt', '.json')):
        raise ValueError(f"Unsupported file type")

    return file_path
```

### Database Access Control

```sql
-- Create read-only user for dashboard
CREATE USER agentguard_readonly WITH PASSWORD 'secure_pass';
GRANT SELECT ON execution_traces TO agentguard_readonly;

-- Create write user for backend
CREATE USER agentguard_backend WITH PASSWORD 'secure_pass';
GRANT SELECT, INSERT, UPDATE ON execution_traces TO agentguard_backend;
```

---

## 🎓 Examples

### Example 1: Email Extraction Service

```python
from agentguard import AgentGuardClient
from fastapi import FastAPI, UploadFile

app = FastAPI()
client = AgentGuardClient()

@app.post("/extract-emails")
async def extract_emails(file: UploadFile):
    # Save uploaded file
    file_path = f"uploads/{file.filename}"
    with open(file_path, "wb") as f:
        f.write(await file.read())

    # Verify extraction with AgentGuard
    result = client.verify(
        task="email_extraction",
        input={"file_path": file_path}
    )

    if result.verdict == "VERIFIED":
        return {
            "success": True,
            "emails": result.output,
            "verified": True,
            "cost": result.cost
        }
    else:
        return {
            "success": False,
            "error": "Verification failed",
            "details": result.errors
        }
```

### Example 2: Document Processing Pipeline

```python
from agentguard import AgentGuardClient

client = AgentGuardClient()

def process_pipeline(document):
    # Step 1: Extract entities (verified)
    entities = client.verify(
        task="entity_extraction",
        input={"text": document.text}
    )

    # Step 2: Classify sentiment (verified)
    sentiment = client.verify(
        task="sentiment_analysis",
        input={"text": document.text}
    )

    # Step 3: Generate summary (verified)
    summary = client.verify(
        task="summarization",
        input={"text": document.text}
    )

    return {
        "entities": entities.output,
        "sentiment": sentiment.output,
        "summary": summary.output,
        "total_cost": entities.cost + sentiment.cost + summary.cost,
        "all_verified": all([
            entities.verdict == "VERIFIED",
            sentiment.verdict == "VERIFIED",
            summary.verdict == "VERIFIED"
        ])
    }
```

---

## 📞 Support

Questions? Issues? Need help integrating?

- 📚 Docs: `README.md`, `QUICKSTART.md`
- 🐛 Issues: GitHub Issues
- 💬 Discussion: GitHub Discussions
- 📧 Email: support@agentguard.dev

---

**🛡️ AgentGuard** - Drop-in verification for AI agents
