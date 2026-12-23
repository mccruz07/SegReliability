"""Human-readable and machine-readable reporting helpers."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


def json_native(value):
    """Convert NumPy/pandas values to strict JSON-compatible Python objects."""
    if isinstance(value, dict):
        return {str(k): json_native(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_native(v) for v in value]
    if isinstance(value, pd.DataFrame):
        return [json_native(r) for r in value.to_dict(orient="records")]
    if isinstance(value, pd.Series):
        return json_native(value.to_dict())
    if value is pd.NA:
        return None
    if isinstance(value, np.ndarray):
        return [json_native(v) for v in value.tolist()]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def write_json(path: str | Path, payload) -> Path:
    """Write strict JSON with no NaN/Inf literals."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = json_native(payload)
    path.write_text(
        json.dumps(clean, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    return path


def validation_text_report(summary: pd.DataFrame) -> str:
    """Create a compact prospective-validation report."""
    lines = [
        "SegReliability prospective validation",
        "=" * 40,
    ]
    for _, row in summary.iterrows():
        context = row.get("context", "context")
        rel = row.get("reliability_above_threshold", np.nan)
        rel_text = "NOT ESTIMABLE" if not np.isfinite(rel) else f"{float(rel):.4f}"
        lines.extend(
            [
                "",
                str(context),
                f"  threshold              : {row.get('frozen_threshold', np.nan):.6f}",
                f"  n pass                 : {int(row.get('n_pass', 0))}",
                f"  coverage               : {row.get('coverage', np.nan):.4f}",
                f"  reliability among pass : {rel_text}",
                f"  status                 : {row.get('validation_status', '')}",
            ]
        )
    return "\n".join(lines) + "\n"
