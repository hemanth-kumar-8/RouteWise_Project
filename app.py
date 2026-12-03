"""RouteWise — compare sample journeys and OpenStreetMap driving routes."""
from __future__ import annotations
import html
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium
from routewise.data_loader import DEFAULT_ROUTES_PATH, load_routes, load_stops, DataLoadError
from routewise.validation import validate_routes
from routewise.scoring import score_routes
from routewise.explanations import money
from routewise.osm_routes import fetch_osm_routes, OSMError
from routewise.osm_map import build_osm_map

st.set_page_config(page_title="RouteWise | Smart Route Comparison", page_icon="🧭", layout="wide")
st.markdown("""
<style>

html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.block-container{max-width:1240px;padding-top:1.8rem;padding-bottom:3rem}
.hero{background:linear-gradient(115deg,#101d35,#173e60);padding:30px 34px;border-radius:20px;color:white;margin:8px 0 22px}
.hero small{color:#b8d5e8;letter-spacing:2px;font-weight:700}
.hero h1{font-size:38px;margin:8px 0 5px;color:white}
.hero p{color:#d2e2ef;margin:0;font-size:16px}
.panel{border:1px solid #e2e8f0;border-radius:16px;padding:18px 20px;background:var(--secondary-background-color)}
.metric{font-size:12px;color:#64748b;font-weight:700;text-transform:uppercase;letter-spacing:.8px}
.metric-value{font-size:25px;font-weight:800;color:var(--text-color);margin-top:4px}
.route-card{border:1px solid #dbe4ee;border-radius:14px;padding:15px 18px;margin:8px 0;background:var(--secondary-background-color)}
.route-card.best{border:2px solid #26966f}
.route-name{font-weight:800;font-size:17px}
.muted{color:#718096;font-size:13px}
.stButton>button[kind="primary"]{border-radius:10px;font-weight:700}
div[data-testid="stMetric"]{background:var(--secondary-background-color);border:1px solid #e5eaf0;padding:13px;border-radius:13px}
</style>
<div class="hero">
 <small>SMART MOBILITY • ANDHRA PRADESH</small>
 <h1>RouteWise</h1>
 <p>Enter your journey. Compare route options. Choose the smarter way.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🧭 Journey planner")
    mode = st.radio("Choose data source", ["Sample data", "OpenStreetMap"], horizontal=False)
    st.caption("Sample mode runs on the included demonstration routes. OpenStreetMap looks up places and compares road-route alternatives.")
    st.divider()
    priority = st.radio("Compare by", ["Fastest", "Shortest distance"], index=0)
    st.divider()
    st.caption("RouteWise • Open map data")

if mode == "Sample data":
    try:
        raw = load_routes(DEFAULT_ROUTES_PATH)
        valid, errors = validate_routes(raw)
        stops = load_stops(DEFAULT_ROUTES_PATH)
    except (DataLoadError, Exception) as exc:
        st.error(f"Could not load the bundled sample data: {exc}")
        st.stop()
    if valid.empty:
        st.error("The bundled sample route file contains no valid routes.")
        st.stop()
    defaults = valid.iloc[0]
    c1,c2,c3 = st.columns([2,2,1])
    with c1: origin = st.text_input("📍 Starting location", value=str(defaults["origin"]), placeholder="Enter your location")
    with c2: destination = st.text_input("🏁 Destination", value=str(defaults["destination"]), placeholder="Enter destination")
    with c3:
        st.write("")
        st.write("")
        go = st.button("Compare routes", type="primary", use_container_width=True)
    if "sample_go" not in st.session_state: st.session_state.sample_go = True
    if go: st.session_state.sample_go = True
    if not st.session_state.sample_go: st.info("Enter your starting point and destination, then compare routes."); st.stop()
    journey = valid[(valid.origin.str.casefold()==origin.strip().casefold()) & (valid.destination.str.casefold()==destination.strip().casefold())]
    if journey.empty:
        st.warning("These locations are not in the sample dataset. Switch to OpenStreetMap to look up a real journey, or use the sample locations shown in the CSV.")
        st.stop()
    ranked = score_routes(journey, "Fastest" if priority=="Fastest" else "Cheapest")
    top=ranked.iloc[0]
    st.markdown("### Your route comparison")
    st.caption(f"{origin}  →  {destination}  ·  SAMPLE DATA")
    a,b,c=st.columns(3)
    a.metric("Recommended route", str(top.route_name))
    b.metric("Travel time", f"{top.travel_time_min:g} min")
    c.metric("Sample fare", money(top.cost, top.currency))
    st.success(f"Best match: {top.route_name} — selected for {priority.lower()} based on the sample records.")
    table=pd.DataFrame({"Rank":ranked["rank"],"Route":ranked["route_name"],"Travel time (min)":ranked["travel_time_min"],"Sample fare":ranked.apply(lambda r: money(r.cost,r.currency),axis=1),"Transfers":ranked["transfers"]})
    st.dataframe(table,hide_index=True,use_container_width=True)
    st.markdown("### Sample route map")
    import folium
    fmap=folium.Map(location=[16.80,80.86],zoom_start=13,tiles="OpenStreetMap")
    palette=["#2563eb","#e87924","#16a34a"]
    for i,row in enumerate(ranked.itertuples()):
        seq=stops[stops.route_id==row.route_id].dropna(subset=["latitude","longitude"]).sort_values("stop_order")
        if len(seq):
            folium.PolyLine(list(zip(seq.latitude,seq.longitude)),color=palette[i%3],weight=6,tooltip=row.route_name).add_to(fmap)
            for j,p in enumerate(seq.itertuples()):
                folium.CircleMarker([p.latitude,p.longitude],radius=4,tooltip=p.stop_name,color=palette[i%3],fill=True).add_to(fmap)
    st_folium(fmap,use_container_width=True,height=480,key="sample_osm_map")
    st.caption("Sample routes, times, stops and fares are demonstration data, not live schedules or real fares.")
else:
    c1,c2=st.columns(2)
    with c1: origin=st.text_input("📍 Starting location",placeholder="e.g. Nuzvid Bus Stand, Andhra Pradesh")
    with c2: destination=st.text_input("🏁 Destination",placeholder="e.g. Vijayawada Railway Station, Andhra Pradesh")
    go=st.button("Find and compare routes",type="primary",use_container_width=True)
    st.caption("Place search is limited to India. Road routes and estimated drive times come from the public OpenStreetMap / OSRM services.")
    if go:
        if not origin.strip() or not destination.strip():
            st.error("Please enter both a starting location and a destination.")
        else:
            with st.spinner("Finding places and calculating alternative road routes…"):
                try:
                    st.session_state.osm_result=fetch_osm_routes(origin,destination)
                    st.session_state.pop("osm_error",None)
                except OSMError as exc:
                    st.session_state.osm_error=str(exc)
                    st.session_state.pop("osm_result",None)
    if st.session_state.get("osm_error"):
        st.error(st.session_state.osm_error)
    result=st.session_state.get("osm_result")
    if not result:
        st.info("Enter your start and destination above, then select **Find and compare routes**.")
        st.markdown("#### How it works")
        x,y,z=st.columns(3)
        x.markdown("**1 · Find places**\n\nOpenStreetMap searches for the locations you entered.")
        y.markdown("**2 · Calculate routes**\n\nOSRM requests alternative driving routes.")
        z.markdown("**3 · Compare**\n\nReview estimated distance and travel time on the map.")
    else:
        rows=[]
        for r in result["routes"]:
            rows.append({"route_id":r["route_id"],"route_name":r["route_name"],"origin":origin,"destination":destination,
                         "travel_time_min":r["travel_time_min"],"cost":r["distance_km"],"currency":"KM","transfers":0})
        df=pd.DataFrame(rows)
        if priority=="Fastest":
            ranked=df.sort_values(["travel_time_min","cost"]).reset_index(drop=True)
        else:
            ranked=df.sort_values(["cost","travel_time_min"]).reset_index(drop=True)
        ranked["rank"]=range(1,len(ranked)+1)
        top=ranked.iloc[0]
        st.markdown("### Your route comparison")
        st.caption(f"{origin}  →  {destination}  ·  OPENSTREETMAP")
        m1,m2,m3=st.columns(3)
        m1.metric("Recommended route",top.route_name)
        m2.metric("Estimated distance",f"{top.cost:.1f} km")
        m3.metric("Estimated drive time",f"{top.travel_time_min:.0f} min")
        st.success(f"{top.route_name} is the {priority.lower()} option among the alternatives returned.")
        table=pd.DataFrame({"Rank":ranked["rank"],"Route":ranked["route_name"],"Distance (km)":ranked["cost"].round(2),"Estimated drive time (min)":ranked["travel_time_min"].round().astype(int)})
        st.dataframe(table,hide_index=True,use_container_width=True)
        st.markdown("### Route map")
        st_folium(build_osm_map(result,ranked),use_container_width=True,height=540,key="osm_route_map")
        with st.expander("Route details"):
            for row in ranked.itertuples():
                route=next(r for r in result["routes"] if r["route_id"]==row.route_id)
                st.markdown(f"**{row.route_name}** · {route['distance_km']:.1f} km · {route['travel_time_min']:.0f} min")
                if route["steps"]:
                    st.caption("Roads: "+" → ".join(dict.fromkeys(route["steps"][:12])))
        st.caption("Times are routing estimates, not live traffic predictions. OpenStreetMap/OSRM public services may impose usage limits; for production use, follow their policies or host your own services.")

st.divider()
st.caption("© RouteWise · Map data © OpenStreetMap contributors")
