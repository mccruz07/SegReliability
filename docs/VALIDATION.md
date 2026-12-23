# How much segmentation error can your experiment tolerate?

Suppose you expect a drug to increase the fraction of responding cells from 20% to 30%. That is a change of ten percentage points. If segmentation shifts the estimate by five points, you have lost half the size of the effect you hoped to measure.

## Decide what a useful answer looks like

Before you inspect the predictions, write down the comparison you will report. Include its units and the largest change that would leave your interpretation intact. You may care about the difference between two groups, a ratio between compartments or a rare population of cells. Check that quantity directly.

For the example above, allowing one quarter of the effect for segmentation error gives a margin of ±2.5 percentage points. If your assay measures a different effect, choose a margin that makes sense for that assay.

## Try a few errors on purpose

Choose reference images that include the range of staining, cell density and image quality you expect. Ask someone familiar with the biology to check the annotations. Keep fields from the same specimen together when you separate the images for calibration and testing.

The preset `PerturbationProtocol.paper1()` makes 40 masks from each reference. The package retains its original names so existing scripts keep working.

| What changes? | Name in the output | Levels | Draws at each level |
| --- | --- | --- | ---: |
| Shrink each outline | `erosion` | 1, 2, 4, 6 pixels | 1 |
| Expand each outline | `dilation` | 1, 2, 4, 6 pixels | 1 |
| Move the labels together | `shift` | 1, 2, 4, 6 pixels | 1 |
| Omit objects | `missing` | 5%, 10%, 20%, 30% | 3 |
| Fuse objects | `merge` | 5%, 10%, 20%, 30% | 1 |
| Divide objects | `split` | 5%, 10%, 20%, 30% | 3 |

Percentages are targets. Check how many objects actually changed. Record the pixel size. A two-pixel shift has a different physical meaning at a different magnification. Several edits of one image still represent one image.

## Measure the effect

Measure every field with the reference and edited masks. Keep the image and the analysis settings fixed. If positive and negative controls share the same wells across mask conditions, calculate the change within each well before combining groups.

In the BBBC013 example, both drugs still produced a detectable response after all 40 edits. Under the ±2.5 point rule, the full 90% interval for the contrast change had to fit within the margin for both drugs and all draws through each tested level. One pixel of displacement, 10% omission, 10% fusion and 5% division met that criterion. One pixel of erosion or dilation already exceeded the margin. Smaller boundary edits were never tested.

These are examples from one plate with technical replicates and shared controls. The margins were chosen after measurement. For a new equivalence study, choose the margin first and include independent plates and biological replicates.

## If you have many features

The study summarized each image by the median of each feature across objects. It then averaged the [symmetric relative errors](SCIENTIFIC_CONTRACT.md) across features. Decide how much error is acceptable for *your* profile and how often an accepted mask should meet that limit. To estimate a cutoff using your own table of paired mask scores and profile errors, use one imaging context at a time.

```python
import pandas as pd
from segreliability import fit_reliability_threshold

runs = pd.read_csv("calibration.csv")
fit = fit_reliability_threshold(
    runs["PQ50"], runs["mean_sre"],
    sre_tolerance=0.20, target_reliability=0.95,
)
if fit.threshold_attainable:
    print(fit.threshold)
else:
    print("No tested score reached this target.")
```

Here 0.20 and 0.95 are examples for a profile. A mean SRE of 0.20 tells you nothing by itself about the number of percentage points a drug response might lose. If a particular feature or channel matters, check that feature or channel separately.

## Test the cutoff on new images

Save the cutoff, feature list, masks used for calibration and software settings. Run your candidate segmenter on the independent images. A reference mask is needed to compute PQ50. You cannot infer it from a prediction alone.

For a numerical profile comparison, keep one row per prediction with `context`, `context_uid`, `PQ50` and `mean_sre`. Each `context_uid` identifies a field and compartment across models. Keep empty references and empty predictions in a separate count. Use a cutoff table with one `context,threshold` row per imaging context.

```python
import numpy as np
import pandas as pd
from segreliability import validate_frozen_thresholds

test = pd.read_csv("evaluable_predictions.csv")
assert np.isfinite(test[["PQ50", "mean_sre"]]).all().all()
test["measurement_reliable"] = test["mean_sre"] <= 0.20
fixed = pd.read_csv("thresholds.csv", float_precision="round_trip")
rows, summary = validate_frozen_thresholds(test, fixed)
print(summary[["context", "n_pass", "coverage", "reliability_above_threshold"]])
print(rows.loc[rows.false_reassurance.fillna(False), "context_uid"])
```

**Coverage** is the fraction of evaluable masks that pass the cutoff. **Reliability** is the fraction of passing masks that preserve the measurement. **False reassurance** means the mask passed but the measurement exceeded tolerance. Inspect those images. If none pass, report that reliability could not be estimated.

## What to report

Include the reference policy, number of independent samples, endpoint and units, tolerance and target, scoring convention, measurement settings, cutoff, numbers of empty masks, denominators and uncertainty. State how you handled repeated measurements on the same field. If you change the model or assay after looking at the results, reserve new images for the next test.
