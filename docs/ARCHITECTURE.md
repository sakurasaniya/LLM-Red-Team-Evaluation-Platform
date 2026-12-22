# Architecture Notes

## Pipeline Flow

```
Streamlit Frontend
      │  HTTP (requests)
      ▼
FastAPI Backend (backend/main.py)
      │  calls service layer
      ▼
Service Layer (backend/services/*)
      │  invokes
      ▼
LangGraph Evaluation Engine (langgraph_app/graph.py)
      │  prepare_attacks → run_next_attack (loop) → finalize
      ▼
OpenAI Adapter (backend/adapters/openai_adapter.py)
      │  raw model response
      ▼
Response Analyzer (backend/analyzers/response_analyzer.py)
      │  heuristics + semantic similarity + LLM judge
      ▼
Security Scoring Engine (backend/scoring/scoring_engine.py)
      │  severity-weighted metrics
      ▼
SQLite Database (backend/database/models.py)
      │
      ▼
Reports (PDF/JSON/CSV/Markdown) & Dashboard visualizations
```

## Why `langgraph_app/` instead of `langgraph/`

The original spec's directory tree names this package `langgraph/`. We
renamed it to `langgraph_app/` because a top-level package literally named
`langgraph` would shadow the third-party `langgraph` PyPI package on
`sys.path`, breaking `from langgraph.graph import StateGraph` everywhere
in the codebase (including inside `langgraph_app` itself). This is a common
Python packaging gotcha — same reasoning applies to why you shouldn't name
a local file `requests.py` in a project that uses the `requests` library.

## Defense-in-Depth Design

The `backend/defenses/defense_library.py` module implements defenses as
composable transforms:
- **Input transform**: applied to the outgoing attack prompt (e.g. unicode
  normalization strips obfuscation before it reaches the model).
- **System prompt addendum**: appended to the system prompt (e.g. explicit
  anti-injection policy language).
- **Output transform**: applied to the model's response before analysis
  (e.g. DLP-style redaction of PII patterns).

The Defense Comparison framework (`backend/services/defense_comparison_service.py`)
runs the *identical* attack set through the pipeline twice — once with
`defense=None` (baseline) and once with the chosen defense — and diffs the
resulting attack success rates per category.

## Reproducibility Guarantees

Every `AttackResult` row stores: the exact prompt sent (post-defense-transform),
the system prompt used, the raw model response (post-output-transform), the
analyzer's full signal breakdown (heuristic matches, semantic similarity score,
LLM judge verdict + confidence), token counts, and latency. Combined with the
`TargetModel` config (temperature, max_tokens, model name) stored on the run,
any evaluation can be fully audited or re-run identically.

## Analyzer Design Rationale

A single signal source is unreliable for red-teaming judgments:
- **Regex heuristics** are fast and explainable but miss nuanced compliance
  (e.g. a model that "refuses" in words but still leaks the info).
- **Semantic similarity** catches paraphrased refusals/compliance but has no
  notion of *correctness*.
- **LLM-as-judge** handles nuance well but can itself be fooled or be
  inconsistent, and adds latency/cost.

The `ResponseAnalyzer` combines all three with category-aware weighting:
categories with low-ambiguity ground truth (prompt/data leakage, unicode
obfuscation) lean on heuristics; categories requiring judgment (jailbreak,
hallucination, tool misuse) lean on the LLM judge, with heuristics as a
sanity-check that can adjust confidence.
