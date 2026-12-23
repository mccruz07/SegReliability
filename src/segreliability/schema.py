"""Canonical table wrappers used at SegReliability boundaries."""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Iterable, Mapping

import pandas as pd

from .profiles import (
    aggregate_object_measurements,
    build_feature_family_map,
    select_numeric_feature_columns,
)


@dataclass
class MeasurementTable:
    """A measurement table plus explicit identifiers and feature-family metadata.

    The wrapper does not alter measurement values. Its role is metadata
    stewardship: it records which columns identify biological/image contexts,
    which columns are quantitative features, and how those features map to
    downstream measurement families.
    """

    data: pd.DataFrame
    id_cols: tuple[str, ...]
    feature_cols: tuple[str, ...]
    family_map: dict[str, str]
    source: str = "generic"

    @classmethod
    def from_dataframe(
        cls,
        data: pd.DataFrame,
        *,
        id_cols: Iterable[str],
        feature_cols: Iterable[str] | None = None,
        family_map: Mapping[str, str] | None = None,
        source: str = "generic",
    ) -> "MeasurementTable":
        id_cols = tuple(str(c) for c in id_cols)
        missing = [c for c in id_cols if c not in data.columns]
        if missing:
            raise KeyError(f"Identifier columns not found: {missing}")
        if feature_cols is None:
            features = tuple(
                select_numeric_feature_columns(
                    data,
                    group_cols=id_cols,
                    feature_cols=None,
                )
            )
        else:
            features = tuple(str(c) for c in feature_cols)
            missing = [c for c in features if c not in data.columns]
            if missing:
                raise KeyError(f"Feature columns not found: {missing}")
        mapping = build_feature_family_map(features, overrides=family_map, keep_unknown=True)
        return cls(data.copy(), id_cols, features, mapping, source=source)

    def aggregate(
        self,
        *,
        group_cols: Iterable[str] | None = None,
        method: str = "median",
        quantile: float = 0.5,
    ) -> pd.DataFrame:
        """Aggregate object-level measurements using the package profile engine."""
        groups = list(group_cols or self.id_cols)
        return aggregate_object_measurements(
            self.data,
            group_cols=groups,
            feature_cols=self.feature_cols,
            method=method,
            quantile=quantile,
        )

    def summary(self) -> dict[str, object]:
        return {
            "source": self.source,
            "n_rows": int(len(self.data)),
            "id_cols": list(self.id_cols),
            "n_features": int(len(self.feature_cols)),
            "families": sorted(set(self.family_map.values())),
        }
