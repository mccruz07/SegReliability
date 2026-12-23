from segreliability.protocols import PerturbationProtocol


def test_paper1_protocol_has_40_conditions():
    p = PerturbationProtocol.paper1()
    assert len(p.conditions) == 40


def test_paper1_protocol_counts():
    p = PerturbationProtocol.paper1()
    counts = {}
    for c in p:
        counts[c.error_type] = counts.get(c.error_type, 0) + 1
    assert counts == {
        "erosion": 4,
        "dilation": 4,
        "shift": 4,
        "missing": 12,
        "split": 12,
        "merge": 4,
    }
