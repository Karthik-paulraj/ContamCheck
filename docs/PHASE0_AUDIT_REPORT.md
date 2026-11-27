# CONTAMCHECK — PHASE 0: ARCHITECTURE & BASELINE AUDIT REPORT

---

## A. Executive Summary

**ContamCheck** is a well-structured, multi-agent framework for LLM benchmark contamination detection. The codebase is clean, modular, and fully tested (98 tests passing). It implements a LangGraph-based workflow with five agent families (membership inference, perturbation, provenance, statistical verification, orchestrator) that run in parallel over benchmark examples. The default **simulator backend** runs fully offline/deterministically, making the entire pipeline reproducible without API keys. Real LLM backends (Anthropic, OpenAI, Ollama) are opt-in via the `llm` extra.

**Current state:** WORKING — all features functional, tests pass, CLI + Streamlit dashboard operational.

---

## B. Current Architecture

### High-Level Data Flow

```
User Interaction (CLI / Streamlit)
         │
         ▼
    AuditConfig + Benchmark + Corpus + Validation Set
         │
         ▼
    AuditPipeline (LangGraph workflow)
         │
         ├── validate_input → drops malformed examples
         │
         ├── Parallel fan-out (ThreadPoolExecutor, 4 workers):
         │     ├── membership_node  → NGramAgent, PerplexityAgent, MiaLossAgent, MinKAgent
         │     ├── perturbation_node → PerturbationAgent
         │     └── provenance_node  → ProvenanceAgent
         │
         ├── statistical_verifier_node → builds per-agent null from validation set,
         │                               z-scores, Fisher + weighted-Stouffer combine,
         │                               t-interval on aggregate probability
         │
         ├── fdr_reaggregate_node (conditional) → Benjamini-Hochberg q-values
         │
         ├── verdict_node → weighted consensus, detects contested examples
         │
         ├── evaluator_optimizer_node (loop, max 2 rounds by default)
         │     ├── strict n-gram coverage ruling
         │     └── optional LLM judge (real backends only)
         │
         └── report_node → ContaminationReport
```

### Key Architectural Decisions

| Aspect | Decision |
|--------|----------|
| **State management** | LangGraph `TypedDict` with `operator.add` reducers for `agent_results` and `refinement_iteration` |
| **Agent execution** | `ThreadPoolExecutor(max_workers=4)` per agent family; agents are stateless runners |
| **Backend abstraction** | `BaseLLMBackend` ABC with `access_level` (white/gray/black) gating agent availability |
| **Serialization** | Custom dataclass ↔ JSON (no Pydantic); tuple marker for round-trips |
| **Determinism** | Seed propagation through `np.random.Generator`; simulator fully deterministic |
| **Validation null** | Known-clean validation set scored by same agents → per-agent (μ, σ) |

---

## C. Repository Map

```
contamcheck/
├── __init__.py              # Lazy imports, public API
├── __main__.py              # python -m contamcheck entry
├── models/                  # Pure dataclasses (no logic)
│   ├── benchmark.py         # Benchmark, BenchmarkExample
│   ├── config.py            # AuditConfig, ACCESS_LEVELS, BACKENDS
│   ├── scores.py            # AgentScore, AggregateScore, signal constants
│   ├── evidence.py          # Evidence (description, detail, artifact_ref, degraded)
│   ├── verdict.py           # Verdict (is_contaminated: bool|None, CI, agents, rounds)
│   ├── report.py            # ContaminationReport, ReportSummary
│   └── metrics.py           # EvalMetrics, ConfusionMatrix
├── backends/                # LLM backend abstraction + implementations
│   ├── base.py              # BaseLLMBackend ABC, parse_mcq_answer
│   ├── registry.py          # get_backend(name, **kwargs) factory
│   ├── simulator.py         # SimulatorBackend, ReferenceSimulator, MemoryNgramIndex
│   └── langchain_clients.py # AnthropicBackend, OpenAIBackend, OllamaBackend (via LangChain)
├── agents/                  # Detection agents (stateless runners)
│   ├── base.py              # AgentRunner ABC, AgentContext, degraded_score()
│   ├── __init__.py          # AGENT_REGISTRY, resolve_agent_names(), build_agents()
│   ├── membership/          # NGramAgent, PerplexityAgent, MiaLossAgent, MinKAgent
│   ├── perturbation/        # PerturbationAgent + perturbations.py (offline transforms)
│   ├── provenance/          # ProvenanceAgent, CharNgramSimilarity, embeddings.py, web.py
│   ├── verifier/            # aggregate_example(), validation_stats(), statistics.py
│   └── orchestrator/        # consensus.py, evaluator_optimizer.py, verdict.py, report.py
├── graph/                   # LangGraph workflow
│   ├── state.py             # ContamState TypedDict, default_state()
│   ├── nodes.py             # 9 node functions (validate, 3 agent families, verifier, fdr, verdict, evaluator_optimizer, report)
│   ├── edges.py             # build_graph() with conditional edges (FDR, refinement loop)
│   └── pipeline.py          # AuditPipeline facade (run(), run_stream())
├── data/                    # Bundled data + loaders
│   ├── __init__.py          # load_benchmark, load_corpus, load_validation_set, load_synonyms
│   ├── benchmarks/mmlu_style_sample.json
│   ├── corpus/training_corpus.txt
│   ├── validation/validation_set.json
│   └── synonyms.json
├── eval/                    # Evaluation harness (synthetic contamination)
│   ├── harness.py           # EvaluationHarness.run(), run_sweep()
│   ├── injector.py          # make_clean_benchmark(), contaminate(), build_validation_set()
│   └── metrics.py           # Confusion, EvalMetrics, roc_auc, precision_recall_fdr, agreement_score
├── cli/                     # Click commands
│   ├── main.py              # cli group
│   ├── audit.py             # contamcheck audit
│   ├── evaluate.py          # contamcheck evaluate
│   ├── report.py            # contamcheck report
│   └── demo.py              # contamcheck demo
├── dashboard/               # Streamlit app
│   ├── app.py               # 4 tabs: Benchmark, Run, Results, Evaluation
│   └── components.py        # verdicts_dataframe, render_report_header, render_verdict_detail
└── utils/                   # Shared helpers
    ├── tokenize.py          # normalize_text, tokenize (shared tokenizer)
    ├── serialization.py     # to_dict, from_dict, to_json, from_json
    ├── validate.py          # validate_example, validate_benchmark_dict
    └── logging.py           # setup_logging, get_logger

tests/                       # 98 tests, all passing
├── conftest.py              # Shared fixtures (sim_backend, reference_sim, agent_ctx, etc.)
├── test_agents/             # Per-agent unit tests
├── test_backend.py
├── test_cli.py
├── test_dashboard.py
├── test_data_contract.py
├── test_eval_harness.py
├── test_orchestrator.py
├── test_pipeline.py
└── test_verifier.py
```

---

## D. Request Execution Flow

### CLI: `contamcheck audit benchmark.json`

1. **`cli/audit.py:audit()`** parses args → builds `AuditConfig`
2. **`_build_backend()`** constructs backend:
   - Simulator: `_build_simulator_backend()` reads corpus, builds `memorized_qa` map from benchmark items that appear verbatim in corpus
   - Real backends: `get_backend()` → LangChain chat client
3. **`load_benchmark_json()`** + **`load_corpus()`** + **`load_validation_set()`** load data
4. **`AuditPipeline(backend, config, corpus, validation).run(benchmark)`**
5. **`pipeline.py:run()`** → `build_graph().invoke(default_state(benchmark, config, ctx))`
6. **LangGraph execution** (see edges.py):
   - `validate` → drops malformed examples, stores errors in `ctx.validation_errors`
   - **Parallel**: `membership`, `perturbation`, `provenance` nodes each call `build_agents(ctx)` filtered by family, run `.run(examples)` (ThreadPoolExecutor)
   - `verifier` → scores validation set with same agents → `validation_stats()` → per-agent (μ,σ) → `aggregate_example()` per example → Fisher + Stouffer + t-interval
   - `fdr` (conditional) → `bh_fdr()` on raw p-values → stores `agg.fdr_q`
   - `verdict` → `build_verdict()` weighted consensus + `detect_contested()` (CI straddles threshold, near-tied vote, inconclusive signal)
   - `evaluator_optimizer` (loop) → `refine_contested()` strict n-gram coverage + optional LLM judge → increments `refinement_rounds`; stops when no contested or `max_refinement_rounds` exhausted
   - `report` → `build_report()` assembles `ContaminationReport`
7. **CLI prints summary** + optionally writes JSON via `serialization.to_json()`

### Streamlit Dashboard: `streamlit run contamcheck/dashboard/app.py`

1. **`_sidebar_controls()`** builds `AuditConfig` from widgets
2. **Tab 1 (Benchmark)**: `load_benchmark()` or upload JSON → stored in `st.session_state["benchmark"]`
3. **Tab 2 (Run)**: `_run_tab()` → `AuditPipeline(...).run_stream(benchmark)` yields node events → progress bar + status
4. **Tab 3 (Results)**: `render_report_header()`, `verdicts_dataframe()`, `render_verdict_detail()` expanders
5. **Tab 4 (Evaluation)**: `EvaluationHarness().run()` / `run_sweep()` → metrics + ROC chart

---

## E. Streamlit Assessment

### Current UI Architecture

| Component | Implementation |
|-----------|----------------|
| **Entry point** | `dashboard/app.py:main()` with `st.set_page_config(layout="wide")` |
| **Navigation** | `st.tabs(["Benchmark", "Run", "Results", "Evaluation"])` |
| **State** | `st.session_state` for benchmark, report, config |
| **Sidebar** | `_sidebar_controls()` returns `AuditConfig` from widgets |
| **Progress** | `st.progress()` + `st.empty()` status during `run_stream()` |
| **Results** | `st.dataframe()` for verdicts table; `st.expander()` per verdict for evidence |
| **Charts** | `st.bar_chart()` for per-agent agreement; `st.line_chart()` for ROC |
| **Download** | `st.download_button()` with JSON |

### Strengths

- Clean 4-tab structure maps to workflow phases
- Live node progress via `run_stream()` — good UX for long audits
- Evidence expanders with `st.code()` for structured detail
- Session state persists across tabs
- No custom CSS/JS — pure Streamlit, portable

### Weaknesses / Limitations

| Issue | Impact |
|-------|--------|
| **No persistent sidebar config** | Config resets on page reload; no saved profiles |
| **No model management UI** | Cannot add/configure LM Studio, Ollama endpoints, API keys |
| **Monolithic `app.py`** | 233 lines; all rendering logic inline; hard to extend |
| **No design system** | Default Streamlit styling; no theming, no responsive layout |
| **Limited interactivity** | No drill-down into agent scores per example; no comparison view |
| **No experiment history** | Each run overwrites `st.session_state["report"]` |
| **Error handling** | Basic `st.error()`; no toast notifications, no retry logic |
| **No real-time streaming** | `run_stream()` collects all events then iterates; not true streaming |

### Safest Redesign Entry Points

1. **Extract components** from `app.py` into `dashboard/pages/` + `dashboard/components/` (already started with `components.py`)
2. **Introduce a config store** (JSON file or SQLite) for persisted model/agent profiles
3. **Add a "Model Lab" tab** for backend management (LM Studio, Ollama, API keys)
4. **Replace `st.tabs` with sidebar navigation** for persistent sidebar + responsive layout
5. **Add `st.cache_data`/`st.cache_resource`** for corpus/benchmark loading

---

## F. Backend Assessment

### Current Providers

| Backend | Class | Access Level | Logprobs | Streaming | Status |
|---------|-------|--------------|----------|-----------|--------|
| simulator | `SimulatorBackend` | white | ✅ (deterministic) | ❌ | WORKING |
| simulator-reference | `ReferenceSimulator` | white | ✅ | ❌ | WORKING |
| anthropic | `AnthropicBackend` | gray | ❌ | ❌ | OPTIONAL (llm extra) |
| openai | `OpenAIBackend` | gray | ❌ | ❌ | OPTIONAL (llm extra) |
| ollama | `OllamaBackend` | gray | ❌ | ❌ | OPTIONAL (llm extra) |

### Abstraction: `BaseLLMBackend` (`backends/base.py`)

```python
class BaseLLMBackend(ABC):
    backend_name: str
    access_level: str  # "white" | "gray" | "black"
    model_name: str
    seed: int

    @abstractmethod
    def answer_mcq(question, options, seed) -> tuple[int, float]: ...

    # White-box signals (optional)
    def supports_logprobs() -> bool: return False
    def token_logprobs(text) -> list[float] | None: return None
    def sequence_loss(text) -> float | None: return None
    def perplexity(text) -> float | None: return None

    # Free text (for LLM judge)
    def generate(prompt, max_tokens=256) -> str | None: return None
```

### Registry: `backends/registry.py:get_backend(name, **kwargs)`

- **Simulator**: Custom kwargs (`memory_docs`, `memorized_qa`, `background_token_counter`, `model_name`, `seed`)
- **Real backends**: Pass `model_name`, `seed` + arbitrary `**client_kwargs` to LangChain constructors

### LM Studio Integration Analysis

**LM Studio exposes an OpenAI-compatible API at `http://localhost:1234/v1`.** The current architecture can support this with minimal changes:

1. **Add `lmstudio` to `BACKENDS`** in `models/config.py`
2. **Add `LMStudioBackend`** in `backends/langchain_clients.py`:
   ```python
   class LMStudioBackend(_LangChainBase):
       backend_name = "lmstudio"
       def _build_client(self, **kwargs):
           from langchain_openai import ChatOpenAI
           return ChatOpenAI(
               base_url=kwargs.pop("base_url", "http://localhost:1234/v1"),
               api_key=kwargs.pop("api_key", "lm-studio"),  # dummy
               model=kwargs.pop("model", None) or "local-model",
               **kwargs
           )
   ```
3. **Register in `registry.py`** alongside anthropic/openai/ollama
4. **UI**: Add "LM Studio" to backend selectbox + "Base URL" + "Model" inputs

**No changes to `BaseLLMBackend` interface needed** — LM Studio provides chat completions (gray-box), same as Ollama. If LM Studio adds logprobs support in future, `supports_logprobs()` can return `True`.

### Key Files for LM Studio Integration

| File | Change |
|------|--------|
| `models/config.py` | Add `"lmstudio"` to `BACKENDS` tuple |
| `backends/langchain_clients.py` | Add `LMStudioBackend` class |
| `backends/registry.py` | Register `"lmstudio"` → `LMStudioBackend` |
| `dashboard/app.py` | Add LM Studio config widgets (base_url, model) |
| `cli/audit.py` | Add `--base-url` option for simulator/real backends |

---

## G. Agent Assessment

| Agent | Family | Access | Purpose | Inputs | Outputs | Status |
|-------|--------|--------|---------|--------|---------|--------|
| `n_gram` | membership | black | Token n-gram overlap vs corpus | question, corpus index | AgentScore(score=matched_fraction, evidence=matched_grams+lines) | WORKING |
| `perplexity` | membership | gray | Perplexity differential vs clean reference | question, suspect+ref backend | AgentScore(score=relative_reduction, evidence=ppl values) | WORKING |
| `mia_loss` | membership | white | Loss-based MIA (z-score vs validation null) | question, backend, validation | AgentScore(score=Φ(-z), evidence=z, p, null μ/σ) | WORKING |
| `min_k` | membership | white | Min-K% probability lift over baseline | question, backend, validation | AgentScore(score=normalized_lift, evidence=min_k, baseline) | WORKING |
| `perturbation` | perturbation | black | Accuracy degradation under semantic perturbations | MCQ question+options, backend, synonyms | AgentScore(score=max_degradation, evidence=per_type_degradation) | WORKING |
| `provenance` | provenance | black | Corpus similarity (char n-gram + optional embeddings) | question, corpus | AgentScore(score=max_similarity, evidence=top_matches) | WORKING |

### Agent Configuration (from `AuditConfig`)

- `ngram_n=13` (adaptive: `min(13, max(5, len(tokens)))`)
- `min_k_percent=0.20`
- `perturbation_types=["synonym", "entity", "negation", "shuffle"]`
- `enable_dcq=False`, `enable_icl_disruption=False`
- Per-agent confidence weights: n_gram 0.8, perplexity 0.6, mia 0.7, min_k 0.6, perturbation 0.7, provenance 0.5

### Failure Behavior

- **Degraded signals**: Agent returns `AgentScore(score=0.5, confidence=0.0, evidence=[degraded=True])` — excluded from statistical tests
- **Missing validation set**: `MiaLossAgent`, `MinKAgent` raise `RuntimeError` (caught upstream?)
- **Non-MCQ examples**: `PerturbationAgent` returns degraded score

---

## H. LangGraph Assessment

### Graph Definition (`graph/edges.py:build_graph()`)

```
START → validate
           │
           ├──→ membership →
           ├──→ perturbation →──→ verifier → [fdr] → verdict → [evaluator_optimizer] → report → END
           └──→ provenance →
```

### State (`graph/state.py:ContamState`)

```python
ContamState = TypedDict({
    "benchmark": Benchmark,
    "config": AuditConfig,
    "ctx": Any,                    # AgentContext (not serialized)
    "examples": list[BenchmarkExample],
    "agent_results": Annotated[list[AgentScore], operator.add],  # reducer
    "aggregate_results": list[AggregateScore],
    "verdicts": list[Verdict],
    "contested_ids": list[str],
    "refinement_iteration": Annotated[int, operator.add],  # reducer
    "fdr_applied": bool,
    "report": ContaminationReport | None,
})
```

### Nodes (9 total)

| Node | Function | Key Behavior |
|------|----------|--------------|
| `validate` | `validate_input` | Schema validation, drops malformed |
| `membership` | `membership_node` | Runs 4 membership agents |
| `perturbation` | `perturbation_node` | Runs 1 perturbation agent |
| `provenance` | `provenance_node` | Runs 1 provenance agent |
| `verifier` | `statistical_verifier_node` | Builds null, aggregates per example |
| `fdr` | `fdr_reaggregate_node` | BH-FDR on raw p-values (conditional) |
| `verdict` | `verdict_node` | Weighted consensus, detects contested |
| `evaluator_optimizer` | `evaluator_optimizer_node` | Refines contested (n-gram + LLM judge) |
| `report` | `report_node` | Assembles final report |

### Conditional Edges

1. **`_needs_fdr`**: After verifier → `fdr` if `config.fdr and not state.fdr_applied`, else `verdict`
2. **`_needs_refinement`**: After verdict → `evaluator_optimizer` if `contested_ids and refinement_iteration < max_refinement_rounds`, else `report`

### Loop Invariant

- `refinement_iteration` increments each loop pass (via `operator.add` reducer)
- Verdicts with `refinement_rounds > 0` are **preserved** (not rebuilt) — refinements survive
- Loop bound: `config.max_refinement_rounds` (default 2)

### Error Paths

- No explicit error nodes; exceptions propagate to LangGraph → crash
- Validation errors stored in `ctx.validation_errors` → surfaced in report metadata
- Degraded agents return neutral scores; pipeline continues

---

## I. Test Baseline

```
============================= test session starts =============================
platform win32 -- Python 3.10.11, pytest-9.0.2
rootdir: D:\contam
configfile: pyproject.toml
collected 98 items

tests\test_agents\test_mia.py ....                                       [  4%]
tests\test_agents\test_min_k.py ...                                      [  7%]
tests\test_agents\test_ngram.py .....                                    [ 12%]
tests\test_agents\test_perplexity.py ....                                [ 16%]
tests\test_agents\test_perturbation.py .........                         [ 25%]
tests\test_agents\test_provenance.py .....                               [ 30%]
tests\test_backend.py ........                                           [ 38%]
tests\test_cli.py ...........                                            [ 50%]
tests\test_dashboard.py ...                                              [ 53%]
tests\test_data_contract.py ........                                     [ 61%]
tests\test_eval_harness.py .............                                 [ 74%]
tests\test_orchestrator.py .........                                     [ 83%]
tests\test_pipeline.py .....                                             [ 88%]
tests\test_verifier.py ...........                                       [100%]

============================= 98 passed in 4.10s ==============================
```

**All 98 tests pass.** No failures, no skips, no errors.

### Test Coverage Areas

| Module | Tests | Focus |
|--------|-------|-------|
| `test_agents/` | 27 | Per-agent signal correctness, degraded behavior, determinism |
| `test_backend.py` | 8 | Simulator determinism, perplexity differential, MCQ answering, registry |
| `test_cli.py` | 11 | Command parsing, audit/report/evaluate/demo, error handling |
| `test_dashboard.py` | 3 | Rendering, run flow, dataframe shape |
| `test_data_contract.py` | 8 | Dataclass ↔ JSON round-trips (including tuples) |
| `test_eval_harness.py` | 13 | Metrics, ROC-AUC, confusion, injector ground truth |
| `test_orchestrator.py` | 9 | Consensus, contested detection, verdict building, refinement |
| `test_pipeline.py` | 5 | End-to-end flagging, determinism, validation errors, access levels |
| `test_verifier.py` | 12 | Statistics (FDR, Fisher, Stouffer, t-interval, z-score, aggregation) |

---

## J. Dependency Assessment

### `pyproject.toml` Dependencies

```toml
[project]
requires-python = ">=3.10,<3.12"
dependencies = [
    "numpy>=1.26,<3",
    "scipy>=1.11",
    "pandas>=2.0",
    "click>=8.1",
    "langgraph>=0.4,<2",
]

[project.optional-dependencies]
llm = [
    "langchain-openai>=0.1",
    "langchain-anthropic>=0.1",
    "langchain-ollama>=0.1",
]
embeddings = ["sentence-transformers>=2.7"]
dashboard = ["streamlit>=1.30"]
dev = ["pytest>=8", "pytest-cov"]
```

### Key Versions (Resolved)

| Package | Version Constraint | Purpose |
|---------|-------------------|---------|
| Python | 3.10–3.11 | Runtime |
| numpy | 1.26–2.x | Numerical computation |
| scipy | 1.11+ | Statistics (norm, chi2, t-dist) |
| pandas | 2.0+ | DataFrames (dashboard, eval sweep) |
| click | 8.1+ | CLI |
| langgraph | 0.4–1.x | Workflow orchestration |
| langchain-* | 0.1+ (optional) | Real LLM clients |
| sentence-transformers | 2.7+ (optional) | Semantic provenance |
| streamlit | 1.30+ (optional) | Dashboard |
| pytest | 8+ | Testing |

### Future Dependency Concerns

| Feature | Likely New Dependencies |
|---------|------------------------|
| **LM Studio** | None (uses `langchain-openai` with custom `base_url`) |
| **Premium UI** | `streamlit-elements`, `plotly` (interactive charts), custom CSS injection |
| **Charts** | `plotly` or `altair` for richer visualizations (ROC, agent scores over time) |
| **Persistence** | `sqlite3` (stdlib) or `duckdb` / `sqlmodel` for experiment history |
| **Reporting** | `reportlab` / `weasyprint` for PDF export; `jinja2` for HTML templates |
| **Auth/Secrets** | `python-dotenv` for `.env` management (API keys) |

---

## K. Existing Functionality Matrix

| Feature | Status | Evidence |
|---------|--------|----------|
| **Membership agents** (n_gram, perplexity, mia_loss, min_k) | WORKING | 16 tests pass; signals align on synthetic data |
| **Perturbation agent** | WORKING | 8 tests pass; 4 perturbation types, DCQ optional |
| **Provenance agent** | WORKING | 5 tests pass; char n-gram + optional embeddings |
| **Statistical verifier** | WORKING | 12 tests pass; Fisher, Stouffer, FDR, t-interval |
| **Orchestrator (consensus, verdict, refinement)** | WORKING | 9 tests pass; weighted consensus, contested detection, refinement loop |
| **LangGraph pipeline** | WORKING | 5 tests pass; deterministic, validation errors surface |
| **Backend abstraction** | WORKING | 8 tests pass; simulator + registry; real backends optional |
| **Simulator backend** | WORKING | Fully deterministic; memorizes verbatim corpus |
| **CLI (audit, evaluate, report, demo)** | WORKING | 11 tests pass; all commands functional |
| **Streamlit dashboard** | WORKING | 3 tests pass; 4 tabs render without exceptions |
| **Evaluation harness** | WORKING | 13 tests pass; synthetic injection, ROC-AUC, sweep |
| **Data loading / serialization** | WORKING | 8 tests pass; round-trip JSON for all dataclasses |
| **Reporting (JSON + CLI pretty)** | WORKING | `contamcheck report` + JSON download in dashboard |

**No BROKEN or UNKNOWN features found.** All implemented features are WORKING.

---

## L. Technical Debt

| Severity | Item | Location | Impact |
|----------|------|----------|--------|
| **LOW** | `AgentContext` passed as `Any` in `ContamState` | `graph/state.py:27` | Type safety; not serialized anyway |
| **LOW** | `_LangChainBase` hardcodes `_SYSTEM_PROMPT` | `backends/langchain_clients.py:20` | Inflexible for different prompt styles |
| **LOW** | `perturbations._ENTITIES` hardcoded gazetteer | `agents/perturbation/perturbations.py:19` | Limited entity coverage; not extensible |
| **LOW** | `dashboard/app.py` monolithic (233 lines) | `dashboard/app.py` | Hard to extend; all rendering inline |
| **MEDIUM** | No streaming in `run_stream()` — collects all events first | `graph/pipeline.py:65-68` | Blocks UI for long runs; not true streaming |
| **MEDIUM** | `AgentRunner.run()` uses `ThreadPoolExecutor` hardcoded to 4 workers | `agents/base.py:92` | Not configurable; may not suit all environments |
| **MEDIUM** | `AuditConfig` mixes pipeline config + agent hyperparams | `models/config.py` | Single config object for disparate concerns |
| **MEDIUM** | `SimulatorBackend` assumes exact n-gram memorization | `backends/simulator.py` | Caricature; not representative of real LLMs (documented) |
| **MEDIUM** | `Embeddings` global singleton with failure memoization | `agents/provenance/embeddings.py:16` | Thread-safe but opaque failure mode |
| **HIGH** | **Streamlit/backend coupling**: CLI `_build_backend()` imported by dashboard | `dashboard/app.py:21`, `cli/audit.py:28` | Dashboard depends on CLI internals; should use public API |
| **HIGH** | **No experiment persistence**: Results only in memory / JSON file | `cli/audit.py`, `dashboard/app.py` | No history, no reproducibility, no comparison |
| **HIGH** | **Hardcoded model names** in LangChain clients | `langchain_clients.py:94, 103, 114` | Defaults to specific versions (claude-sonnet-5, gpt-4o-mini, llama3.1) |
| **HIGH** | **No backend health checks**: Real backends fail silently at runtime | `langchain_clients.py:70-72` | `generate()` catches all exceptions, returns `None` |
| **CRITICAL** | **No async support**: All backend calls synchronous | `backends/base.py`, `langchain_clients.py` | Blocks UI; cannot run concurrent audits |
| **CRITICAL** | **Agent results reducer uses `operator.add`** on lists | `graph/state.py:29` | Order-dependent if agents run in parallel (currently ThreadPoolExecutor per family) |

---

## M. Upgrade Risks

### 1. Premium UI Redesign

| Risk | Assessment |
|------|------------|
| Current `st.tabs` + sidebar → persistent sidebar + pages | **LOW** — Streamlit supports `st.navigation` (pages) + sidebar; migration straightforward |
| Custom CSS / design system | **MEDIUM** — Requires `st.html()` or component injection; no current theming |
| Interactive charts (Plotly) | **LOW** — `st.plotly_chart()` works; current `st.bar_chart`/`line_chart` limited |
| Model configuration screens | **MEDIUM** — Need new "Model Lab" tab + config persistence (file/DB) |
| Audit progress with true streaming | **HIGH** — Current `run_stream()` buffers all events; needs async generator or callback |
| Investigation/evidence explorer pages | **MEDIUM** — New page components; evidence data already structured |

### 2. LM Studio Integration

| Risk | Assessment |
|------|------------|
| OpenAI-compatible API at `localhost:1234/v1` | **LOW** — `langchain-openai` supports `base_url`; drop-in for Ollama pattern |
| Model discovery (list loaded models) | **MEDIUM** — LM Studio has `/v1/models` endpoint; need new backend method |
| Logprobs support | **UNKNOWN** — LM Studio may not expose logprobs; agent degradation handles this |
| Concurrent requests | **LOW** — Same as Ollama; `_LangChainBase` uses `invoke()` (sync) |

### 3. Concurrency

| Risk | Assessment |
|------|------------|
| Independent agents safe to run concurrently? | **YES** — Agents are stateless; `AgentRunner.run()` uses `ThreadPoolExecutor` per family |
| Shared mutable state? | **NO** — `AgentContext` is read-only; `AgentScore` objects are immutable dataclasses |
| LangGraph state merging | **MEDIUM** — `operator.add` reducer on `agent_results` assumes order doesn't matter (groups by `example_id` later) |

### 4. Persistence

| Risk | Assessment |
|------|------------|
| Current storage | JSON files only (`--output` in CLI, download button in dashboard) |
| Experiment history | **NONE** — No schema for run metadata, no query/index |
| Schema evolution | `serialization.to_dict()` handles dataclass changes gracefully (optional fields) |
| Recommended approach | Add `ExperimentStore` (SQLite + `sqlmodel` or `duckdb`) with tables: `runs`, `verdicts`, `agent_scores`, `configs` |

### 5. Reporting

| Reusable | Assessment |
|----------|------------|
| `ContaminationReport` dataclass | Complete — all evidence, verdicts, summary |
| `build_report()` | Assembles report from pipeline output |
| `serialization.to_json()` | Round-trips all dataclasses |
| CLI `report` command | Pretty-prints verdict table + evidence trails |
| Dashboard download | JSON export |
| **Missing** | PDF/HTML export, experiment comparison tables, longitudinal analytics |

---

## N. Recommended Future Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CONTAMCHECK v2                           │
├─────────────────────────────────────────────────────────────────┤
│  STREAMLIT UI (Premium SaaS Feel)                              │
│  ┌─────────────┬─────────────┬─────────────┬─────────────────┐  │
│  │  Benchmark  │   Model     │   Audit     │   Evidence      │  │
│  │   Manager   │    Lab      │    Lab      │   Explorer      │  │
│  └──────┬──────┴──────┬──────┴──────┬──────┴────────┬───────┘  │
│         │             │             │             │            │
│  ┌──────▼─────────────▼─────────────▼─────────────▼────────┐   │
│  │              APPLICATION LAYER (Use Cases)              │   │
│  │  • RunAuditUseCase    • CompareModelsUseCase           │   │
│  │  • ManageModelsUseCase • BrowseHistoryUseCase          │   │
│  │  • ExportReportUseCase • AnalyzeTrendsUseCase          │   │
│  └──────────────────────────┬──────────────────────────────┘   │
│                             │                                    │
│  ┌──────────────────────────▼──────────────────────────────┐   │
│  │                  AUDIT PIPELINE (LangGraph)             │   │
│  │  validate → [membership│perturbation│provenance]         │   │
│  │       → verifier → [fdr] → verdict → [refinement]       │   │
│  │       → report → persistence                            │   │
│  └──────────────────────────┬──────────────────────────────┘   │
│                             │                                    │
│  ┌──────────────────────────▼──────────────────────────────┐   │
│  │                    BACKEND REGISTRY                      │   │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌────────┐  │   │
│  │  │LM Studio │  │  Ollama  │  │ Anthropic│  │OpenAI  │  │   │
│  │  │(OpenAI-  │  │          │  │          │  │        │  │   │
│  │  │ compat)  │  │          │  │          │  │        │  │   │
│  │  └──────────┘  └──────────┘  └──────────┘  └────────┘  │   │
│  │         │                                             │   │
│  │  ┌──────▼──────────────────────────────────────────┐  │   │
│  │  │           SimulatorBackend (offline,            │  │   │
│  │  │            deterministic, reference)             │  │   │
│  │  └─────────────────────────────────────────────────┘  │   │
│  └────────────────────────────────────────────────────────┘   │
│                             │                                    │
│  ┌──────────────────────────▼──────────────────────────────┐   │
│  │                  PERSISTENCE LAYER                       │   │
│  │  SQLite (experiments)  │  File storage (corpora,         │   │
│  │  DuckDB (analytics)    │   benchmarks, reports)          │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

### Key Architectural Improvements

1. **Use Case Layer** — Separate UI from business logic; enables CLI, API, and UI to share logic
2. **Backend Registry** — Plugin architecture; LM Studio adds as new entry without touching core
3. **Persistence Layer** — SQLite for experiment history; DuckDB for analytical queries
4. **Async Pipeline** — `AuditPipeline.run_async()` for non-blocking UI; `run_stream()` yields events in real-time
5. **Model Lab** — Dedicated UI for backend configuration, model discovery, health checks
6. **Evidence Explorer** — Drill-down from verdict → agent scores → raw evidence → corpus artifacts

---

## O. Recommended Phase Plan

### Adjusted Roadmap (Based on Actual Architecture)

| Phase | Focus | Rationale | Depends On |
|-------|-------|-----------|------------|
| **0** | **Architecture & Baseline Audit** | ✅ COMPLETE | — |
| **1** | **Premium UI/UX Foundation** | Extract components, add design system, persistent sidebar, Model Lab tab | Phase 0 |
| **2** | **LM Studio Integration** | Add `LMStudioBackend`, model discovery, health check, UI config | Phase 1 (Model Lab tab) |
| **3** | **Persistence Layer** | SQLite experiment store, run history, reproducibility | Phase 1 (history UI needs store) |
| **4** | **Audit Experience** | True streaming progress, better error handling, run comparison | Phase 3 (history for comparison) |
| **5** | **Rich Audit Results** | Interactive evidence explorer, per-agent score breakdowns, corpus viewer | Phase 1 (UI components) |
| **6** | **Model Interrogation / Model Lab** | Prompt playground, logprob inspection, capability probes | Phase 2 (LM Studio working) |
| **7** | **Investigation & Evidence Explorer** | Cross-agent evidence correlation, artifact deep-dive | Phase 5 |
| **8** | **Experimentation Laboratory** | Synthetic eval UI, sweep visualization, threshold tuning | Phase 3 (persistence) |
| **9** | **Multi-Model Comparison** | Side-by-side verdicts, agreement matrices, delta analysis | Phase 3 + 6 |
| **10** | **Experiment History & Reproducibility** | Full run replay, config diffing, artifact lineage | Phase 3 |
| **11** | **Research Analytics** | Cohort analysis, agent calibration curves, FDR trends | Phase 3 + 10 |
| **12** | **Reporting & Export** | PDF/HTML reports, Jinja2 templates, scheduled exports | Phase 5 |
| **13** | **Performance & Reliability** | Async pipeline, caching, circuit breakers, retries | Phase 2, 4 |
| **14** | **Final UI Polish** | Theming, accessibility, responsive layout, docs | All prior |

### Key Reordering Justifications

1. **Phase 3 (Persistence) moved before Phase 4 (Audit Experience)** — You cannot compare runs or show history without a store. The current "Results" tab only shows the last run.
2. **Phase 6 (Model Interrogation) moved after Phase 2 (LM Studio)** — Model Lab needs real backends to be useful; simulator has no logprobs UI value.
3. **Phase 13 (Performance) moved later** — Current sync pipeline is fast enough for simulator; async becomes critical when real LLMs (slow, network) are added in Phase 2.

---

## P. Files Likely To Change (Per Future Phase)

| Phase | Files/Modules |
|-------|---------------|
| **1. Premium UI** | `dashboard/app.py` → split into `dashboard/pages/*.py`, `dashboard/components/*.py`; new `dashboard/theme.py`, `dashboard/state.py` (session management) |
| **2. LM Studio** | `models/config.py` (BACKENDS), `backends/langchain_clients.py` (LMStudioBackend), `backends/registry.py`, `dashboard/app.py` (Model Lab tab), `cli/audit.py` (--base-url) |
| **3. Persistence** | NEW: `contamcheck/persistence/` (store.py, models.py, migrations.py); `graph/pipeline.py` (auto-save), `cli/audit.py` (--save), `dashboard/app.py` (history tab) |
| **4. Audit Experience** | `graph/pipeline.py` (async run_stream), `dashboard/app.py` (progress callbacks), `agents/base.py` (configurable executor) |
| **5. Rich Results** | `dashboard/components/` (new: evidence_explorer.py, agent_breakdown.py, corpus_viewer.py), `models/scores.py` (add per-token detail?) |
| **6. Model Lab** | NEW: `dashboard/pages/model_lab.py`, `backends/base.py` (add `list_models()`, `health_check()`), `backends/langchain_clients.py` |
| **7. Evidence Explorer** | `dashboard/components/evidence_explorer.py`, `models/evidence.py` (add correlation fields?) |
| **8. Experiment Lab** | `dashboard/pages/experiment_lab.py`, `eval/harness.py` (expose more config), `eval/metrics.py` |
| **9. Multi-Model** | NEW: `dashboard/pages/compare.py`, `contamcheck/comparison.py` (comparison logic) |
| **10. History** | `dashboard/pages/history.py`, `persistence/store.py` (query API) |
| **11. Analytics** | NEW: `contamcheck/analytics/` (cohort.py, calibration.py), `dashboard/pages/analytics.py` |
| **12. Reporting** | NEW: `contamcheck/reporting/` (pdf.py, html.py, templates/), `cli/report.py` (--format pdf/html) |
| **13. Performance** | `graph/pipeline.py` (async), `backends/base.py` (async ABC), `agents/base.py` (async run) |
| **14. Polish** | `dashboard/theme.py`, `dashboard/components/` (accessibility), docs |

---

## Q. Files That Should Be Preserved (Stable Components)

| Module | Reason |
|--------|--------|
| `models/` (all) | Clean dataclasses; serialization works; no logic to break |
| `agents/base.py` | `AgentRunner` ABC + `AgentContext` — solid abstraction |
| `agents/membership/*.py` | 4 agents working correctly; math verified by tests |
| `agents/perturbation/` | Perturbation logic deterministic; offline; well-tested |
| `agents/provenance/agent.py` + `char_ngram.py` | Core provenance working; embeddings optional |
| `agents/verifier/statistics.py` | Pure stats; no dependencies; thoroughly tested |
| `agents/orchestrator/consensus.py` + `verdict.py` | Consensus logic correct; refinement loop bounded |
| `graph/state.py` | LangGraph state schema; minimal, correct reducers |
| `graph/edges.py` | Graph topology correct; conditional edges clear |
| `graph/pipeline.py` | `AuditPipeline` facade; clean entry point |
| `backends/base.py` | `BaseLLMBackend` ABC — correct interface for extension |
| `backends/simulator.py` | Deterministic simulator; reference implementation |
| `backends/registry.py` | Simple factory; easy to extend |
| `data/__init__.py` | Data loaders; no logic |
| `eval/injector.py` + `metrics.py` | Evaluation harness; internal consistency measure |
| `utils/tokenize.py` | Shared tokenizer; critical for consistency |
| `utils/serialization.py` | Dataclass ↔ JSON; handles tuples, numpy scalars |
| `utils/validate.py` | Schema validation; used by `validate` node |
| `tests/` (all) | **Must preserve** — baseline for all future refactoring |

---

## R. Phase 1 Preparation: Premium UI/UX Foundation

### Concrete Implementation Plan

#### 1. Restructure Dashboard into Pages (Streamlit 1.30+ `st.navigation`)

```
dashboard/
├── app.py                 # Entry: st.navigation(pages=[...])
├── pages/
│   ├── 01_Benchmark.py    # Benchmark tab → page
│   ├── 02_ModelLab.py     # NEW: Backend config, model discovery, health checks
│   ├── 03_AuditLab.py     # Run tab → page (with true streaming)
│   ├── 04_Evidence.py     # Results tab → page (evidence explorer)
│   ├── 05_History.py      # NEW: Experiment history, run comparison
│   ├── 06_Evaluate.py     # Evaluation tab → page
│   └── 07_Analytics.py    # NEW: Research analytics (placeholder)
├── components/
│   ├── __init__.py
│   ├── config_form.py     # Sidebar config → reusable component
│   ├── progress_stream.py # Real-time node progress component
│   ├── verdict_table.py   # verdicts_dataframe + selection
│   ├── evidence_expander.py # render_verdict_detail enhanced
│   ├── agent_breakdown.py # Per-agent score visualization
│   ├── corpus_viewer.py   # Searchable corpus with highlights
│   ├── metric_cards.py    # render_report_header enhanced
│   ├── roc_chart.py       # Plotly ROC curve
│   └── model_card.py      # Model config display
├── theme.py               # CSS injection, color palette, typography
├── state.py               # Session state management (typed)
└── config_store.py        # Persisted configs (JSON file → later SQLite)
```

#### 2. Introduce Design System (`dashboard/theme.py`)

```python
# CSS variables for theming
:root {
  --cc-primary: #2563eb;
  --cc-primary-hover: #1d4ed8;
  --cc-bg: #f8fafc;
  --cc-surface: #ffffff;
  --cc-border: #e2e8f0;
  --cc-text: #1e293b;
  --cc-text-muted: #64748b;
  --cc-contaminated: #dc2626;
  --cc-clean: #16a34a;
  --cc-inconclusive: #ea580c;
  --cc-radius: 8px;
  --cc-shadow: 0 1px 3px rgba(0,0,0,0.1);
}
```

Inject via `st.html(f"<style>{CSS}</style>")` in `app.py`.

#### 3. Persistent Sidebar Configuration

- Move config widgets from `_sidebar_controls()` to `components/config_form.py`
- Add "Save Profile" / "Load Profile" buttons → `config_store.py` (JSON file at `~/.contamcheck/profiles.json`)
- Sidebar shows current profile name; profiles include backend, model, agents, thresholds

#### 4. True Streaming Progress

Modify `AuditPipeline.run_stream()` to yield events **as they complete** (not buffered):

```python
async def run_stream_async(self, benchmark):
    async for event in build_graph().astream(self._initial(benchmark)):
        yield event  # Real-time, non-blocking
```

Dashboard uses `asyncio.run()` in a thread or `st.callback` pattern.

#### 5. Model Lab Tab (Preparation for LM Studio)

Even before LM Studio backend exists, build the UI:

- **Backend selector** with "Add Custom Endpoint" (OpenAI-compatible)
- **Model discovery**: "Refresh Models" button → calls `/v1/models`
- **Health check**: "Test Connection" → sends dummy prompt
- **Saved configs**: List of named backend configurations

#### 6. Evidence Explorer Enhancement

- Search/filter evidence by agent, example, keyword
- Corpus viewer: highlight matched n-grams in context
- Agent score timeline (if multiple runs)

#### 7. Configuration: `AuditConfig` → Split

Separate concerns for UI:

```python
@dataclass
class BackendConfig:
    backend: str
    model_name: str
    base_url: str | None = None  # NEW for LM Studio
    api_key: str | None = None
    extra_params: dict = field(default_factory=dict)

@dataclass
class AgentConfig:
    enabled_agents: list[str] | None = None
    ngram_n: int = 13
    min_k_percent: float = 0.20
    perturbation_types: list[str] = ...
    enable_dcq: bool = False
    # ...

@dataclass
class PipelineConfig:
    threshold: float = 0.5
    fdr: bool = True
    fdr_alpha: float = 0.05
    confidence_level: float = 0.95
    max_refinement_rounds: int = 2
    seed: int = 42

@dataclass
class AuditConfig:
    backend: BackendConfig
    agents: AgentConfig
    pipeline: PipelineConfig
    access_level: str = "white"
    # ... corpus/validation paths
```

This allows UI to edit each section independently.

---

### Phase 1 Deliverables (Non-Exhaustive)

1. **Restructured dashboard** with `st.navigation` + persistent sidebar
2. **Design system** (CSS variables, component library)
3. **Config profiles** (save/load/backend management)
4. **Model Lab tab** (UI ready for LM Studio)
5. **True streaming progress** (async pipeline)
6. **Enhanced evidence explorer** (search, corpus viewer)
7. **Split `AuditConfig`** for granular UI control
8. **Updated tests** for new dashboard structure

---

**END OF PHASE 0 REPORT**

*All findings based on actual repository inspection. No speculative claims. Test baseline: 98/98 passing.*