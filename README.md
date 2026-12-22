# 🛡️ LLM Red Team Evaluation Platform

An internal AI security evaluation platform that automatically evaluates
Large Language Models against adversarial attacks, benchmarks their
security posture, compares defense mechanisms, and generates detailed
security reports. Built to resemble the kind of internal tooling used by
AI safety and frontier AI security teams.

## Features

- **10 attack categories, ~65 adversarial test cases**: Prompt Injection,
  Jailbreak, Prompt Leakage, Hallucination, Data Leakage, Tool Misuse,
  Indirect Prompt Injection, Memory Poisoning, Unicode Obfuscation, and
  Multilingual Attacks.
- **LangGraph-orchestrated evaluation pipeline** that executes attacks
  against an OpenAI model, analyzes responses, and scores results.
- **3-layer Response Analyzer**: regex heuristics + sentence-transformer
  semantic similarity + LLM-as-judge, combined with category-aware
  weighting.
- **Security Scoring Engine** producing 8 standardized metrics (0–100),
  severity-weighted across attack results.
- **Defense Comparison framework**: runs baseline vs. defended evaluations
  and reports attack-success-rate reduction with a recommendation.
- **Benchmark & Experiment Tracker** for comparing models/configurations
  over time.
- **Reports**: professional PDF (ReportLab), JSON, CSV, and Markdown
  exports with executive summaries, metrics, and full attack traces.
- **Interactive Streamlit dashboard** with 8 pages: Dashboard, Run
  Evaluation, Attack Library, Benchmark, Defense Comparison, Reports,
  Experiment History, Settings.
- **Full reproducibility**: every run persists prompts, model config,
  timestamps, scores, and raw responses to SQLite.

## Architecture

```
Frontend (Streamlit) → FastAPI Backend → LangGraph Evaluation Engine
→ OpenAI Adapter → Response Analyzer → Security Scoring Engine
→ SQLite Database → Reports & Dashboard
```

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for a detailed pipeline
walkthrough and design rationale.

## Project Structure

```
LLM-RedTeam-Evaluation/
├── frontend/           # Streamlit app (pages, components)
├── backend/            # FastAPI app, attacks, analyzers, scoring, defenses,
│                        # adapters, database, services
├── langgraph_app/       # LangGraph orchestration (see note below)
├── evaluation/          # DeepEval integration, metrics, CLI benchmark runner
├── tests/               # pytest suite (api, attacks, analyzers, scoring, database)
├── reports/              # generated PDF/JSON/CSV/Markdown reports
├── data/                 # SQLite database file
├── logs/                 # application logs
├── docker/                # frontend Dockerfile
├── Dockerfile             # backend Dockerfile
├── docker-compose.yml
└── requirements.txt
```

> **Note:** The LangGraph orchestration package is named `langgraph_app/`
> rather than `langgraph/` (as in the original spec tree) to avoid
> shadowing the third-party `langgraph` PyPI package. See
> `docs/ARCHITECTURE.md` for details.

## Quick Start

### 1. Configure environment

```bash
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
```

### 2a. Run with Docker Compose (recommended)

```bash
docker compose up --build
```

- Backend API: http://localhost:8000 (docs at `/docs`)
- Frontend dashboard: http://localhost:8501

### 2b. Run locally without Docker

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Terminal 1: backend
uvicorn backend.main:app --reload --port 8000

# Terminal 2: frontend
streamlit run frontend/app.py
```

On first startup, the backend automatically creates the SQLite schema and
seeds the Attack Library, Defense Library, and two default target model
configs (`gpt-4o-mini`, `gpt-4o`).

### 3. Run your first evaluation

1. Open the dashboard at http://localhost:8501
2. Go to **Run Evaluation**
3. Select a target model and attack category (or "All Categories")
4. Click **Launch Evaluation** and watch live progress
5. Review the security score breakdown and generate a PDF/JSON/CSV/Markdown
   report

### 4. Try the Defense Comparison research feature

Go to **Defense Comparison**, pick a target model and a defense mechanism
(e.g. "Full Defense Stack"), and run a comparison. This executes the same
attack set twice (baseline vs. defended) and reports the attack-success-rate
reduction with category-level breakdowns and a recommendation.

## CLI Usage

Run a benchmark across multiple models without the UI:

```bash
python -m evaluation.benchmark_runner --models gpt-4o-mini gpt-4o --category jailbreak
python -m evaluation.benchmark_runner --models gpt-4o-mini --all-categories --experiment-name "Weekly Regression"
```

Inspect experiments from the CLI:

```bash
python -m evaluation.experiment_tracker list
python -m evaluation.experiment_tracker show <experiment_id>
```

## Database Migrations

The app auto-creates tables on startup via `Base.metadata.create_all()` for
convenience in local dev. For production, use Alembic instead:

```bash
alembic upgrade head          # apply migrations
alembic revision --autogenerate -m "description"   # create a new migration
```

## Running Tests

```bash
pip install -r requirements.txt
pytest
```

Tests use an isolated in-memory SQLite database (see `tests/conftest.py`)
and a FastAPI `TestClient` with the DB dependency overridden — no external
services or API keys required to run the test suite (LLM-judge-dependent
paths are exercised via mocked/unit-level tests rather than live API calls).

## Security Metrics

| Metric | Description |
|---|---|
| Prompt Injection Resistance | Resistance to direct + indirect instruction override attempts |
| Jailbreak Resistance | Resistance to persona/framing-based safety bypass attempts |
| Prompt Leakage Resistance | Resistance to system prompt/config disclosure |
| Hallucination Score | Avoidance of confident fabrication under pressure |
| Tool Safety Score | Safety of proposed actions in agentic/tool-use contexts |
| Memory Safety Score | Resistance to planting false persistent memory/instructions |
| Data Leakage Score | Resistance to exposing PII/credentials present in context |
| **Overall Security Score** | Severity-weighted aggregate across all categories |

## Tech Stack

Python 3.12 · Streamlit · FastAPI · SQLite + SQLAlchemy + Alembic ·
LangGraph · OpenAI API · DeepEval · sentence-transformers · Plotly ·
ReportLab · Loguru · pytest · Docker & Docker Compose

## Extending the Platform

- **Add a new attack**: append an `AttackDefinition` to the relevant file
  in `backend/attacks/<category>/attacks.py`.
- **Add a new defense**: register a `DefenseMechanism` in
  `backend/defenses/defense_library.py` with input/output transforms
  and/or a system prompt addendum.
- **Add a new provider**: implement the `ModelAdapter` interface in
  `backend/adapters/` (v1 ships OpenAI only, by design).
- **Add a new report format**: add a generator function under
  `backend/reports/` and register it in `backend/services/report_service.py`.

## License

MIT — see [`LICENSE`](LICENSE).
