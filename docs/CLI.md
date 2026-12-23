# Command-line interface

Start with a reference mask and a candidate mask of the same field. Replace the example filenames with your own. The commands below are independent examples. To prepare the matching inputs, see [the measurement guide](MEASUREMENT_INPUTS.md). Run `segreliability <command> --help` for the current argument list.

## `protocol`

List the 40 mask edits in the study preset.

```bash
segreliability protocol --output paper1_protocol.csv
```

## `perturb`

Create 40 masks and a manifest from one reference. Use a new folder for each run.

```bash
segreliability perturb \
  --mask gt_nuclei.tif \
  --sample-id image_001 \
  --object-type nucleus \
  --output-dir perturbations/
```

## `metrics`

Compute segmentation-quality metrics from one GT/prediction pair.

```bash
segreliability metrics \
  --gt gt_nuclei.tif \
  --pred predicted_nuclei.tif \
  --output segmentation_metrics.json
```

## `ingest-cellprofiler`

Preserve CellProfiler measurements and create a feature-family map.

```bash
segreliability ingest-cellprofiler \
  --input Per_Object.csv \
  --output object_measurements.csv
```

For SQLite:

```bash
segreliability ingest-cellprofiler \
  --input Measurements.db \
  --sqlite \
  --sqlite-table Per_Object \
  --output object_measurements.csv
```

## `aggregate`

Aggregate object measurements. By default the package takes the median across objects. Use an explicit feature list for a planned analysis.

```bash
segreliability aggregate \
  --input object_measurements.csv \
  --group-cols ImageNumber \
  --feature-cols AreaShape_Area \
  --method median \
  --output profiles.csv
```

## `distortion`

Pair profiles by a stable identifier. Both tables must contain the named columns. This example assumes you have added a common field ID to each profile table.

```bash
segreliability distortion \
  --gt gt_profiles.csv \
  --pred pred_profiles.csv \
  --key-cols FieldID \
  --feature-cols AreaShape_Area,Texture_Entropy \
  --sre-tolerance 0.20 \
  --output feature_sre.csv
```

## `calibrate`

Fit a cutoff from observed scores. The input has one row per numerical comparison. Give edits from the same original field and compartment the same `pair_key`. For the study grid, see [the reproduction notes](PAPER1_COMPATIBILITY.md).

```bash
segreliability calibrate \
  --input synthetic_runs.csv \
  --metric-col PQ50 \
  --distortion-col mean_sre \
  --group-cols context \
  --cluster-col pair_key \
  --sre-tolerance 0.20 \
  --target-reliability 0.95 \
  --bootstrap 300 \
  --seed 42 \
  --output thresholds.csv
```

## `sensitivity`

Evaluate alternative reliability contracts without changing the primary analysis.

```bash
segreliability sensitivity \
  --input synthetic_runs.csv \
  --sre-tolerances 0.10,0.15,0.20,0.25,0.30 \
  --target-reliabilities 0.90,0.95 \
  --output sensitivity.csv
```

## `validate`

Use independent predictions with `context`, `context_uid`, `PQ50` and `measurement_reliable`. The threshold table needs one row per context and a `threshold` column. Keep the original cutoff fixed.

```bash
segreliability validate \
  --input prospective_continuous.csv \
  --thresholds thresholds.csv \
  --metric-col PQ50 \
  --reliable-col measurement_reliable \
  --cluster-col context_uid \
  --bootstrap 300 \
  --seed 42 \
  --output-dir validation/
```

## `diagnose`

Classify four threshold/outcome states and quantify false reassurance.

```bash
segreliability diagnose \
  --input validation/validation_runs.csv \
  --metrics PQ50,Dice,IoU \
  --distortion-col mean_sre \
  --output discordance.csv
```

## `paper1-contract`

Export the frozen study constants used for software regression tests.

```bash
segreliability paper1-contract --output paper1_contract.json
```
