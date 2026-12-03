"""CSV / SQLite access. Returns raw DataFrames; validation happens elsewhere."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_ROUTES_PATH = BASE_DIR / "data" / "sample_routes.csv"


class DataLoadError(Exception):
    """Raised with a user-friendly message when data cannot be loaded."""


def _stops_csv_for(routes_path: Path) -> Path:
    return routes_path.with_name(routes_path.stem.replace("routes", "stops") + routes_path.suffix)


def load_routes(path) -> pd.DataFrame:
    path = Path(path).expanduser()
    if not path.exists():
        raise DataLoadError(
            f"Data file not found: {path}. Check the path, or press 'Reset to sample data'."
        )
    suffix = path.suffix.lower()
    if suffix not in {".csv", ".db", ".sqlite", ".sqlite3"}:
        raise DataLoadError("Unsupported file type. Use a .csv or .db/.sqlite file.")
    try:
        if suffix == ".csv":
            return pd.read_csv(path)
        with sqlite3.connect(path) as conn:
            return pd.read_sql_query("SELECT * FROM routes", conn)
    except Exception as exc:  # malformed file, missing table, etc.
        raise DataLoadError(
            f"The data file could not be read ({type(exc).__name__}). "
            "Check that it is a valid CSV or a SQLite file with a 'routes' table."
        ) from exc


def load_stops(path) -> pd.DataFrame:
    """Optional stop details. Returns an empty frame when unavailable."""
    cols = ["route_id", "stop_order", "stop_name", "latitude", "longitude"]
    path = Path(path).expanduser()
    try:
        if path.suffix.lower() == ".csv":
            stops_path = _stops_csv_for(path)
            if not stops_path.exists():
                return pd.DataFrame(columns=cols)
            df = pd.read_csv(stops_path)
        else:
            with sqlite3.connect(path) as conn:
                df = pd.read_sql_query("SELECT * FROM route_stops", conn)
    except Exception:
        return pd.DataFrame(columns=cols)
    for c in cols:
        if c not in df.columns:
            df[c] = None
    df["route_id"] = df["route_id"].astype(str).str.strip()
    return df[cols].sort_values(["route_id", "stop_order"]).reset_index(drop=True)
