# A small regression example

The two TIFFs are instance labels from one [BBBC038v1](https://bbbc.broadinstitute.org/BBBC038) example and a stored one-pixel shift. The original data are CC0. See the [credits](../../../docs/DATA_SOURCES.md). The CSV files store earlier measurement outputs, including a separate 13-profile check. No fluorescence image is needed.

The [provenance record](PROVENANCE.json) lists the input file digests. The [regression tests](../../test_archived_paper1_regression.py) compare computed labels, mask scores and feature medians with those saved values.
