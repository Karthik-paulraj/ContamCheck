"""``contamcheck audit BENCHMARK.json`` — run a contamination audit."""

from __future__ import annotations

import click

from contamcheck.agents import resolve_agent_names
from contamcheck.backends.registry import get_backend
from contamcheck.data import load_benchmark_json, load_corpus, load_validation_set
from contamcheck.graph.pipeline import AuditPipeline
from contamcheck.models.benchmark import Benchmark
from contamcheck.models.config import AuditConfig
from contamcheck.utils.logging import get_logger, setup_logging
from contamcheck.utils.serialization import to_json
from contamcheck.utils.tokenize import normalize_text

logger = get_logger("cli.audit")


def _parse_agents(raw: str | None) -> list[str] | None:
    """Comma-separated allowlist -> list, or ``None`` (access-level default)."""
    if not raw:
        return None
    names = [a.strip() for a in raw.split(",") if a.strip()]
    return names or None


def _build_simulator_backend(
    corpus: list[str],
    benchmark: Benchmark,
    seed: int,
    model_name: str,
    memorize: str,
):
    """A simulator whose memory is the user's corpus.

    ``memorize`` mirrors :attr:`AuditConfig.simulator_memorize`: when a
    benchmark question appears verbatim in the corpus, the simulator is taught
    its answer key (only for examples stamped contaminated, all examples, or
    none) so MCQ-perturbation signals behave as they would for a genuinely
    contaminated model.
    """
    from contamcheck.backends.simulator import SimulatorBackend

    backend = SimulatorBackend(
        memory_docs=corpus,
        model_name=model_name or "contamcheck-simulator",
        seed=seed,
    )
    if memorize == "none":
        return backend
    for ex in benchmark.examples:
        if memorize == "contaminated" and ex.contaminated_ground_truth is not True:
            continue
        if ex.correct_index() is None or not backend.is_verbatim(ex.question):
            continue
        backend.memorized_qa[normalize_text(ex.question)] = ex.correct_index()
    return backend


def _build_backend(
    name: str,
    model_name: str,
    seed: int,
    corpus: list[str],
    benchmark: Benchmark,
    memorize: str,
):
    if name != "simulator":
        return get_backend(name, model_name=model_name or "", seed=seed)
    return _build_simulator_backend(corpus, benchmark, seed, model_name, memorize)


@click.command()
@click.argument("benchmark_path", type=click.Path(exists=True, dir_okay=False))
@click.option(
    "--backend",
    type=click.Choice(["simulator", "anthropic", "openai", "ollama"]),
    default="simulator",
    show_default=True,
    help="Backend the 'suspect model' is scored with.",
)
@click.option("--model", "model_name", default=None, help="Model name (real backends).")
@click.option(
    "--access",
    "access_level",
    type=click.Choice(["white", "gray", "black"]),
    default="white",
    show_default=True,
    help="Access level driving the default agent allowlist.",
)
@click.option(
    "--agents",
    default=None,
    help="Comma-separated agent allowlist (e.g. n_gram,perplexity,min_k).",
)
@click.option(
    "--corpus",
    type=click.Path(exists=True, dir_okay=False),
    default=None,
    help="Training-corpus file (one document per line); bundled by default.",
)
@click.option(
    "--validation",
    type=click.Path(exists=True, dir_okay=False),
    default=None,
    help="Known-clean validation questions; bundled by default.",
)
@click.option("--no-fdr", is_flag=True, default=False, help="Disable BH-FDR control.")
@click.option("--threshold", type=click.FloatRange(0.0, 1.0), default=0.5, show_default=True)
@click.option("--seed", type=int, default=42, show_default=True)
@click.option(
    "--memorize",
    type=click.Choice(["contaminated", "all", "none"]),
    default="contaminated",
    show_default=True,
    help="Which benchmark answers the simulator memorizes (simulator backend).",
)
@click.option("--output", type=click.Path(dir_okay=False), default=None,
              help="Write the full report as JSON here.")
@click.option("--verbose", is_flag=True, default=False, help="Show INFO-level logging.")
def audit(
    benchmark_path: str,
    backend: str,
    model_name: str | None,
    access_level: str,
    agents: str | None,
    corpus: str | None,
    validation: str | None,
    no_fdr: bool,
    threshold: float,
    seed: int,
    memorize: str,
    output: str | None,
    verbose: bool,
) -> None:
    """Audit a benchmark against a model's training corpus."""
    setup_logging(verbose)
    benchmark = load_benchmark_json(benchmark_path)
    corpus_docs = load_corpus(corpus)
    validation_set = load_validation_set(validation)

    config = AuditConfig(
        backend=backend,
        model_name=model_name or ("contamcheck-simulator" if backend == "simulator" else ""),
        access_level=access_level,
        agents=_parse_agents(agents),
        corpus_path=corpus,
        validation_path=validation,
        fdr=not no_fdr,
        threshold=threshold,
        seed=seed,
        simulator_memorize=memorize,
    )

    backend_obj = _build_backend(
        backend, model_name or "", seed, corpus_docs, benchmark, memorize
    )
    logger.info("auditing %s with %d examples (%s access)",
                benchmark.name, len(benchmark.examples), access_level)
    if config.agents:
        logger.info("agents: %s", ", ".join(config.agents))
    else:
        logger.info("agents: %s", ", ".join(resolve_agent_names(config)))

    report = AuditPipeline(
        backend=backend_obj, config=config, corpus=corpus_docs, validation=validation_set
    ).run(benchmark)

    click.echo(f"Benchmark       : {report.benchmark_name}")
    click.echo(f"Model           : {report.model_name} ({report.backend})")
    click.echo(f"Examples        : {report.total_examples}")
    click.echo(f"Flagged         : {report.flagged_count} "
               f"({report.summary.contamination_rate:.1%})")
    click.echo(f"Contested       : {report.summary.contested_count}")
    click.echo(f"Agreement       : " + ", ".join(
        f"{k}={v:.2f}" for k, v in sorted(report.summary.per_agent_agreement.items())
    ) or "n/a")
    click.echo(f"Mean aggregate z: {report.summary.aggregate_z_mean:.3f}")
    click.echo(f"Flagged ids     : {', '.join(sorted(report.summary.flagged_ids)) or '-'}")

    if output:
        with open(output, "w", encoding="utf-8") as fh:
            fh.write(to_json(report, indent=2))
        click.echo(f"Report written  : {output}")
