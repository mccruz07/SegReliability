"""Independent frozen artifacts, never regenerated as test expectations."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import tifffile

from segreliability import compute_segmentation_metrics, generate_protocol_perturbations
from segreliability.profiles import aggregate_object_measurements
from segreliability.perturbations import perturb_shift, stable_shift_direction


DATA = Path(__file__).parent / "data" / "paper1_bbbc038"
SAMPLE = "00071198d059ba7f5914a526d124d28e6d010c92466da21d4a04cd5413362552"


def test_shift_reproduces_literal_archived_mask():
    gt = tifffile.imread(DATA / "sample_gt.tif")
    archived = tifffile.imread(DATA / "archived_shift_L1.tif")
    actual, metadata = perturb_shift(gt, 1, SAMPLE)
    assert stable_shift_direction(SAMPLE) == "E"
    assert (metadata["direction"], metadata["dy"], metadata["dx"]) == ("E", 0, 1)
    np.testing.assert_array_equal(actual, archived)


def test_all_40_perturbations_reproduce_28_archived_metric_fields():
    gt = tifffile.imread(DATA / "sample_gt.tif")
    archive = pd.read_csv(DATA / "sample_archived_metrics.csv")
    column_map = json.loads((DATA / "metric_column_mapping.json").read_text())
    assert len(archive) == 40
    checked = 0
    for condition, mask, _ in generate_protocol_perturbations(gt, SAMPLE, "nucleus"):
        row = archive[
            archive.error_type.eq(condition.error_type)
            & archive.level.eq(condition.level)
            & archive.replicate.eq(condition.replicate)
        ]
        assert len(row) == 1
        result = compute_segmentation_metrics(gt, mask)
        for original, current in column_map.items():
            np.testing.assert_allclose(
                result[current], float(row.iloc[0][original]),
                atol=1e-12, rtol=0, equal_nan=True,
                err_msg=f"{condition.condition_id}: {original} -> {current}",
            )
            checked += 1
    assert checked == 1120


@pytest.mark.parametrize("state", ["empty_prediction", "empty_gt", "both_empty", "no_overlap"])
def test_frozen_safe_div_semantics_at_empty_mask_edges(state):
    gt = np.zeros((12, 12), dtype=np.int32)
    pred = np.zeros_like(gt)
    if state in ("empty_prediction", "no_overlap"):
        gt[1:4, 1:4] = 1
    if state in ("empty_gt", "no_overlap"):
        pred[7:10, 7:10] = 2
    result = compute_segmentation_metrics(gt, pred)
    assert np.isnan(result["SQ50"])
    if state == "both_empty":
        for name in ("PQ50", "RQ50", "F1_50", "Precision50", "Recall50", "IoU", "Dice"):
            assert np.isnan(result[name]), name
        assert result["boundary_f1_1px"] == 1.0
    else:
        assert result["PQ50"] == result["RQ50"] == result["F1_50"] == 0.0
        assert result["IoU"] == result["Dice"] == 0.0
    if state in ("empty_prediction", "both_empty"):
        assert np.isnan(result["pixel_precision"])
        assert np.isnan(result["Precision50"])
    if state in ("empty_gt", "both_empty"):
        assert np.isnan(result["pixel_recall"])
        assert np.isnan(result["Recall50"])


def test_all_13_archived_profiles_reproduce_223_frozen_medians():
    objects = pd.read_csv(DATA / "archived_microvalidation_objects.csv")
    reference = pd.read_csv(DATA / "archived_13_median_profiles.csv")
    features = [c.removeprefix("median__") for c in reference if c.startswith("median__")]
    assert len(features) == 223
    before = objects.copy(deep=True)
    actual = aggregate_object_measurements(
        objects, group_cols=["Metadata_ImageSetKey"], feature_cols=features,
    ).set_index("Metadata_ImageSetKey")
    reference = reference.set_index("Metadata_ImageSetKey").loc[actual.index]
    assert len(actual) == 13
    np.testing.assert_allclose(
        actual[features].to_numpy(float),
        reference[["median__" + f for f in features]].to_numpy(float),
        atol=1e-12, rtol=0, equal_nan=True,
    )
    pd.testing.assert_frame_equal(objects, before)


@pytest.mark.parametrize("method", ["median", "mean", "quantile"])
def test_nonfinite_measurements_remain_missing_before_aggregation(method):
    objects = pd.DataFrame({
        "ImageNumber": [1, 1, 1, 2, 2],
        "AreaShape_Area": [2.0, 4.0, np.inf, -np.inf, np.nan],
    })
    actual = aggregate_object_measurements(
        objects, group_cols=["ImageNumber"], feature_cols=["AreaShape_Area"], method=method,
    ).set_index("ImageNumber")
    assert actual.loc[1, "AreaShape_Area"] == 3.0
    assert np.isnan(actual.loc[2, "AreaShape_Area"])
    assert np.isinf(objects.loc[2, "AreaShape_Area"])
