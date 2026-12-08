# Waypoint AI — Multi-Agent Travel Planning System

Refactor of the supplied LangGraph + MCP travel-planning project. The original supervisor-led workflow, specialist research roles, MCP integrations and human approval step are retained and separated into maintainable modules. The UI is React + Vite and the API is FastAPI.

## Architecture

```mermaid
flowchart TD
  UI[React UI] --> API[FastAPI]
  API --> SG[LangGraph Supervisor]
  SG --> G{Input guardrail + routing}
  G --> F[Flight agent]
  G --> H[Hotel agent]
  G --> W[Weather agent]
  G --> B[Budget agent]
  F --> I[Itinerary agent]
  H --> I
  W --> I
  B --> I
  I --> HITL[Human approval interrupt]
  HITL --> Final[Final response agent]
  Final --> API
  F -.-> MCP[MCP tools: AviationStack]
  H -.-> Tavily[Tavily MCP]
  W -.-> Weather[OpenWeather MCP]
  SG -.-> LLM[LLM Gateway / LiteLLM]
  Final -.-> Eval[LLM evaluation]
```

## Project layout

- `backend/app/agents/`: one module per agent
- `backend/app/graph/`: typed graph state, routing and workflow
- `backend/app/mcp/`: lazy configurable MCP client and weather MCP server
- `backend/app/llm/`: provider-neutral LiteLLM gateway and usage accumulator\n- `backend/app/core/observability.py`: optional Logfire + Langfuse spans, events and LLM generations
- `backend/app/guardrails/`: deterministic input and output validation
- `backend/app/evaluation/`: heuristic regression metrics and optional LLM-as-judge evaluator
- `backend/tests/`: unit, agent, integration, API and security tests
- `frontend/`: React single-page application
- `.github/workflows/ci.yml`: pytest coverage and frontend build

## Observability: Logfire + Langfuse

The application emits correlated telemetry at the HTTP request boundary, every LangGraph node, input/output guardrails, every LLM generation, MCP discovery/tool execution, and evaluation. Each Python module uses module-scoped logging where operational events matter; the graph wrapper gives consistent start/completion/failure coverage for all agent nodes.

- **Logfire** receives application spans, structured events and request telemetry. Create a project at https://logfire.pydantic.dev and set `LOGFIRE_TOKEN`.
- **Langfuse** receives LLM generation records and workflow/MCP/guardrail spans. Set `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, and `LANGFUSE_HOST`.
- Both integrations are optional and fail open: telemetry initialization or export errors are logged but do not stop travel planning.
- Set `OBSERVABILITY_CAPTURE_INPUTS=false` (recommended default) to avoid sending raw travel prompts/tool arguments to telemetry. Model names, node names, durations, outcome flags and token usage metadata are tracked. Enable input capture only after privacy review and appropriate user notice.
- For production, set service/environment names, restrict dashboard access, define retention, and never put credentials or raw payment/passport data in trace metadata.

## 1. Configure environment

```bash
cp backend/.env.example backend/.env
```

The current implementation in `backend/app/llm/gateway.py` calls the Velona gateway and reads `VELONA_API_KEY` and `VELONA_MODEL`. It does not currently use `GROQ_API_KEY` or `OPENAI_API_KEY`. Set `VELONA_API_KEY` before running the backend, or update the gateway implementation before using another provider.

MCP integrations are disabled by default so the app can boot and tests can run without external services. Configure keys and set `ENABLE_EXTERNAL_MCP=true` to activate Tavily and configured AviationStack MCP. `MCP_AVIATION_COMMAND` must be the executable available in the deployment container; `MCP_AVIATION_ARGS` is a comma-separated argument list. To launch the included weather MCP server, set `MCP_WEATHER_COMMAND=python` and `MCP_WEATHER_ARGS=-m,app.mcp.weather_server`. Do not paste secrets into source control.

The OpenWeather MCP server is available as `python -m app.mcp.weather_server` from the backend directory. To register it in a deployment, add its stdio command to the MCP client configuration for that environment.

## 2. Run backend locally

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs
Health: http://localhost:8000/api/v1/health

## 3. Run React frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Set `VITE_API_BASE_URL` if the API is hosted elsewhere.

## 4. Run tests

```bash
cd backend
pytest
pytest --cov=app --cov-report=term-missing
```

Tests mock the LLM/MCP boundaries and do not require paid API keys. Categories include unit, routing, agent, API validation, security and gateway integration tests. Current evaluation metrics are deterministic heuristics; use `evaluate_with_llm()` for a model-as-judge score (requires configured LLM credentials).

## 5. Docker

Create `backend/.env` first, then from repository root:

```bash
docker compose up --build
```

Frontend: http://localhost:5173 · API: http://localhost:8000/docs

## LLM evaluation

`backend/app/evaluation/metrics.py` supplies deterministic relevance, reference-fact completeness and a conservative unsupported-booking claim check. `llm_judge.py` asks the configured gateway to score correctness, relevance, groundedness and completeness. Keep a versioned dataset in `evaluation/dataset.json`; run evaluations after prompt, model or agent changes. LLM-judge results are probabilistic and should be reviewed against human-labelled examples.

## Production hardening notes

This is a production-oriented starter, not a claim of fully production-certified infrastructure. Before public deployment add authentication/authorization, rate limiting, secrets management, persistent LangGraph checkpoint storage, database migrations/backups, distributed tracing, metrics, provider cost budgets, MCP server allowlisting, SSRF controls, load tests and deployment-specific health/readiness checks. The default checkpointer is in-memory for local development; configure a durable PostgreSQL checkpointer for multi-replica production. Never expose API keys to React.

Live flight/hotel prices and availability are not guaranteed. The application must distinguish tool-sourced facts from LLM estimates and users should verify details before booking.


## Deploy to AWS EKS

See [DEPLOY_AWS_EKS.md](DEPLOY_AWS_EKS.md) for Terraform infrastructure, ECR repositories, GitHub OIDC, GitHub Actions and Kubernetes deployment instructions.
