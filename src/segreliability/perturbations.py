"""Controlled perturbations of instance-label masks.

The implementations in this module preserve the scientific semantics frozen in
Paper 1.  They operate on integer instance masks where zero is background and
positive integers identify objects.  Stochastic-looking operations use stable
SHA256-derived seeds so that the same sample, object type, severity and replicate
produce the same perturbation across runs and machines.
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict
from typing import Iterator

import numpy as np
from scipy.ndimage import binary_erosion, distance_transform_edt
from skimage.draw import line
from skimage.measure import regionprops
from skimage.morphology import disk
from skimage.segmentation import expand_labels

from .protocols import PerturbationCondition, PerturbationProtocol


SHIFT_DIRECTIONS: dict[str, tuple[int, int]] = {
    "N": (-1, 0),
    "S": (1, 0),
    "E": (0, 1),
    "W": (0, -1),
}


def instance_ids(mask: np.ndarray) -> np.ndarray:
    """Return non-zero instance identifiers in ascending order."""
    ids = np.unique(np.asarray(mask))
    return ids[ids != 0]


def stable_seed(
    sample_id: object,
    object_type: object,
    error_type: object,
    severity: object,
    replicate: int = 0,
) -> int:
    """Return the 32-bit SHA256-derived deterministic seed used by Paper 1."""
    text = f"{sample_id}|{object_type}|{error_type}|{severity}|{replicate}"
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return int.from_bytes(digest[:4], byteorder="little", signed=False)


def stable_shift_direction(sample_id: object) -> str:
    """Assign one deterministic cardinal direction to a sample.

    Paper 1 used a stable SHA256-derived cardinal direction so that requested
    shift distance equals the actual Euclidean displacement.  Direction is
    intentionally tied to the sample rather than severity; all shift levels for
    the same sample therefore move along the same axis and direction.
    """
    digest = hashlib.sha256(str(sample_id).encode("utf-8")).digest()
    # Frozen Paper1_Production_v0.3 helper: the first byte and N/S/E/W
    # ordering are part of the artifact identity, not interchangeable RNGs.
    return ("N", "S", "E", "W")[digest[0] % 4]


def translate_mask(mask: np.ndarray, dy: int, dx: int) -> np.ndarray:
    """Translate a label mask without wrap-around; cropped pixels are lost."""
    mask = np.asarray(mask, dtype=np.int64)
    out = np.zeros_like(mask, dtype=np.int64)
    h, w = mask.shape

    src_r0 = max(0, -dy)
    src_r1 = min(h, h - dy)
    src_c0 = max(0, -dx)
    src_c1 = min(w, w - dx)
    dst_r0 = max(0, dy)
    dst_r1 = min(h, h + dy)
    dst_c0 = max(0, dx)
    dst_c1 = min(w, w + dx)

    if src_r1 > src_r0 and src_c1 > src_c0:
        out[dst_r0:dst_r1, dst_c0:dst_c1] = mask[
            src_r0:src_r1, src_c0:src_c1
        ]
    return out


def perturb_erosion(mask: np.ndarray, radius_px: int) -> tuple[np.ndarray, dict]:
    """Erode each instance independently while preserving surviving labels.

    The operation is evaluated in an object bounding box expanded by the erosion
    radius. This is pixel-equivalent to eroding each object on the full image,
    but avoids repeating a full-frame binary morphology operation for every
    instance in dense images.
    """
    mask = np.asarray(mask, dtype=np.int64)
    output = np.zeros_like(mask, dtype=np.int64)
    ids = instance_ids(mask)
    radius = int(radius_px)
    if radius < 0:
        raise ValueError("radius_px must be non-negative.")
    footprint = disk(radius)
    deleted_ids: list[int] = []
    h, w = mask.shape
    props = {int(p.label): p.bbox for p in regionprops(mask)}

    for label_id_raw in ids:
        label_id = int(label_id_raw)
        minr, minc, maxr, maxc = props[label_id]
        r0 = max(0, minr - radius)
        c0 = max(0, minc - radius)
        r1 = min(h, maxr + radius)
        c1 = min(w, maxc + radius)

        binary = mask[r0:r1, c0:c1] == label_id
        eroded = binary_erosion(binary, structure=footprint)
        if np.any(eroded):
            target = output[r0:r1, c0:c1]
            target[eroded] = label_id
        else:
            deleted_ids.append(label_id)

    return output, {
        "error_type": "erosion",
        "radius_px": int(radius_px),
        "n_before": int(len(ids)),
        "n_after": int(len(instance_ids(output))),
        "n_deleted": int(len(deleted_ids)),
        "deleted_ids": deleted_ids,
    }


def perturb_dilation(mask: np.ndarray, radius_px: int) -> tuple[np.ndarray, dict]:
    """Expand labels by nearest-object assignment without introducing overlap."""
    mask = np.asarray(mask, dtype=np.int64)
    ids_before = instance_ids(mask)
    output = expand_labels(mask, distance=int(radius_px)).astype(np.int64)
    ids_after = instance_ids(output)
    changed_pixels = np.count_nonzero(output != mask)
    return output, {
        "error_type": "dilation",
        "radius_px": int(radius_px),
        "n_before": int(len(ids_before)),
        "n_after": int(len(ids_after)),
        "changed_pixels": int(changed_pixels),
        "changed_fraction_image": float(changed_pixels / mask.size),
    }


def perturb_shift(
    mask: np.ndarray,
    distance_px: int,
    sample_id: object,
) -> tuple[np.ndarray, dict]:
    """Translate the complete instance mask in a deterministic cardinal direction."""
    mask = np.asarray(mask, dtype=np.int64)
    direction = stable_shift_direction(sample_id)
    uy, ux = SHIFT_DIRECTIONS[direction]
    dy = int(uy * int(distance_px))
    dx = int(ux * int(distance_px))
    ids_before = instance_ids(mask)
    foreground_before = int(np.count_nonzero(mask))
    output = translate_mask(mask, dy, dx)
    ids_after = instance_ids(output)
    foreground_after = int(np.count_nonzero(output))
    lost_ids = sorted(set(map(int, ids_before)) - set(map(int, ids_after)))
    fraction_area_lost = (
        (foreground_before - foreground_after) / foreground_before
        if foreground_before > 0
        else 0.0
    )
    return output, {
        "error_type": "shift",
        "distance_px": int(distance_px),
        "direction": direction,
        "dy": dy,
        "dx": dx,
        "n_before": int(len(ids_before)),
        "n_after": int(len(ids_after)),
        "n_objects_lost": int(len(lost_ids)),
        "lost_ids": lost_ids,
        "foreground_before": foreground_before,
        "foreground_after": foreground_after,
        "fraction_area_lost_border": float(fraction_area_lost),
    }


def perturb_missing(
    mask: np.ndarray,
    fraction_objects: float,
    sample_id: object,
    object_type: object,
    replicate: int = 0,
) -> tuple[np.ndarray, dict]:
    """Remove a deterministic pseudo-random fraction of complete instances."""
    mask = np.asarray(mask, dtype=np.int64)
    ids = instance_ids(mask)
    n_before = len(ids)
    if n_before == 0:
        return mask.copy(), {
            "error_type": "missing",
            "fraction_requested": float(fraction_objects),
            "replicate": int(replicate),
            "n_before": 0,
            "n_removed": 0,
            "n_after": 0,
            "actual_fraction_removed": 0.0,
            "foreground_fraction_removed": 0.0,
            "removed_ids": [],
        }

    n_remove = max(1, int(np.round(n_before * float(fraction_objects))))
    n_remove = min(n_remove, n_before)
    seed = stable_seed(
        sample_id, object_type, "missing", fraction_objects, replicate
    )
    rng = np.random.default_rng(seed)
    removed_ids = rng.choice(ids, size=n_remove, replace=False)
    output = mask.copy()
    output[np.isin(output, removed_ids)] = 0
    n_after = len(instance_ids(output))
    foreground_before = np.count_nonzero(mask)
    foreground_after = np.count_nonzero(output)
    area_removed_fraction = (
        (foreground_before - foreground_after) / foreground_before
        if foreground_before > 0
        else 0.0
    )
    return output, {
        "error_type": "missing",
        "fraction_requested": float(fraction_objects),
        "replicate": int(replicate),
        "seed": int(seed),
        "n_before": int(n_before),
        "n_removed": int(n_remove),
        "n_after": int(n_after),
        "actual_fraction_removed": float(n_remove / n_before),
        "foreground_fraction_removed": float(area_removed_fraction),
        "removed_ids": [int(x) for x in removed_ids],
    }


def closest_pixels_between_objects(
    mask: np.ndarray, id1: int, id2: int
) -> tuple[np.ndarray | None, np.ndarray | None]:
    """Locate the closest pixel pair between two instances."""
    obj1 = mask == id1
    obj2 = mask == id2
    if not np.any(obj1) or not np.any(obj2):
        return None, None
    distance_to_obj1 = distance_transform_edt(~obj1)
    coords2 = np.argwhere(obj2)
    distances2 = distance_to_obj1[coords2[:, 0], coords2[:, 1]]
    p2 = coords2[np.argmin(distances2)]
    coords1 = np.argwhere(obj1)
    squared_distances = (
        (coords1[:, 0] - p2[0]) ** 2 + (coords1[:, 1] - p2[1]) ** 2
    )
    p1 = coords1[np.argmin(squared_distances)]
    return p1, p2


def candidate_merge_pairs_boundary(mask: np.ndarray) -> list[tuple[float, int, int]]:
    """Find deterministic candidate pairs by minimum object-to-object distance."""
    mask = np.asarray(mask, dtype=np.int64)
    ids = instance_ids(mask)
    candidate_dict: dict[tuple[int, int], float] = {}
    for id1_raw in ids:
        id1 = int(id1_raw)
        distance_map = distance_transform_edt(~(mask == id1))
        best_id: int | None = None
        best_distance = np.inf
        for id2_raw in ids:
            id2 = int(id2_raw)
            if id2 == id1:
                continue
            d = float(distance_map[mask == id2].min())
            if d < best_distance:
                best_distance = d
                best_id = id2
        if best_id is None:
            continue
        pair = tuple(sorted((id1, best_id)))
        if pair not in candidate_dict or best_distance < candidate_dict[pair]:
            candidate_dict[pair] = best_distance
    pairs = [
        (float(distance), int(id1), int(id2))
        for (id1, id2), distance in candidate_dict.items()
    ]
    pairs.sort(key=lambda x: x[0])
    return pairs


def connect_objects(
    output: np.ndarray,
    original_mask: np.ndarray,
    id_keep: int,
    id_merge: int,
) -> tuple[np.ndarray, int]:
    """Merge two labels and add a straight bridge only through background.

    Pixels belonging to a third object are never overwritten. If such an object
    blocks the Bresenham path, the retained label can therefore consist of
    disconnected islands while still representing one instance identifier. This
    behavior is preserved intentionally because it is part of the audited Paper 1
    reference semantics.
    """
    p1, p2 = closest_pixels_between_objects(original_mask, id_keep, id_merge)
    if p1 is None or p2 is None:
        return output, 0
    output[output == id_merge] = id_keep
    rr, cc = line(int(p1[0]), int(p1[1]), int(p2[0]), int(p2[1]))
    bridge_pixels = 0
    for r, c in zip(rr, cc):
        current_label = output[r, c]
        if current_label == 0 or current_label == id_keep:
            if current_label == 0:
                bridge_pixels += 1
            output[r, c] = id_keep
    return output, bridge_pixels


def perturb_merge(
    mask: np.ndarray,
    fraction_objects: float,
    sample_id: object,
    object_type: object,
    replicate: int = 0,
) -> tuple[np.ndarray, dict]:
    """Merge nearest disjoint pairs while preventing third-object overwrite.

    This is the validated reference semantics from Paper 1. The production
    benchmark used an optimized candidate-search implementation that was shown
    to be pixel-identical to this reference algorithm; using the reference path
    here prioritizes auditability over benchmark-specific speed.
    """
    mask = np.asarray(mask, dtype=np.int64)
    ids = instance_ids(mask)
    n_before = len(ids)
    if n_before < 2:
        return mask.copy(), {
            "error_type": "merge",
            "fraction_requested": float(fraction_objects),
            "replicate": int(replicate),
            "n_before": int(n_before),
            "target_pairs": 0,
            "n_pairs": 0,
            "n_objects_involved": 0,
            "actual_fraction_involved": 0.0,
            "n_after": int(n_before),
            "object_count_change": 0,
            "total_bridge_pixels": 0,
            "pairs": [],
        }

    target_objects = int(np.round(n_before * float(fraction_objects)))
    target_objects = max(2, target_objects)
    if target_objects % 2 != 0:
        target_objects += 1
    target_objects = min(target_objects, n_before)
    if target_objects % 2 != 0:
        target_objects -= 1
    target_pairs = target_objects // 2

    candidates = candidate_merge_pairs_boundary(mask)
    selected_pairs: list[tuple[float, int, int]] = []
    used_ids: set[int] = set()
    for distance, id1, id2 in candidates:
        if id1 in used_ids or id2 in used_ids:
            continue
        selected_pairs.append((distance, id1, id2))
        used_ids.add(id1)
        used_ids.add(id2)
        if len(selected_pairs) >= target_pairs:
            break

    output = mask.copy()
    merge_info: list[dict] = []
    total_bridge_pixels = 0
    for distance, id1, id2 in selected_pairs:
        output, bridge_pixels = connect_objects(
            output, mask, id1, id2
        )
        total_bridge_pixels += bridge_pixels
        merge_info.append(
            {
                "id_keep": int(id1),
                "id_merge": int(id2),
                "boundary_distance_px": float(distance),
                "bridge_pixels": int(bridge_pixels),
            }
        )

    n_after = len(instance_ids(output))
    n_pairs = len(selected_pairs)
    actual_objects_involved = 2 * n_pairs
    return output, {
        "error_type": "merge",
        "fraction_requested": float(fraction_objects),
        "replicate": int(replicate),
        "n_before": int(n_before),
        "target_pairs": int(target_pairs),
        "n_pairs": int(n_pairs),
        "n_objects_involved": int(actual_objects_involved),
        "actual_fraction_involved": float(actual_objects_involved / n_before),
        "n_after": int(n_after),
        "object_count_change": int(n_after - n_before),
        "total_bridge_pixels": int(total_bridge_pixels),
        "pairs": merge_info,
    }


def split_single_object(
    output: np.ndarray,
    label_id: int,
    new_label_id: int,
    min_fragment_area: int = 5,
) -> tuple[np.ndarray, bool, dict]:
    """Split one object by a PCA-derived linear half-plane through its centroid.

    Pixels are partitioned by the sign of their projection onto the axis
    orthogonal to the first principal component. Connectivity is not enforced
    after the partition; a strongly concave object can therefore yield one label
    represented by more than one connected component. This audited behavior is
    retained for Paper 1 reproducibility.
    """
    coords = np.argwhere(output == label_id)
    area = len(coords)
    if area < 2 * min_fragment_area:
        return output, False, {
            "label_id": int(label_id),
            "reason": "object_too_small",
            "original_area": int(area),
        }
    centroid = coords.mean(axis=0)
    centered = coords - centroid
    try:
        _, _, vh = np.linalg.svd(centered, full_matrices=False)
    except np.linalg.LinAlgError:
        return output, False, {
            "label_id": int(label_id),
            "reason": "svd_failed",
            "original_area": int(area),
        }
    principal_axis = vh[0]
    split_axis = np.array([-principal_axis[1], principal_axis[0]])
    projection = centered @ split_axis
    threshold = np.median(projection)
    group_new = projection > threshold
    group_old = ~group_new
    area_old = int(np.count_nonzero(group_old))
    area_new = int(np.count_nonzero(group_new))
    if area_old < min_fragment_area or area_new < min_fragment_area:
        return output, False, {
            "label_id": int(label_id),
            "reason": "fragment_too_small",
            "original_area": int(area),
            "fragment_1_area": area_old,
            "fragment_2_area": area_new,
        }
    new_coords = coords[group_new]
    output[new_coords[:, 0], new_coords[:, 1]] = new_label_id
    return output, True, {
        "label_id": int(label_id),
        "new_label_id": int(new_label_id),
        "original_area": int(area),
        "fragment_1_area": int(area_old),
        "fragment_2_area": int(area_new),
        "fragment_balance": float(min(area_old, area_new) / max(area_old, area_new)),
        "reason": "success",
    }


def perturb_split(
    mask: np.ndarray,
    fraction_objects: float,
    sample_id: object,
    object_type: object,
    replicate: int = 0,
    min_fragment_area: int = 5,
) -> tuple[np.ndarray, dict]:
    """Split a deterministic pseudo-random fraction of eligible instances."""
    mask = np.asarray(mask, dtype=np.int64)
    ids = instance_ids(mask)
    n_before = len(ids)
    if n_before == 0:
        return mask.copy(), {
            "error_type": "split",
            "fraction_requested": float(fraction_objects),
            "replicate": int(replicate),
            "n_before": 0,
            "target_splits": 0,
            "n_splits": 0,
            "actual_fraction_split": 0.0,
            "n_after": 0,
            "object_count_change": 0,
            "failed_attempts": 0,
            "foreground_identical": True,
            "split_objects": [],
            "failed_objects": [],
        }

    target_splits = max(1, int(np.round(n_before * float(fraction_objects))))
    target_splits = min(target_splits, n_before)
    seed = stable_seed(sample_id, object_type, "split", fraction_objects, replicate)
    rng = np.random.default_rng(seed)
    area_by_id = {int(p.label): int(p.area) for p in regionprops(mask)}
    eligible_ids = np.array(
        [
            int(label_id)
            for label_id in ids
            if area_by_id[int(label_id)] >= 2 * min_fragment_area
        ],
        dtype=int,
    )
    candidate_ids = (
        rng.permutation(eligible_ids)
        if len(eligible_ids) > 0
        else np.array([], dtype=int)
    )
    output = mask.copy()
    next_label = int(mask.max()) + 1
    successful_splits: list[dict] = []
    failed_splits: list[dict] = []

    for label_id in candidate_ids:
        if len(successful_splits) >= target_splits:
            break
        output, success, info = split_single_object(
            output,
            label_id=int(label_id),
            new_label_id=int(next_label),
            min_fragment_area=min_fragment_area,
        )
        if success:
            successful_splits.append(info)
            next_label += 1
        else:
            failed_splits.append(info)

    n_splits = len(successful_splits)
    n_after = len(instance_ids(output))
    foreground_identical = bool(np.array_equal(mask > 0, output > 0))
    return output, {
        "error_type": "split",
        "fraction_requested": float(fraction_objects),
        "replicate": int(replicate),
        "seed": int(seed),
        "n_before": int(n_before),
        "target_splits": int(target_splits),
        "n_splits": int(n_splits),
        "actual_fraction_split": float(n_splits / n_before),
        "n_after": int(n_after),
        "object_count_change": int(n_after - n_before),
        "failed_attempts": int(len(failed_splits)),
        "foreground_identical": foreground_identical,
        "split_objects": successful_splits,
        "failed_objects": failed_splits,
    }


def apply_perturbation(
    mask: np.ndarray,
    condition: PerturbationCondition,
    sample_id: object,
    object_type: object,
) -> tuple[np.ndarray, dict]:
    """Apply one protocol condition and return the perturbed mask plus metadata."""
    et = condition.error_type.lower()
    if et == "erosion":
        output, meta = perturb_erosion(mask, int(condition.value))
    elif et == "dilation":
        output, meta = perturb_dilation(mask, int(condition.value))
    elif et == "shift":
        output, meta = perturb_shift(mask, int(condition.value), sample_id)
    elif et == "missing":
        output, meta = perturb_missing(
            mask, condition.value, sample_id, object_type, condition.replicate
        )
    elif et == "merge":
        output, meta = perturb_merge(
            mask, condition.value, sample_id, object_type, condition.replicate
        )
    elif et == "split":
        output, meta = perturb_split(
            mask, condition.value, sample_id, object_type, condition.replicate
        )
    else:
        raise ValueError(f"Unsupported error_type: {condition.error_type}")

    meta = dict(meta)
    meta.update(
        {
            "level": condition.level,
            "value": float(condition.value),
            "replicate": int(condition.replicate),
            "condition_id": condition.condition_id,
            "sample_id": str(sample_id),
            "object_type": str(object_type),
        }
    )
    return output, meta


def generate_protocol_perturbations(
    mask: np.ndarray,
    sample_id: object,
    object_type: object,
    protocol: PerturbationProtocol | None = None,
) -> Iterator[tuple[PerturbationCondition, np.ndarray, dict]]:
    """Yield all perturbations specified by a protocol."""
    protocol = protocol or PerturbationProtocol.paper1()
    for condition in protocol:
        perturbed, metadata = apply_perturbation(
            mask, condition, sample_id=sample_id, object_type=object_type
        )
        yield condition, perturbed, metadata
