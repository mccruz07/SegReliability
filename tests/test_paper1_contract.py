from segreliability.paper1 import (
    PAPER1_GLOBAL_THRESHOLDS,
    PAPER1_EXPECTED_COUNTS,
    PAPER1_PROSPECTIVE_GLOBAL_STATUS,
    family_threshold_table,
)


def test_frozen_global_threshold_values():
    assert abs(PAPER1_GLOBAL_THRESHOLDS["BBBC038_nucleus"] - 0.84789217439141806) < 1e-15
    assert abs(PAPER1_GLOBAL_THRESHOLDS["LIVECell_cell"] - 0.72161473224163974) < 1e-15
    assert abs(PAPER1_GLOBAL_THRESHOLDS["TissueNet_cell"] - 0.82800000000000007) < 1e-15
    assert abs(PAPER1_GLOBAL_THRESHOLDS["TissueNet_nucleus"] - 0.82200000000000006) < 1e-15


def test_contract_counts_and_status():
    assert PAPER1_EXPECTED_COUNTS["synthetic_perturbations"] == 18400
    assert PAPER1_EXPECTED_COUNTS["prospective_predictions"] == 17480
    assert PAPER1_PROSPECTIVE_GLOBAL_STATUS == {
        "BBBC038_nucleus": "PASS",
        "LIVECell_cell": "PASS",
        "TissueNet_cell": "NOT_ESTIMABLE",
        "TissueNet_nucleus": "FAIL",
    }
    assert len(family_threshold_table()) == 24
