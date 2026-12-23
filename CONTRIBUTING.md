# Contributing to SegReliability

A useful bug report can be as small as two masks and one unexpected number. Tell us what you expected to measure, what you observed and which versions of Python and SegReliability you used. A small synthetic example is especially helpful. Please check that you can share any images or data you attach.

## Run the tests

In a fresh environment, start in the directory that contains `pyproject.toml`.

```bash
python -m pip install -e ".[dev,parquet]"
python -m pytest -q
python scripts/smoke_test.py
segreliability --version
```

The [CellProfiler check](pipelines/README.md) uses a separate environment. For notebook changes, run a clean copy in Colab and keep the run record. Review any files you plan to share for private paths, image rights and saved credentials.

## Suggest a change

Include an example that fails before your fix and passes afterwards. Describe which measurements could change. If you speed up an existing operation, compare the resulting labels or values with the original output.

Keep existing columns and public names when possible. The files under `tests/data` contain independent reference values. Replacing those values with the output of the code being tested would hide regressions. Explain any new definition, tolerance or matching convention and give it a separate test.
