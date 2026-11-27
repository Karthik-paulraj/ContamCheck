"""``contamcheck report report.json`` — pretty-print an audit report."""

from __future__ import annotations

import json

import click

from contamcheck.models.report import ContaminationReport
from contamcheck.utils.serialization import from_json


@click.command()
@click.argument("report_path", type=click.Path(exists=True, dir_okay=False))
@click.option("--json", "as_json", is_flag=True, default=False,
              help="Dump the raw report JSON instead of a summary.")
@click.option("--full", is_flag=True, default=False,
              help="Also print every verdict's full evidence trail.")
def report(report_path: str, as_json: bool, full: bool) -> None:
    """Pretty-print a saved contamination report."""
    with open(report_path, "r", encoding="utf-8") as fh:
        text = fh.read()

    if as_json:
        click.echo(json.dumps(json.loads(text), indent=2))
        return

    rep = from_json(ContaminationReport, text)
    _print_report(rep, full=full)


def _print_report(rep: ContaminationReport, full: bool) -> None:
    click.echo(f"Benchmark : {rep.benchmark_name}")
    click.echo(f"Model     : {rep.model_name} ({rep.backend})")
    click.echo(f"Generated : {rep.generated_at}")
    click.echo(f"Examples  : {rep.total_examples}   Flagged: {rep.flagged_count} "
               f"({rep.summary.contamination_rate:.1%})   "
               f"Contested: {rep.summary.contested_count}")
    click.echo("Agreement : " + ", ".join(
        f"{k}={v:.2f}" for k, v in sorted(rep.summary.per_agent_agreement.items())
    ) or "n/a")
    click.echo(f"Aggregate z mean: {rep.summary.aggregate_z_mean:.3f}")
    click.echo("")

    header = f"{'id':<8} {'signal':<13} {'prob':>6} {'CI':>18} {'agents':<42} refinements"
    click.echo(header)
    click.echo("-" * len(header))
    for v in sorted(rep.verdicts, key=lambda v: v.example_id):
        lo, hi = v.confidence_interval
        supporters = ",".join(v.supporting_agents) or "-"
        dissenters = ",".join(v.dissenting_agents) or "-"
        agents = f"{supporters} / {dissenters}"[:42]
        click.echo(
            f"{v.example_id:<8} {v.signal:<13} {v.probability:>6.3f} "
            f"[{lo:>5.3f},{hi:>5.3f}] {agents:<42} {v.refinement_rounds}"
        )
    click.echo("")

    if full:
        click.echo("=== Evidence trails ===")
        for v in sorted(rep.verdicts, key=lambda v: v.example_id):
            click.echo(f"\n-- {v.example_id} ({v.signal}) --")
            if not v.evidence_trail:
                click.echo("   (no evidence)")
            for ev in v.evidence_trail:
                click.echo(f"   [{ev.agent}] {ev.description}"
                           + (f"  @ {ev.artifact_ref}" if ev.artifact_ref else "")
                           + ("  [degraded]" if ev.degraded else ""))
