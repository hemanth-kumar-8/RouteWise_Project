import pandas as pd
import pytest

from routewise.explanations import explain
from routewise.scoring import score_routes

ROUTES = pd.DataFrame(
    [
        dict(route_id="A", route_name="Express", origin="X", destination="Y", travel_time_min=25.0, cost=30.0, currency="INR", transfers=0),
        dict(route_id="B", route_name="Standard", origin="X", destination="Y", travel_time_min=33.0, cost=15.0, currency="INR", transfers=1),
        dict(route_id="C", route_name="Shuttle", origin="X", destination="Y", travel_time_min=29.0, cost=20.0, currency="INR", transfers=0),
    ]
)


@pytest.mark.parametrize("priority,winner", [("Fastest", "A"), ("Cheapest", "B"), ("Fewest Transfers", "C")])
def test_winner_per_priority(priority, winner):
    assert score_routes(ROUTES, priority).iloc[0]["route_id"] == winner


def test_priority_change_changes_ranking():
    orders = {p: tuple(score_routes(ROUTES, p)["route_id"]) for p in ("Fastest", "Cheapest", "Fewest Transfers")}
    assert len(set(orders.values())) == 3


def test_deterministic():
    a = score_routes(ROUTES, "Cheapest")
    b = score_routes(ROUTES, "Cheapest")
    pd.testing.assert_frame_equal(a, b)


def test_equal_metric_normalises_to_zero():
    df = ROUTES.copy()
    df["transfers"] = 0
    assert (score_routes(df, "Fastest")["norm_transfers"] == 0).all()


def test_tie_break_by_route_id():
    df = ROUTES.iloc[[0]].copy()
    df2 = df.copy()
    df2["route_id"] = "Z"
    out = score_routes(pd.concat([df2, df]), "Fastest")
    assert list(out["route_id"]) == ["A", "Z"]


def test_explanation_mentions_priority_and_metrics():
    ranked = score_routes(ROUTES, "Cheapest")
    text = explain(ranked, "Cheapest")
    assert "Cheapest" in text and "₹15" in text and "Route B" in text
    assert "8 minutes longer" in text
