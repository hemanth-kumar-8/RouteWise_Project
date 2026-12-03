"""OpenStreetMap geocoding + OSRM driving-route alternatives (no API key)."""
from __future__ import annotations
import json
import urllib.parse
import urllib.request

NOMINATIM = "https://nominatim.openstreetmap.org/search"
OSRM = "https://router.project-osrm.org/route/v1/driving/"
HEADERS = {"User-Agent": "RouteWiseAndhra/2.0 (route comparison demo)"}

class OSMError(Exception):
    """User-friendly geocoding/routing error."""

def _get_json(url: str, timeout: int = 25):
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise OSMError("Could not reach the OpenStreetMap routing service. Check your internet connection and try again.") from exc

def geocode(place: str) -> dict:
    place = (place or "").strip()
    if not place:
        raise OSMError("Enter both your starting location and destination.")
    url = NOMINATIM + "?" + urllib.parse.urlencode({"q": place, "format": "jsonv2", "limit": 1, "countrycodes": "in"})
    rows = _get_json(url)
    if not rows:
        raise OSMError(f"Could not find '{place}'. Try adding the town, district, or state.")
    return {"name": rows[0].get("display_name", place), "lat": float(rows[0]["lat"]), "lon": float(rows[0]["lon"])}

def fetch_osm_routes(origin: str, destination: str) -> dict:
    start, end = geocode(origin), geocode(destination)
    coords = f"{start['lon']},{start['lat']};{end['lon']},{end['lat']}"
    url = OSRM + coords + "?" + urllib.parse.urlencode({
        "alternatives": "true", "steps": "true", "overview": "full", "geometries": "geojson"
    })
    payload = _get_json(url)
    if payload.get("code") != "Ok" or not payload.get("routes"):
        raise OSMError("No driving route was found between these places. Try more precise locations.")
    routes = []
    for i, route in enumerate(payload["routes"][:3], 1):
        distance = float(route["distance"]) / 1000
        minutes = float(route["duration"]) / 60
        routes.append({
            "route_id": f"OSM{i}", "route_name": ["Recommended alternative", "Alternative route 2", "Alternative route 3"][i-1],
            "distance_km": distance, "travel_time_min": minutes,
            "geometry": route.get("geometry", {}).get("coordinates", []),
            "steps": [s.get("name") for leg in route.get("legs", []) for s in leg.get("steps", []) if s.get("name")],
        })
    return {"origin": origin.strip(), "destination": destination.strip(), "start": start, "end": end, "routes": routes}
