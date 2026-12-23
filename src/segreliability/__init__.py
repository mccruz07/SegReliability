"""SegReliability: task-aware segmentation validation for quantitative bioimaging.

The package separates three questions that are often conflated in image-analysis
workflows: how similar two segmentations are, how strongly segmentation errors
alter downstream measurements, and whether a pre-specified segmentation-quality
criterion provides the desired reliability for those measurements.
"""

from .protocols import PerturbationCondition, PerturbationProtocol
from .perturbations import apply_perturbation, generate_protocol_perturbations
from .metrics import compute_segmentation_metrics
from .distortion import (
    symmetric_relative_error,
    compare_profiles,
    summarize_profile_distortion,
    classify_measurement_state,
)
from .profiles import (
    aggregate_object_measurements,
    infer_feature_family,
    select_numeric_feature_columns,
)
from .schema import MeasurementTable
from .provenance import ModelRecord, environment_record
from .calibration import (
    CalibrationResult,
    fit_reliability_threshold,
    bootstrap_threshold,
    calibrate_groups,
    sensitivity_surface,
)
from .validation import (
    summarize_binary_reliability,
    cluster_bootstrap_reliability,
    validate_frozen_thresholds,
    wilson_interval,
)

__all__ = [
    "PerturbationCondition",
    "PerturbationProtocol",
    "apply_perturbation",
    "generate_protocol_perturbations",
    "compute_segmentation_metrics",
    "symmetric_relative_error",
    "compare_profiles",
    "summarize_profile_distortion",
    "classify_measurement_state",
    "aggregate_object_measurements",
    "infer_feature_family",
    "select_numeric_feature_columns",
    "MeasurementTable",
    "ModelRecord",
    "environment_record",
    "CalibrationResult",
    "fit_reliability_threshold",
    "bootstrap_threshold",
    "calibrate_groups",
    "sensitivity_surface",
    "summarize_binary_reliability",
    "cluster_bootstrap_reliability",
    "validate_frozen_thresholds",
    "wilson_interval",
]

__version__ = "0.1.1rc1"
