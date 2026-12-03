import pandas as pd

from routewise.validation import validate_routes

GOOD = dict(route_id="A", route_name="Express", origin="X", destination="Y",
            travel_time_min=25, cost=30, currency="INR", transfers=0)


def test_valid_row_passes():
    valid, errs = validate_routes(pd.DataFrame([GOOD]))
    assert len(valid) == 1 and errs == []


def test_bad_rows_excluded_with_messages():
    bad_time = {**GOOD, "route_id": "B", "travel_time_min": -5}
    bad_transfers = {**GOOD, "route_id": "C", "transfers": 1.5}
    dup = {**GOOD}
    valid, errs = validate_routes(pd.DataFrame([GOOD, bad_time, bad_transfers, dup]))
    assert list(valid["route_id"]) == ["A"]
    assert len(errs) == 3


def test_missing_columns_reported():
    valid, errs = validate_routes(pd.DataFrame([{"route_id": "A"}]))
    assert valid.empty and "missing required columns" in errs[0]


def test_empty_dataset():
    valid, errs = validate_routes(pd.DataFrame())
    assert valid.empty and errs


def test_mixed_currency_excluded():
    other = {**GOOD, "route_id": "B", "currency": "USD"}
    valid, errs = validate_routes(pd.DataFrame([GOOD, other]))
    assert list(valid["route_id"]) == ["A"] and any("currency" in e for e in errs)
