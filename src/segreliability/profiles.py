"""Measurement-family harmonization and object-to-image profile aggregation."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

import numpy as np
import pandas as pd


PAPER1_FAMILIES = (
    "AreaShape",
    "Granularity",
    "Intensity",
    "Neighbors",
    "RadialDistribution",
    "Texture",
)


DEFAULT_NONBIOLOGICAL_NUMERIC_TOKENS = (
    "imagenumber",
    "objectnumber",
    "number_object_number",
    "metadata_",
    "path",
    "filename",
    "url",
    "location_",
    "center_x",
    "center_y",
    "center_z",
    "parent_",
    "children_",
    "group_number",
    "group_index",
)


def infer_feature_family(feature_name: str) -> str | None:
    """Infer a Paper 1 measurement family from a feature name.

    The matcher is intentionally conservative. It recognizes common
    CellProfiler export tokens and similarly named columns from external tools;
    unknown features return ``None`` rather than being silently assigned to an
    unrelated family. Spatial coordinates should normally be excluded before
    family inference when automatic feature selection is used.
    """
    name = str(feature_name)
    low = name.lower()
    rules = (
        ("radialdistribution", "RadialDistribution"),
        ("intensitydistribution", "RadialDistribution"),
        ("areashape", "AreaShape"),
        ("granularity", "Granularity"),
        ("neighbors", "Neighbors"),
        ("neighbour", "Neighbors"),
        ("texture", "Texture"),
        ("haralick", "Texture"),
        ("intensity", "Intensity"),
    )
    for token, family in rules:
        if token in low:
            return family
    return None


def build_feature_family_map(
    feature_columns: Iterable[str],
    overrides: Mapping[str, str] | None = None,
    *,
    keep_unknown: bool = False,
) -> dict[str, str]:
    """Build a feature-to-family mapping with optional explicit overrides."""
    overrides = dict(overrides or {})
    mapping: dict[str, str] = {}
    for feature in feature_columns:
        feature = str(feature)
        if feature in overrides:
            mapping[feature] = overrides[feature]
            continue
        family = infer_feature_family(feature)
        if family is not None:
            mapping[feature] = family
        elif keep_unknown:
            mapping[feature] = "Other"
    return mapping


def select_numeric_feature_columns(
    table: pd.DataFrame,
    *,
    group_cols: Iterable[str] = (),
    feature_cols: Iterable[str] | None = None,
    excluded_tokens: Iterable[str] = DEFAULT_NONBIOLOGICAL_NUMERIC_TOKENS,
) -> list[str]:
    """Select numeric measurement features while excluding bookkeeping columns.

    Automatic selection deliberately removes common CellProfiler spatial
    coordinates and object-relationship columns (for example
    ``Location_Center_X``, ``AreaShape_Center_Y``, ``Parent_Nuclei`` and
    ``Children_Cytoplasm_Count``). These values describe where an object occurs
    or how it was linked in a pipeline rather than an intrinsic quantitative
    phenotype. A user can still include any such column explicitly by supplying
    ``feature_cols``.
    """
    groups = [str(c) for c in group_cols]

    if feature_cols is not None:
        cols = [str(c) for c in feature_cols]
        missing = [c for c in cols if c not in table.columns]
        if missing:
            raise KeyError(f"Feature columns not found: {missing}")
        return cols

    tokens = tuple(str(token).lower() for token in excluded_tokens)
    cols: list[str] = []
    for col in table.columns:
        if col in groups:
            continue
        low = str(col).lower()
        if any(token in low for token in tokens):
            continue
        if pd.api.types.is_numeric_dtype(table[col]):
            cols.append(str(col))
    return cols


# Backward-compatible private alias used internally by the first release candidate.
def _numeric_feature_columns(
    table: pd.DataFrame,
    group_cols: list[str],
    feature_cols: Iterable[str] | None,
) -> list[str]:
    return select_numeric_feature_columns(
        table,
        group_cols=group_cols,
        feature_cols=feature_cols,
    )


def aggregate_object_measurements(
    table: pd.DataFrame,
    *,
    group_cols: Iterable[str],
    feature_cols: Iterable[str] | None = None,
    method: str = "median",
    quantile: float = 0.5,
) -> pd.DataFrame:
    """Aggregate object-level measurements to one quantitative profile per group.

    ``median`` is the Paper 1 primary mode and is therefore the default. Mean
    and quantile aggregation are provided for explicitly exploratory workflows;
    they should not be described as Paper 1-validated without independent
    benchmarking. When ``feature_cols`` is omitted, common CellProfiler
    coordinates, object identifiers and parent/child bookkeeping columns are
    excluded automatically to prevent field position from entering the
    biological profile. Positive and negative infinity are converted to
    missing values on a copy before aggregation, following frozen 07G-1B
    v0.2. Values are never imputed to zero; an entirely nonfinite feature
    within a group retains a missing aggregate.
    """
    group_cols = [str(c) for c in group_cols]
    missing = [c for c in group_cols if c not in table.columns]
    if missing:
        raise KeyError(f"Grouping columns not found: {missing}")
    features = select_numeric_feature_columns(
        table,
        group_cols=group_cols,
        feature_cols=feature_cols,
    )
    if not features:
        raise ValueError("No numeric feature columns were selected for aggregation.")

    clean = table[group_cols + features].copy()
    for col in features:
        clean[col] = pd.to_numeric(clean[col], errors="coerce").replace(
            [np.inf, -np.inf], np.nan
        )

    grouped = clean.groupby(group_cols, dropna=False, sort=False)[features]
    method_low = method.lower()
    if method_low == "median":
        result = grouped.median(numeric_only=True)
    elif method_low == "mean":
        result = grouped.mean(numeric_only=True)
    elif method_low == "quantile":
        if not (0.0 <= float(quantile) <= 1.0):
            raise ValueError("quantile must be between 0 and 1.")
        result = grouped.quantile(float(quantile), numeric_only=True)
    else:
        raise ValueError("method must be one of: median, mean, quantile")
    return result.reset_index()


def profiles_to_long(
    table: pd.DataFrame,
    *,
    id_cols: Iterable[str],
    family_map: Mapping[str, str] | None = None,
    value_name: str = "value",
) -> pd.DataFrame:
    """Convert a wide profile table to canonical long-form measurements."""
    id_cols = [str(c) for c in id_cols]
    missing = [c for c in id_cols if c not in table.columns]
    if missing:
        raise KeyError(f"Identifier columns not found: {missing}")
    feature_cols = [c for c in table.columns if c not in id_cols]
    mapping = dict(family_map or build_feature_family_map(feature_cols, keep_unknown=True))
    long = table.melt(
        id_vars=id_cols,
        value_vars=feature_cols,
        var_name="feature_name",
        value_name=value_name,
    )
    long["feature_family"] = long["feature_name"].map(mapping).fillna("Other")
    return long
