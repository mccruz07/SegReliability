# Which edge cases do the tests cover?

These checks date to the 0.1.0 candidate. They explain what happens to missing values, image labels and measurement columns before a result reaches the summary table. See the [changelog](../CHANGELOG.md) for the later corrections in 0.1.1rc1.

## Corrected logic

| Area | Audit risk | 0.1.0 pre-freeze resolution |
|---|---|---|
| Diagnostics | `NaN`/`pd.NA` converted with `.astype(bool)` | Nullable boolean coercion; incomplete rows are `UNCLASSIFIED` and cannot enter false reassurance. |
| Prospective validation | Missing downstream outcome converted to a boolean | Reliability denominators now include only threshold passers with evaluable outcome; evaluable counts are reported explicitly. |
| Frozen thresholds | `threshold = NaN` confused with an absent threshold row | Missing context rows still raise; calibrated-but-unattainable thresholds are retained as `UNATTAINABLE_IN_CALIBRATION` with no extrapolation. |
| Family diagnostics | Missing context-family combination silently interpreted as reliable | Missing values remain missing; the matrix reports evaluable-family count and incomplete coverage. |
| Automatic profiles | Spatial coordinates and parent/child bookkeeping entered profiles | Conservative automatic exclusions for `Location_*`, center coordinates, object number, parent/children and group bookkeeping. Explicit feature lists remain authoritative. |
| Mask I/O | Singleton TIFF plane rejected; large `uint32` labels could wrap to negative `int32` | Safe singleton-axis collapse and signed-int64 validation; compact int32 is used on write only when labels fit. |
| Segmentation metrics | Non-default match threshold still exported under historical `PQ50` names | The exact `iou_threshold` is now recorded in every metric result; historical names remain for Paper 1 compatibility. |
| CLI derived files | Compound suffixes could produce names such as `results.csv__summary.csv` | Compound table suffixes are stripped before derived filenames are created; gzip text tables are supported. |
| JSON | Two serialization implementations could diverge | `io.write_json` now delegates to the single strict implementation in `reporting.py`. |

## Audited geometry retained intentionally

The PCA/SVD split is a linear half-plane partition of an object's pixels and does not enforce connected components after relabeling. A sufficiently concave object can therefore produce a label represented by disconnected pieces. The merge bridge likewise refuses to overwrite a third object; if another label blocks the straight Bresenham path, the retained merged label can contain disconnected islands. These behaviors are documented rather than modified because they are part of the deterministic perturbation semantics used by Paper 1.

## Performance-preserving change

Per-instance erosion now evaluates morphology only within each object's bounding box expanded by the requested radius. A regression test compares this implementation with the original full-frame per-object erosion at radii 0, 1, 2, 4 and 6 pixels and requires exact pixel equality. The change therefore reduces unnecessary computation without changing the perturbation mask.
