"""Check the portable examples without downloading study images."""
from pathlib import Path
import csv
import hashlib
import json
import subprocess
import sys
import numpy as np

import segreliability as sr

ROOT = Path(__file__).resolve().parents[1]


def test_merged_objects_keep_pixels_but_change_count():
    labels = np.zeros((12, 20), dtype=np.int32)
    labels[2:10, 2:10] = 1
    labels[2:10, 10:18] = 2
    merged = (labels > 0).astype(np.int32)
    scores = sr.compute_segmentation_metrics(labels, merged)
    assert scores["Dice"] == 1.0
    assert scores["pred_objects"] == 1
    assert scores["gt_objects"] == 2
    # The package accepts IoU == 0.5. The study follow-up uses strict >.
    assert scores["TP50"] == 1
    assert np.isclose(scores["PQ50"], 1 / 3)
    assert np.isclose(sr.symmetric_relative_error(64, 128), 2 / 3)


def test_regression_fixture_integrity():
    folder = ROOT / "tests" / "data" / "paper1_bbbc038"
    expected = json.loads((folder / "PROVENANCE.json").read_text())["files"]
    for name, digest in expected.items():
        assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest


def test_public_notebook_cells_compile():
    for sub in ["examples", "notebooks"]:
        for path in (ROOT / sub).rglob("*.ipynb"):
            notebook = json.loads(path.read_text(encoding="utf-8"))
            for cell in notebook["cells"]:
                if cell["cell_type"] == "code":
                    compile("".join(cell["source"]), str(path), "exec")


def test_pipeline_examples_and_feature_lists(tmp_path):
    pipelines = ROOT / "pipelines"
    for name, n_features in [("TissueNet", 414), ("LIVECell", 223), ("BBBC038", 223)]:
        folder = tmp_path / name
        subprocess.run(
            [sys.executable, str(pipelines / "smoke_test.py"), "create", name, str(folder)],
            check=True,
        )
        with (folder / "LoadData.csv").open(encoding="utf-8", newline="") as f:
            inputs = list(csv.DictReader(f))
        assert len(inputs) == 2
        with (pipelines / "features" / f"{name}.csv").open(encoding="utf-8", newline="") as f:
            keys = list(csv.DictReader(f))
        assert len({r["csv_name"] for r in keys}) == n_features
        assert len({r["family"] for r in keys}) == 6
