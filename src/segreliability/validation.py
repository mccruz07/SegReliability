"""Prospective validation of frozen segmentation-quality requirements."""

from __future__ import annotations

from math import sqrt

import numpy as np
import pandas as pd

from .utils import nullable_boolean


def summarize_binary_reliability(
    table: pd.DataFrame,
    *,
    reliable_col: str,
    pass_col: str,
) -> dict[str, object]:
    """Summarize coverage and reliability among threshold-passing runs.

    Missing boolean values are treated as non-evaluable rather than being
    converted through Python truthiness. Coverage is calculated among rows with
    an evaluable pass/fail status. Reliability is calculated among threshold
    passers with an evaluable downstream outcome. For the complete continuous
    tables used in Paper 1, these denominators reduce exactly to the original
    definitions.
    """
    reliable = nullable_boolean(table[reliable_col], name=reliable_col)
    passed = nullable_boolean(table[pass_col], name=pass_col)

    pass_status_valid = passed.notna()
    passed_true = pass_status_valid & passed.fillna(False)
    outcome_valid_passers = passed_true & reliable.notna()
    reliable_passers = outcome_valid_passers & reliable.fillna(False)

    n_total = int(len(table))
    n_pass_status_evaluable = int(pass_status_valid.sum())
    n_pass = int(passed_true.sum())
    n_evaluable_passers = int(outcome_valid_passers.sum())
    n_reliable_pass = int(reliable_passers.sum())

    coverage = (
        float(n_pass / n_pass_status_evaluable)
        if n_pass_status_evaluable
        else np.nan
    )
    reliability = (
        float(n_reliable_pass / n_evaluable_passers)
        if n_evaluable_passers
        else np.nan
    )

    return {
        "n_total": n_total,
        "n_pass_status_evaluable": n_pass_status_evaluable,
        "n_pass": n_pass,
        "n_evaluable_passers": n_evaluable_passers,
        "n_reliable_pass": n_reliable_pass,
        "coverage": coverage,
        "reliability_above_threshold": reliability,
    }


def percentile_ci(values, low: float = 0.025, high: float = 0.975) -> tuple[float, float, int]:
    values = pd.to_numeric(pd.Series(values), errors="coerce")
    values = values[np.isfinite(values)]
    if len(values) == 0:
        return np.nan, np.nan, 0
    return float(values.quantile(low)), float(values.quantile(high)), int(len(values))


def cluster_bootstrap_reliability(
    table: pd.DataFrame,
    *,
    reliable_col: str,
    pass_col: str,
    cluster_col: str = "context_uid",
    iterations: int = 300,
    seed: int = 42,
) -> pd.DataFrame:
    """Cluster-bootstrap prospective reliability while preserving repeated model outputs."""
    required = [reliable_col, pass_col, cluster_col]
    missing = [c for c in required if c not in table.columns]
    if missing:
        raise KeyError(f"Missing bootstrap columns: {missing}")
    if int(iterations) < 0:
        raise ValueError("iterations must be >= 0.")

    cluster_ids = pd.unique(table[cluster_col].dropna())
    if len(cluster_ids) == 0:
        raise ValueError("No non-null clusters found.")
    groups = {cid: table[table[cluster_col] == cid] for cid in cluster_ids}
    rng = np.random.default_rng(int(seed))
    rows: list[dict[str, object]] = []

    for b in range(int(iterations)):
        sampled_ids = rng.choice(cluster_ids, size=len(cluster_ids), replace=True)
        boot_df = pd.concat([groups[cid] for cid in sampled_ids], ignore_index=True)
        stats = summarize_binary_reliability(
            boot_df,
            reliable_col=reliable_col,
            pass_col=pass_col,
        )
        rows.append(
            {
                "bootstrap_iteration": b + 1,
                "n_clusters_sampled": int(len(cluster_ids)),
                "n_rows": int(stats["n_total"]),
                "n_pass": int(stats["n_pass"]),
                "n_evaluable_passers": int(stats["n_evaluable_passers"]),
                "reliability_above_threshold": stats["reliability_above_threshold"],
                "coverage": stats["coverage"],
            }
        )
    return pd.DataFrame(rows)


def wilson_interval(successes: int, total: int, z: float = 1.959963984540054) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    successes = int(successes)
    total = int(total)
    if total == 0:
        return np.nan, np.nan
    p = successes / total
    denom = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denom
    half = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / denom
    return max(0.0, center - half), min(1.0, center + half)


def _empty_validation_summary(
    *,
    context_col: str,
    context: object,
    threshold_value: float,
    n_clusters: int,
    n_rows: int,
    target_reliability: float,
    status: str,
) -> dict[str, object]:
    return {
        context_col: context,
        "frozen_threshold": threshold_value,
        "n_clusters": int(n_clusters),
        "n_continuous_rows": int(n_rows),
        "n_pass_status_evaluable": 0,
        "n_pass": 0,
        "n_evaluable_passers": 0,
        "coverage": np.nan,
        "bootstrap_coverage_ci_low": np.nan,
        "bootstrap_coverage_ci_high": np.nan,
        "reliability_above_threshold": np.nan,
        "bootstrap_reliability_ci_low": np.nan,
        "bootstrap_reliability_ci_high": np.nan,
        "bootstrap_valid_reliability_iterations": 0,
        "bootstrap_zero_pass_iterations": int(0),
        "wilson_reliability_ci_low": np.nan,
        "wilson_reliability_ci_high": np.nan,
        "false_reassurance_n": 0,
        "false_reassurance_rate": np.nan,
        "target_reliability": float(target_reliability),
        "validation_status": status,
    }


def validate_frozen_thresholds(
    data: pd.DataFrame,
    thresholds: pd.DataFrame,
    *,
    context_col: str = "context",
    metric_col: str = "PQ50",
    threshold_col: str = "threshold",
    reliable_col: str = "measurement_reliable",
    cluster_col: str = "context_uid",
    target_reliability: float = 0.95,
    bootstrap_iterations: int = 300,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply frozen context-specific thresholds without fitting on validation data.

    A context absent from the threshold table is an input error and raises
    ``ValueError``. By contrast, a context present in the calibration table with
    a missing threshold is a legitimate scientific state: the requested
    reliability target was unattainable during calibration. Such groups are
    retained and reported as ``UNATTAINABLE_IN_CALIBRATION`` rather than being
    extrapolated or conflated with a failed merge.
    """
    required_data = [context_col, metric_col, reliable_col, cluster_col]
    missing = [c for c in required_data if c not in data.columns]
    if missing:
        raise KeyError(f"Missing validation columns: {missing}")
    required_thr = [context_col, threshold_col]
    missing = [c for c in required_thr if c not in thresholds.columns]
    if missing:
        raise KeyError(f"Missing threshold columns: {missing}")
    if thresholds[context_col].duplicated().any():
        raise ValueError("Threshold table contains duplicate contexts.")
    if data[context_col].isna().any():
        raise ValueError("Validation data contain missing context identifiers.")
    if thresholds[context_col].isna().any():
        raise ValueError("Threshold table contains missing context identifiers.")

    data_contexts = set(data[context_col].astype(str).unique())
    threshold_contexts = set(thresholds[context_col].astype(str).unique())
    missing_contexts = sorted(data_contexts - threshold_contexts)
    if missing_contexts:
        raise ValueError(f"No frozen threshold row for contexts: {missing_contexts}")

    merged = data.merge(
        thresholds[required_thr],
        on=context_col,
        how="left",
        validate="many_to_one",
    )

    metric_values = pd.to_numeric(merged[metric_col], errors="coerce")
    threshold_values = pd.to_numeric(merged[threshold_col], errors="coerce")
    threshold_evaluable = np.isfinite(threshold_values)
    metric_evaluable = np.isfinite(metric_values)

    passes = pd.Series(pd.NA, index=merged.index, dtype="boolean")
    evaluable_pass = threshold_evaluable & metric_evaluable
    passes.loc[evaluable_pass] = (
        metric_values.loc[evaluable_pass] >= threshold_values.loc[evaluable_pass]
    ).to_numpy(dtype=bool)
    merged["passes_frozen_threshold"] = passes

    reliable = nullable_boolean(merged[reliable_col], name=reliable_col)
    false_reassurance = pd.Series(pd.NA, index=merged.index, dtype="boolean")
    valid_outcome = passes.notna() & reliable.notna()
    false_reassurance.loc[valid_outcome] = (
        passes.loc[valid_outcome].astype(bool)
        & ~reliable.loc[valid_outcome].astype(bool)
    )
    merged["false_reassurance"] = false_reassurance

    summaries: list[dict[str, object]] = []
    for context, group in merged.groupby(context_col, sort=False):
        threshold_value = float(pd.to_numeric(group[threshold_col], errors="coerce").iloc[0])
        n_clusters = int(group[cluster_col].nunique())

        if not np.isfinite(threshold_value):
            summaries.append(
                _empty_validation_summary(
                    context_col=context_col,
                    context=context,
                    threshold_value=np.nan,
                    n_clusters=n_clusters,
                    n_rows=len(group),
                    target_reliability=target_reliability,
                    status="UNATTAINABLE_IN_CALIBRATION",
                )
            )
            continue

        point = summarize_binary_reliability(
            group,
            reliable_col=reliable_col,
            pass_col="passes_frozen_threshold",
        )

        if int(bootstrap_iterations) > 0:
            boot = cluster_bootstrap_reliability(
                group,
                reliable_col=reliable_col,
                pass_col="passes_frozen_threshold",
                cluster_col=cluster_col,
                iterations=bootstrap_iterations,
                seed=seed,
            )
            rel_low, rel_high, rel_valid = percentile_ci(boot["reliability_above_threshold"])
            cov_low, cov_high, _ = percentile_ci(boot["coverage"])
            zero_pass_iterations = int((boot["n_pass"] == 0).sum())
        else:
            rel_low = rel_high = cov_low = cov_high = np.nan
            rel_valid = 0
            zero_pass_iterations = 0

        n_false = int((group["false_reassurance"] == True).sum())
        false_denom = int(point["n_evaluable_passers"])
        false_rate = float(n_false / false_denom) if false_denom else np.nan
        w_low, w_high = wilson_interval(
            point["n_reliable_pass"],
            point["n_evaluable_passers"],
        )
        reliability = point["reliability_above_threshold"]
        if point["n_evaluable_passers"] == 0:
            status = "NOT_ESTIMABLE"
        elif reliability >= target_reliability:
            status = "PASS"
        else:
            status = "FAIL"

        summaries.append(
            {
                context_col: context,
                "frozen_threshold": threshold_value,
                "n_clusters": n_clusters,
                "n_continuous_rows": int(len(group)),
                "n_pass_status_evaluable": int(point["n_pass_status_evaluable"]),
                "n_pass": int(point["n_pass"]),
                "n_evaluable_passers": int(point["n_evaluable_passers"]),
                "coverage": point["coverage"],
                "bootstrap_coverage_ci_low": cov_low,
                "bootstrap_coverage_ci_high": cov_high,
                "reliability_above_threshold": reliability,
                "bootstrap_reliability_ci_low": rel_low,
                "bootstrap_reliability_ci_high": rel_high,
                "bootstrap_valid_reliability_iterations": rel_valid,
                "bootstrap_zero_pass_iterations": zero_pass_iterations,
                "wilson_reliability_ci_low": w_low,
                "wilson_reliability_ci_high": w_high,
                "false_reassurance_n": n_false,
                "false_reassurance_rate": false_rate,
                "target_reliability": float(target_reliability),
                "validation_status": status,
            }
        )
    return merged, pd.DataFrame(summaries)
