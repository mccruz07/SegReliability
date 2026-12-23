# Changelog

## Study materials for 0.1.1rc1

- Support the revised Zenodo documentation (data v1.1.1) while retaining compatibility with v1.1.0. The two data editions have identical measurements.
- Add portable CellProfiler measurement pipelines, feature maps and a two-object example.
- Add Colab guides for the companion data v1.1.1, including the BBBC013 translocation assay and the TissueNet follow-up.
- Document the differences between the library defaults and the study analysis. The Python modules match the original 0.1.1rc1 installer.

## 0.1.1rc1 — archived-data regression corrections

- Restore the frozen SHA256 first-byte N/S/E/W shift assignment and literal direction metadata.
- Restore Stage 05 undefined-denominator semantics: SQ50 is NaN without qualifying instance matches; empty-mask precision, recall, Dice/IoU and PQ/RQ retain the frozen safe-division behavior. F1 is calculated directly from instance counts.
- Convert positive/negative infinity to missing values on a copy before object-profile aggregation, as specified in frozen 07G-1B v0.2. Do not impute zero or modify the caller's table.
- Add 10 tests, including independent archived-mask, 40-condition metric and 13-profile oracles.
- Scientific thresholds, feature lists, perturbation severities, SRE equation and prospective inclusion rules are unchanged.

This is a candidate for completing full raw-data validation, not a frozen release.


## 0.1.0 — initial research release candidate

- Added the six-topology Paper 1 perturbation protocol and 40-condition preset.
- Added PQ50-centered segmentation metrics with Dice, IoU, SQ50, RQ50, object-count, split/merge-like, and optional boundary diagnostics.
- Added CellProfiler CSV/SQLite and generic table adapters; MorphoLibJ is supported as an exported-table provider.
- Added median object-level profile aggregation and feature-family harmonization.
- Added symmetric relative error with explicit catastrophic zero-object semantics.
- Added isotonic reliability calibration, clustered threshold bootstrap, sensitivity analysis, frozen-threshold prospective validation, Wilson diagnostics, and false-reassurance analysis.
- Added CLI commands mirroring the Python API.
- Added frozen Paper 1 software-regression constants and unit tests.
- Full archived-data regression validation is the next milestone.

### Audit hardening before the 0.1.0 freeze

- Preserved missing boolean states with pandas nullable booleans in prospective validation and diagnostics; missing outcomes can no longer become `True` through `.astype(bool)`.
- Distinguished a missing threshold-table row from a legitimately unattainable calibration threshold. Unattainable groups are retained as `UNATTAINABLE_IN_CALIBRATION` and are never extrapolated.
- Excluded common CellProfiler spatial-coordinate and parent/child bookkeeping columns from automatic profile feature selection while preserving explicit opt-in.
- Added safe singleton-axis handling and signed-64-bit label validation for imported masks, preventing silent `uint32 -> int32` overflow.
- Recorded the exact `iou_threshold` used by segmentation metrics while retaining historical Paper 1 field names such as `PQ50` for compatibility.
- Clarified that boundary metrics include interfaces between touching instance labels, not only external binary-foreground contours.
- Documented the audited disconnected-component edge cases of PCA split and background-only merge bridges without changing Paper 1 semantics.
- Optimized per-instance erosion with radius-padded object bounding boxes and added a pixel-equivalence regression test against the full-frame reference implementation.
- Added gzip CSV/TSV/JSON table support and collision-free derived CLI filenames for compound suffixes.
- Consolidated strict JSON serialization on one implementation and updated repository links to `mccruz07/segreliability`.
