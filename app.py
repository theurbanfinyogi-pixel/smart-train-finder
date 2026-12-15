import streamlit as st
import pandas as pd
from datetime import date, timedelta
from railway_api import RailCoreClient, RailCoreError
from route_engine import build_connection_candidates, format_duration

st.set_page_config(page_title="Smart Train Finder AI", page_icon="🚆", layout="wide")
st.title("🚆 Smart Train Finder AI")
st.caption("Free train discovery • direct journeys • practical connecting routes")

st.info(
    "Free version: this app searches train schedules and builds timetable-based alternatives. "
    "It does not check live seat availability, RAC, or current waitlist. "
    "Any availability summary supplied with a train result may be old."
)

with st.sidebar:
    st.header("Journey details")
    from_text = st.text_input("From station (name or code)", "Bhagalpur (BGP)")
    to_text = st.text_input("To station (name or code)", "Puri (PURI)")
    journey_date = st.date_input("Journey date", value=date.today() + timedelta(days=7), min_value=date.today())
    travel_class = st.selectbox("Preferred class", ["SL", "3A", "3E", "2A", "1A", "CC", "2S"])
    date_window = st.slider("Also check following days", 0, 3, 1)
    st.subheader("Alternative route settings")
    use_connections = st.checkbox("Find connecting trains", True)
    hub_text = st.text_area(
        "Interchange station codes (comma-separated)",
        "JSME, KIUL, PNBE, HWH, ASN, DHN, KGP, TATA",
        help="Edit these for your route. Use railway station codes. The app tests at most 6 hubs to protect your free API quota."
    )
    min_transfer = st.slider("Minimum transfer time (hours)", 1, 8, 2)
    max_transfer = st.slider("Maximum transfer time (hours)", 3, 24, 12)
    max_hubs = st.slider("Maximum interchange stations to test", 1, 6, 4)
    search_button = st.button("🔎 Find trains", type="primary", use_container_width=True)

@st.cache_data(ttl=1800, show_spinner=False)
def cached_station_search(api_key, query):
    client = RailCoreClient(api_key)
    return client.resolve_station(query)

@st.cache_data(ttl=1800, show_spinner=False)
def cached_journey_search(api_key, origin, destination, day, mode):
    client = RailCoreClient(api_key)
    return client.journey_search(origin, destination, day, mode)

def train_row(t, day, requested_class):
    classes = t.get("classes") or []
    return {
        "Date": day,
        "Train no.": t.get("train_number", ""),
        "Train name": t.get("extended_train_name") or t.get("train_name", ""),
        "From": f"{t.get('from_station_name','')} ({t.get('from_station_code','')})",
        "Departure": t.get("departure_time", ""),
        "To": f"{t.get('to_station_name','')} ({t.get('to_station_code','')})",
        "Arrival": t.get("arrival_time", ""),
        "Duration": format_duration(t.get("duration_minutes")),
        "_duration_minutes": int(t.get("duration_minutes") or 10**9),
        "Class offered": "Yes" if requested_class in classes else "No",
        "Running days": ", ".join(t.get("running_days") or []),
        "Pantry": "Yes" if t.get("has_pantry") is True else ("No" if t.get("has_pantry") is False else "Unknown"),
    }

if search_button:
    if not from_text.strip() or not to_text.strip():
        st.error("Enter both the origin and destination.")
        st.stop()
    if min_transfer >= max_transfer:
        st.error("Maximum transfer time must be greater than minimum transfer time.")
        st.stop()

    try:
        api_key = st.secrets["RAILWAY_API_KEY"]
    except Exception:
        st.error("Missing RAILWAY_API_KEY. Add it in Streamlit Cloud → App settings → Secrets.")
        st.stop()

    try:
        with st.spinner("Finding the correct stations..."):
            src = cached_station_search(api_key, from_text.strip())
            dst = cached_station_search(api_key, to_text.strip())

        origin, destination = src["station_code"], dst["station_code"]
        st.markdown(f"**Resolved:** {src['display_name']} ({origin}) → {dst['display_name']} ({destination})")

        dates = [journey_date + timedelta(days=n) for n in range(date_window + 1)]
        direct_records = []
        direct_by_day = {}

        with st.spinner("Searching direct train services..."):
            for day in dates:
                try:
                    trains = cached_journey_search(api_key, origin, destination, day.isoformat(), "city")
                    direct_by_day[day.isoformat()] = trains
                    for t in trains:
                        if travel_class in (t.get("classes") or []):
                            direct_records.append(train_row(t, day.isoformat(), travel_class))
                except RailCoreError as exc:
                    if exc.status_code != 404:
                        st.warning(f"Direct search for {day.isoformat()}: {exc}")

        st.subheader("1. Direct trains")
        if direct_records:
            direct_records.sort(key=lambda r: (r["_duration_minutes"], r["Departure"]))
            direct_display = [{k:v for k,v in row.items() if not k.startswith("_")} for row in direct_records]
            st.dataframe(pd.DataFrame(direct_display), use_container_width=True, hide_index=True)
            st.caption("Only trains that list your selected class are shown. This is not a seat-availability check.")
        else:
            st.warning(f"No direct train with class {travel_class} was returned for the selected dates.")

        if use_connections:
            hubs = []
            for code in hub_text.replace("\n", ",").split(","):
                code = code.strip().upper()
                if code and code not in hubs and code not in (origin, destination):
                    hubs.append(code)
            hubs = hubs[:max_hubs]
            if not hubs:
                st.warning("Enter at least one interchange station code to search alternatives.")
            else:
                st.subheader("2. Alternative connecting routes")
                # At most: direct days + 2 calls per hub per date (plus cached station lookups).
                estimated = len(dates) + (2 * len(dates) * len(hubs))
                st.caption(f"Maximum route-search calls for this run: about {estimated}. Cached results may reduce this. Free plan limit: 100 requests/day and 500/month.")
                all_candidates = []
                progress = st.progress(0, text="Checking interchange stations...")
                total = len(hubs) * len(dates)
                completed = 0

                for hub in hubs:
                    for day in dates:
                        completed += 1
                        progress.progress(completed / total, text=f"Checking {hub} for {day.isoformat()}")
                        try:
                            first_leg = cached_journey_search(api_key, origin, hub, day.isoformat(), "station")
                        except RailCoreError as exc:
                            if exc.status_code == 404:
                                continue
                            st.warning(f"Could not search {origin} → {hub}: {exc}")
                            continue

                        # Search onward trains on the same date and next date.
                        for add_day in (0, 1):
                            onward_day = day + timedelta(days=add_day)
                            try:
                                second_leg = cached_journey_search(api_key, hub, destination, onward_day.isoformat(), "station")
                            except RailCoreError as exc:
                                if exc.status_code == 404:
                                    continue
                                st.warning(f"Could not search {hub} → {destination}: {exc}")
                                continue

                            all_candidates.extend(build_connection_candidates(
                                first_leg, second_leg, hub, day.isoformat(), onward_day.isoformat(),
                                travel_class, min_transfer, max_transfer
                            ))
                progress.empty()

                # Remove duplicates from overlapping date/hub searches.
                unique = {}
                for candidate in all_candidates:
                    key = (candidate["Train 1 no."], candidate["Train 2 no."],
                           candidate["Interchange code"], candidate["First date"], candidate["Second date"])
                    unique[key] = candidate
                ranked = sorted(unique.values(), key=lambda x: (
                    x["_total_minutes"], x["_transfer_minutes"]
                ))

                if ranked:
                    shown = []
                    for c in ranked[:30]:
                        shown.append({k:v for k,v in c.items() if not k.startswith("_")})
                    st.dataframe(pd.DataFrame(shown), use_container_width=True, hide_index=True)
                    st.caption("Ranked by total scheduled journey time, then transfer time. These are unprotected connections; allow extra buffer and verify both legs independently.")
                else:
                    st.info("No timetable connection matched the selected class and transfer-time limits. Try more interchange codes or a wider transfer window.")

        with st.expander("How this search works and its limits"):
            st.markdown(
                "- Direct search uses RailCore's Journey Search endpoint.\n"
                "- Connecting routes search each chosen interchange station as two separate train legs.\n"
                "- Both legs must list your selected class.\n"
                "- The connection window is checked using scheduled departure plus journey duration.\n"
                "- The app does not check seats, RAC, waitlist, fare, cancellations, platform changes, or guarantee a connection.\n"
                "- RailCore is an independent data provider, not IRCTC or Indian Railways."
            )
    except RailCoreError as exc:
        st.error(f"RailCore API error: {exc}")
    except Exception as exc:
        st.exception(exc)

st.divider()
st.caption("No booking is performed. Verify schedules and book through official IRCTC channels.")
