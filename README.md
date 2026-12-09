# ✈️ Waypoint AI – Multi-Agent Travel Planner

A travel planning app. You write what trip you want, and a team of AI agents makes a travel plan for you. You can read the plan and say **approve** or **change it** before you get the final answer.

Built with **LangGraph**, **FastAPI**, **React**, **Docker**, **GitHub Actions**, **Terraform** and **AWS EKS**.

---

## 🏗️ Overall Architecture

```mermaid
flowchart LR
    User([👤 User]) --> LB[AWS Load Balancer]

    subgraph EKS["☁️ AWS EKS Cluster (namespace: travel)"]
        direction LR
        FE["React + Nginx<br/>(2 pods)"]
        BE["FastAPI Backend<br/>(1 pod)"]
        subgraph AI["🧠 LangGraph Agent"]
            direction TB
            IG["Input Guardrail"] --> SUP["Supervisor"]
            SUP --> AG["Flight / Hotel / Weather<br/>Budget / Itinerary agents"]
            AG --> HIL["Human Approval"]
            HIL --> FIN["Final Response<br/>+ Output Guardrail"]
        end
        MEM[("Memory<br/>MemorySaver + thread_id")]
    end

    LB --> FE
    FE -- "/api/v1" --> BE
    BE --> AI
    AI <--> MEM
    AI --> GW["LLM Gateway<br/>(Velona AI)"]
    AI --> MCP["MCP Tools<br/>Tavily · AviationStack · OpenWeather"]
    BE -.-> OBS["Observability<br/>Logfire + Langfuse"]

    subgraph CICD["🔁 CI/CD"]
        GH["GitHub Actions"] --> ECR[("AWS ECR<br/>backend + frontend images")]
    end
    ECR -- "images pulled" --> EKS
    TF["🏗️ Terraform"] -. "creates VPC, EKS, ECR, IAM" .-> EKS
```

**Simple words:** User opens the website → React sends the request to FastAPI → LangGraph agents work together, using the LLM gateway and MCP tools → a human approves the plan → user gets the final plan. Everything runs on AWS EKS. Terraform builds the AWS parts. GitHub Actions builds and deploys the app.

---

## 📌 Table of Contents

1. [What this project does](#-what-this-project-does)
2. [Main features](#-main-features)
3. [How the agent works (LangGraph)](#-how-the-agent-works-langgraph)
4. [The agents](#-the-agents)
5. [Tools and MCP](#-tools-and-mcp)
6. [LLM Gateway](#-llm-gateway)
7. [Memory](#-memory)
8. [Guardrails](#-guardrails)
9. [Human approval](#-human-approval-human-in-the-loop)
10. [Observability](#-observability)
11. [Evaluation](#-evaluation)
12. [Backend – FastAPI](#-backend--fastapi)
13. [Frontend – React](#-frontend--react)
14. [Docker](#-docker)
15. [GitHub Actions (CI/CD)](#-github-actions-cicd)
16. [Terraform](#-terraform-infrastructure)
17. [Deploy on AWS EKS](#-deploy-on-aws-eks)
18. [Tech stack](#-tech-stack)
19. [Folder structure](#-folder-structure)
20. [Run locally](#-run-locally)
21. [Limits of this project](#-limits-of-this-project)

---

## 🎯 What this project does

You type something like:

> "Plan a 3-day trip to Goa for two people with a moderate budget."

Then the app:

1. Checks that your message is safe and is about travel.
2. Decides which agents are needed.
3. Gets flight info, hotel info, weather and budget ideas.
4. Makes a draft trip plan (itinerary).
5. **Stops and waits for you** to approve it or give feedback.
6. Makes the final travel plan and shows it on the screen.

---

## ✨ Main features

- 🤖 **Multi-agent system** – 1 supervisor + 5 specialist agents (flight, hotel, weather, budget, itinerary)
- 🔀 **Smart routing** – the supervisor chooses only the agents that are needed
- 🔌 **MCP tools** – real data from Tavily search, AviationStack and OpenWeather
- 🌐 **LLM gateway** – one place to call the model, with retries
- 🧠 **Memory** – LangGraph checkpointer saves the state for each `thread_id`
- 🛡️ **Guardrails** – checks input and output
- 🙋 **Human approval** – the user must approve the plan
- 📊 **Observability** – Logfire and Langfuse tracing
- ✅ **Evaluation** – simple score checks and an LLM judge
- 🧪 **Tests** – unit, API, integration and security tests
- 🚀 **Full DevOps** – Docker, GitHub Actions, Terraform, AWS ECR and EKS

---

## 🧩 How the agent works (LangGraph)

The graph is made in `backend/app/graph/workflow.py`. The shared state is in `state.py`, and the routing rules are in `routing.py`.

```mermaid
flowchart TD
    S([START]) --> SUP["🧭 Supervisor<br/>(input guardrail + choose agents)"]
    SUP -- "blocked" --> BL["⛔ Blocked<br/>(safe message)"]
    SUP --> F["✈️ Flight agent"]
    SUP --> H["🏨 Hotel agent"]
    SUP --> W["🌦️ Weather agent"]
    SUP --> B["💰 Budget agent"]
    F --> H
    H --> W
    W --> B
    B --> I["🗓️ Itinerary agent"]
    F -. "skip if not selected" .-> I
    H -. "skip" .-> I
    W -. "skip" .-> I
    I --> A{{"🙋 Human approval<br/>(graph pauses here)"}}
    A -- "approve / feedback" --> FR["📝 Final response<br/>(output guardrail)"]
    FR --> E([END])
    BL --> E
```

**How routing works:**
- The supervisor picks the agents it needs. It always adds the itinerary agent.
- The agents run **one by one** in this fixed order: `flight → hotel → weather → budget → itinerary`.
- If an agent is not selected, the graph skips it.
- Every node is wrapped with a tracing function, so we log the time and result of each step.

---

## 🤖 The agents

All agents are in `backend/app/agents/`.

| Agent | What it does | Where its data comes from |
|---|---|---|
| **Supervisor** | Checks the input guardrail, reads the request, picks agents, and extracts trip details (destination, origin, duration, budget, style, preferences) as JSON | LLM |
| **Flight agent** | Gives flight planning advice | MCP: AviationStack (airports and airlines) |
| **Hotel agent** | Suggests hotel options and good areas | MCP: Tavily web search |
| **Weather agent** | Explains the weather for the trip | MCP: OpenWeather (current + forecast) |
| **Budget agent** | Makes a cost estimate and says if the plan is possible | Results of other agents |
| **Itinerary agent** | Makes the draft day-by-day plan | Results of all agents |
| **Human approval** | Pauses and asks the user to approve | User |
| **Final response agent** | Makes the final plan from the draft + feedback | LLM + output guardrail |

**Good rules inside the prompts:**
- "Never invent live fares or availability."
- "Never fabricate exact prices."
- "Do not claim a booking."
- The agents must say clearly what is verified data and what is only an estimate.

---

## 🔌 Tools and MCP

**MCP (Model Context Protocol)** is a standard way to connect the agent to outside tools. The code is in `backend/app/mcp/`.

| MCP server | How it connects | Tools used |
|---|---|---|
| **Tavily** | `streamable_http` | `tavily_search` |
| **AviationStack** | `stdio` (runs as a local command) | `list_airports`, `list_airlines` |
| **Weather (my own MCP server)** | `stdio` – `python -m app.mcp.weather_server` | `get_current_weather`, `get_forecast` |

How it works:
- `client.py` uses `langchain-mcp-adapters` (`MultiServerMCPClient`). It connects **lazily** (only when needed) and finds the tools by itself.
- A server is added only if its API key is set.
- If one MCP server fails, the others keep working.
- `safe_tool_call()` never crashes the graph. If a tool is down, it returns `"Live data is currently unavailable"`, and the agent says this honestly.
- I built the **weather MCP server** myself with `FastMCP` (`weather_server.py`). It calls the OpenWeatherMap API.
- `services/travel_data.py` is a small layer between the agents and the MCP tools.
- MCP is controlled by the setting `ENABLE_EXTERNAL_MCP` (it is turned **on** in the EKS deployment).

---

## 🌐 LLM Gateway

File: `backend/app/llm/gateway.py`

- All agents call the model through **one gateway class** (`VelonaService`). The agents never talk to the model directly.
- It uses the **Velona AI gateway** (`https://velona.in/gateway/v1`) with the OpenAI Python client.
- The default model is `openai/gpt-oss-20b` (you can change it with `VELONA_MODEL`).
- **Retries:** if a call fails, it tries again (default 2 retries) and waits longer each time (1s, 2s, 4s … up to 8s).
- **Timeout:** 120 seconds by default.
- It checks that the answer is not empty and is a string.
- Every call is traced in Langfuse and Logfire.
- `token_usage.py` can count prompt and completion tokens.

---

## 🧠 Memory

- The graph uses LangGraph's **checkpointer** (`MemorySaver`). It saves the state of the graph after each step.
- Each conversation has a **`thread_id`**. The backend gives one to the frontend, and the frontend sends it back when the user approves. This is how the graph can **pause and resume** the same trip.
- The state (`TravelState`) keeps the messages, the user query, trip details, each agent's result, the draft itinerary, the approval and the final answer.

> ⚠️ Memory is **in RAM**, so it is lost when the pod restarts. This is why the backend runs with **1 replica**. The project already has `langgraph-checkpoint-postgres` in the requirements and a `DATABASE_URL` setting, so moving to PostgreSQL is the next step (not done yet).

---

## 🛡️ Guardrails

Code is in `backend/app/guardrails/`.

**Input guardrail** (`input_guardrail.py`) – the request is blocked if:
- it is shorter than 8 characters or longer than 5000 characters,
- it looks like a **prompt injection** (for example "ignore previous instructions", "reveal the system prompt", "act as unrestricted"),
- it is **not about travel** (no travel words like trip, flight, hotel, visit, itinerary…).

If blocked, the graph goes to a `blocked` node and returns a safe message. No LLM call is made.

**Output guardrail** (`output_guardrail.py`) – the final plan must:
- not be empty,
- not be longer than 30,000 characters.

**Also:**
- Pydantic checks the API input (`PlanRequest`: query 8–5000 characters, feedback max 3000).
- The agents' prompts say never to invent bookings or prices.
- Raw user prompts are **not** sent to telemetry by default (`OBSERVABILITY_CAPTURE_INPUTS=false`).

---

## 🙋 Human approval (Human-in-the-loop)

- After the itinerary agent, the graph uses LangGraph `interrupt()` and **stops**.
- The API returns `status: "awaiting_approval"` and the draft plan.
- The React app shows the draft with **Approve plan** and **Request changes** buttons.
- When the user clicks, the app calls `/travel/approve`. The graph **resumes** with `Command(resume=...)`.
- The final response agent uses the user's feedback to improve the plan.

---

## 📊 Observability

File: `backend/app/core/observability.py`

- **Logfire** – app traces: HTTP requests, every LangGraph node, guardrails, MCP calls.
- **Langfuse** – LLM traces: every model call (generation).
- Both are **optional**. If they fail, the app still works.
- Every request gets an `x-request-id` header, and each request is logged with its time.
- Logs are written to stdout in one clean format.

---

## ✅ Evaluation

Folder: `backend/app/evaluation/`

- `metrics.py` – simple rule-based scores: **relevance**, **completeness**, and a **faithfulness check** (it fails if the answer says "guaranteed booking" or "confirmed reservation").
- `llm_judge.py` – **LLM-as-a-judge**. It scores correctness, relevance, groundedness and completeness from 1 to 5.
- `dataset.json` – small test questions (a Japan 7-day trip and a Tokyo packing question).

---

## ⚙️ Backend – FastAPI

Folder: `backend/app/`

| Method | Endpoint | What it does |
|---|---|---|
| `POST` | `/api/v1/travel/plan` | Starts a new plan. Returns `thread_id` and `status` |
| `POST` | `/api/v1/travel/approve` | Sends approve/feedback and resumes the graph |
| `GET` | `/api/v1/health` | Liveness check |
| `GET` | `/api/v1/ready` | Readiness check |
| `GET` | `/docs` | Swagger API docs |

Other things in the backend:
- CORS settings, request-id middleware and timing logs.
- Settings with `pydantic-settings` (read from environment variables or `.env`).
- The API only returns safe fields to the frontend (`_public_result`).
- If the graph fails, the API returns a clean `502` error.
- Tests are in `backend/tests/`: unit, agents, API, integration (gateway, MCP, observability) and security tests.

---

## 🎨 Frontend – React

Folder: `frontend/` (React 18 + Vite)

- One simple page: a text box, a **Create travel plan** button, and a result area.
- Shows the status, the approval box (with a feedback field) and the final plan.
- The plan is shown as nice text with `react-markdown` and `remark-gfm`.
- The API address comes from `VITE_API_BASE_URL` (in production it is `/api/v1`).
- **Nginx** serves the built files. It also works as a **reverse proxy**: `/api/`, `/docs` and `/openapi.json` go to the backend service. So the browser only talks to one address.

---

## 🐳 Docker

- `backend/Dockerfile` – Python 3.12 slim, runs as a **non-root user**, has a health check, starts with `uvicorn`.
- `frontend/Dockerfile` – **multi-stage build**: Node 20 builds the app, then Nginx 1.27 serves it.
- `docker-compose.yml` – runs frontend + backend together on your laptop.

---

## 🔁 GitHub Actions (CI/CD)

Folder: `.github/workflows/`

```mermaid
flowchart LR
    DEV["👩‍💻 git push to main"] --> T

    subgraph TEST["Job 1: test"]
        T["Install deps<br/>Build React app"]
    end

    T --> OIDC

    subgraph DEPLOY["Job 2: deploy"]
        OIDC["Login to AWS<br/>(OIDC, no keys)"] --> ECRL["Login to ECR"]
        ECRL --> BUILD["Build Docker images<br/>(backend + frontend)"]
        BUILD --> PUSH["Push to ECR<br/>(tag: commit SHA + latest)"]
        PUSH --> KUBE["Configure kubectl"]
        KUBE --> CFG["Create ConfigMap + Secret"]
        CFG --> APPLY["Apply k8s files<br/>set new image"]
        APPLY --> ROLL["Wait for rollout"]
    end

    ROLL --> LIVE(["✅ App live on EKS"])
```

| Workflow | When it runs | What it does |
|---|---|---|
| `ci.yml` | On pull request to `main` | Runs backend tests with coverage, and builds the frontend |
| `deploy-eks.yml` | On push to `main` (or manual) | Builds both images → pushes to ECR → deploys to EKS |
| `check.yml` | Manual / push to `main` | Small test to check that the GitHub → AWS OIDC login works |

Good points:
- **No AWS keys in GitHub.** The workflow uses **OIDC** to get a short-lived AWS role.
- Images are tagged with the **commit SHA**, so every version can be tracked.
- API keys are saved as **GitHub Secrets** and then put into a **Kubernetes Secret**. They are never inside the Docker image.
- `concurrency` makes sure two deployments do not run at the same time.
- The job waits for the rollout to finish and fails if something is wrong.

---

## 🏗️ Terraform (Infrastructure)

Folder: `terraform/`

Terraform creates:

- **VPC** with 2 public subnets in 2 availability zones, internet gateway and route table
- **EKS cluster** + **managed node group** (EC2 workers, scales 1–3 nodes)
- **2 ECR repositories** (backend and frontend) with image scanning on push
- **IAM roles** for the cluster and the nodes
- **GitHub OIDC provider** + an **IAM role for GitHub Actions** (it can only push to these ECR repos and describe the cluster, and only for the chosen repo and branch)
- **EKS access entry** so the GitHub role can deploy to the cluster

Use the file `terraform.tfvars.example` as a start (set your GitHub owner and repo name).

> This is a low-cost learning setup: nodes are in public subnets and there is no NAT gateway.

---

## ☸️ Deploy on AWS EKS

Folder: `k8s/`

- **Namespace:** `travel`
- **Backend:** 1 pod, `ClusterIP` service on port 8000, config from a ConfigMap and a Secret, readiness and liveness probes
- **Frontend:** 2 pods, `LoadBalancer` service on port 80 (this is the public address)
- CPU and memory limits are set for both.

**Full flow:**

1. `terraform apply` → creates AWS infrastructure
2. Add GitHub variables and secrets
3. `git push` to `main`
4. GitHub Actions builds and pushes images to ECR
5. GitHub Actions deploys to EKS
6. Run `kubectl get svc -n travel` and open the `EXTERNAL-IP` in the browser

More details are in [DEPLOY_AWS_EKS.md](DEPLOY_AWS_EKS.md).

---

## 🧰 Tech stack

| Area | Tools |
|---|---|
| Agent framework | LangGraph, LangChain Core |
| Tools | MCP, `langchain-mcp-adapters`, FastMCP |
| LLM access | Velona AI gateway (OpenAI client) |
| Backend | Python 3.12, FastAPI, Pydantic, Uvicorn |
| Frontend | React 18, Vite, react-markdown, Nginx |
| External APIs | Tavily, AviationStack, OpenWeatherMap |
| Observability | Logfire, Langfuse |
| Testing | pytest, pytest-asyncio, respx, pytest-cov |
| Containers | Docker, Docker Compose |
| CI/CD | GitHub Actions (OIDC) |
| Infrastructure | Terraform |
| Cloud | AWS EKS, ECR, VPC, IAM |

---

## 📁 Folder structure

```
final-project/
├── backend/
│   ├── app/
│   │   ├── agents/        # supervisor, flight, hotel, weather, budget, itinerary, approval, final
│   │   ├── graph/         # LangGraph state, routing, workflow
│   │   ├── mcp/           # MCP client + my weather MCP server
│   │   ├── llm/           # LLM gateway + token usage
│   │   ├── guardrails/    # input and output guardrails
│   │   ├── services/      # travel data layer (calls MCP tools)
│   │   ├── evaluation/    # metrics, LLM judge, dataset
│   │   ├── api/routes/    # FastAPI endpoints
│   │   ├── schemas/       # request/response models
│   │   ├── core/          # config, logging, observability
│   │   └── main.py        # FastAPI app
│   ├── tests/             # unit, agents, api, integration, security
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/              # React + Vite + Nginx
├── k8s/                   # namespace, backend, frontend manifests
├── terraform/             # AWS infrastructure
├── .github/workflows/     # ci.yml, deploy-eks.yml, check.yml
├── docker-compose.yml
└── DEPLOY_AWS_EKS.md
```

---

## 💻 Run locally

**1. Backend**

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in `backend/`:

```env
VELONA_API_KEY=your_key_here
# optional
ENABLE_EXTERNAL_MCP=true
TAVILY_API_KEY=
AVIATION_STACK_API_KEY=
OPENWEATHER_API_KEY=
```

```bash
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000/docs

**2. Frontend**

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

**3. Or use Docker**

```bash
docker compose up --build
```

**4. Run tests**

```bash
cd backend
pytest
```

---

## ⚠️ Limits of this project

I want to be honest about what is not finished yet:

- Memory is in RAM (`MemorySaver`), so the backend uses only 1 replica. PostgreSQL memory is the next step.
- Agents run one after another, not at the same time.
- The AviationStack MCP package is not in `requirements.txt`, so flight data is "unavailable" until it is installed.
- The app does **not** book flights or hotels. Prices and availability are not guaranteed.
- No login system and no rate limiting yet.
- The AWS setup is for learning (public subnets), not hardened for production.
