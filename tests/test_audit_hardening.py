import numpy as np
import pandas as pd
import pytest
from scipy.ndimage import binary_erosion
from skimage.morphology import disk

from segreliability.cli import _derived_output_path
from segreliability.diagnostics import (
    add_discordance_state,
    false_reassurance_summary,
    family_failure_matrix,
)
from segreliability.io import read_mask, write_mask, read_table, write_table
from segreliability.metrics import compute_segmentation_metrics
from segreliability.perturbations import perturb_erosion
from segreliability.profiles import aggregate_object_measurements
from segreliability.validation import validate_frozen_thresholds


def test_discordance_missing_boolean_values_remain_unclassified():
    df = pd.DataFrame(
        {
            "passes_frozen_threshold": pd.Series([True, True, pd.NA], dtype="boolean"),
            "measurement_reliable": pd.Series([True, pd.NA, False], dtype="boolean"),
        }
    )
    out = add_discordance_state(df)
    assert out.loc[0, "discordance_state"] == "PASS_PQ50_RELIABLE"
    assert out.loc[1, "discordance_state"] == "UNCLASSIFIED"
    assert out.loc[2, "discordance_state"] == "UNCLASSIFIED"
    assert bool(out.loc[0, "false_reassurance"]) is False
    assert pd.isna(out.loc[1, "false_reassurance"])
    assert pd.isna(out.loc[2, "false_reassurance"])


def test_false_reassurance_excludes_missing_outcomes_from_denominator():
    df = pd.DataFrame(
        {
            "context": ["A", "A", "A"],
            "passes_frozen_threshold": pd.Series([True, True, False], dtype="boolean"),
            "measurement_reliable": pd.Series([False, pd.NA, True], dtype="boolean"),
        }
    )
    out = false_reassurance_summary(df).iloc[0]
    assert out.n_pass == 2
    assert out.n_evaluable_passers == 1
    assert out.false_reassurance_n == 1
    assert out.false_reassurance_rate == 1.0


def test_family_failure_matrix_preserves_missing_family_measurements():
    global_false = pd.DataFrame({"context_uid": [1], "cellpose_model": ["m"]})
    family = pd.DataFrame(
        {
            "context_uid": [1, 1],
            "cellpose_model": ["m", "m"],
            "family": ["AreaShape", "Texture"],
            "family_measurement_reliable": pd.Series([True, pd.NA], dtype="boolean"),
        }
    )
    out = family_failure_matrix(global_false, family)
    assert bool(out.loc[0, "AreaShape"]) is False
    assert pd.isna(out.loc[0, "Texture"])
    assert out.loc[0, "n_unreliable_families"] == 0
    assert out.loc[0, "n_evaluable_families"] == 1
    assert bool(out.loc[0, "has_missing_family_data"]) is True


def test_validation_accepts_unattainable_threshold_without_extrapolation():
    data = pd.DataFrame(
        {
            "context": ["A", "A", "B"],
            "context_uid": [1, 2, 3],
            "PQ50": [0.9, 0.8, 0.9],
            "measurement_reliable": pd.Series([True, False, True], dtype="boolean"),
        }
    )
    thresholds = pd.DataFrame(
        {"context": ["A", "B"], "threshold": [0.85, np.nan]}
    )
    enriched, summary = validate_frozen_thresholds(
        data,
        thresholds,
        bootstrap_iterations=5,
        seed=42,
    )
    b = summary.set_index("context").loc["B"]
    assert b.validation_status == "UNATTAINABLE_IN_CALIBRATION"
    assert np.isnan(b.frozen_threshold)
    assert pd.isna(enriched.loc[enriched.context == "B", "passes_frozen_threshold"].iloc[0])


def test_validation_distinguishes_missing_threshold_row_from_unattainable_threshold():
    data = pd.DataFrame(
        {
            "context": ["A", "B"],
            "context_uid": [1, 2],
            "PQ50": [0.9, 0.9],
            "measurement_reliable": [True, True],
        }
    )
    thresholds = pd.DataFrame({"context": ["A"], "threshold": [0.8]})
    with pytest.raises(ValueError, match="No frozen threshold row"):
        validate_frozen_thresholds(data, thresholds, bootstrap_iterations=0)


def test_validation_nullable_reliability_does_not_become_true_or_false_silently():
    data = pd.DataFrame(
        {
            "context": ["A", "A"],
            "context_uid": [1, 2],
            "PQ50": [0.9, 0.95],
            "measurement_reliable": pd.Series([True, pd.NA], dtype="boolean"),
        }
    )
    thresholds = pd.DataFrame({"context": ["A"], "threshold": [0.8]})
    enriched, summary = validate_frozen_thresholds(
        data,
        thresholds,
        bootstrap_iterations=0,
    )
    row = summary.iloc[0]
    assert row.n_pass == 2
    assert row.n_evaluable_passers == 1
    assert row.reliability_above_threshold == 1.0
    assert pd.isna(enriched.loc[1, "false_reassurance"])


def test_automatic_profiles_exclude_cellprofiler_coordinates_and_relationships():
    df = pd.DataFrame(
        {
            "ImageNumber": [1, 1],
            "AreaShape_Area": [10.0, 20.0],
            "Texture_Entropy": [1.0, 2.0],
            "Location_Center_X": [100.0, 120.0],
            "AreaShape_Center_Y": [50.0, 70.0],
            "Number_Object_Number": [1, 2],
            "Parent_Nuclei": [1, 2],
            "Children_Cytoplasm_Count": [1, 1],
        }
    )
    out = aggregate_object_measurements(df, group_cols=["ImageNumber"])
    assert "AreaShape_Area" in out.columns
    assert "Texture_Entropy" in out.columns
    for bad in [
        "Location_Center_X",
        "AreaShape_Center_Y",
        "Number_Object_Number",
        "Parent_Nuclei",
        "Children_Cytoplasm_Count",
    ]:
        assert bad not in out.columns


def test_read_mask_accepts_singleton_channel_axis(tmp_path):
    arr = np.zeros((8, 9, 1), dtype=np.uint16)
    arr[2:5, 3:7, 0] = 4
    path = tmp_path / "mask.tif"
    import tifffile

    tifffile.imwrite(path, arr)
    out = read_mask(path)
    assert out.shape == (8, 9)
    assert out.dtype == np.int64
    assert out.max() == 4


def test_mask_roundtrip_preserves_labels_above_int32(tmp_path):
    high = np.iinfo(np.int32).max + 123
    arr = np.zeros((6, 6), dtype=np.uint32)
    arr[1:4, 1:4] = high
    path = tmp_path / "large_ids.tif"
    write_mask(path, arr)
    out = read_mask(path)
    assert out.dtype == np.int64
    assert int(out.max()) == high
    assert not np.any(out < 0)


def test_gzip_table_io_and_derived_cli_names(tmp_path):
    df = pd.DataFrame({"a": [1, 2]})
    path = tmp_path / "results.csv.gz"
    write_table(df, path)
    observed = read_table(path)
    pd.testing.assert_frame_equal(df, observed)
    assert _derived_output_path(path, "__summary.csv").name == "results__summary.csv"
    assert _derived_output_path(path, ".feature_families.json").name == "results.feature_families.json"


def test_metrics_record_nondefault_iou_threshold():
    gt = np.zeros((10, 10), dtype=np.int32)
    gt[2:8, 2:8] = 1
    pred = gt.copy()
    out = compute_segmentation_metrics(gt, pred, iou_threshold=0.75, include_boundary=False)
    assert out["iou_threshold"] == 0.75
    assert out["PQ50"] == 1.0


def _full_frame_reference_erosion(mask: np.ndarray, radius: int) -> np.ndarray:
    out = np.zeros_like(mask, dtype=np.int64)
    for label_id in np.unique(mask):
        if label_id == 0:
            continue
        eroded = binary_erosion(mask == label_id, structure=disk(radius))
        out[eroded] = int(label_id)
    return out


def test_bbox_erosion_is_pixel_identical_to_full_frame_reference():
    rng = np.random.default_rng(42)
    mask = np.zeros((90, 110), dtype=np.int64)
    label_id = 1
    for _ in range(25):
        r = int(rng.integers(0, 82))
        c = int(rng.integers(0, 102))
        h = int(rng.integers(3, 9))
        w = int(rng.integers(3, 9))
        region = mask[r : min(90, r + h), c : min(110, c + w)]
        region[region == 0] = label_id
        label_id += 1

    for radius in (0, 1, 2, 4, 6):
        observed, _ = perturb_erosion(mask, radius)
        expected = _full_frame_reference_erosion(mask, radius)
        assert np.array_equal(observed, expected)
