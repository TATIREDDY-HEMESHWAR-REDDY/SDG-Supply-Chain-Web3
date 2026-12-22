import json

import pytest

from sdg import carbon, fraud


def test_carbon_footprint_and_mode_ordering():
    assert carbon.footprint_kg(1000, 10, "road") == 1050.0
    modes = carbon.compare_modes(1000, 10)
    assert list(modes)[0] == "sea" and list(modes)[-1] == "air"
    with pytest.raises(ValueError):
        carbon.footprint_kg(100, 1, "teleport")
    with pytest.raises(ValueError):
        carbon.footprint_kg(-5, 1, "road")


def test_model_is_actually_evaluated_on_held_out_data():
    metrics = json.loads(fraud.METRICS_PATH.read_text()) if fraud.METRICS_PATH.exists() else fraud.train()
    assert metrics["rows"] >= 5000 and metrics["test_rows"] >= 1000
    # Label noise caps the ceiling; these floors catch a broken pipeline, not a perfect one.
    assert metrics["recall"] >= 0.7 and metrics["precision"] >= 0.6 and metrics["roc_auc"] >= 0.85


NORMAL = {"mode": "road", "distance_km": 1350, "weight_tonnes": 8, "declared_hours": 29, "price_inr": 35000, "route_deviation_pct": 4, "handoffs": 2}


def test_normal_shipment_is_low_risk():
    r = fraud.score(NORMAL)
    assert r["risk"] == "low" and not r["flagged"] and r["reasons"] == []


@pytest.mark.parametrize(
    "patch, reason",
    [
        ({"declared_hours": 4}, "transit time"),
        ({"price_inr": 140000}, "Freight charge"),
        ({"route_deviation_pct": 60, "handoffs": 7}, "deviates"),
    ],
)
def test_each_fraud_pattern_is_flagged_with_a_reason(patch, reason):
    r = fraud.score({**NORMAL, **patch})
    assert r["flagged"], r
    assert any(reason in x for x in r["reasons"])


def test_invalid_input_rejected():
    with pytest.raises(ValueError):
        fraud.score({**NORMAL, "mode": "rocket"})
    with pytest.raises(ValueError):
        fraud.score({**NORMAL, "price_inr": 0})
