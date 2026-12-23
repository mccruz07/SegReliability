"""Command-line interface for SegReliability."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from . import __version__
from .calibration import (
    bootstrap_threshold,
    calibrate_groups,
    fit_reliability_threshold,
    sensitivity_surface,
)
from .diagnostics import add_discordance_state, false_reassurance_summary, metric_distortion_spearman
from .distortion import compare_profile_tables, summarize_profile_distortion
from .io import (
    cellprofiler_feature_map,
    read_cellprofiler_csv,
    read_cellprofiler_sqlite,
    read_mask,
    read_table,
    write_json,
    write_mask,
    write_table,
)
from .metrics import compute_segmentation_metrics
from .paper1 import PAPER1_PRIMARY_CONTRACT, family_threshold_table, global_threshold_table
from .perturbations import generate_protocol_perturbations
from .profiles import aggregate_object_measurements, build_feature_family_map
from .protocols import PerturbationProtocol
from .reporting import validation_text_report
from .validation import validate_frozen_thresholds


def _csv_list(value: str | None) -> list[str]:
    if value is None or value.strip() == "":
        return []
    return [x.strip() for x in value.split(",") if x.strip()]


def _load_json_mapping(path: str | None) -> dict[str, str] | None:
    if path is None:
        return None
    return json.loads(Path(path).read_text(encoding="utf-8"))


_COMPOUND_TABLE_SUFFIXES = (
    ".csv.gz",
    ".tsv.gz",
    ".txt.gz",
    ".json.gz",
    ".parquet",
    ".csv",
    ".tsv",
    ".txt",
    ".json",
    ".pq",
)


def _derived_output_path(path: str | Path, suffix: str) -> Path:
    """Create a sibling output path without leaking compound source suffixes.

    For example, ``results.csv.gz`` plus ``__summary.csv`` becomes
    ``results__summary.csv`` rather than ``results.csv__summary.csv``.
    """
    source = Path(path)
    name = source.name
    low = name.lower()
    stem = name
    for known in _COMPOUND_TABLE_SUFFIXES:
        if low.endswith(known):
            stem = name[: -len(known)]
            break
    return source.with_name(stem + suffix)


def _cmd_protocol(args: argparse.Namespace) -> int:
    protocol = PerturbationProtocol.paper1()
    table = pd.DataFrame(protocol.describe())
    if args.output:
        write_table(table, args.output)
    else:
        print(table.to_string(index=False))
    print(f"\nProtocol: {protocol.name}; perturbations per context: {len(protocol.conditions)}")
    return 0


def _cmd_perturb(args: argparse.Namespace) -> int:
    mask = read_mask(args.mask)
    protocol = PerturbationProtocol.paper1()
    out_dir = Path(args.output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for condition, perturbed, metadata in generate_protocol_perturbations(
        mask,
        sample_id=args.sample_id,
        object_type=args.object_type,
        protocol=protocol,
    ):
        filename = f"{args.sample_id}__{args.object_type}__{condition.condition_id}.tif"
        path = out_dir / filename
        write_mask(path, perturbed)
        row = dict(metadata)
        row["mask_path"] = str(path)
        rows.append(row)
    manifest = pd.DataFrame(rows)
    manifest_path = out_dir / "perturbation_manifest.csv"
    manifest.to_csv(manifest_path, index=False)
    print(f"Wrote {len(manifest):,} perturbations to {out_dir}")
    print(f"Manifest: {manifest_path}")
    return 0


def _cmd_metrics(args: argparse.Namespace) -> int:
    gt = read_mask(args.gt)
    pred = read_mask(args.pred)
    metrics = compute_segmentation_metrics(
        gt,
        pred,
        iou_threshold=args.iou_threshold,
        include_boundary=not args.no_boundary,
    )
    if args.output:
        path = Path(args.output)
        if path.suffix.lower() == ".json":
            write_json(path, metrics)
        else:
            write_table(pd.DataFrame([metrics]), path)
        print(path)
    else:
        for key, value in metrics.items():
            print(f"{key:36s} {value}")
    return 0


def _cmd_ingest_cellprofiler(args: argparse.Namespace) -> int:
    if args.sqlite:
        table = read_cellprofiler_sqlite(args.input, table=args.sqlite_table)
    else:
        table = read_cellprofiler_csv(args.input)
    mapping = cellprofiler_feature_map(table, overrides=_load_json_mapping(args.family_map))
    write_table(table, args.output)
    mapping_path = _derived_output_path(args.output, ".feature_families.json")
    write_json(mapping_path, mapping)
    print(f"Rows: {len(table):,}; recognized measurement columns: {len(mapping):,}")
    print(f"Table: {args.output}\nFeature map: {mapping_path}")
    return 0


def _cmd_aggregate(args: argparse.Namespace) -> int:
    table = read_table(args.input)
    group_cols = _csv_list(args.group_cols)
    feature_cols = _csv_list(args.feature_cols) or None
    out = aggregate_object_measurements(
        table,
        group_cols=group_cols,
        feature_cols=feature_cols,
        method=args.method,
        quantile=args.quantile,
    )
    write_table(out, args.output)
    print(f"Aggregated {len(table):,} object rows into {len(out):,} profiles using {args.method}.")
    return 0


def _cmd_distortion(args: argparse.Namespace) -> int:
    gt = read_table(args.gt)
    pred = read_table(args.pred)
    keys = _csv_list(args.key_cols)
    features = _csv_list(args.feature_cols)
    if not keys or not features:
        raise ValueError("--key-cols and --feature-cols are required.")
    family_map = _load_json_mapping(args.family_map)
    if family_map is None:
        family_map = build_feature_family_map(features, keep_unknown=True)
    long = compare_profile_tables(
        gt,
        pred,
        key_cols=keys,
        feature_cols=features,
        family_map=family_map,
    )
    write_table(long, args.output)

    summaries = []
    family_parts = []
    grouper = keys[0] if len(keys) == 1 else keys
    for key, group in long.groupby(grouper, sort=False, dropna=False):
        keys_tuple = (key,) if len(keys) == 1 else tuple(key)
        global_summary, family_summary = summarize_profile_distortion(
            group,
            tolerance=args.sre_tolerance,
        )
        id_values = {col: value for col, value in zip(keys, keys_tuple)}
        summaries.append({**id_values, **global_summary})
        if len(family_summary):
            for _, row in family_summary.iterrows():
                family_parts.append({**id_values, **row.to_dict()})
    summary_path = _derived_output_path(args.output, "__summary.csv")
    family_path = _derived_output_path(args.output, "__families.csv")
    write_table(pd.DataFrame(summaries), summary_path)
    write_table(pd.DataFrame(family_parts), family_path)
    print(f"Feature-level SRE: {args.output}")
    print(f"Global summaries: {summary_path}")
    print(f"Family summaries: {family_path}")
    return 0


def _cmd_calibrate(args: argparse.Namespace) -> int:
    table = read_table(args.input)
    groups = _csv_list(args.group_cols)
    if groups:
        result = calibrate_groups(
            table,
            group_cols=groups,
            metric_col=args.metric_col,
            distortion_col=args.distortion_col,
            cluster_col=args.cluster_col,
            sre_tolerance=args.sre_tolerance,
            target_reliability=args.target_reliability,
            bootstrap_iterations=args.bootstrap,
            seed=args.seed,
        )
        write_table(result, args.output)
    else:
        fit = fit_reliability_threshold(
            table[args.metric_col],
            table[args.distortion_col],
            sre_tolerance=args.sre_tolerance,
            target_reliability=args.target_reliability,
        )
        payload = fit.to_dict()
        if args.bootstrap:
            if not args.cluster_col:
                raise ValueError("--cluster-col is required with --bootstrap.")
            boot, boot_summary = bootstrap_threshold(
                table,
                metric_col=args.metric_col,
                distortion_col=args.distortion_col,
                cluster_col=args.cluster_col,
                sre_tolerance=args.sre_tolerance,
                target_reliability=args.target_reliability,
                iterations=args.bootstrap,
                seed=args.seed,
            )
            payload.update(boot_summary)
            boot_path = _derived_output_path(args.output, "__bootstrap.csv")
            write_table(boot, boot_path)
        if Path(args.output).suffix.lower() == ".json":
            write_json(args.output, payload)
        else:
            write_table(pd.DataFrame([payload]), args.output)
    print(args.output)
    return 0


def _cmd_sensitivity(args: argparse.Namespace) -> int:
    table = read_table(args.input)
    tolerances = [float(x) for x in _csv_list(args.sre_tolerances)]
    targets = [float(x) for x in _csv_list(args.target_reliabilities)]
    out = sensitivity_surface(
        table,
        metric_col=args.metric_col,
        distortion_col=args.distortion_col,
        sre_tolerances=tolerances,
        target_reliabilities=targets,
    )
    write_table(out, args.output)
    print(args.output)
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    data = read_table(args.input)
    thresholds = read_table(args.thresholds)
    enriched, summary = validate_frozen_thresholds(
        data,
        thresholds,
        context_col=args.context_col,
        metric_col=args.metric_col,
        threshold_col=args.threshold_col,
        reliable_col=args.reliable_col,
        cluster_col=args.cluster_col,
        target_reliability=args.target_reliability,
        bootstrap_iterations=args.bootstrap,
        seed=args.seed,
    )
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    enriched_path = out / "validation_runs.csv"
    summary_path = out / "validation_summary.csv"
    report_path = out / "validation_report.txt"
    write_table(enriched, enriched_path)
    write_table(summary, summary_path)
    report_path.write_text(validation_text_report(summary), encoding="utf-8")
    print(summary.to_string(index=False))
    print(f"\nOutputs: {out}")
    return 0


def _cmd_diagnose(args: argparse.Namespace) -> int:
    table = read_table(args.input)
    if args.pass_col not in table.columns:
        raise KeyError(f"Missing pass column: {args.pass_col}")
    out = add_discordance_state(
        table,
        pass_col=args.pass_col,
        reliable_col=args.reliable_col,
    )
    write_table(out, args.output)
    groups = _csv_list(args.group_cols) or ["context"]
    summary = false_reassurance_summary(
        out,
        group_cols=groups,
        pass_col=args.pass_col,
        reliable_col=args.reliable_col,
    )
    summary_path = _derived_output_path(args.output, "__false_reassurance.csv")
    write_table(summary, summary_path)
    if args.metrics:
        metric_cols = _csv_list(args.metrics)
        corr = metric_distortion_spearman(
            out,
            metric_cols=metric_cols,
            distortion_col=args.distortion_col,
            group_col=args.correlation_group_col,
        )
        corr_path = _derived_output_path(args.output, "__metric_correlations.csv")
        write_table(corr, corr_path)
        print(f"Metric correlations: {corr_path}")
    print(f"Discordance table: {args.output}\nFalse reassurance: {summary_path}")
    return 0


def _cmd_paper1(args: argparse.Namespace) -> int:
    payload = {
        "primary_contract": PAPER1_PRIMARY_CONTRACT,
        "global_thresholds": global_threshold_table().to_dict(orient="records"),
        "family_thresholds": family_threshold_table().to_dict(orient="records"),
    }
    if args.output:
        write_json(args.output, payload)
        print(args.output)
    else:
        print(json.dumps(payload, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="segreliability",
        description=(
            "Task-aware validation of segmentation quality against downstream "
            "quantitative measurement reliability."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("protocol", help="Show the frozen Paper 1 perturbation protocol.")
    p.add_argument("--output", help="Optional CSV/JSON output path.")
    p.set_defaults(func=_cmd_protocol)

    p = sub.add_parser("perturb", help="Generate the 40 Paper 1 perturbations for one mask.")
    p.add_argument("--mask", required=True)
    p.add_argument("--sample-id", required=True)
    p.add_argument("--object-type", required=True)
    p.add_argument("--output-dir", required=True)
    p.set_defaults(func=_cmd_perturb)

    p = sub.add_parser("metrics", help="Compute segmentation quality metrics for GT and prediction masks.")
    p.add_argument("--gt", required=True)
    p.add_argument("--pred", required=True)
    p.add_argument(
        "--iou-threshold",
        type=float,
        default=0.50,
        help=(
            "IoU threshold for one-to-one instance matching. Paper 1 used 0.50; "
            "historical TP50/PQ50 field names are retained and the exact threshold "
            "is recorded in the iou_threshold output column."
        ),
    )
    p.add_argument("--no-boundary", action="store_true")
    p.add_argument("--output")
    p.set_defaults(func=_cmd_metrics)

    p = sub.add_parser("ingest-cellprofiler", help="Import CellProfiler CSV or SQLite measurements.")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--sqlite", action="store_true")
    p.add_argument("--sqlite-table", default="Per_Object")
    p.add_argument("--family-map", help="Optional JSON feature-to-family overrides.")
    p.set_defaults(func=_cmd_ingest_cellprofiler)

    p = sub.add_parser("aggregate", help="Aggregate object measurements to profiles; median is Paper 1 default.")
    p.add_argument("--input", required=True)
    p.add_argument("--group-cols", required=True, help="Comma-separated grouping columns.")
    p.add_argument("--feature-cols", help="Optional comma-separated feature columns.")
    p.add_argument("--method", choices=["median", "mean", "quantile"], default="median")
    p.add_argument("--quantile", type=float, default=0.5)
    p.add_argument("--output", required=True)
    p.set_defaults(func=_cmd_aggregate)

    p = sub.add_parser("distortion", help="Compare matched GT/predicted profiles using feature-level SRE.")
    p.add_argument("--gt", required=True)
    p.add_argument("--pred", required=True)
    p.add_argument("--key-cols", required=True)
    p.add_argument("--feature-cols", required=True)
    p.add_argument("--family-map", help="Optional JSON feature-to-family mapping.")
    p.add_argument("--sre-tolerance", type=float, default=0.20)
    p.add_argument("--output", required=True)
    p.set_defaults(func=_cmd_distortion)

    p = sub.add_parser("calibrate", help="Calibrate a segmentation-quality requirement with isotonic regression.")
    p.add_argument("--input", required=True)
    p.add_argument("--metric-col", default="PQ50")
    p.add_argument("--distortion-col", default="mean_sre")
    p.add_argument("--group-cols", help="Optional comma-separated groups such as context or context,family.")
    p.add_argument("--cluster-col", default="pair_key")
    p.add_argument("--sre-tolerance", type=float, default=0.20)
    p.add_argument("--target-reliability", type=float, default=0.95)
    p.add_argument("--bootstrap", type=int, default=300)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--output", required=True)
    p.set_defaults(func=_cmd_calibrate)

    p = sub.add_parser("sensitivity", help="Evaluate alternative SRE tolerances and reliability targets.")
    p.add_argument("--input", required=True)
    p.add_argument("--metric-col", default="PQ50")
    p.add_argument("--distortion-col", default="mean_sre")
    p.add_argument("--sre-tolerances", default="0.10,0.20,0.30")
    p.add_argument("--target-reliabilities", default="0.90,0.95")
    p.add_argument("--output", required=True)
    p.set_defaults(func=_cmd_sensitivity)

    p = sub.add_parser("validate", help="Apply frozen thresholds prospectively without refitting.")
    p.add_argument("--input", required=True)
    p.add_argument("--thresholds", required=True)
    p.add_argument("--context-col", default="context")
    p.add_argument("--metric-col", default="PQ50")
    p.add_argument("--threshold-col", default="threshold")
    p.add_argument("--reliable-col", default="measurement_reliable")
    p.add_argument("--cluster-col", default="context_uid")
    p.add_argument("--target-reliability", type=float, default=0.95)
    p.add_argument("--bootstrap", type=int, default=300)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--output-dir", required=True)
    p.set_defaults(func=_cmd_validate)

    p = sub.add_parser("diagnose", help="Classify threshold/outcome discordance and false reassurance.")
    p.add_argument("--input", required=True)
    p.add_argument("--pass-col", default="passes_frozen_threshold")
    p.add_argument("--reliable-col", default="measurement_reliable")
    p.add_argument("--group-cols", default="context")
    p.add_argument("--metrics", help="Optional comma-separated segmentation metrics for Spearman diagnostics.")
    p.add_argument("--distortion-col", default="mean_sre")
    p.add_argument("--correlation-group-col", default="context")
    p.add_argument("--output", required=True)
    p.set_defaults(func=_cmd_diagnose)

    p = sub.add_parser("paper1-contract", help="Print or save the frozen Paper 1 software-regression contract.")
    p.add_argument("--output")
    p.set_defaults(func=_cmd_paper1)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:  # CLI boundary: concise user-facing failure, full exception type.
        print(f"ERROR [{type(exc).__name__}]: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
