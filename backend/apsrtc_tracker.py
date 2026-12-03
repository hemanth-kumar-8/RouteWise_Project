"""Fetch and normalize community-published APSRTC GTFS-Realtime JSON feeds.
This is an unofficial source; feed shape/availability may change.
"""
from __future__ import annotations
import json, urllib.request, urllib.error
from datetime import datetime, timezone

DEFAULT_FEED = "https://maps.reclaim.city/apsrtc/rt/vehicle_positions.json"

def _first(d, *keys):
    for k in keys:
        if isinstance(d, dict) and k in d and d[k] is not None:
            return d[k]
    return None

def normalize_feed(payload):
    """Accept JSON-transcoded GTFS-RT (entity[].vehicle) and common flat JSON feeds."""
    entities = payload.get("entity", payload.get("entities", payload.get("vehicles", []))) if isinstance(payload, dict) else []
    if isinstance(entities, dict):
        entities = list(entities.values())
    rows = []
    for item in entities or []:
        if not isinstance(item, dict): continue
        vehicle = item.get("vehicle", item.get("Vehicle", item))
        if not isinstance(vehicle, dict): continue
        pos = vehicle.get("position", vehicle.get("Position", vehicle.get("location", {}))) or {}
        lat = _first(pos, "latitude", "lat")
        lon = _first(pos, "longitude", "lon", "lng")
        if lat is None or lon is None: continue
        trip = vehicle.get("trip", {}) or {}
        descriptor = vehicle.get("vehicle", {}) or {}
        rows.append({
            "vehicle_id": str(_first(descriptor, "id", "label") or _first(vehicle, "id", "vehicle_id") or item.get("id") or "APSRTC"),
            "route_id": str(_first(trip, "route_id", "routeId") or _first(vehicle, "route_id", "routeId") or "Unknown"),
            "trip_id": str(_first(trip, "trip_id", "tripId") or ""),
            "latitude": float(lat), "longitude": float(lon),
            "bearing": _first(pos, "bearing"), "speed_mps": _first(pos, "speed"),
            "timestamp": _first(vehicle, "timestamp", "timestamp_sec") or _first(item, "timestamp"),
            "source": "Unofficial APSRTC community feed",
        })
    return rows

def fetch_apsrtc_positions(url=DEFAULT_FEED, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent":"RouteWise/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    return normalize_feed(payload)
