# Where do the data come from?

The companion archive is `SegReliability_data_v1.1.0.zip`. Its `MANIFEST.csv` lists the files, `DATA_DICTIONARY.md` defines their columns, and `SOURCES_AND_RIGHTS.md` credits the providers. Use the [notebook guide](../notebooks/README.md) to see which results you can check directly from the tables.

| Source | What you need for a new image run |
| --- | --- |
| [BBBC038v1](https://bbbc.broadinstitute.org/BBBC038) | Training images and separate object annotations from the 2018 Data Science Bowl |
| [LIVECell](https://sartorius-research.github.io/LIVECell/) | Phase-contrast images and the matching instance annotations |
| [TissueNet](https://datasets.deepcell.org/) | Version 1.1, both image channels and the relevant nuclear or cell labels. Obtain access through the provider. |
| [BBBC013v1](https://bbbc.broadinstitute.org/BBBC013) | FKHR–GFP and DNA images, illumination fields and the corrected plate maps. Credit Ilya Ravkin and the Broad Bioimage Benchmark Collection. |

The [BBBC038v1 test fixtures](../tests/data/paper1_bbbc038/) include a label image, its one-pixel shift and derived measurements. The Broad Bioimage Benchmark Collection lists BBBC038v1 as [CC0](https://bbbc.broadinstitute.org/BBBC038). Cite [Caicedo et al. (2019)](https://doi.org/10.1038/s41592-019-0612-7). [Provenance](../tests/data/paper1_bbbc038/PROVENANCE.json) identifies the sample and file checksums.

The repository includes derived tables for checking code. It does not distribute the TissueNet images or labels, LIVECell images or annotations, full microscopy datasets or model weights. Follow each provider's terms for downloading, using and sharing the material. The [software license](../LICENSE) covers this project's code.
