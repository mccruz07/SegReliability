"""Generic regression comparator for archived Paper 1 tables.

This script is intentionally schema-explicit. It compares one observed table to
one frozen reference table using user-provided keys and columns, reports exact
and tolerance-based mismatches, and exits non-zero when the contract fails.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from segreliability.io import read_table


def csv_list(text: str) -> list[str]:
    return [x.strip() for x in text.split(",") if x.strip()]


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--expected", required=True)
    p.add_argument("--observed", required=True)
    p.add_argument("--keys", required=True, help="Comma-separated unique join keys")
    p.add_argument("--columns", required=True, help="Comma-separated values to compare")
    p.add_argument("--atol", type=float, default=1e-12)
    p.add_argument("--rtol", type=float, default=1e-10)
    p.add_argument("--output", default="regression_comparison.csv")
    args = p.parse_args(argv)

    keys = csv_list(args.keys)
    cols = csv_list(args.columns)
    exp = read_table(args.expected)
    obs = read_table(args.observed)
    for label, table in [("expected", exp), ("observed", obs)]:
        missing = [c for c in keys + cols if c not in table.columns]
        if missing:
            raise KeyError(f"{label} table missing columns: {missing}")
        if table[keys].duplicated().any():
            raise ValueError(f"{label} table has duplicate regression keys")

    merged = exp[keys + cols].merge(
        obs[keys + cols],
        on=keys,
        how="outer",
        suffixes=("__expected", "__observed"),
        indicator=True,
        validate="one_to_one",
    )
    rows = []
    for col in cols:
        e = merged[f"{col}__expected"]
        o = merged[f"{col}__observed"]
        e_num = pd.to_numeric(e, errors="coerce")
        o_num = pd.to_numeric(o, errors="coerce")
        numeric = e_num.notna() | o_num.notna()
        match = pd.Series(False, index=merged.index)
        if numeric.any():
            match.loc[numeric] = np.isclose(
                e_num.loc[numeric].to_numpy(float),
                o_num.loc[numeric].to_numpy(float),
                atol=args.atol,
                rtol=args.rtol,
                equal_nan=True,
            )
        if (~numeric).any():
            match.loc[~numeric] = (
                e.loc[~numeric].astype("string").fillna("<NA>")
                == o.loc[~numeric].astype("string").fillna("<NA>")
            )
        rows.append(
            {
                "column": col,
                "n_rows": int(len(merged)),
                "n_mismatch": int((~match).sum()),
                "all_match": bool(match.all()),
            }
        )

    summary = pd.DataFrame(rows)
    summary.to_csv(args.output, index=False)
    key_complete = bool((merged["_merge"] == "both").all())
    passed = key_complete and bool(summary["all_match"].all())
    print(summary.to_string(index=False))
    print(f"\nAll keys matched: {key_complete}")
    print(f"Regression status: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
