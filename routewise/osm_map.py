"""Folium map renderer for OpenStreetMap route geometry."""
import folium

COLORS = ["#2563eb", "#e87924", "#16a34a"]

def build_osm_map(result, ranked):
    start, end = result["start"], result["end"]
    fmap = folium.Map(location=[start["lat"], start["lon"]], zoom_start=12, control_scale=True, tiles="OpenStreetMap")
    folium.Marker([start["lat"], start["lon"]], tooltip="Starting location", popup="A · Start",
                  icon=folium.Icon(color="green", icon="play")).add_to(fmap)
    folium.Marker([end["lat"], end["lon"]], tooltip="Destination", popup="B · Destination",
                  icon=folium.Icon(color="red", icon="flag")).add_to(fmap)
    by_id = {r["route_id"]: r for r in result["routes"]}
    bounds = [[start["lat"], start["lon"]], [end["lat"], end["lon"]]]
    for i, row in enumerate(ranked.itertuples()):
        route = by_id[row.route_id]
        points = [[lat, lon] for lon, lat in route["geometry"]]
        if points:
            folium.PolyLine(points, color=COLORS[i % len(COLORS)], weight=7 if i == 0 else 5,
                            opacity=0.9 if i == 0 else 0.62,
                            tooltip=f"{row.route_id} · {route['distance_km']:.1f} km · {route['travel_time_min']:.0f} min").add_to(fmap)
            bounds.extend(points)
    fmap.fit_bounds(bounds, padding=(24, 24))
    return fmap
