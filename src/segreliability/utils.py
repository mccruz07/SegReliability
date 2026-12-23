"""Internal helpers shared across SegReliability modules."""

from __future__ import annotations

import numpy as np
import pandas as pd


def nullable_boolean(series: pd.Series, *, name: str | None = None) -> pd.Series:
    """Coerce a boolean-like Series to pandas' nullable BooleanDtype.

    Missing values remain ``pd.NA`` rather than being interpreted through Python
    truthiness. Accepted non-missing values are booleans, numeric 0/1, and common
    textual boolean tokens. Unexpected values raise ``ValueError`` so that a
    malformed input table cannot silently alter reliability counts.
    """
    source = pd.Series(series, copy=False)
    out = pd.Series(pd.NA, index=source.index, dtype="boolean")

    if pd.api.types.is_bool_dtype(source.dtype):
        return source.astype("boolean")

    true_tokens = {"true", "t", "1", "yes", "y"}
    false_tokens = {"false", "f", "0", "no", "n"}

    bad: list[object] = []
    for idx, value in source.items():
        if pd.isna(value):
            continue
        if isinstance(value, (bool, np.bool_)):
            out.at[idx] = bool(value)
            continue
        if isinstance(value, (int, np.integer)) and int(value) in (0, 1):
            out.at[idx] = bool(int(value))
            continue
        if isinstance(value, (float, np.floating)):
            if np.isfinite(value) and float(value) in (0.0, 1.0):
                out.at[idx] = bool(int(value))
                continue
        if isinstance(value, str):
            token = value.strip().lower()
            if token in true_tokens:
                out.at[idx] = True
                continue
            if token in false_tokens:
                out.at[idx] = False
                continue
        bad.append(value)

    if bad:
        label = name or getattr(series, "name", None) or "boolean column"
        examples = bad[:5]
        raise ValueError(
            f"{label!r} contains non-boolean values that cannot be interpreted safely: {examples}"
        )

    return out
