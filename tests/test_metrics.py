import numpy as np

from segreliability.metrics import compute_segmentation_metrics


def test_perfect_segmentation():
    gt = np.zeros((20, 20), dtype=np.int32)
    gt[2:8, 2:8] = 1
    gt[10:17, 10:17] = 2
    out = compute_segmentation_metrics(gt, gt)
    assert out["IoU"] == 1.0
    assert out["Dice"] == 1.0
    assert out["TP50"] == 2
    assert out["FP50"] == 0
    assert out["FN50"] == 0
    assert out["PQ50"] == 1.0
    assert out["split_like_GT_objects"] == 0
    assert out["merge_like_prediction_objects"] == 0


def test_empty_prediction_is_zero_pq_and_catastrophic_candidate():
    gt = np.zeros((20, 20), dtype=np.int32)
    gt[2:8, 2:8] = 1
    pred = np.zeros_like(gt)
    out = compute_segmentation_metrics(gt, pred, include_boundary=False)
    assert out["zero_gt"] is False
    assert out["zero_pred"] is True
    assert out["PQ50"] == 0.0
    assert out["FN50"] == 1


def test_split_like_overlap():
    gt = np.zeros((20, 20), dtype=np.int32)
    gt[2:12, 2:12] = 1
    pred = np.zeros_like(gt)
    pred[2:12, 2:7] = 1
    pred[2:12, 7:12] = 2
    out = compute_segmentation_metrics(gt, pred, include_boundary=False)
    assert out["split_like_GT_objects"] == 1
    assert out["pred_objects"] == 2


def test_merge_like_overlap():
    gt = np.zeros((20, 20), dtype=np.int32)
    gt[2:8, 2:8] = 1
    gt[2:8, 10:16] = 2
    pred = np.zeros_like(gt)
    pred[2:8, 2:16] = 1
    out = compute_segmentation_metrics(gt, pred, include_boundary=False)
    assert out["merge_like_prediction_objects"] == 1
