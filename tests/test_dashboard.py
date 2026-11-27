"""Streamlit dashboard tests (skipped when streamlit is not installed)."""

from __future__ import annotations

import pytest

streamlit = pytest.importorskip("streamlit")

from contamcheck.dashboard.components import verdicts_dataframe  # noqa: E402
from contamcheck.models.verdict import Verdict  # noqa: E402
from contamcheck.models.report import ContaminationReport  # noqa: E402

APP_PATH = "contamcheck/dashboard/app.py"


def test_dashboard_renders_no_exceptions():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(APP_PATH, default_timeout=60).run()
    assert not at.exception
    assert len(at.tabs) == 4


def test_dashboard_run_flow():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(APP_PATH, default_timeout=180)
    at.run()
    at.button[0].click()  # "Run audit" on the Run tab
    at.run()
    assert not at.exception
    assert any("5/24 flagged" in s.value for s in at.success)
    labels = {m.label for m in at.metric}
    assert {"Examples", "Flagged", "Contested"} <= labels


def test_verdicts_dataframe_shape():
    report = ContaminationReport(
        benchmark_name="tiny",
        model_name="m",
        backend="simulator",
        generated_at="now",
        config={},
        total_examples=2,
        flagged_count=1,
        verdicts=[
            Verdict(example_id="c1", is_contaminated=True, probability=0.95,
                    confidence_interval=(0.8, 1.0),
                    supporting_agents=["n_gram"], dissenting_agents=[]),
            Verdict(example_id="k1", is_contaminated=False, probability=0.1,
                    confidence_interval=(0.0, 0.3),
                    supporting_agents=[], dissenting_agents=["n_gram"]),
        ],
    )
    df = verdicts_dataframe(report)
    assert list(df.columns) == [
        "id", "signal", "probability", "CI lower", "CI upper",
        "supporting", "dissenting", "rounds",
    ]
    assert len(df) == 2
    assert df.loc[0, "signal"] == "contaminated"
    assert df.loc[1, "signal"] == "clean"
