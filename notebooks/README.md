# Which notebook should I open?

For a first look, start with the [two nuclei example](../examples/01_quickstart.ipynb). To check the paper, download the [study data from Zenodo](https://doi.org/10.5281/zenodo.25565756). You can answer most questions about the reported numbers without running a segmenter.

| Question | Notebook | Inputs |
| --- | --- | --- |
| Can a merge change my measurement even when Dice is 1? | [Two nuclei or one?](../examples/01_quickstart.ipynb) | Software only |
| How much did my own measurements change? | [Compare your measurements](Compare_your_measurements.ipynb) | Software and two [CellProfiler exports](../pipelines/README.md) |
| Can I recover the cutoffs, counts and limits? | [Recheck the study](Recheck_the_study.ipynb) | Software and the original data ZIP |
| How do coverage and reliability compare across datasets? | [Plot the benchmark](Plot_the_benchmark.ipynb) | Data ZIP or its extracted `05_source_data` directory |

See [how to start in Colab](../docs/QUICKSTART_COLAB.md) and [the nine study notebooks](study/README.md). Each study notebook lists its inputs. The numbers in their names preserve the link to the original experiments.

## Find a figure or table

| Manuscript item | Where to look |
| --- | --- |
| Fig. 1 | [17A](study/17A_Figures_1_5_6.ipynb) uses the study schematic |
| Figs. 2 and 3 | [Plot the benchmark](Plot_the_benchmark.ipynb) draws the archived data. The layout differs from the manuscript and Fig. 2 shows the full SRE range from 0 to 2. |
| Fig. 4 | [12B](study/12B_TissueNet_texture.ipynb) checks channel contributions. [12C](study/12C_TissueNet_Figure4.ipynb) draws the figure. |
| Fig. 5 | [17A](study/17A_Figures_1_5_6.ipynb) checks the numbers. The microscopy panels require [additional files](study/README.md) outside the public archive. |
| Fig. 6 | [11A](study/11A_BBBC013_translocation.ipynb) measures translocation. [11B](study/11B_BBBC013_matched_scores.ipynb) matches mask scores. [17A](study/17A_Figures_1_5_6.ipynb) draws the figure. |
| Extended Data Fig. 1 | [12C](study/12C_TissueNet_Figure4.ipynb) or [Plot the benchmark](Plot_the_benchmark.ipynb) |
| Extended Data Figs. 2 and 3 | [14A](study/14A_Effect_and_threshold_sensitivity.ipynb) |
| Extended Data Tables 1 and 2 | See `05_source_data/ExtendedDataTables/` in the archive. [Recheck the study](Recheck_the_study.ipynb) checks the whole-profile cutoff and prediction counts. |
| Extended Data Table 3 | [12C](study/12C_TissueNet_Figure4.ipynb) |
| Extended Data Table 4 | [19B](study/19B_TissueNet_results_audit.ipynb) checks archived pairs. [19A](study/19A_TissueNet_StarDist_watershed.ipynb) runs the two additional methods on TissueNet. |

[18A](study/18A_BBBC013_mask_export.ipynb) recreates the altered BBBC013 labels and compares them to the saved measurements. To see which inputs come from the original providers, read the [data credits](../docs/DATA_SOURCES.md).
