"""click entry point: ``contamcheck <command>``."""

from __future__ import annotations

import click

from contamcheck import __version__
from contamcheck.cli.audit import audit
from contamcheck.cli.demo import demo
from contamcheck.cli.evaluate import evaluate
from contamcheck.cli.report import report


@click.group()
@click.version_option(__version__, prog_name="contamcheck")
def cli() -> None:
    """ContamCheck — multi-agent LLM benchmark contamination detection.

    Audits a benchmark against a (simulated or real) model's training corpus
    using membership-inference, perturbation, provenance, and statistical-
    verification agents coordinated by an orchestrator.
    """


cli.add_command(audit)
cli.add_command(evaluate)
cli.add_command(report)
cli.add_command(demo)

__all__ = ["cli"]
