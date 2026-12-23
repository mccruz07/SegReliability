"""Reliability calibration from segmentation quality to downstream measurements."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression


@dataclass(frozen=True)
class CalibrationResult:
    """One fitted quality-to-reliability calibration."""

    n_rows: int
    observed_reliability_all_runs: float
    metric_min: float
    metric_max: float
    model_status: str
    threshold: float
    threshold_attainable: bool
    max_predicted_reliability: float
    min_predicted_reliability: float
    n_above_threshold: int
    empirical_reliability_above_threshold: float
    sre_tolerance: float
    target_reliability: float

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _clean_calibration_data(
    metric: Iterable[float],
    distortion: Iterable[float],
    sre_tolerance: float,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    x = np.asarray(list(metric), dtype=float)
    d = np.asarray(list(distortion), dtype=float)
    if x.shape != d.shape:
        raise ValueError("metric and distortion must have the same length.")
    keep = np.isfinite(x) & np.isfinite(d)
    x = x[keep]
    d = d[keep]
    reliable = (d <= float(sre_tolerance)).astype(float)
    return x, d, reliable


def fit_reliability_threshold(
    metric: Iterable[float],
    distortion: Iterable[float],
    *,
    sre_tolerance: float = 0.20,
    target_reliability: float = 0.95,
) -> CalibrationResult:
    """Fit isotonic reliability and identify the minimum attainable quality threshold.

    Higher segmentation-quality values are constrained to have non-decreasing
    predicted downstream reliability. The candidate threshold is selected from
    observed metric values, which keeps the returned requirement on the scale of
    actual segmentations rather than an arbitrary interpolation grid.
    """
    x, _, reliable = _clean_calibration_data(metric, distortion, sre_tolerance)
    if len(x) == 0:
        return CalibrationResult(
            n_rows=0,
            observed_reliability_all_runs=np.nan,
            metric_min=np.nan,
            metric_max=np.nan,
            model_status="no_continuous_rows",
            threshold=np.nan,
            threshold_attainable=False,
            max_predicted_reliability=np.nan,
            min_predicted_reliability=np.nan,
            n_above_threshold=0,
            empirical_reliability_above_threshold=np.nan,
            sre_tolerance=float(sre_tolerance),
            target_reliability=float(target_reliability),
        )

    unique_x = np.sort(np.unique(x))
    if len(np.unique(reliable)) == 1:
        constant = float(reliable[0])
        pred = np.full_like(unique_x, constant, dtype=float)
        model_status = "constant_outcome"
    else:
        model = IsotonicRegression(
            increasing=True,
            y_min=0.0,
            y_max=1.0,
            out_of_bounds="clip",
        )
        model.fit(x, reliable)
        pred = np.asarray(model.predict(unique_x), dtype=float)
        model_status = "ok"

    max_pred = float(np.max(pred))
    min_pred = float(np.min(pred))
    attainable = bool(max_pred >= float(target_reliability))
    if attainable:
        candidate_index = int(np.flatnonzero(pred >= float(target_reliability))[0])
        threshold = float(unique_x[candidate_index])
        pass_mask = x >= threshold
        n_above = int(np.count_nonzero(pass_mask))
        empirical = float(np.mean(reliable[pass_mask])) if n_above else np.nan
    else:
        threshold = np.nan
        n_above = 0
        empirical = np.nan

    return CalibrationResult(
        n_rows=int(len(x)),
        observed_reliability_all_runs=float(np.mean(reliable)),
        metric_min=float(np.min(x)),
        metric_max=float(np.max(x)),
        model_status=model_status,
        threshold=threshold,
        threshold_attainable=attainable,
        max_predicted_reliability=max_pred,
        min_predicted_reliability=min_pred,
        n_above_threshold=n_above,
        empirical_reliability_above_threshold=empirical,
        sre_tolerance=float(sre_tolerance),
        target_reliability=float(target_reliability),
    )


def bootstrap_threshold(
    table: pd.DataFrame,
    *,
    metric_col: str,
    distortion_col: str,
    cluster_col: str,
    sre_tolerance: float = 0.20,
    target_reliability: float = 0.95,
    iterations: int = 300,
    seed: int = 42,
) -> tuple[pd.DataFrame, dict[str, object]]:
    """Cluster-bootstrap a reliability threshold.

    Paper 1 calibration resampled ``pair_key`` clusters rather than treating the
    multiple perturbations from one GT context as independent observations.
    Duplicate sampled clusters are retained as duplicate bootstrap blocks.
    """
    required = [metric_col, distortion_col, cluster_col]
    missing = [c for c in required if c not in table.columns]
    if missing:
        raise KeyError(f"Missing bootstrap columns: {missing}")
    base = table[required].copy()
    cluster_ids = pd.unique(base[cluster_col].dropna())
    if len(cluster_ids) == 0:
        raise ValueError("No non-null bootstrap clusters were found.")
    grouped = {cid: base[base[cluster_col] == cid] for cid in cluster_ids}
    rng = np.random.default_rng(int(seed))
    rows: list[dict[str, object]] = []

    for b in range(int(iterations)):
        sampled = rng.choice(cluster_ids, size=len(cluster_ids), replace=True)
        boot = pd.concat([grouped[cid] for cid in sampled], ignore_index=True)
        result = fit_reliability_threshold(
            boot[metric_col],
            boot[distortion_col],
            sre_tolerance=sre_tolerance,
            target_reliability=target_reliability,
        )
        rows.append(
            {
                "bootstrap_iteration": b + 1,
                "n_clusters_sampled": int(len(cluster_ids)),
                "n_rows": int(result.n_rows),
                "threshold": result.threshold,
                "threshold_attainable": result.threshold_attainable,
                "empirical_reliability_above_threshold": result.empirical_reliability_above_threshold,
            }
        )

    boot_df = pd.DataFrame(rows)
    finite = pd.to_numeric(boot_df["threshold"], errors="coerce")
    finite = finite[np.isfinite(finite)]
    if len(finite):
        median = float(finite.quantile(0.50))
        ci_low = float(finite.quantile(0.025))
        ci_high = float(finite.quantile(0.975))
    else:
        median = ci_low = ci_high = np.nan
    attainable = boot_df["threshold_attainable"].fillna(False).astype(bool)
    summary = {
        "bootstrap_iterations": int(iterations),
        "bootstrap_attainable": int(attainable.sum()),
        "bootstrap_attainable_fraction": float(attainable.mean()) if len(attainable) else np.nan,
        "bootstrap_threshold_median": median,
        "bootstrap_threshold_ci_low": ci_low,
        "bootstrap_threshold_ci_high": ci_high,
        "seed": int(seed),
        "cluster_col": cluster_col,
    }
    return boot_df, summary


def calibrate_groups(
    table: pd.DataFrame,
    *,
    group_cols: list[str],
    metric_col: str,
    distortion_col: str,
    cluster_col: str | None = None,
    sre_tolerance: float = 0.20,
    target_reliability: float = 0.95,
    bootstrap_iterations: int = 0,
    seed: int = 42,
) -> pd.DataFrame:
    """Fit reliability thresholds independently within pre-defined groups."""
    rows: list[dict[str, object]] = []
    grouper = group_cols[0] if len(group_cols) == 1 else group_cols
    for key, group in table.groupby(grouper, dropna=False, sort=False):
        keys = (key,) if len(group_cols) == 1 else tuple(key)
        result = fit_reliability_threshold(
            group[metric_col],
            group[distortion_col],
            sre_tolerance=sre_tolerance,
            target_reliability=target_reliability,
        )
        row = {col: value for col, value in zip(group_cols, keys)}
        row.update(result.to_dict())
        if bootstrap_iterations:
            if cluster_col is None:
                raise ValueError("cluster_col is required when bootstrap_iterations > 0.")
            _, boot_summary = bootstrap_threshold(
                group,
                metric_col=metric_col,
                distortion_col=distortion_col,
                cluster_col=cluster_col,
                sre_tolerance=sre_tolerance,
                target_reliability=target_reliability,
                iterations=bootstrap_iterations,
                seed=seed,
            )
            row.update(boot_summary)
        rows.append(row)
    return pd.DataFrame(rows)


def sensitivity_surface(
    table: pd.DataFrame,
    *,
    metric_col: str,
    distortion_col: str,
    sre_tolerances: Iterable[float] = (0.10, 0.20, 0.30),
    target_reliabilities: Iterable[float] = (0.90, 0.95),
) -> pd.DataFrame:
    """Evaluate how the required segmentation quality changes with the reliability contract."""
    rows: list[dict[str, object]] = []
    for tolerance in sre_tolerances:
        for target in target_reliabilities:
            result = fit_reliability_threshold(
                table[metric_col],
                table[distortion_col],
                sre_tolerance=float(tolerance),
                target_reliability=float(target),
            )
            rows.append(result.to_dict())
    return pd.DataFrame(rows)
