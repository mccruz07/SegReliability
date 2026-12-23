# How to read a result

## What does the mask score tell me?

Dice and intersection over union (IoU) compare foreground pixels. Neither distinguishes touching nuclei that share one label. Panoptic quality (PQ50) also considers which individual objects match. If two objects merge, the score can change even when foreground Dice stays at 1.

PQ50 divides the sum of matched IoUs by the number of matched objects plus half the number of unmatched objects on each side. The package defaults to one-to-one matches at IoU ≥ 0.50. The prospective study used a different [assignment rule](PAPER1_COMPATIBILITY.md). If you change `iou_threshold`, record it alongside your output. The field names retain `50` for compatibility.

## How much did the measurement change?

For reference value G and candidate value P, symmetric relative error is

```text
SRE = 2 × |P − G| / (|P| + |G|)
```

| G | P | SRE | What happened? |
| ---: | ---: | ---: | --- |
| 50 | 50 | 0 | No change |
| 50 | 100 | 0.667 | The value doubled |
| 100 | 50 | 0.667 | The value halved |
| 0 | 0 | 0 | Both values are zero |
| 0 | 5 | 2 | Only one value is zero |
| −1 | 1 | 2 | The sign changed |

The error ranges from 0 to 2 and has no direction. Keep the original values alongside SRE. For a drug response you may want a signed difference in percentage points instead.

The study used a median across objects for each feature and a mean across finite feature errors. Infinite values become missing before aggregation. An entirely missing feature stays missing. Check the number of finite pairs. A profile that contains many measurements from one family gives that family more weight.

## What if the mask is empty?

| Input | Status from `classify_measurement_state` | How to treat it |
| --- | --- | --- |
| Reference has no objects | `not_applicable_zero_gt` | Report separately |
| Reference has objects, prediction is empty | `catastrophic_zero_object` | Record a measurement failure. There is no numerical profile. |
| Both masks have objects but no finite SRE pairs | `non_evaluable` | Check the feature names and measurement settings |
| Paired numerical measurements available | `continuous` | Include in the numerical comparison |

If both masks are empty, foreground Dice, IoU and PQ50 are undefined. If only one is empty, those scores are zero. SQ50 is undefined whenever there is no qualifying match. Boundary scores count interfaces between labels as well as edges against the background. Two absent boundary sets receive a boundary F1 of one.

## How does SegReliability pick a cutoff?

Choose a tolerance and a target reliability. A tolerance of 0.20 for mean SRE classifies each numerical profile as within or above tolerance. A 95% target asks whether at least 19 in 20 accepted masks preserve that profile.

Isotonic regression fits a curve whose predicted probability of preservation can increase or stay level as the mask score rises. The package checks the observed scores in ascending order. If the curve never reaches the target, the cutoff is unattainable. The [study analysis](PAPER1_COMPATIBILITY.md) used a fixed grid. Neither approach should extrapolate past the observed score range.

## How well did the cutoff transfer?

Test the saved cutoff on independent masks. Report both denominators.

- **Coverage** = number reaching the cutoff divided by all evaluable predictions.
- **Reliability** = number within measurement tolerance among those reaching the cutoff, divided by the number reaching the cutoff with a numerical outcome.
- **False reassurance** occurs when a passing mask gives a measurement above tolerance.

No passing masks means `NOT_ESTIMABLE`. An unattainable cutoff at calibration is a different result, `UNATTAINABLE_IN_CALIBRATION`. A missing row in your threshold table is an input error.

To estimate uncertainty, keep related observations together. The study used 300 bootstrap draws, seed 42, with `pair_key` for controlled mask edits and `context_uid` for prospective predictions. Choose the appropriate independent unit for your experiment.

## Why do some labels have disconnected parts?

The division operator splits an object's pixels along a line through its centroid. A concave object can yield disconnected parts with the same label. Fusion can add a bridge through background but never overwrites a third object. An intervening object can therefore leave a merged label in separate pieces. These details can affect how another program reads a label image. Inspect a few examples after import.

The [six operations](VALIDATION.md#try-a-few-errors-on-purpose) use stable sample IDs. For shifts, the first byte of the sample ID's SHA-256 digest modulo four selects north, south, east or west. For omission and division the sample ID, object type, operation, level value and draw index determine the random seed. Keep these fields when sharing results.
