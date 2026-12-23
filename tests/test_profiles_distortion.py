import numpy as np
import pandas as pd

from segreliability.distortion import (
    symmetric_relative_error,
    classify_measurement_state,
    compare_profiles,
    summarize_profile_distortion,
)
from segreliability.profiles import aggregate_object_measurements, infer_feature_family


def test_sre_contract():
    assert symmetric_relative_error(0.0, 0.0) == 0.0
    assert symmetric_relative_error(1.0, 0.0) == 2.0
    assert symmetric_relative_error(1.0, 1.0) == 0.0
    assert np.isclose(symmetric_relative_error(2.0, 1.0), 2 / 3)
    assert np.isnan(symmetric_relative_error(np.nan, 1.0))


def test_measurement_state_semantics():
    assert classify_measurement_state(gt_objects=2, pred_objects=0) == "catastrophic_zero_object"
    assert classify_measurement_state(gt_objects=0, pred_objects=0) == "not_applicable_zero_gt"
    assert classify_measurement_state(gt_objects=2, pred_objects=2, n_finite_sre=0) == "non_evaluable"
    assert classify_measurement_state(gt_objects=2, pred_objects=2, n_finite_sre=4) == "continuous"


def test_median_aggregation():
    df = pd.DataFrame(
        {
            "ImageNumber": [1, 1, 1, 2, 2],
            "AreaShape_Area": [1, 10, 3, 4, 8],
            "Texture_Entropy": [0.1, 0.5, 0.3, 0.2, 0.4],
        }
    )
    out = aggregate_object_measurements(df, group_cols=["ImageNumber"], method="median")
    assert out.loc[out.ImageNumber == 1, "AreaShape_Area"].iloc[0] == 3
    assert out.loc[out.ImageNumber == 2, "AreaShape_Area"].iloc[0] == 6


def test_family_inference_and_profile_summary():
    assert infer_feature_family("Objects_AreaShape_Area") == "AreaShape"
    assert infer_feature_family("Objects_Texture_Entropy_3") == "Texture"
    comp = compare_profiles(
        {"AreaShape_Area": 10.0, "Texture_Entropy": 1.0},
        {"AreaShape_Area": 10.0, "Texture_Entropy": 2.0},
    )
    global_summary, family = summarize_profile_distortion(comp, tolerance=0.2)
    assert global_summary["n_finite_sre"] == 2
    assert set(family["family"]) == {"AreaShape", "Texture"}
