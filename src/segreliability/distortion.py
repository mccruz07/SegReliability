"""Quantify downstream measurement distortion caused by segmentation errors."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import pandas as pd

from .profiles import build_feature_family_map


def symmetric_relative_error(gt, pred):
    """Compute Paper 1 symmetric relative error (SRE).

    SRE = 2*|P-G|/(|P|+|G|), with both-zero defined as zero. The theoretical
    range is [0, 2]. Non-finite inputs remain non-finite and are never silently
    imputed to zero.
    """
    g = np.asarray(gt, dtype=float)
    p = np.asarray(pred, dtype=float)
    g, p = np.broadcast_arrays(g, p)
    out = np.full(g.shape, np.nan, dtype=float)
    finite = np.isfinite(g) & np.isfinite(p)
    both_zero = finite & (g == 0) & (p == 0)
    denom = np.abs(g) + np.abs(p)
    ordinary = finite & ~both_zero & (denom > 0)
    out[both_zero] = 0.0
    out[ordinary] = 2.0 * np.abs(p[ordinary] - g[ordinary]) / denom[ordinary]
    if out.ndim == 0:
        return float(out)
    return out


def classify_measurement_state(
    *,
    gt_objects: int,
    pred_objects: int,
    n_finite_sre: int | None = None,
) -> str:
    """Classify Paper 1 continuous-endpoint eligibility.

    ``GT>0, PRED=0`` is a catastrophic zero-object failure and is deliberately
    not represented by an artificial continuous SRE value. ``GT=0`` is not
    applicable to the object-level endpoint. A positive-object comparison with
    no finite SRE values is non-evaluable.
    """
    gt_objects = int(gt_objects)
    pred_objects = int(pred_objects)
    if gt_objects == 0:
        return "not_applicable_zero_gt"
    if pred_objects == 0:
        return "catastrophic_zero_object"
    if n_finite_sre is not None and int(n_finite_sre) == 0:
        return "non_evaluable"
    return "continuous"


def compare_profiles(
    gt_profile: Mapping[str, float] | pd.Series,
    pred_profile: Mapping[str, float] | pd.Series,
    *,
    family_map: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Compare one GT and one predicted quantitative profile feature-by-feature."""
    gt_series = pd.Series(dict(gt_profile), dtype=float)
    pred_series = pd.Series(dict(pred_profile), dtype=float)
    features = gt_series.index.intersection(pred_series.index).tolist()
    if not features:
        raise ValueError("GT and predicted profiles share no feature names.")
    mapping = dict(family_map or build_feature_family_map(features, keep_unknown=True))
    g = pd.to_numeric(gt_series.loc[features], errors="coerce").to_numpy(float)
    p = pd.to_numeric(pred_series.loc[features], errors="coerce").to_numpy(float)
    sre = symmetric_relative_error(g, p)
    return pd.DataFrame(
        {
            "feature_name": features,
            "family": [mapping.get(f, "Other") for f in features],
            "gt_value": g,
            "pred_value": p,
            "SRE": sre,
        }
    )


def summarize_profile_distortion(
    comparison: pd.DataFrame,
    *,
    sre_col: str = "SRE",
    family_col: str = "family",
    tolerance: float = 0.20,
) -> tuple[dict[str, object], pd.DataFrame]:
    """Summarize feature-level SRE globally and by measurement family."""
    if sre_col not in comparison.columns:
        raise KeyError(f"Missing SRE column: {sre_col}")
    values = pd.to_numeric(comparison[sre_col], errors="coerce")
    finite = np.isfinite(values.to_numpy(float))
    finite_values = values.to_numpy(float)[finite]
    global_summary = {
        "n_features": int(len(comparison)),
        "n_finite_sre": int(finite.sum()),
        "mean_sre": float(np.mean(finite_values)) if len(finite_values) else np.nan,
        "median_sre": float(np.median(finite_values)) if len(finite_values) else np.nan,
        "q90_sre": float(np.quantile(finite_values, 0.90)) if len(finite_values) else np.nan,
        "q95_sre": float(np.quantile(finite_values, 0.95)) if len(finite_values) else np.nan,
        "fraction_sre_eq_2": float(np.mean(np.isclose(finite_values, 2.0))) if len(finite_values) else np.nan,
    }
    global_summary["measurement_reliable"] = (
        bool(global_summary["mean_sre"] <= float(tolerance))
        if np.isfinite(global_summary["mean_sre"])
        else False
    )

    if family_col not in comparison.columns:
        family = pd.DataFrame(
            columns=[
                "family",
                "n_features_family",
                "n_finite_sre_family",
                "mean_sre_family",
                "median_sre_family",
                "family_measurement_reliable",
            ]
        )
        return global_summary, family

    rows: list[dict[str, object]] = []
    for family_name, group in comparison.groupby(family_col, dropna=False, sort=False):
        arr = pd.to_numeric(group[sre_col], errors="coerce").to_numpy(float)
        arr = arr[np.isfinite(arr)]
        mean = float(np.mean(arr)) if len(arr) else np.nan
        rows.append(
            {
                "family": str(family_name),
                "n_features_family": int(len(group)),
                "n_finite_sre_family": int(len(arr)),
                "mean_sre_family": mean,
                "median_sre_family": float(np.median(arr)) if len(arr) else np.nan,
                "family_measurement_reliable": bool(mean <= tolerance) if np.isfinite(mean) else False,
            }
        )
    return global_summary, pd.DataFrame(rows)


def compare_profile_tables(
    gt: pd.DataFrame,
    pred: pd.DataFrame,
    *,
    key_cols: list[str],
    feature_cols: list[str],
    family_map: Mapping[str, str] | None = None,
) -> pd.DataFrame:
    """Return long feature-level SRE comparisons for matched profile tables."""
    merged = gt[key_cols + feature_cols].merge(
        pred[key_cols + feature_cols],
        on=key_cols,
        how="inner",
        suffixes=("__GT", "__PRED"),
        validate="one_to_one",
    )
    mapping = dict(family_map or build_feature_family_map(feature_cols, keep_unknown=True))
    parts: list[pd.DataFrame] = []
    for feature in feature_cols:
        g = pd.to_numeric(merged[f"{feature}__GT"], errors="coerce").to_numpy(float)
        p = pd.to_numeric(merged[f"{feature}__PRED"], errors="coerce").to_numpy(float)
        part = merged[key_cols].copy()
        part["feature_name"] = feature
        part["family"] = mapping.get(feature, "Other")
        part["gt_value"] = g
        part["pred_value"] = p
        part["SRE"] = symmetric_relative_error(g, p)
        parts.append(part)
    return pd.concat(parts, ignore_index=True)
