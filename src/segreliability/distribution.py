"""Experimental distribution-level measurement distortion.

These functions address analyses where image-level medians may hide changes in
single-cell distributions. They are intentionally marked experimental because
Paper 1 validated median-profile SRE, not distributional endpoints.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import ks_2samp, wasserstein_distance


def wasserstein_feature_distance(gt_values, pred_values) -> float:
    """1D Wasserstein distance after removing non-finite values."""
    g = np.asarray(gt_values, dtype=float)
    p = np.asarray(pred_values, dtype=float)
    g = g[np.isfinite(g)]
    p = p[np.isfinite(p)]
    if len(g) == 0 or len(p) == 0:
        return np.nan
    return float(wasserstein_distance(g, p))


def ks_feature_distance(gt_values, pred_values) -> tuple[float, float]:
    """Two-sample Kolmogorov-Smirnov statistic and p-value.

    The p-value is descriptive here and should not be treated as a calibrated
    SegReliability endpoint without a pre-specified multiple-testing and
    biological decision framework.
    """
    g = np.asarray(gt_values, dtype=float)
    p = np.asarray(pred_values, dtype=float)
    g = g[np.isfinite(g)]
    p = p[np.isfinite(p)]
    if len(g) == 0 or len(p) == 0:
        return np.nan, np.nan
    result = ks_2samp(g, p)
    return float(result.statistic), float(result.pvalue)
