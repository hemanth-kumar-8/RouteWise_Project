"""Normalization, weights and ranking (SRS section 6)."""
from __future__ import annotations

import pandas as pd

PRIORITIES = ["Cheapest", "Fastest", "Fewest Transfers"]

# Prototype default weights from SRS 6.2
WEIGHTS = {
    "Fastest":          {"time": 0.70, "cost": 0.15, "transfers": 0.15},
    "Cheapest":         {"time": 0.15, "cost": 0.70, "transfers": 0.15},
    "Fewest Transfers": {"time": 0.15, "cost": 0.15, "transfers": 0.70},
}

PRIORITY_COLUMN = {
    "Fastest": "travel_time_min",
    "Cheapest": "cost",
    "Fewest Transfers": "transfers",
}


def normalise(series: pd.Series) -> pd.Series:
    """(value - min) / (max - min); 0 for every route when all values are equal."""
    lo, hi = series.min(), series.max()
    if hi == lo:
        return pd.Series([0.0] * len(series), index=series.index)
    return (series - lo) / (hi - lo)


def score_routes(routes: pd.DataFrame, priority: str) -> pd.DataFrame:
    """Return routes sorted best-first with norm_*, score and rank columns."""
    if priority not in WEIGHTS:
        raise ValueError(f"Unknown priority: {priority}")
    w = WEIGHTS[priority]
    df = routes.copy().reset_index(drop=True)
    df["norm_time"] = normalise(df["travel_time_min"])
    df["norm_cost"] = normalise(df["cost"])
    df["norm_transfers"] = normalise(df["transfers"].astype(float))
    df["score"] = (
        w["time"] * df["norm_time"]
        + w["cost"] * df["norm_cost"]
        + w["transfers"] * df["norm_transfers"]
    )
    # Rounded sort key so float noise cannot break ties differently between runs.
    df["_key"] = df["score"].round(9)
    df = df.sort_values(["_key", PRIORITY_COLUMN[priority], "route_id"], kind="mergesort")
    df = df.drop(columns="_key").reset_index(drop=True)
    df["rank"] = range(1, len(df) + 1)
    return df
