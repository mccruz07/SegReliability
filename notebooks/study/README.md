# How much can a mask change before your measurement does?

If you want to check the main findings first, open [Recheck the study](../Recheck_the_study.ipynb). For Figures 2 and 3, start with [Plot the benchmark](../Plot_the_benchmark.ipynb). You can work from the archived tables without segmenting a single image.

## Choose a question

The numbers identify the original Colab analyses. You can run each notebook on its own. **Data** means the study archive. **Wheel** means the original Python installer (a `.whl` file) used for the BBBC013 measurements.

| What would you like to do? | Open | What you need |
| --- | --- | --- |
| See whether a response can remain detectable as its estimated size changes | [11A](11A_BBBC013_translocation.ipynb) | Wheel and internet access to BBBC013 |
| Compare changes in drug response for pairs with similar Dice and PQ50 | [11B](11B_BBBC013_matched_scores.ipynb) | Data and wheel |
| Find out which channel accounts for the texture errors in TissueNet | [12B](12B_TissueNet_texture.ipynb) | Data |
| Draw Figure 4 and Extended Data Figure 1, and check all four rows of Extended Data Table 3 | [12C](12C_TissueNet_Figure4.ipynb) | Data |
| Compare the tested error tolerances and reliability targets, and draw Extended Data Figures 2 and 3 | [14A](14A_Effect_and_threshold_sensitivity.ipynb) | Data |
| Rebuild Figures 1 and 6 and check the measurements in Figure 5 | [17A](17A_Figures_1_5_6.ipynb) | Data and wheel. See below for the optional micrographs. |
| Regenerate the 3,840 altered BBBC013 masks and compare their scores with the study values | [18A](18A_BBBC013_mask_export.ipynb) | Data and wheel |
| Apply the same cutoff to StarDist and watershed on 1,204 TissueNet fields | [19A](19A_TissueNet_StarDist_watershed.ipynb) | TissueNet v1.1 test file, Drive and internet access |
| Rebuild Extended Data Table 4 from the paired measurements | [19B](19B_TissueNet_results_audit.ipynb) | Data. The optional mask check needs the original private checkpoints. |

## Run a notebook in Colab

1. Open a notebook in [Google Colab](https://colab.research.google.com/) and save a copy. Use a fresh CPU runtime. For 19A, a GPU can help.
2. Upload only the inputs listed above using the **Files** panel. Place [`SegReliability_data_v1.1.1.zip`](https://doi.org/10.5281/zenodo.25565756) in `/content`, or use the extracted folder of the same name without `.zip`. If you keep the archive on Drive, mount Drive and set `INPUT_DIR` to the folder that holds the ZIP or the extracted folder.
3. For notebooks that use the wheel, put `segreliability-0.1.1rc1-py3-none-any.whl` from the [GitHub releases](https://github.com/mccruz07/segreliability/releases) in that same folder. The notebooks check the original file digest. Rebuilding a wheel can change its digest even when the source code is identical.
4. Select **Runtime → Run all**. Save your copy with outputs and download the results before ending the session. In 18A, copy `/content/SegReliability_replay/regenerated` to your own storage if you want to keep the masks.

Use data version 1.1.1 for the revised documentation. The readers also accept version 1.1.0. They check the scientific files they read against the same fixed checksums in both editions. These public copies start with empty outputs. They use the archived inputs independently, so editing a condition in 11A will not change 11B, 14A or 17A. To test a new experiment, keep the original checks and work in a separate copy with your own inputs and acceptance criteria.

### Which images do I need?

**BBBC013.** Only 11A downloads the original material. The data archive includes the reconstructed masks, well measurements and the image crop needed by 17A. The BBBC013v1 images are by Ilya Ravkin, [Broad Bioimage Benchmark Collection](https://bbbc.broadinstitute.org/BBBC013), [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/). The study cropped and annotated the example and reconstructed the masks.

**TissueNet.** Get the test file from [DeepCell](https://datasets.deepcell.org/) under the provider's terms. For 19A, place it in `MyDrive/SegReliability/Datasets/tissuenet_v1.1/tissuenet_v1.1_test.npz`. Section 1 includes the frozen Cellpose comparison tables, paired medians, three reference profiles and the measurement pipeline. Keeping those inputs together preserves the original plan identifier. The next sections download the StarDist weights and install isolated environments for segmentation and CellProfiler. Checkpoints stay in your private Drive folder. The study uses these fields again, so failure frequencies across the small groups that passed the cutoff should be interpreted cautiously.

### What about the images in Figure 5?

By default 17A checks the measurements and skips the microscopy panels. The repository includes an image-free layout. Rendering the panels requires the original processing intermediates, which are outside the public archive. If you have them, place the following files in `Figure5_private` under `INPUT_DIR` and set `DRAW_PRIVATE = True`.

| Field | Files in your private folder |
| --- | --- |
| [LIVECell](https://sartorius-research.github.io/LIVECell/) sample `BT474_Phase_D3_2_00d16h00m_1` | `Phase.tif`, `GT.tif`, `erosion.tif`, `fusion.tif`. Use the full 520 × 704 field and the level 3 masks. The notebook reads the crop coordinates from the archive. |
| TissueNet field `07H_CTX_003506`, test index 381 | `Nuclear.tif`, `Membrane.tif`, `gt.npy`, `cpsam.npy`, `cpsam_v2.npy`. Each array is 256 × 256. |

The optional step checks file digests before it draws any outlines. Re-encoding an image can change its digest. The LIVECell contours are redrawn from labels and can differ in appearance from the published rendering. Keep the images, labels and any outputs containing them private in accordance with the original agreements. See `SOURCES_AND_RIGHTS.md` in the data archive for attribution and reuse terms.
