"""Small end-to-end smoke test for a local SegReliability installation."""

from pathlib import Path
import tempfile

import numpy as np
import pandas as pd

from segreliability import (
    PerturbationProtocol,
    compute_segmentation_metrics,
    symmetric_relative_error,
    fit_reliability_threshold,
)
from segreliability.perturbations import apply_perturbation


mask = np.zeros((64, 64), dtype=np.int32)
mask[8:20, 8:20] = 1
mask[30:45, 10:25] = 2
mask[25:42, 38:55] = 3

protocol = PerturbationProtocol.paper1()
condition = next(c for c in protocol if c.error_type == "erosion" and c.level == "L1")
perturbed, metadata = apply_perturbation(mask, condition, "demo", "nucleus")
metrics = compute_segmentation_metrics(mask, perturbed)
assert 0 <= metrics["PQ50"] <= 1
assert symmetric_relative_error(1.0, 0.0) == 2.0

runs = pd.DataFrame(
    {
        "PQ50": [0.3, 0.5, 0.7, 0.8, 0.9, 0.95],
        "mean_sre": [0.7, 0.5, 0.3, 0.15, 0.10, 0.05],
    }
)
cal = fit_reliability_threshold(runs.PQ50, runs.mean_sre, target_reliability=0.95)
assert cal.threshold_attainable
print("SegReliability smoke test PASS")
print("Example perturbation metadata:", metadata)
print("Example PQ50:", metrics["PQ50"])
print("Example calibrated threshold:", cal.threshold)
