# Start in Google Colab

You can run the first example without your own images or a GPU.

1. Download `segreliability-0.1.1rc1-py3-none-any.whl` from [Releases](https://github.com/mccruz07/segreliability/releases). Keep the filename and leave the file intact.
2. Open [Two nuclei or one?](https://colab.research.google.com/github/mccruz07/segreliability/blob/main/examples/01_quickstart.ipynb) or upload [the notebook](../examples/01_quickstart.ipynb) to [Colab](https://colab.research.google.com/).
3. Save a copy, start a fresh CPU session and run the cells in order. Choose the wheel when asked.
4. Look at the object count and median area. A perfect foreground Dice score can coexist with a twofold change in median area.

If you already installed the package locally, the [same example](../examples/01_quickstart.ipynb) works in Jupyter. The study notebooks use Colab paths and some use Colab services.

## Revisit a figure

The [notebook index](../notebooks/README.md) lists the inputs for each result. Only upload material you are allowed to process in Colab. Keep local and restricted data private. You can download the [study data ZIP](https://doi.org/10.5281/zenodo.25565756) from Zenodo and the Python wheel from GitHub.

Use a fresh session when switching between measurement environments. Save a copy with outputs and download the result files before disconnecting. Review the copy for personal paths or restricted images before you share it.

## If something goes wrong

- **The wheel cannot be found.** Check for a duplicate download suffix such as `(1)`. The study notebooks look for the exact filename.
- **A checksum differs.** Use the original file. Rebuilding a wheel from the same source can produce a different file. The study checks protect the provenance of the run.
- **The data ZIP is missing.** In Colab, uploading a notebook does not upload its inputs. Add the files listed in the first cell or point the notebook to your own location.
- **No masks passed.** This can be a real result. Check the number of evaluable masks and the score distribution before interpreting reliability.
