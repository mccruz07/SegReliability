import numpy as np
import pandas as pd

from segreliability import MeasurementTable, ModelRecord, environment_record
from segreliability.distribution import wasserstein_feature_distance, ks_feature_distance


def test_measurement_table_contract():
    df = pd.DataFrame(
        {
            "ImageNumber": [1, 1, 2],
            "AreaShape_Area": [10.0, 12.0, 20.0],
            "Texture_Entropy": [1.0, 1.2, 1.4],
        }
    )
    table = MeasurementTable.from_dataframe(df, id_cols=["ImageNumber"], source="CellProfiler")
    assert table.summary()["n_features"] == 2
    out = table.aggregate(method="median")
    assert len(out) == 2


def test_model_record_and_environment():
    model = ModelRecord(name="example", framework="cellpose", framework_version="x")
    assert model.to_dict()["framework"] == "cellpose"
    env = environment_record()
    assert "python" in env and "numpy" in env


def test_experimental_distribution_distances():
    assert wasserstein_feature_distance([0, 1], [1, 2]) == 1.0
    stat, p = ks_feature_distance([0, 0, 0], [1, 1, 1])
    assert stat == 1.0
    assert 0 <= p <= 1
