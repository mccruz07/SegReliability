# SegReliability

**How accurate do your masks need to be for the measurement you care about?**

Imagine two touching nuclei. Your software finds every nuclear pixel and calls the pair one object. If you want the total nuclear area, you have the right answer. If you want the number of nuclei or the area of a typical nucleus, the same mask gives you the wrong answer.

SegReliability helps you find out which segmentation errors change your answer. It works with labeled masks and measurement tables. You can change a reference mask in controlled ways, measure the same image again and check predictions from the software you actually use.

[Try the example in Colab](https://colab.research.google.com/github/mccruz07/segreliability/blob/main/examples/01_quickstart.ipynb) · [Use CellProfiler](pipelines/README.md) · [Check the study](notebooks/README.md) · [Read the documentation](docs/README.md)

## Where should I start?

| I have… | Start here | What you get |
| --- | --- | --- |
| A few minutes and no images | [Two nuclei or one?](examples/01_quickstart.ipynb) | A small example you can run on a CPU |
| Images and reference masks | [Plan a validation experiment](docs/VALIDATION.md) | A way to choose the errors and tolerances to test |
| Object measurements from CellProfiler, Fiji, QuPath or another tool | [Pair your measurements](docs/MEASUREMENT_INPUTS.md) | A comparison by image, feature and measurement family |
| A candidate model and independent reference images | [Test a cutoff](docs/VALIDATION.md#test-the-cutoff-on-new-images) | Coverage, reliability and a list of masks to inspect |
| [The companion data ZIP](https://doi.org/10.5281/zenodo.25565756) | [Recheck the study](notebooks/Recheck_the_study.ipynb) | Checks of the calibration, predictions and drug response estimates |

## Try it locally

Use Python 3.10 or later. Download and unpack the repository, open a terminal in the folder that contains `pyproject.toml` and start a fresh environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install .
segreliability --version
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1`. For Parquet tables, install with `python -m pip install ".[parquet]"`. If you prefer a browser, follow the [Colab instructions](docs/QUICKSTART_COLAB.md).

The source here corresponds to **0.1.1rc1**, the release candidate used in the translocation study. CellProfiler and segmentation models have separate environments. You do not need them for this example.

### What can a perfect Dice score miss?

```python
import numpy as np
from segreliability import compute_segmentation_metrics

reference = np.zeros((12, 20), dtype=np.int32)
reference[2:10, 2:10] = 1
reference[2:10, 10:18] = 2
merged = reference.copy()
merged[merged == 2] = 1

scores = compute_segmentation_metrics(reference, merged)
print("Dice", scores["Dice"])
print("Objects", scores["gt_objects"], "→", scores["pred_objects"])
```

Dice is 1.0. The count falls from two nuclei to one. The median area rises from 64 to 128 pixels. [Run the notebook](examples/01_quickstart.ipynb) to see why the answers differ.

## Use your own data

1. **Choose a measurement.** If a change of ten percentage points in the fraction of responding cells would alter your conclusion, how many of those points can you afford to lose?
2. **Keep the image fixed.** Measure it with a reference mask and with each edited or predicted mask. Use the same channels, preprocessing and measurement settings throughout.
3. **Compare like with like.** Pair measurements from the same field and compartment. Keep a record of empty masks. Look at the channel or feature that matters to your conclusion, even if the average looks good.
4. **Check the cutoff on new images.** Report what fraction of evaluable masks pass (coverage) and what fraction of those preserve the measurement (reliability). When no masks pass, reliability is unknown.

For example, generate the 40 controlled mask errors for one two-dimensional label image. Use a unique sample ID and a fresh output folder. Zero is background and each object has its own positive integer label.

```bash
segreliability perturb --mask reference.tif --sample-id field_01 --object-type nucleus --output-dir outputs/field_01
```

This writes masks and a manifest. Measure the original image with each mask using the [CellProfiler pipelines](pipelines/README.md) or your own measurement software. [See the command examples](docs/CLI.md) for the next steps.

## Revisit the study

The study examines both image profiles and a nuclear translocation assay. Both drug responses remained detectable across 40 mask changes. Expanding or shrinking the nuclear boundaries by six pixels reduced the estimated effects by more than half. A mask can be good enough to detect a response and still give a misleading estimate of its size.

Use the [notebook guide](notebooks/README.md) to match figures to inputs. Download [`SegReliability_data_v1.1.1.zip`](https://doi.org/10.5281/zenodo.25565756) from Zenodo and use it with the Python package **0.1.1rc1**. The [reproduction notes](docs/PAPER1_COMPATIBILITY.md) explain the study's scoring and calibration settings and when you need original images. The cutoffs in [data/paper1_contract](data/paper1_contract/) describe the study datasets. Check your own images before using a cutoff in a new assay.

## Get help or contribute

[Open an issue](https://github.com/mccruz07/segreliability/issues) with the measurement you want to make, your software versions and a small shareable example. Please leave out patient information and private file paths. See [Contributing](CONTRIBUTING.md) for the tests and how to suggest changes.

## Citation and license

If you use SegReliability, cite Mario Costa Cruz, *SegReliability*, version 0.1.1rc1. GitHub can read the [citation file](CITATION.cff). Cite the dataset providers and measurement software you used as well.

If you use the study data, cite Mario Costa Cruz, *What you measure dictates how accurately you must segment microscopy images — SegReliability study data*, version 1.1.1, Zenodo, [10.5281/zenodo.25565756](https://doi.org/10.5281/zenodo.25565756).

The code is available under the [BSD 3-Clause License](LICENSE). [Data credits](docs/DATA_SOURCES.md) cover the example files and external datasets.
