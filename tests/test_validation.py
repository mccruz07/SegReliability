import numpy as np
import pandas as pd

from segreliability.validation import (
    summarize_binary_reliability,
    cluster_bootstrap_reliability,
    validate_frozen_thresholds,
)
from segreliability.diagnostics import add_discordance_state


def test_binary_reliability():
    df = pd.DataFrame({"pass": [1, 1, 0, 0], "reliable": [1, 0, 1, 0]})
    out = summarize_binary_reliability(df, reliable_col="reliable", pass_col="pass")
    assert out["n_pass"] == 2
    assert out["coverage"] == 0.5
    assert out["reliability_above_threshold"] == 0.5


def test_validation_no_refit_and_not_estimable():
    data = pd.DataFrame(
        {
            "context": ["A", "A", "B", "B"],
            "context_uid": [1, 2, 3, 4],
            "PQ50": [0.9, 0.8, 0.4, 0.5],
            "measurement_reliable": [True, False, True, False],
        }
    )
    thresholds = pd.DataFrame({"context": ["A", "B"], "threshold": [0.85, 0.8]})
    enriched, summary = validate_frozen_thresholds(
        data,
        thresholds,
        bootstrap_iterations=10,
        seed=42,
    )
    a = summary.set_index("context").loc["A"]
    b = summary.set_index("context").loc["B"]
    assert a.n_pass == 1
    assert a.validation_status == "PASS"
    assert b.n_pass == 0
    assert b.validation_status == "NOT_ESTIMABLE"
    states = add_discordance_state(enriched)
    assert "discordance_state" in states.columns


def test_cluster_bootstrap_reproducible():
    df = pd.DataFrame(
        {
            "context_uid": [1, 1, 2, 2, 3, 3],
            "pass": [1, 0, 1, 1, 0, 1],
            "reliable": [1, 1, 1, 0, 1, 1],
        }
    )
    a = cluster_bootstrap_reliability(
        df,
        reliable_col="reliable",
        pass_col="pass",
        iterations=20,
        seed=42,
    )
    b = cluster_bootstrap_reliability(
        df,
        reliable_col="reliable",
        pass_col="pass",
        iterations=20,
        seed=42,
    )
    pd.testing.assert_frame_equal(a, b)
