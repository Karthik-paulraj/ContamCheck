"""``contamcheck evaluate`` — score the framework against injected contamination."""

from __future__ import annotations

import json

import click
import pandas as pd

from contamcheck.eval.harness import EvaluationHarness, summarize
from contamcheck.utils.logging import setup_logging


def _parse_floats(raw: str | None, default: tuple[float, ...]) -> tuple[float, ...]:
    if not raw:
        return default
    values = tuple(float(x) for x in raw.split(",") if x.strip())
    return values or default


def _parse_ints(raw: str | None, default: tuple[int, ...]) -> tuple[int, ...]:
    if not raw:
        return default
    values = tuple(int(x) for x in raw.split(",") if x.strip())
    return values or default


@click.command()
@click.option("--examples", type=int, default=20, show_default=True,
              help="Number of benchmark items per run.")
@click.option("--contamination", type=click.FloatRange(0.0, 1.0), default=0.3,
              show_default=True, help="Fraction of items injected as contaminated.")
@click.option("--sweep", is_flag=True, default=False,
              help="Sweep contamination fractions x seeds into a table.")
@click.option("--fractions", default=None,
              help="Comma-separated contamination fractions for --sweep.")
@click.option("--seeds", default=None,
              help="Comma-separated seeds for --sweep.")
@click.option("--access", "access_level",
              type=click.Choice(["white", "gray", "black"]), default="white",
              show_default=True, help="Access level used for each run.")
@click.option("--output", type=click.Path(dir_okay=False), default=None,
              help="Write the metrics (single run) or table (sweep) here.")
@click.option("--verbose", is_flag=True, default=False)
def evaluate(
    examples: int,
    contamination: float,
    sweep: bool,
    fractions: str | None,
    seeds: str | None,
    access_level: str,
    output: str | None,
    verbose: bool,
) -> None:
    """Evaluate detection accuracy on synthetic injected contamination."""
    setup_logging(verbose)
    harness = EvaluationHarness()

    if sweep:
        fracs = _parse_floats(fractions, (0.1, 0.3, 0.5))
        seed_vals = _parse_ints(seeds, (1, 2, 3))
        df = harness.run_sweep(
            fractions=fracs, seeds=seed_vals, n_examples=examples
        )
        click.echo(df.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
        mean_auc = df["roc_auc"].mean()
        mean_recall = df["recall"].mean()
        click.echo(f"\naverage AUC-ROC={mean_auc:.3f}  average recall={mean_recall:.3f} "
                   f"over {len(df)} runs")
        if output:
            if output.endswith(".json"):
                with open(output, "w", encoding="utf-8") as fh:
                    json.dump(df.to_dict(orient="records"), fh, indent=2)
            else:
                df.to_csv(output, index=False)
            click.echo(f"Table written  : {output}")
        return

    m = harness.run(
        n_examples=examples, contamination=contamination, seed=42,
        access_level=access_level,
    )
    click.echo(summarize(m))
    click.echo(
        f"confusion: TP={m.confusion.tp} FP={m.confusion.fp} "
        f"FN={m.confusion.fn} TN={m.confusion.tn} "
        f"inconclusive={m.confusion.inconclusive}"
    )
    if output:
        with open(output, "w", encoding="utf-8") as fh:
            json.dump(m.as_dict(), fh, indent=2)
        click.echo(f"Metrics written : {output}")
