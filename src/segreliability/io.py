"""Input/output adapters for masks and quantitative measurement tables."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Mapping

import numpy as np
import pandas as pd
import tifffile

from .profiles import build_feature_family_map
from .reporting import write_json


def _squeeze_singleton_plane(arr: np.ndarray) -> np.ndarray:
    """Collapse one singleton axis when it yields a two-dimensional mask."""
    if arr.ndim == 2:
        return arr
    if arr.ndim == 3:
        for axis, size in enumerate(arr.shape):
            if size != 1:
                continue
            candidate = np.squeeze(arr, axis=axis)
            if candidate.ndim == 2:
                return candidate
    return arr


def _validated_integer_mask(mask: np.ndarray) -> np.ndarray:
    """Return a non-negative 2D signed-int64 label mask without silent overflow."""
    arr = _squeeze_singleton_plane(np.asarray(mask))
    if arr.ndim != 2:
        raise ValueError(f"Expected a 2D mask, found shape {arr.shape}.")

    if not np.issubdtype(arr.dtype, np.integer):
        finite = np.all(np.isfinite(arr))
        integer_like = finite and np.allclose(arr, np.round(arr))
        if not integer_like:
            raise ValueError("Mask contains non-integer labels.")
        arr = np.round(arr)

    if np.any(arr < 0):
        raise ValueError("Mask labels must be non-negative.")

    # Convert through uint64/int64 bounds explicitly. This prevents a uint32 or
    # uint64 label from silently wrapping to a negative int32 value.
    if np.issubdtype(arr.dtype, np.unsignedinteger):
        max_label = int(arr.max(initial=0))
        if max_label > np.iinfo(np.int64).max:
            raise OverflowError(
                "Mask contains a label larger than the maximum supported signed int64 value."
            )
    else:
        max_label = int(np.max(arr, initial=0))
        if max_label > np.iinfo(np.int64).max:
            raise OverflowError(
                "Mask contains a label larger than the maximum supported signed int64 value."
            )

    return arr.astype(np.int64, copy=False)


def read_mask(path: str | Path) -> np.ndarray:
    """Read a 2D integer label mask from TIFF or NumPy format.

    Singleton channel/plane axes such as ``(1, H, W)`` and ``(H, W, 1)`` are
    accepted because they are common in Fiji, QuPath and microscopy exporters.
    Labels are returned as signed 64-bit integers to avoid silent overflow for
    valid ``uint32`` instance identifiers.
    """
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in {".tif", ".tiff"}:
        arr = tifffile.imread(path)
    elif suffix == ".npy":
        arr = np.load(path)
    else:
        raise ValueError("Supported mask formats are TIFF/TIF and NPY.")
    return _validated_integer_mask(arr)


def write_mask(path: str | Path, mask: np.ndarray) -> None:
    """Write a 2D non-negative instance mask to TIFF or NPY without label overflow."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    arr64 = _validated_integer_mask(mask)

    # Preserve the compact Paper 1 representation when possible while retaining
    # large identifiers safely when necessary.
    max_label = int(arr64.max(initial=0))
    arr = arr64.astype(np.int32) if max_label <= np.iinfo(np.int32).max else arr64

    if path.suffix.lower() in {".tif", ".tiff"}:
        tifffile.imwrite(path, arr, compression=None)
    elif path.suffix.lower() == ".npy":
        np.save(path, arr)
    else:
        raise ValueError("Supported mask formats are TIFF/TIF and NPY.")


def _table_kind(path: Path) -> str:
    """Return the logical table format, including common gzip-compressed text files."""
    name = path.name.lower()
    for suffix, kind in (
        (".csv.gz", "csv"),
        (".tsv.gz", "tsv"),
        (".txt.gz", "tsv"),
        (".json.gz", "json"),
        (".csv", "csv"),
        (".tsv", "tsv"),
        (".txt", "tsv"),
        (".parquet", "parquet"),
        (".pq", "parquet"),
        (".json", "json"),
    ):
        if name.endswith(suffix):
            return kind
    raise ValueError(f"Unsupported table format: {''.join(path.suffixes) or path.suffix}")


def read_table(path: str | Path, **kwargs) -> pd.DataFrame:
    """Read CSV, TSV, Parquet, or JSON-record tables, optionally gzip-compressed."""
    path = Path(path)
    kind = _table_kind(path)
    if kind == "csv":
        return pd.read_csv(path, **kwargs)
    if kind == "tsv":
        return pd.read_csv(path, sep="\t", **kwargs)
    if kind == "parquet":
        try:
            return pd.read_parquet(path, **kwargs)
        except ImportError as exc:
            raise ImportError(
                "Parquet support requires pyarrow or fastparquet. Install "
                "SegReliability with: pip install 'segreliability[parquet]'"
            ) from exc
    if kind == "json":
        return pd.read_json(path, orient="records", **kwargs)
    raise AssertionError("Unreachable table format branch.")


def write_table(table: pd.DataFrame, path: str | Path, **kwargs) -> None:
    """Write CSV, TSV, Parquet, or JSON-record tables, optionally gzip-compressed."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    kind = _table_kind(path)
    if kind == "csv":
        table.to_csv(path, index=False, **kwargs)
        return
    if kind == "tsv":
        table.to_csv(path, sep="\t", index=False, **kwargs)
        return
    if kind == "parquet":
        try:
            table.to_parquet(path, index=False, **kwargs)
        except ImportError as exc:
            raise ImportError(
                "Parquet support requires pyarrow or fastparquet. Install "
                "SegReliability with: pip install 'segreliability[parquet]'"
            ) from exc
        return
    if kind == "json":
        table.to_json(path, orient="records", indent=2, **kwargs)
        return
    raise AssertionError("Unreachable table format branch.")


def read_cellprofiler_csv(path: str | Path) -> pd.DataFrame:
    """Read a CellProfiler spreadsheet export without altering column names."""
    return pd.read_csv(path)


def read_cellprofiler_sqlite(
    path: str | Path,
    *,
    table: str = "Per_Object",
) -> pd.DataFrame:
    """Read a CellProfiler SQLite table.

    The adapter does not assume a particular pipeline schema; it preserves all
    native CellProfiler columns so that metadata and measurements remain
    auditable. ``Per_Object`` is the default because Paper 1 aggregated
    object-level measurements by image using the median.
    """
    path = Path(path)
    with sqlite3.connect(path) as conn:
        available = pd.read_sql_query(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name", conn
        )["name"].tolist()
        if table not in available:
            raise KeyError(f"Table {table!r} not found. Available tables: {available}")
        return pd.read_sql_query(f'SELECT * FROM "{table}"', conn)


def cellprofiler_feature_map(
    table: pd.DataFrame,
    *,
    overrides: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Map recognized CellProfiler measurement columns to canonical families."""
    return build_feature_family_map(table.columns, overrides=overrides, keep_unknown=False)


def read_morpholibj_csv(
    path: str | Path,
    *,
    family_map: Mapping[str, str] | None = None,
) -> tuple[pd.DataFrame, dict[str, str]]:
    """Read a MorphoLibJ/Fiji CSV and return data plus an explicit family map.

    MorphoLibJ is treated as an interoperable measurement provider rather than a
    runtime dependency. If feature names are not recognizable, callers should
    supply ``family_map`` instead of relying on silent guesses.
    """
    table = pd.read_csv(path)
    mapping = build_feature_family_map(
        table.columns,
        overrides=family_map,
        keep_unknown=True,
    )
    return table, mapping
