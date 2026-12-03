"""Optional NetworkX helpers. The app works without NetworkX installed."""
from __future__ import annotations

try:
    import networkx as nx
except ImportError:  # optional dependency
    nx = None


def stop_sequence(stops, route_id):
    if stops is None or stops.empty:
        return []
    rows = stops[stops["route_id"] == route_id].sort_values("stop_order")
    return [str(s) for s in rows["stop_name"]]


def build_network(stops):
    """Stops as nodes, consecutive stops of a route as edges labelled with route_id."""
    if nx is None or stops is None or stops.empty:
        return None
    g = nx.MultiGraph()
    for rid, grp in stops.groupby("route_id"):
        names = list(grp.sort_values("stop_order")["stop_name"])
        g.add_nodes_from(names)
        for a, b in zip(names, names[1:]):
            g.add_edge(a, b, route_id=rid)
    return g
