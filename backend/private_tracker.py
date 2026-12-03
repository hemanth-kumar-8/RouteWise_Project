"""SQLite storage for consent-based Android browser GPS updates."""
from __future__ import annotations
import sqlite3, os
from pathlib import Path
DB_PATH = Path(os.environ.get("ROUTEWISE_VEHICLES_DB", Path(__file__).resolve().parents[1] / "database" / "vehicles.db"))
def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.execute("""CREATE TABLE IF NOT EXISTS vehicle_positions (
      vehicle_id TEXT PRIMARY KEY, latitude REAL NOT NULL, longitude REAL NOT NULL,
      accuracy REAL, speed REAL, heading REAL, updated_at TEXT NOT NULL)""")
    return con
def save_position(vehicle_id, latitude, longitude, accuracy=None, speed=None, heading=None, updated_at=None):
    if not vehicle_id or len(vehicle_id) > 80: raise ValueError("vehicle_id must be 1-80 characters")
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180): raise ValueError("Invalid coordinates")
    from datetime import datetime, timezone
    updated_at = updated_at or datetime.now(timezone.utc).isoformat()
    with connect() as con:
        con.execute("""INSERT INTO vehicle_positions VALUES (?,?,?,?,?,?,?)
          ON CONFLICT(vehicle_id) DO UPDATE SET latitude=excluded.latitude,
          longitude=excluded.longitude, accuracy=excluded.accuracy, speed=excluded.speed,
          heading=excluded.heading, updated_at=excluded.updated_at""",
          (vehicle_id, latitude, longitude, accuracy, speed, heading, updated_at))
    return {"vehicle_id":vehicle_id,"latitude":latitude,"longitude":longitude,"accuracy":accuracy,
            "speed":speed,"heading":heading,"updated_at":updated_at}
def get_positions():
    with connect() as con:
        con.row_factory = sqlite3.Row
        return [dict(r) for r in con.execute("SELECT * FROM vehicle_positions ORDER BY updated_at DESC")]
