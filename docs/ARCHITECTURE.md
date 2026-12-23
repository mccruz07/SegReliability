# Where does each calculation live?

The command line calls the same functions you can import in Python. The [first notebook](../examples/01_quickstart.ipynb) shows the calls for a pair of masks. The [study notebooks](../notebooks/study/README.md) also retain analysis steps specific to the paper.

| To change or inspect… | Look in [src/segreliability](../src/segreliability/) |
| --- | --- |
| The six types of controlled error, their levels and draws | `protocols.py` and `perturbations.py` |
| Foreground, instance and boundary scores | `metrics.py` |
| Mask files, object tables and measurement columns | `io.py`, `schema.py` and `profiles.py` |
| Small measurements for examples | `measurements.py` |
| Profile errors and empty-mask handling | `distortion.py` |
| Cutoffs, sensitivity and resampling | `calibration.py` |
| Independent validation, coverage and discordant cases | `validation.py` and `diagnostics.py` |
| Experimental distribution comparisons | `distribution.py` |
| Software and model records, output formats | `provenance.py` and `reporting.py` |
| Study reference numbers | `paper1.py` |
| Command-line options | `cli.py` |

The library reads measurements exported by other tools. The [CellProfiler files](../pipelines/README.md) specify how the study measured each channel. If you change a measurement setting, document that change and test the resulting profiles again.
