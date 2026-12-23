# What changes when you measure the same image with two masks?

Imagine two touching nuclei. One mask gives each nucleus its own label. A second mask joins them. The fluorescent pixels are the same in both images. How many objects did you measure? How much did the median object area change?

These CellProfiler 4.2.8 pipelines measure objects you supply. Start with one field, keep its image channels fixed and swap the label image. Each row of `LoadData.csv` describes one measurement of that field. SegReliability compares the resulting measurements.

## Choose the channels you need

| Pipeline | Image names in LoadData | Label image | Features in the study profile |
| --- | --- | --- | ---: |
| [BBBC038](BBBC038.cppipe) | `Nuclear` | Nuclei | [223](features/BBBC038.csv) |
| [LIVECell](LIVECell.cppipe) | `Phase` | Cells | [223](features/LIVECell.csv) |
| [TissueNet](TissueNet.cppipe) | `Nuclear`, `Membrane` | Cells or nuclei, one set per row | [414](features/TissueNet.csv) |

For TissueNet, the second channel captures membrane or cytoplasmic signal. The same pipeline measures both channels inside the supplied objects. If you load nuclear labels, a membrane texture feature describes signal **inside those nuclear outlines**. Run the cell and nuclear label sets separately when you want to distinguish the two compartments.

The BBBC013 translocation assay uses a different measurement. The assay notebooks compare the mean GFP signal in a nucleus with the signal in its outer ring.

## Try two touching objects

From the repository root, use the Python environment where you installed SegReliability. The [example](smoke_test.py) uses NumPy and tifffile. Run CellProfiler separately using its application or an environment with the `cellprofiler` command. Use a fresh directory for each run.

```bash
python pipelines/smoke_test.py create TissueNet outputs/example/input
```

In CellProfiler 4.2.8, load `pipelines/TissueNet.cppipe`. Set the default input folder to `outputs/example/input` and the default output folder to a new `outputs/example/results` directory. Click **Analyze Images**. If you prefer the command line, use the equivalent commands below in a POSIX shell.

```bash
mkdir outputs/example/results && \
cellprofiler -c -r -p "$PWD/pipelines/TissueNet.cppipe" \
  -i "$PWD/outputs/example/input" -o "$PWD/outputs/example/results" \
  --data-file "$PWD/outputs/example/input/LoadData.csv"
```

Check the two exported tables from your SegReliability environment.

```bash
python pipelines/smoke_test.py check TissueNet outputs/example/results
```

Expect two objects in the reference and one in the merged mask. The check looks for three object rows and all 414 study feature names. Compare `AreaShape_Area` across the rows in `MyExpt_Objects.csv`. Which value would represent a typical nucleus? For either single-channel example, replace `TissueNet` in the commands and pipeline name with `BBBC038` or `LIVECell`, and use a new folder.

Run [Compare your measurements](../notebooks/Compare_your_measurements.ipynb) with the two exported CSVs to see what happened to median area.

## Use your own images

1. Make a copy of the example CSV. Give each field a stable `Metadata_SampleID` and each field–mask pair a unique `Metadata_RunID` and `Metadata_ImageSetKey`. Record which mask you used in `Metadata_Condition`.
2. Point the `Image_PathName_*` and `Image_FileName_*` columns to each intensity channel. Use absolute directory paths and separate filenames. Keep the channel files identical for both rows. Keep paths local when you share results.
3. Set `Image_ObjectsPathName_Objects` and `Image_ObjectsFileName_Objects` to the directory and name of the label TIFF. Use a 2D integer array with one positive label per object and zero for background. Check that its dimensions and orientation match the intensity images.
4. Save the table as `LoadData.csv`. Repeat the run with new input and output folders. Inspect `Count_Objects` in `MyExpt_Image.csv` before summarizing `MyExpt_Objects.csv`. Keep empty masks in your run log. An empty mask has no median object measurement.

Use `ImageNumber` to join tables **within one run**. Keep your stable metadata keys when combining batches. The study took the median of finite object values for each feature in each image. A feature with no finite observations stays missing. The [feature lists](features/) map `csv_name` to the prospective database column `archive_name` and its feature family. Calibration profiles add `median__` to the CSV name. Use the mapping because some long database column names are abbreviated.

## What was kept fixed?

All three pipelines measure size and shape, intensity, texture, radial distribution, neighbors and granularity. Texture uses 256 gray levels at 1, 3 and 5 pixels. The radial distribution has four scaled bins. Neighbor distance is five pixels. Granularity uses a ten-pixel background radius and eight scales. TissueNet divides each input channel by its own image maximum before measurement. If you change these settings or image preparation, check your measurement tolerance again.

[Provenance](provenance.csv) records the four source files identified by the 07H preflight audit and their SHA-256 checksums. The portable copies use default input and output folders and `LoadData.csv`. The two TissueNet templates share the same measurement settings. Their two rescaling display windows are off in the shared copy. These files export CSV. The original prospective runs stored measurements in SQLite.

[19A/measure.cppipe](19A/measure.cppipe) is the exact copy used in the StarDist and watershed follow-up. It differs from the portable TissueNet file only in its overwrite setting. **Always use an empty output folder for 19A. It overwrites files without prompting.** The example checks file integrity, counts and feature names. To assess agreement on real images, use the reference measurements and quality checks in the study notebooks.

