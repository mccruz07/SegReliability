# Which settings reproduce the study?

The package, the study notebooks and the data archive serve different purposes. For a new experiment, choose your tolerances before testing your segmenter. To check a published number, use the same scoring convention, feature set and candidate cutoffs as the original analysis.

## Two settings that can change your result

| Step | Python package 0.1.1rc1 | Study workflow |
| --- | --- | --- |
| Match objects | `compute_segmentation_metrics` takes candidate pairs in decreasing IoU order and accepts IoU **at least** 0.50 by default. | The Cellpose, StarDist and watershed comparison maximized total IoU by Hungarian assignment and retained assigned pairs **above** 0.50. The controlled edits and the BBBC013 assay use the benchmark mask convention. |
| Choose a cutoff | `fit_reliability_threshold` checks observed score values. | The original calibration checked 1,001 evenly spaced scores from the minimum to the maximum in each group. [Recheck the study](../notebooks/Recheck_the_study.ipynb) reconstructs the primary cutoffs on this grid. |

An equal split shows why the matching convention matters. Each fragment has IoU 0.50 with the original object. One fragment can match under the inclusive rule. Neither can match under the strict rule. Changing the numeric threshold alone does not change the assignment algorithm.

For the prospective results, use the archived `PQ50` column. [19A](../notebooks/study/19A_TissueNet_StarDist_watershed.ipynb) implements the strict rule for the two follow-up methods. When comparing new tools, use a common scoring implementation throughout and report it.

## Check the tables

| Check | Expected result |
| --- | --- |
| Controlled mask edits | 460 reference contexts × 40 conditions, 18,400 rows, 23 empty masks |
| Original Cellpose test | 4,370 contexts × 4 models, 17,480 predictions. Excluding 120 empty references and 348 empty predictions against nonempty references leaves 17,012 numerical comparisons. |
| TissueNet nuclei | 236 of 4,713 evaluable Cellpose predictions passed the whole-profile cutoff. Of those, 39 exceeded the measurement tolerance. |
| Follow-up | 1,204 fields per method, 1,187 evaluable. Three StarDist predictions and one watershed prediction passed. These counts are too small to rank the methods. |
| BBBC013 | 96 wells, 20,869 evaluable nuclei, 40 edited masks per well. Use the corrected plate maps. |

The follow-up table reuses 4,816 Cellpose predictions. Count only the 2,408 StarDist and watershed predictions as additional predictions. Each field can contribute multiple predictions. Never treat them as independent biological replicates.

## Where to start

The [data archive](DATA_SOURCES.md) contains reference measurements, scores, status codes and source tables. The [notebook index](../notebooks/README.md) links them to the paper. For a full rebuild, obtain the original datasets, recover the same fields and channel preprocessing, and use the inference settings and checksums in `02_prospective/manifests/`. The archive supplies the Cellpose scores and manifests. This repository does not include the original full Cellpose inference environment, a full image cache or a single script that rebuilds every input.

The [CellProfiler pipelines](../pipelines/README.md) use CSV for portable runs. Check the feature maps against the original SQLite exports. The [reference constants](../data/paper1_contract/) and the `paper1-contract` command support regression tests. For analysis, read the full-precision threshold table in `01_calibration/thresholds/`. Some family values in the package are rounded for reporting.

## What the tests check

The source modules match the 0.1.1rc1 wheel used for the translocation assay. The regression tests check a one-pixel shift against a stored mask, 40 edited masks against 28 archived metric fields each and 13 profiles against 223 feature medians each. The expected values come from existing fixtures. They are independent of the code that runs the tests.

These checks cover selected inputs. To assess a new dataset or microscope, [test the measurements directly](VALIDATION.md).
