"""Segmentation quality metrics for instance-label masks.

The primary Paper 1 metric is PQ50: panoptic quality using an instance IoU
matching threshold of 0.50.  This module also reports foreground IoU and Dice,
pixel precision/recall, object-count errors, instance precision/recall/F1,
segmentation quality (SQ50), recognition quality (RQ50), and interpretable
split/merge-like overlap counts.

The returned table uses the literal capitalization adopted by the prospective
Paper 1 dataset (``PQ50``, ``Dice``, ``IoU``, ``TP50`` ...), which minimizes
nomenclature drift when the package is used for regression testing against the
frozen study artifacts.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import distance_transform_edt
from skimage.segmentation import find_boundaries


@dataclass(frozen=True)
class OverlapPairs:
    gt_ids: np.ndarray
    pred_ids: np.ndarray
    intersections: np.ndarray
    unions: np.ndarray
    ious: np.ndarray


def _positive_ids_and_counts(mask: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    labels, counts = np.unique(mask, return_counts=True)
    keep = labels != 0
    return labels[keep].astype(np.int64), counts[keep].astype(np.int64)


def _overlap_pairs(gt: np.ndarray, pred: np.ndarray) -> OverlapPairs:
    """Return all GT/prediction instance pairs sharing at least one pixel."""
    gt_ids, gt_counts = _positive_ids_and_counts(gt)
    pred_ids, pred_counts = _positive_ids_and_counts(pred)
    gt_area = {int(i): int(c) for i, c in zip(gt_ids, gt_counts)}
    pred_area = {int(i): int(c) for i, c in zip(pred_ids, pred_counts)}

    both = (gt > 0) & (pred > 0)
    if not np.any(both):
        empty_i = np.array([], dtype=np.int64)
        empty_f = np.array([], dtype=float)
        return OverlapPairs(empty_i, empty_i.copy(), empty_i.copy(), empty_i.copy(), empty_f)

    pairs = np.column_stack((gt[both].astype(np.int64), pred[both].astype(np.int64)))
    unique_pairs, intersections = np.unique(pairs, axis=0, return_counts=True)
    unions = np.array(
        [
            gt_area[int(g)] + pred_area[int(p)] - int(inter)
            for (g, p), inter in zip(unique_pairs, intersections)
        ],
        dtype=np.int64,
    )
    ious = intersections.astype(float) / unions.astype(float)
    return OverlapPairs(
        gt_ids=unique_pairs[:, 0].astype(np.int64),
        pred_ids=unique_pairs[:, 1].astype(np.int64),
        intersections=intersections.astype(np.int64),
        unions=unions,
        ious=ious,
    )


def _greedy_iou_matching(
    pairs: OverlapPairs,
    threshold: float = 0.50,
) -> list[tuple[int, int, float]]:
    """Build a deterministic one-to-one match from IoU-qualified pairs.

    With non-overlapping instance masks, IoU > 0.5 already imposes uniqueness in
    ordinary cases. Sorting candidates by descending IoU additionally makes the
    exact 0.5 boundary deterministic and prevents duplicate object assignment.
    """
    candidates = [
        (int(g), int(p), float(iou))
        for g, p, iou in zip(pairs.gt_ids, pairs.pred_ids, pairs.ious)
        if float(iou) >= float(threshold)
    ]
    candidates.sort(key=lambda x: (-x[2], x[0], x[1]))
    used_gt: set[int] = set()
    used_pred: set[int] = set()
    matches: list[tuple[int, int, float]] = []
    for g, p, iou in candidates:
        if g in used_gt or p in used_pred:
            continue
        used_gt.add(g)
        used_pred.add(p)
        matches.append((g, p, iou))
    return matches


def boundary_metrics(
    gt: np.ndarray,
    pred: np.ndarray,
    tolerance_px: int,
) -> dict[str, float]:
    """Compute instance-boundary precision, recall and F1 at a pixel tolerance.

    Boundaries are extracted from the integer label image itself, so the metric
    includes both object-background contours and interfaces between touching
    instances with different labels. This is intentionally different from
    measuring only the external foreground contour of ``mask > 0``.
    """
    gt_b = find_boundaries(gt, mode="inner") & (gt > 0)
    pred_b = find_boundaries(pred, mode="inner") & (pred > 0)
    n_gt = int(np.count_nonzero(gt_b))
    n_pred = int(np.count_nonzero(pred_b))

    if n_gt == 0 and n_pred == 0:
        precision = recall = 1.0
    else:
        if n_pred == 0:
            precision = 0.0
        else:
            dist_to_gt = distance_transform_edt(~gt_b)
            precision = float(np.mean(dist_to_gt[pred_b] <= tolerance_px))
        if n_gt == 0:
            recall = 0.0
        else:
            dist_to_pred = distance_transform_edt(~pred_b)
            recall = float(np.mean(dist_to_pred[gt_b] <= tolerance_px))

    if precision == 0.0 and recall == 0.0:
        f1 = 0.0
    else:
        f1 = float(2 * precision * recall / (precision + recall))
    suffix = f"{int(tolerance_px)}px"
    return {
        f"boundary_precision_{suffix}": precision,
        f"boundary_recall_{suffix}": recall,
        f"boundary_f1_{suffix}": f1,
    }


def compute_segmentation_metrics(
    gt: np.ndarray,
    pred: np.ndarray,
    *,
    iou_threshold: float = 0.50,
    include_boundary: bool = True,
    boundary_tolerances: tuple[int, ...] = (1, 2),
) -> dict[str, object]:
    """Compute Paper 1-compatible segmentation metrics from two label masks.

    Parameters
    ----------
    gt, pred:
        Two-dimensional integer instance masks. Zero is background.
    iou_threshold:
        Instance matching threshold. Paper 1 used ``>= 0.50``.
    include_boundary:
        Also compute boundary precision/recall/F1 at the requested tolerances.
    boundary_tolerances:
        Pixel tolerances; Paper 1 used one and two pixels for the synthetic
        benchmark.

    Notes
    -----
    The historical metric names ``TP50``, ``FP50``, ``FN50``, ``SQ50``,
    ``RQ50`` and ``PQ50`` are retained for Paper 1 compatibility even when a
    caller supplies a non-default ``iou_threshold``. The exact threshold used is
    therefore also returned in the ``iou_threshold`` field and should be
    preserved in exported tables.
    """
    gt = np.asarray(gt)
    pred = np.asarray(pred)
    if not (0.0 <= float(iou_threshold) <= 1.0):
        raise ValueError("iou_threshold must be between 0 and 1.")
    if any(int(t) < 0 for t in boundary_tolerances):
        raise ValueError("boundary tolerances must be non-negative integers.")
    if gt.shape != pred.shape:
        raise ValueError(f"gt and pred must have identical shape; got {gt.shape} vs {pred.shape}")
    if gt.ndim != 2:
        raise ValueError("SegReliability v0.1 expects 2D instance-label masks.")
    if np.any(gt < 0) or np.any(pred < 0):
        raise ValueError("Instance labels must be non-negative integers.")
    gt = gt.astype(np.int64, copy=False)
    pred = pred.astype(np.int64, copy=False)

    gt_ids, _ = _positive_ids_and_counts(gt)
    pred_ids, _ = _positive_ids_and_counts(pred)
    gt_objects = int(len(gt_ids))
    pred_objects = int(len(pred_ids))
    count_error = int(pred_objects - gt_objects)
    abs_count_error = int(abs(count_error))
    relative_count_error = (
        float(count_error / gt_objects) if gt_objects > 0 else np.nan
    )
    zero_gt = gt_objects == 0
    zero_pred = pred_objects == 0

    gt_fg = gt > 0
    pred_fg = pred > 0
    gt_foreground_pixels = int(np.count_nonzero(gt_fg))
    pred_foreground_pixels = int(np.count_nonzero(pred_fg))
    intersection_pixels = int(np.count_nonzero(gt_fg & pred_fg))
    union_pixels = int(np.count_nonzero(gt_fg | pred_fg))
    fp_pixels = int(np.count_nonzero(~gt_fg & pred_fg))
    fn_pixels = int(np.count_nonzero(gt_fg & ~pred_fg))

    # Stage 05's frozen safe_div returns NaN for an undefined denominator.
    IoU = float(intersection_pixels / union_pixels) if union_pixels else np.nan
    denom_dice = gt_foreground_pixels + pred_foreground_pixels
    Dice = float(2 * intersection_pixels / denom_dice) if denom_dice else np.nan
    pixel_precision = (
        float(intersection_pixels / pred_foreground_pixels)
        if pred_foreground_pixels else np.nan
    )
    pixel_recall = (
        float(intersection_pixels / gt_foreground_pixels)
        if gt_foreground_pixels else np.nan
    )

    pairs = _overlap_pairs(gt, pred)
    positive_ious = pairs.ious
    matched_objects_any_overlap = int(len(positive_ious))
    mean_matched_IoU = float(np.mean(positive_ious)) if len(positive_ious) else 0.0
    median_matched_IoU = float(np.median(positive_ious)) if len(positive_ious) else 0.0

    matches = _greedy_iou_matching(pairs, threshold=iou_threshold)
    matched_ious = np.array([m[2] for m in matches], dtype=float)
    TP50 = int(len(matches))
    FP50 = int(pred_objects - TP50)
    FN50 = int(gt_objects - TP50)
    Precision50 = (
        float(TP50 / (TP50 + FP50)) if (TP50 + FP50) > 0 else np.nan
    )
    Recall50 = (
        float(TP50 / (TP50 + FN50)) if (TP50 + FN50) > 0 else np.nan
    )
    # Direct count formula remains defined with exactly one empty mask,
    # even though the corresponding precision or recall is undefined.
    denom_f1 = 2 * TP50 + FP50 + FN50
    F1_50 = float(2 * TP50 / denom_f1) if denom_f1 else np.nan

    denom_pq = TP50 + 0.5 * FP50 + 0.5 * FN50
    sum_iou = float(matched_ious.sum())
    SQ50 = float(sum_iou / TP50) if TP50 > 0 else np.nan
    RQ50 = float(TP50 / denom_pq) if denom_pq else np.nan
    PQ50 = float(sum_iou / denom_pq) if denom_pq else np.nan

    if len(pairs.ious):
        gt_overlap_counts: dict[int, int] = {}
        pred_overlap_counts: dict[int, int] = {}
        for g, p in zip(pairs.gt_ids, pairs.pred_ids):
            gt_overlap_counts[int(g)] = gt_overlap_counts.get(int(g), 0) + 1
            pred_overlap_counts[int(p)] = pred_overlap_counts.get(int(p), 0) + 1
    else:
        gt_overlap_counts = {}
        pred_overlap_counts = {}

    split_like_GT_objects = int(sum(v > 1 for v in gt_overlap_counts.values()))
    merge_like_prediction_objects = int(sum(v > 1 for v in pred_overlap_counts.values()))
    unmatched_GT_objects = int(sum(int(g) not in gt_overlap_counts for g in gt_ids))
    unmatched_prediction_objects = int(sum(int(p) not in pred_overlap_counts for p in pred_ids))

    result: dict[str, object] = {
        "iou_threshold": float(iou_threshold),
        "gt_objects": gt_objects,
        "pred_objects": pred_objects,
        "count_error": count_error,
        "abs_count_error": abs_count_error,
        "relative_count_error": relative_count_error,
        "zero_gt": bool(zero_gt),
        "zero_pred": bool(zero_pred),
        "gt_foreground_pixels": gt_foreground_pixels,
        "pred_foreground_pixels": pred_foreground_pixels,
        "intersection_pixels": intersection_pixels,
        "union_pixels": union_pixels,
        "fp_pixels": fp_pixels,
        "fn_pixels": fn_pixels,
        "IoU": IoU,
        "Dice": Dice,
        "pixel_precision": pixel_precision,
        "pixel_recall": pixel_recall,
        "matched_objects_any_overlap": matched_objects_any_overlap,
        "mean_matched_IoU": mean_matched_IoU,
        "median_matched_IoU": median_matched_IoU,
        "TP50": TP50,
        "FP50": FP50,
        "FN50": FN50,
        "Precision50": Precision50,
        "Recall50": Recall50,
        "F1_50": F1_50,
        "SQ50": SQ50,
        "RQ50": RQ50,
        "PQ50": PQ50,
        "split_like_GT_objects": split_like_GT_objects,
        "merge_like_prediction_objects": merge_like_prediction_objects,
        "unmatched_GT_objects": unmatched_GT_objects,
        "unmatched_prediction_objects": unmatched_prediction_objects,
    }

    if include_boundary:
        for tolerance in boundary_tolerances:
            result.update(boundary_metrics(gt, pred, int(tolerance)))
    return result
