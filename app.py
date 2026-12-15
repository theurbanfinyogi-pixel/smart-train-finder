import streamlit as st
import pandas as pd
from datetime import date, timedelta
from railway_api import RailCoreClient, RailCoreError
from route_engine import build_connection_candidates

st.set_page_config(page_title="Smart Train Finder AI", page_icon="🚆", layout="wide")
st.title("🚆 Smart Train Finder AI")
st.caption("Direct trains • alternative connections • timetable-based planning")

with st.sidebar:
    st.header("Journey details")
    source_text = st.text_input("From station (name or code)", "Bhagalpur (BGP)")
    destination_text = st.text_input("To station (name or code)", "Puri (PURI)")
    journey_date = st.date_input("Journey date", value=date.today() + timedelta(days=30), min_value=date.today())
    travel_class = st.selectbox("Class", ["SL", "3A", "3E", "2A", "1A", "CC", "2S"])
    passengers = st.number_input("Passengers", min_value=1, max_value=6, value=2)
    date_window = st.slider("Nearby dates (± days)", 0, 3, 0)
    find_connections = st.checkbox("Search connecting routes", value=True)
    max_interchanges = st.slider("Interchange stations to test", 2, 8, 3)
    search = st.button("🔎 Find trains", type="primary", use_container_width=True)

st.warning("This version searches live train-route/timetable data. Fresh seat availability is not included in RailCore's Free plan; compact availability snapshots, if returned, may be stale.")

try:
    client = RailCoreClient()
except Exception as e:
    client = None
    st.error(str(e))

if search and client:
    try:
        with st.spinner("Resolving stations and searching trains..."):
            src = client.resolve_station(source_text)
            dst = client.resolve_station(destination_text)
            st.write(f"**Resolved:** {src['display_name']} ({src['station_code']}) → {dst['display_name']} ({dst['station_code']})")
            direct = []
            for offset in range(-date_window, date_window + 1):
                d = journey_date + timedelta(days=offset)
                try:
                    for t in client.trains_between(src["station_code"], dst["station_code"], d.isoformat(), "city"):
                        t["search_date"] = d.isoformat()
                        direct.append(t)
                except RailCoreError as e:
                    if e.status_code != 404: st.warning(f"Direct search {d}: {e}")

        st.subheader("Direct trains")
        if direct:
            rows = []
            for t in direct:
                snap = next((x for x in t.get("availability_summary", []) if x.get("class_code") == travel_class), {})
                rows.append({
                    "Date": t.get("search_date"),
                    "Train": f"{t.get('train_number','')} – {t.get('extended_train_name') or t.get('train_name','')}",
                    "From": f"{t.get('from_station_name','')} ({t.get('from_station_code','')})",
                    "Departure": t.get("departure_time",""),
                    "To": f"{t.get('to_station_name','')} ({t.get('to_station_code','')})",
                    "Arrival": t.get("arrival_time",""),
                    "Duration (min)": t.get("duration_minutes"),
                    "Class offered": travel_class in t.get("classes", []),
                    "Availability snapshot": snap.get("text", "Not provided"),
                    "Snapshot updated": snap.get("last_updated_at", "Unknown"),
                    "Fare snapshot (₹)": snap.get("fare", "—"),
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            st.caption("A snapshot is not a fresh seat check. Confirm availability before booking.")
        else:
            st.info("No direct trains returned for the selected dates.")

        if find_connections:
            st.subheader("Alternative connecting routes")
            hubs = [
                ("Jasidih Junction", "JSME"), ("Kiul Junction", "KIUL"),
                ("Patna Junction", "PNBE"), ("Howrah Junction", "HWH"),
                ("Asansol Junction", "ASN"), ("Dhanbad Junction", "DHN"),
                ("Kharagpur Junction", "KGP"), ("Tatanagar Junction", "TATA"),
            ][:max_interchanges]
            candidates = []
            progress = st.progress(0)
            for i, (hub_name, hub_code) in enumerate(hubs):
                progress.progress((i+1)/len(hubs), text=f"Checking {hub_name}")
                for offset in range(-date_window, date_window+1):
                    d = journey_date + timedelta(days=offset)
                    try:
                        leg1 = client.trains_between(src["station_code"], hub_code, d.isoformat(), "station")
                        for day_add in (0, 1):
                            d2 = d + timedelta(days=day_add)
                            try:
                                leg2 = client.trains_between(hub_code, dst["station_code"], d2.isoformat(), "station")
                            except RailCoreError as e:
                                if e.status_code == 404: continue
                                raise
                            candidates.extend(build_connection_candidates(
                                leg1, leg2, hub_name, hub_code, d.isoformat(), d2.isoformat(), travel_class
                            ))
                    except RailCoreError as e:
                        if e.status_code != 404: st.warning(f"{hub_name}: {e}")
            progress.empty()
            if candidates:
                candidates.sort(key=lambda x: (x["total_duration_minutes"], x["transfer_minutes"]))
                st.dataframe(pd.DataFrame(candidates[:20]).drop(columns=["total_duration_minutes","transfer_minutes"]), use_container_width=True, hide_index=True)
                st.caption("Connections are timetable-based candidates, not protected connections. Check both legs and transfer feasibility before booking.")
            else:
                st.info("No two-leg candidates found in the selected hubs/date window.")

        with st.expander("API usage and limitations"):
            st.write("Each successful station lookup or route query consumes API quota. Start with date window 0 and 2–3 interchange stations to conserve the free quota.")
            st.write("RailCore is an independent data provider, not IRCTC or Indian Railways. This app does not book tickets.")
    except RailCoreError as e:
        st.error(f"RailCore API error: {e}")
    except Exception as e:
        st.exception(e)

st.divider()
st.caption("Booking is not performed here. Verify current availability and book through official IRCTC channels.")
