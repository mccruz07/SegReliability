# How do I pair my measurements?

Start with one field and one compartment. Measure the image twice, once with a reference mask and once with the mask you want to evaluate. Use the same channel names, pixel size, intensity scaling and measurement settings for both.

## I use CellProfiler

Follow the [two-object example](../pipelines/README.md). The [comparison notebook](../notebooks/Compare_your_measurements.ipynb) takes `MyExpt_Image.csv` and `MyExpt_Objects.csv` from one run. It pairs masks by sample, dataset and object type. It records the object counts even when a mask produces no object rows.

- Within a run, `ImageNumber` joins the image and object tables. The same number can refer to a different image in a second run.
- Use a stable field identifier and the compartment to pair different runs. Give every evaluated condition or model its own ID.
- Do not pair nuclei by `ObjectNumber` across masks. A split or merge changes their identities.

If you already have a table, the example below calculates median area for each image number in one export.

```python
import pandas as pd
from segreliability import aggregate_object_measurements

objects = pd.read_csv("MyExpt_Objects.csv")
profiles = aggregate_object_measurements(
    objects, group_cols=["ImageNumber"], feature_cols=["AreaShape_Area"]
)
print(profiles.head())
```

Keep the image table too. A field with no objects will be absent from this summary. You can also [read a SQLite table](CLI.md) and use the [feature lists](../pipelines/features/) to match abbreviated database names to CSV columns.

## I use another measurement tool

Export a table from Fiji, MorphoLibJ, QuPath or your own code. Use one row per object with field and compartment identifiers, or supply one matched profile per condition. Give both tables the same names for measurements with the same definition and units. A column labeled “Area” could mean pixels in one table and square micrometers in another.

Choose the feature list explicitly before the comparison. Automatic selection excludes common coordinates and identifiers, but numeric metadata can look like a measurement. The profile comparison uses shared names. Check for missing columns before you start.

## I want to compare profiles directly

```python
from segreliability import compare_profiles, summarize_profile_distortion

reference = {"AreaShape_Area": 64, "Intensity_MeanIntensity": 50}
candidate = {"AreaShape_Area": 128, "Intensity_MeanIntensity": 50}
assert reference.keys() == candidate.keys()
comparison = compare_profiles(reference, candidate)
overall, families = summarize_profile_distortion(comparison, tolerance=0.20)
print(comparison[["feature_name", "SRE"]])
print(families)
```

Area doubled and mean intensity stayed the same. An average over both features would hide which one changed. If your conclusion depends on one feature, check it in the units you plan to report.
