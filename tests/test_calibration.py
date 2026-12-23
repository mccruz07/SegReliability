import numpy as np
import pandas as pd

from segreliability.calibration import (
    fit_reliability_threshold,
    bootstrap_threshold,
    sensitivity_surface,
)


def calibration_table():
    # Higher quality has monotonically improving reliability by construction.
    rows = []
    for cluster in range(20):
        for q in [0.2, 0.4, 0.6, 0.8, 0.95]:
            # all high-quality runs reliable; low-quality runs alternate
            reliable = q >= 0.8 or (q >= 0.6 and cluster % 2 == 0)
            rows.append(
                {
                    "pair_key": cluster,
                    "PQ50": q,
                    "mean_sre": 0.1 if reliable else 0.5,
                }
            )
    return pd.DataFrame(rows)


def test_isotonic_threshold_is_attainable():
    df = calibration_table()
    result = fit_reliability_threshold(df.PQ50, df.mean_sre, sre_tolerance=0.2, target_reliability=0.95)
    assert result.threshold_attainable is True
    assert result.threshold >= 0.8
    assert result.empirical_reliability_above_threshold >= 0.95


def test_cluster_bootstrap_reproducible():
    df = calibration_table()
    a, sa = bootstrap_threshold(
        df,
        metric_col="PQ50",
        distortion_col="mean_sre",
        cluster_col="pair_key",
        iterations=20,
        seed=42,
    )
    b, sb = bootstrap_threshold(
        df,
        metric_col="PQ50",
        distortion_col="mean_sre",
        cluster_col="pair_key",
        iterations=20,
        seed=42,
    )
    pd.testing.assert_frame_equal(a, b)
    assert sa == sb


def test_sensitivity_surface_shape():
    df = calibration_table()
    out = sensitivity_surface(
        df,
        metric_col="PQ50",
        distortion_col="mean_sre",
        sre_tolerances=[0.1, 0.2],
        target_reliabilities=[0.9, 0.95],
    )
    assert len(out) == 4
