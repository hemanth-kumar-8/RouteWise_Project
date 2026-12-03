"""Input and data checks (FR-04). Invalid rows are reported and excluded."""
from __future__ import annotations

import pandas as pd

REQUIRED_COLUMNS = [
    "route_id", "route_name", "origin", "destination",
    "travel_time_min", "cost", "currency", "transfers",
]


def _blank(v) -> bool:
    return v is None or (isinstance(v, float) and pd.isna(v)) or str(v).strip() == ""


def validate_routes(df):
    """Return (valid_df, error_messages)."""
    errors = []
    if df is None or df.empty:
        return pd.DataFrame(columns=REQUIRED_COLUMNS), [
            "No route records found. Check that the data file contains at least "
            "three routes with matching origin and destination."
        ]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        return df.iloc[0:0].copy(), [f"Data file is missing required columns: {', '.join(missing)}."]

    rows, seen_ids = [], set()
    for idx, row in df.iterrows():
        label = f"Row {idx + 2}"
        problems = []
        for col in ("route_id", "route_name", "origin", "destination", "currency"):
            if _blank(row[col]):
                problems.append(f"{col} is empty")

        rid = "" if _blank(row["route_id"]) else str(row["route_id"]).strip()
        if rid and rid in seen_ids:
            problems.append(f"route_id '{rid}' is duplicated")

        t = pd.to_numeric(row["travel_time_min"], errors="coerce")
        if pd.isna(t) or t <= 0:
            problems.append("travel_time_min must be a number greater than 0")
        c = pd.to_numeric(row["cost"], errors="coerce")
        if pd.isna(c) or c < 0:
            problems.append("cost must be a number of 0 or more")
        n = pd.to_numeric(row["transfers"], errors="coerce")
        if pd.isna(n) or n < 0 or float(n) != int(n):
            problems.append("transfers must be a whole number of 0 or more")

        if problems:
            errors.append(f"{label} ({rid or 'no id'}) excluded: " + "; ".join(problems) + ".")
            continue

        seen_ids.add(rid)
        new = row.copy()
        new["route_id"] = rid
        for col in ("route_name", "origin", "destination"):
            new[col] = str(row[col]).strip()
        new["currency"] = str(row["currency"]).strip().upper()
        new["travel_time_min"] = float(t)
        new["cost"] = float(c)
        new["transfers"] = int(n)
        rows.append(new)

    valid = pd.DataFrame(rows).reset_index(drop=True) if rows else df.iloc[0:0].copy()

    # One currency per comparison - never mix silently.
    if not valid.empty and valid["currency"].nunique() > 1:
        main = valid["currency"].iloc[0]
        for _, r in valid[valid["currency"] != main].iterrows():
            errors.append(
                f"Route {r['route_id']} excluded: currency {r['currency']} differs from {main}. "
                "Use one currency per comparison."
            )
        valid = valid[valid["currency"] == main].reset_index(drop=True)

    if valid.empty:
        errors.append("No valid routes remain after validation.")
    return valid, errors
