"""Perturbation protocols.

A protocol is a declarative description of the segmentation errors that will be
introduced into reference instance masks.  The ``paper1`` preset reproduces the
frozen experimental taxonomy used to build the synthetic benchmark: erosion,
dilation and global shifts of 1/2/4/6 pixels; missing, merge and split errors at
5/10/20/30% of objects; and three deterministic replicates for missing and split.
The resulting design contains exactly 40 perturbations per image-object context.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class PerturbationCondition:
    """One requested perturbation condition."""

    error_type: str
    level: str
    value: float
    replicate: int = 0

    @property
    def condition_id(self) -> str:
        value = f"{self.value:g}"
        return f"{self.error_type}__{self.level}__{value}__r{self.replicate}"


@dataclass(frozen=True)
class PerturbationProtocol:
    """Collection of controlled perturbation conditions."""

    conditions: tuple[PerturbationCondition, ...]
    name: str = "custom"
    description: str = "User-defined controlled segmentation perturbation protocol."

    @classmethod
    def paper1(cls) -> "PerturbationProtocol":
        """Return the frozen perturbation design used in Paper 1.

        The design intentionally changes error topology as well as severity.
        Missing-object and split perturbations use three deterministic replicates
        because the affected objects are selected pseudo-randomly. Merge uses a
        deterministic nearest-object pairing and therefore has one replicate.
        """

        levels_px = (("L1", 1), ("L2", 2), ("L3", 4), ("L4", 6))
        levels_fraction = (
            ("L1", 0.05),
            ("L2", 0.10),
            ("L3", 0.20),
            ("L4", 0.30),
        )
        conditions: list[PerturbationCondition] = []

        for error_type in ("erosion", "dilation", "shift"):
            for level, value in levels_px:
                conditions.append(PerturbationCondition(error_type, level, value, 0))

        for error_type in ("missing", "split"):
            for level, value in levels_fraction:
                for replicate in range(3):
                    conditions.append(
                        PerturbationCondition(error_type, level, value, replicate)
                    )

        for level, value in levels_fraction:
            conditions.append(PerturbationCondition("merge", level, value, 0))

        assert len(conditions) == 40
        return cls(
            conditions=tuple(conditions),
            name="paper1",
            description=(
                "Frozen Paper 1 taxonomy: six error topologies, four severity "
                "levels, and 40 perturbations per image-object context."
            ),
        )

    def __iter__(self) -> Iterable[PerturbationCondition]:
        return iter(self.conditions)

    def describe(self) -> list[dict[str, object]]:
        """Return a JSON-serializable protocol table."""
        return [
            {
                "error_type": c.error_type,
                "level": c.level,
                "value": c.value,
                "replicate": c.replicate,
                "condition_id": c.condition_id,
            }
            for c in self.conditions
        ]
