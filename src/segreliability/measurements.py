"""Lightweight built-in measurements for examples and unit tests.

SegReliability is not intended to replace CellProfiler, Fiji/MorphoLibJ,
QuPath, or dedicated image-profiling software. The functions here deliberately
cover only a small set of transparent 2D object measurements so that tutorials,
continuous integration, and small validation studies can run without an
external measurement engine.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from skimage.measure import regionprops_table


def measure_basic(
    labels: np.ndarray,
    image: np.ndarray | None = None,
) -> pd.DataFrame:
    """Measure a small, transparent 2D object feature set.

    Returns columns whose names encode Paper 1-style measurement families, so
    they can pass through the same family harmonization machinery used for
    external tables.
    """
    labels = np.asarray(labels)
    if labels.ndim != 2:
        raise ValueError("measure_basic expects a 2D label image.")
    properties = ["label", "area", "perimeter", "eccentricity", "solidity"]
    kwargs: dict[str, object] = {"label_image": labels, "properties": properties}
    if image is not None:
        image = np.asarray(image)
        if image.shape != labels.shape:
            raise ValueError("image and labels must have identical shape.")
        kwargs["intensity_image"] = image
        kwargs["properties"] = properties + ["mean_intensity", "min_intensity", "max_intensity"]

    raw = pd.DataFrame(regionprops_table(**kwargs))
    rename = {
        "label": "ObjectNumber",
        "area": "AreaShape_Area",
        "perimeter": "AreaShape_Perimeter",
        "eccentricity": "AreaShape_Eccentricity",
        "solidity": "AreaShape_Solidity",
        "mean_intensity": "Intensity_MeanIntensity",
        "min_intensity": "Intensity_MinIntensity",
        "max_intensity": "Intensity_MaxIntensity",
    }
    return raw.rename(columns=rename)
