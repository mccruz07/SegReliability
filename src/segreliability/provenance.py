"""Model and environment provenance records."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import platform
import sys
from typing import Any, Mapping

import numpy as np
import pandas as pd
import scipy
import sklearn
import skimage


@dataclass(frozen=True)
class ModelRecord:
    """Explicit provenance for a segmentation model or configuration."""

    name: str
    framework: str
    framework_version: str | None = None
    weights: str | None = None
    parameters: Mapping[str, Any] = field(default_factory=dict)
    reference: str | None = None
    notes: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def environment_record() -> dict[str, str]:
    """Return a compact software-environment record for result manifests."""
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "scipy": scipy.__version__,
        "scikit_image": skimage.__version__,
        "scikit_learn": sklearn.__version__,
    }
