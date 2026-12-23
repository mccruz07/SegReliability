"""Frozen Paper 1 contracts used for documentation and regression testing.

These constants are not universal biological truths. They are study-specific
outputs that allow the software implementation to be checked against the frozen
analysis. New datasets should calibrate their own requirements.
"""

from __future__ import annotations

import pandas as pd


PAPER1_GLOBAL_THRESHOLDS = {
    "BBBC038_nucleus": 0.84789217439141806,
    "LIVECell_cell": 0.72161473224163974,
    "TissueNet_cell": 0.82800000000000007,
    "TissueNet_nucleus": 0.82200000000000006,
}

PAPER1_FAMILY_THRESHOLDS = {
    "BBBC038_nucleus": {
        "AreaShape": 0.807563,
        "Granularity": 0.978715,
        "Intensity": 0.812481,
        "Neighbors": 0.981666,
        "RadialDistribution": 0.784940,
        "Texture": 0.914779,
    },
    "LIVECell_cell": {
        "AreaShape": 0.608303,
        "Granularity": 0.975074,
        "Intensity": 0.669929,
        "Neighbors": 0.903509,
        "RadialDistribution": 0.534750,
        "Texture": 0.727578,
    },
    "TissueNet_cell": {
        "AreaShape": 0.752000,
        "Granularity": 0.897000,
        "Intensity": 0.812000,
        "Neighbors": 0.896000,
        "RadialDistribution": 0.814000,
        "Texture": 0.848000,
    },
    "TissueNet_nucleus": {
        "AreaShape": 0.758000,
        "Granularity": 0.904000,
        "Intensity": 0.812000,
        "Neighbors": 0.903000,
        "RadialDistribution": 0.780000,
        "Texture": 0.823000,
    },
}

PAPER1_EXPECTED_COUNTS = {
    "synthetic_perturbations": 18400,
    "synthetic_continuous_profiles": 18377,
    "synthetic_catastrophic_measurement_failures": 23,
    "prospective_predictions": 17480,
    "prospective_continuous_endpoints": 17012,
    "prospective_true_catastrophic_zero_object": 348,
    "prospective_zero_gt_not_applicable": 120,
    "prospective_non_evaluable": 0,
}

PAPER1_PROSPECTIVE_GLOBAL_STATUS = {
    "BBBC038_nucleus": "PASS",
    "LIVECell_cell": "PASS",
    "TissueNet_cell": "NOT_ESTIMABLE",
    "TissueNet_nucleus": "FAIL",
}

PAPER1_PRIMARY_CONTRACT = {
    "segmentation_metric": "PQ50",
    "distortion_metric": "mean_sre",
    "sre_tolerance": 0.20,
    "target_reliability": 0.95,
    "synthetic_bootstrap_cluster": "pair_key",
    "prospective_bootstrap_cluster": "context_uid",
    "bootstrap_iterations": 300,
    "random_seed": 42,
    "object_aggregation": "median",
    "threshold_refitting_on_prospective_data": False,
}


def global_threshold_table() -> pd.DataFrame:
    """Return Paper 1 global thresholds as a two-column DataFrame."""
    return pd.DataFrame(
        [{"context": c, "threshold": t} for c, t in PAPER1_GLOBAL_THRESHOLDS.items()]
    )


def family_threshold_table() -> pd.DataFrame:
    """Return Paper 1 context-by-family thresholds in long form."""
    rows = []
    for context, families in PAPER1_FAMILY_THRESHOLDS.items():
        for family, threshold in families.items():
            rows.append({"context": context, "family": family, "threshold": threshold})
    return pd.DataFrame(rows)
