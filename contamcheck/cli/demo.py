"""``contamcheck demo`` — canned end-to-end audit + mini evaluation."""

from __future__ import annotations

import click

from contamcheck.cli.audit import _build_backend
from contamcheck.cli.report import _print_report
from contamcheck.data import load_benchmark, load_corpus, load_validation_set
from contamcheck.eval.harness import EvaluationHarness, summarize
from contamcheck.graph.pipeline import AuditPipeline
from contamcheck.models.config import AuditConfig
from contamcheck.utils.logging import setup_logging


@click.command()
@click.option("--verbose", is_flag=True, default=False)
def demo(verbose: bool) -> None:
    """Run a canned audit on the bundled sample data, then a mini evaluation."""
    setup_logging(verbose)

    benchmark = load_benchmark()
    corpus = load_corpus()
    validation = load_validation_set()
    config = AuditConfig(backend="simulator", access_level="white")
    backend = _build_backend(
        "simulator", "DemoModel", config.seed, corpus, benchmark,
        config.simulator_memorize,
    )

    click.echo("=== ContamCheck demo: audit of bundled sample benchmark ===\n")
    report = AuditPipeline(
        backend=backend, config=config, corpus=corpus, validation=validation
    ).run(benchmark)
    _print_report(report, full=True)

    click.echo("\n=== Mini evaluation on synthetic contamination ===\n")
    m = EvaluationHarness().run(n_examples=20, contamination=0.5, seed=42)
    click.echo(summarize(m))
