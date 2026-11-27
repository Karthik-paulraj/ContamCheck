# ContamCheck

**A multi-agent framework for LLM benchmark contamination detection.**

ContamCheck audits a benchmark against a model's training corpus to detect
*contamination* — test examples that leaked into the training data and inflated
the model's reported performance. It implements the architecture from
Karthik P & Aravindh S, *"ContamCheck: A Multi-Agent Framework for Benchmark
Contamination Detection in Language Models"*.

Five agent families cooperate over a LangGraph workflow:

| Family | Signals |
|---|---|
| **Membership inference** | exact n-gram overlap, perplexity differential vs a clean reference, loss-based MIA, Min-K% |
| **Perturbation** | paraphrase / entity-swap / negation / option-shuffle degradation in accuracy |
| **Provenance** | character n-gram + (optional) embedding similarity against the corpus |
| **Statistical verifier** | one-sided z-tests, Fisher + weighted-Stouffer combination, Benjamini–Hochberg FDR, t-confidence intervals |
| **Orchestrator** | weighted consensus, conflict detection, bounded evaluator-optimizer refinement, interpretable reports |

The default **simulator backend** is a deterministic, offline model that
"memorizes" its training corpus — so the whole framework runs with **no API key,
no model downloads, and no network**. Real LLM clients (Anthropic / OpenAI /
Ollama) are opt-in extras.

> **What this measures.** The evaluation harness scores *internal consistency*:
> it injects known contamination into a synthetic corpus and checks the pipeline
> recovers it. It does **not** measure real-world contamination of a production
> model. The simulator is a caricature (pure memorizer vs uniform background)
> built to make every agent's signal point the same way; the confidence
> intervals, contested-verdict pathway, and LLM-judge slot are the documented
> upgrade path to real backends.

---

## Install

```bash
cd ContamCheck
python -m pip install -e ".[dev]"        # core + pytest
python -m pip install -e ".[dashboard]"  # + streamlit (for the web UI)
```

Optional extras: `.[llm]` (real model clients), `.[embeddings]` (sentence
transformers for semantic provenance; the framework falls back to character
n-grams when it is absent).

## Quick start

```bash
# Canned end-to-end: audit the bundled sample benchmark + mini evaluation
contamcheck demo

# Audit a benchmark against the bundled fake training corpus
contamcheck audit contamcheck/data/benchmarks/mmlu_style_sample.json \
    --backend simulator --model DemoModel --output report.json

# Pretty-print the report (verdicts + evidence trails)
contamcheck report report.json

# Score the framework on synthetic injected contamination
contamcheck evaluate --examples 20 --contamination 0.5
contamcheck evaluate --sweep --fractions 0.1,0.3,0.5 --seeds 1,2,3

# Web dashboard
streamlit run contamcheck/dashboard/app.py
```

The bundled sample is designed so the pipeline finds exactly the **5
contaminated examples** (`geo_q01, hist_q02, phy_q03, bio_q04, cs_q05`) with
aggregate probability ≈ 0.95 and the 19 clean examples ≈ 0.1–0.3, with a clean
ROC-AUC of 1.0 on the synthetic eval.

## Commands

### `contamcheck audit BENCHMARK.json`

| Option | Default | Meaning |
|---|---|---|
| `--backend` | `simulator` | `simulator` \| `anthropic` \| `openai` \| `ollama` |
| `--model` | — | model name for real backends |
| `--access` | `white` | `white` \| `gray` \| `black` — drives the default agent allowlist |
| `--agents` | — | comma-separated allowlist override (e.g. `n_gram,perplexity`) |
| `--corpus` | bundled | training-corpus file, one document per line |
| `--validation` | bundled | known-clean questions for the verifier's null |
| `--no-fdr` | off | disable Benjamini–Hochberg FDR control |
| `--threshold` | `0.5` | aggregate-probability flag threshold |
| `--memorize` | `contaminated` | which answers the simulator memorizes (`contaminated` \| `all` \| `none`) |
| `--seed` | `42` | determinism seed |
| `--output` | — | write the full report JSON here |

### `contamcheck evaluate`

Runs the pipeline against *synthetic* injected contamination and reports
precision / recall / FDR / ROC-AUC / per-agent agreement. Use `--sweep` to
cross contamination fractions × seeds into a table.

### `contamcheck report report.json`

Human-readable verdict table + evidence trails (`--full`), or the raw JSON
(`--json`).

### `contamcheck demo`

Runs the bundled sample audit and a mini evaluation — the fastest way to see
the framework work.

## Web dashboard

`streamlit run contamcheck/dashboard/app.py` — four tabs:

1. **Benchmark** — pick or upload a benchmark and inspect it.
2. **Run** — configure backend / access / agents and run with live node progress.
3. **Results** — metric cards, per-agent agreement, verdicts table, and full
   evidence trails per example.
4. **Evaluation** — single-run or sweep scoring against injected contamination,
   with an ROC curve.

## Architecture

```
START → validate → (membership | perturbation | provenance)  ← parallel fan-out
                       └──────────────┬────────────────┘
                                      ▼
                              verifier (z/p, Fisher+Stouffer)
                                      │
                              [fdr] → verdict ──(contested & rounds left?)─→ evaluator_optimizer
                                      │                                        │ (loop)
                                      ▼                                        ▼
                                    report ◄───────────────────────────────────┘
```

- **`validate`** drops malformed examples, loads the corpus / validation /
  synonyms / backend into a shared context.
- Three agent-family branches run in **parallel** over the examples
  (`ThreadPoolExecutor`), appending `AgentScore`s via a LangGraph reducer.
- The **statistical verifier** z-scores each agent's signal against the
  *known-clean* validation null, then combines one-sided p-values (Fisher) and
  confidence-weighted z-scores (Stouffer) into an aggregate probability with a
  t-confidence interval.
- **BH-FDR** controls multiplicity across examples before verdicts are drawn.
- The **orchestrator** produces weighted-consensus verdicts; contested examples
  (inconclusive signal, CI straddling the threshold, near-tied vote) go through
  the **evaluator-optimizer** loop, which applies stricter n-gram rulings and an
  optional LLM judge, and marks examples honestly inconclusive once the round
  budget is spent.

Everything in `graph/` is the only LangGraph-touching code; agents, verifier,
and orchestrator are plain Python so their math is independently unit-testable.

## Scoring

Scores are normalized to `[0, 1]` (higher = more contaminated):

- n-gram → matched n-gram coverage
- perplexity → `clip((ppl_reference − ppl_suspect) / ppl_reference, 0, 1)`
- loss MIA → `Φ(−z)` vs the validation null
- Min-K% → bottom-K token-probability lift over baseline
- perturbation → `max` accuracy degradation across enabled perturbation types
- provenance → max corpus similarity

Per-agent confidence weights: n_gram 0.8, perplexity 0.6, mia 0.7, min_k 0.6,
perturbation 0.7, provenance 0.5.

## Data model

Pure dataclasses (no pydantic), JSON round-tripped by
`contamcheck/utils/serialization.py`: `BenchmarkExample` → `Benchmark` →
`AgentScore` → `AggregateScore` → `Verdict` → `ContaminationReport` /
`ReportSummary`. `Evidence` records each agent's *why* (description, structured
detail, corpus artifact reference, degraded flag).

## Testing

```bash
pytest                 # 98 tests: backend determinism, agents, verifier,
                       # orchestrator, pipeline, eval harness, CLI, dashboard
```

The backend determinism tests are the linchpin — the simulator is fully
deterministic given a seed, so every pipeline run is reproducible.

## Layout

```
contamcheck/
  data/          bundled benchmark, fake training corpus, validation, synonyms
  models/        dataclasses (benchmark, scores, verdict, report, config, …)
  backends/      BaseLLMBackend, SimulatorBackend (+ Reference), client registry
  agents/        membership | perturbation | provenance | verifier | orchestrator
  graph/         LangGraph state, 9 nodes, edges, AuditPipeline facade
  eval/          synthetic injector, metrics (numpy-only ROC), harness
  cli/           audit / evaluate / report / demo (click)
  dashboard/     streamlit app (4 tabs) + shared renderers
  utils/         tokenize, serialization, validation, logging
tests/           per-agent unit tests + pipeline / eval / CLI / dashboard
```

## Honest limitations

- The simulator is a **caricature**: exact n-gram memory + uniform background.
  Real models memorize differently, so absolute numbers here should not be read
  as production recall/precision.
- Synthetic ground truth measures **internal consistency**, not real-world
  contamination.
- Embeddings and real LLM clients are optional; without them provenance falls
  back to character n-grams and the evaluator-optimizer has no LLM judge.

## License

MIT (see authors in `pyproject.toml`).
