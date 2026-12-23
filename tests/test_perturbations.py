import numpy as np

from segreliability.perturbations import (
    perturb_erosion,
    perturb_dilation,
    perturb_shift,
    perturb_missing,
    perturb_merge,
    perturb_split,
    stable_seed,
)


def toy_mask():
    m = np.zeros((40, 50), dtype=np.int32)
    m[5:12, 5:12] = 1
    m[5:12, 20:27] = 2
    m[22:31, 7:16] = 3
    m[22:31, 28:37] = 4
    return m


def test_stable_seed_is_reproducible():
    a = stable_seed("sample", "nucleus", "missing", 0.1, 2)
    b = stable_seed("sample", "nucleus", "missing", 0.1, 2)
    assert a == b


def test_erosion_and_dilation_directionality():
    m = toy_mask()
    eroded, _ = perturb_erosion(m, 1)
    dilated, _ = perturb_dilation(m, 1)
    assert np.count_nonzero(eroded) < np.count_nonzero(m)
    assert np.count_nonzero(dilated) > np.count_nonzero(m)


def test_shift_preserves_labels_unless_border_clips():
    m = toy_mask()
    shifted, meta = perturb_shift(m, 1, "sample-A")
    assert shifted.shape == m.shape
    assert meta["distance_px"] == 1
    assert set(np.unique(shifted)) - {0} <= set(np.unique(m)) - {0}


def test_missing_is_reproducible():
    m = toy_mask()
    a, ma = perturb_missing(m, 0.25, "sample-A", "nucleus", 0)
    b, mb = perturb_missing(m, 0.25, "sample-A", "nucleus", 0)
    assert np.array_equal(a, b)
    assert ma["removed_ids"] == mb["removed_ids"]
    assert ma["n_removed"] == 1


def test_merge_reduces_object_count():
    m = toy_mask()
    merged, meta = perturb_merge(m, 0.5, "sample-A", "nucleus")
    assert meta["n_before"] == 4
    assert meta["n_pairs"] == 1
    assert meta["n_after"] == 3
    assert len(set(np.unique(merged)) - {0}) == 3


def test_split_preserves_foreground():
    m = toy_mask()
    split, meta = perturb_split(m, 0.25, "sample-A", "nucleus", 0)
    assert meta["n_splits"] == 1
    assert meta["foreground_identical"] is True
    assert np.array_equal(m > 0, split > 0)
    assert meta["n_after"] == 5
