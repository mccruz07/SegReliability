"""Secondary diagnostics for transfer failure and segmentation/measurement discordance."""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from .utils import nullable_boolean


def add_discordance_state(
    table: pd.DataFrame,
    *,
    pass_col: str = "passes_frozen_threshold",
    reliable_col: str = "measurement_reliable",
) -> pd.DataFrame:
    """Classify evaluable runs into the four threshold/outcome states.

    Missing pass/fail or reliability values remain explicitly unclassified. This
    prevents ``NaN`` or ``pd.NA`` from being converted through Python truthiness
    and inadvertently entering the false-reassurance endpoint.
    """
    out = table.copy()
    passed = nullable_boolean(out[pass_col], name=pass_col)
    reliable = nullable_boolean(out[reliable_col], name=reliable_col)
    valid = passed.notna() & reliable.notna()

    passed_true = passed.fillna(False).to_numpy(dtype=bool)
    reliable_true = reliable.fillna(False).to_numpy(dtype=bool)
    valid_np = valid.to_numpy(dtype=bool)

    out["discordance_state"] = np.select(
        [
            valid_np & passed_true & reliable_true,
            valid_np & passed_true & ~reliable_true,
            valid_np & ~passed_true & reliable_true,
            valid_np & ~passed_true & ~reliable_true,
        ],
        [
            "PASS_PQ50_RELIABLE",
            "PASS_PQ50_UNRELIABLE",
            "FAIL_PQ50_RELIABLE",
            "FAIL_PQ50_UNRELIABLE",
        ],
        default="UNCLASSIFIED",
    )

    false_reassurance = pd.Series(pd.NA, index=out.index, dtype="boolean")
    false_reassurance.loc[valid] = (
        passed.loc[valid].astype(bool) & ~reliable.loc[valid].astype(bool)
    )
    out["false_reassurance"] = false_reassurance
    return out


def false_reassurance_summary(
    table: pd.DataFrame,
    *,
    group_cols: Iterable[str] = ("context",),
    pass_col: str = "passes_frozen_threshold",
    reliable_col: str = "measurement_reliable",
) -> pd.DataFrame:
    """Summarize false reassurance among evaluable threshold-passing runs.

    A threshold-passing run with missing downstream reliability is not counted as
    either reliable or false reassurance. The returned table therefore reports
    both the number of passers and the number of passers with evaluable outcome.
    """
    rows: list[dict[str, object]] = []
    group_cols = list(group_cols)
    grouper = group_cols[0] if len(group_cols) == 1 else group_cols

    for key, group in table.groupby(grouper, dropna=False, sort=False):
        keys = (key,) if len(group_cols) == 1 else tuple(key)
        passed = nullable_boolean(group[pass_col], name=pass_col)
        reliable = nullable_boolean(group[reliable_col], name=reliable_col)

        pass_valid = passed.notna()
        passed_true = pass_valid & passed.fillna(False)
        outcome_valid_passers = passed_true & reliable.notna()
        false = outcome_valid_passers & ~reliable.fillna(False)

        n_pass = int(passed_true.sum())
        n_evaluable_passers = int(outcome_valid_passers.sum())
        n_false = int(false.sum())

        row = {c: v for c, v in zip(group_cols, keys)}
        row.update(
            {
                "n_continuous": int(len(group)),
                "n_pass_status_evaluable": int(pass_valid.sum()),
                "n_pass": n_pass,
                "n_evaluable_passers": n_evaluable_passers,
                "false_reassurance_n": n_false,
                "false_reassurance_rate": (
                    float(n_false / n_evaluable_passers)
                    if n_evaluable_passers
                    else np.nan
                ),
            }
        )
        rows.append(row)
    return pd.DataFrame(rows)


def metric_distortion_spearman(
    table: pd.DataFrame,
    *,
    metric_cols: Iterable[str],
    distortion_col: str = "mean_sre",
    group_col: str | None = "context",
) -> pd.DataFrame:
    """Compute descriptive Spearman associations between quality metrics and distortion."""
    rows: list[dict[str, object]] = []
    groups = [("all", table)] if group_col is None else table.groupby(group_col, sort=False)
    for group_name, group in groups:
        y = pd.to_numeric(group[distortion_col], errors="coerce").to_numpy(float)
        for metric in metric_cols:
            x = pd.to_numeric(group[metric], errors="coerce").to_numpy(float)
            keep = np.isfinite(x) & np.isfinite(y)
            if keep.sum() < 2:
                rho = np.nan
            else:
                rho = float(spearmanr(x[keep], y[keep]).statistic)
            row = {
                "metric": metric,
                "n": int(keep.sum()),
                "spearman_rho": rho,
                "absolute_spearman_rho": abs(rho) if np.isfinite(rho) else np.nan,
            }
            if group_col is not None:
                row[group_col] = group_name
            rows.append(row)
    return pd.DataFrame(rows)


def family_failure_matrix(
    global_false_cases: pd.DataFrame,
    family_endpoints: pd.DataFrame,
    *,
    key_cols: tuple[str, ...] = ("context_uid", "cellpose_model"),
    family_col: str = "family",
    reliable_col: str = "family_measurement_reliable",
) -> pd.DataFrame:
    """Build a run-by-family nullable failure matrix for global false-reassurance cases.

    Missing family measurements are retained as missing rather than silently
    interpreted as reliable. ``n_unreliable_families`` counts only explicitly
    observed failures, while ``n_evaluable_families`` and
    ``has_missing_family_data`` make incomplete family coverage auditable.
    """
    keys = global_false_cases[list(key_cols)].drop_duplicates()
    joined = keys.merge(
        family_endpoints[list(key_cols) + [family_col, reliable_col]],
        on=list(key_cols),
        how="left",
        validate="one_to_many",
    )

    reliable = nullable_boolean(joined[reliable_col], name=reliable_col)
    joined["family_unreliable"] = ~reliable

    wide = joined.pivot(
        index=list(key_cols),
        columns=family_col,
        values="family_unreliable",
    )
    family_columns = list(wide.columns)
    wide["n_unreliable_families"] = wide[family_columns].eq(True).sum(axis=1).astype(int)
    wide["n_evaluable_families"] = wide[family_columns].notna().sum(axis=1).astype(int)
    wide["has_missing_family_data"] = (
        wide["n_evaluable_families"] < len(family_columns)
    )
    return wide.reset_index()
