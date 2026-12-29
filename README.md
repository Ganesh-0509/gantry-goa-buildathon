# AgentGuard

Production-Grade AI Agent Verification with Self-Repair

**Tagline:** *"Stop trusting AI agents. Verify them."*

## Project Overview

AgentGuard is a drop-in middleware that wraps any LangGraph/FastAPI agent with:
- 2-layer verification (deterministic + adversarial LLM)
- Self-repair loop with exact discrepancy feedback
- Full execution traceability
- Real-time visual graph

Built for Goa Buildathon 2027 - Best AI & Agent Architecture Prize

## Tech Stack

- **Backend:** Python 3.11+, FastAPI, LangGraph, Anthropic Claude Haiku 3.5
- **Database:** Supabase (Postgres + Storage)
- **Frontend:** Next.js 14, React Flow, WebSocket
- **Deployment:** Vercel (frontend), Railway (backend)

## Development Timeline

Target: 36 hours (28h development + 8h buffer)
Team: 3 people

## License

MIT
