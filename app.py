import streamlit as st
from datetime import date, timedelta
from route_engine import find_candidate_routes
from railway_api import RailwayDataClient

st.set_page_config(page_title="Smart Train Finder AI", page_icon="🚆", layout="wide")

st.title("🚆 Smart Train Finder AI")
st.caption("Indian train discovery • direct journeys • connecting-route planning")

with st.sidebar:
    st.header("Journey details")
    source = st.text_input("From station (name or code)", "Bhagalpur (BGP)")
    destination = st.text_input("To station (name or code)", "Puri (PURI)")
    journey_date = st.date_input("Journey date", value=date.today() + timedelta(days=30), min_value=date.today())
    travel_class = st.selectbox("Class", ["SL", "3A", "3E", "2A", "1A", "CC", "2S"])
    passengers = st.number_input("Passengers", min_value=1, max_value=6, value=2)
    date_window = st.slider("Search nearby dates (± days)", 0, 3, 1)
    min_transfer = st.number_input("Minimum transfer time (hours)", min_value=1, max_value=12, value=2)
    max_transfer = st.number_input("Maximum transfer time (hours)", min_value=2, max_value=24, value=12)
    search = st.button("🔎 Find trains and alternatives", type="primary", use_container_width=True)

st.info("This starter version includes the route-planning interface. Live seat availability requires a permitted railway-data API key. It will not invent train numbers, schedules, fares, or seat counts.")

if search:
    if not source.strip() or not destination.strip():
        st.error("Enter both source and destination.")
    else:
        client = RailwayDataClient()
        st.subheader("Search results")
        if not client.is_configured():
            st.warning("Live railway data is not connected yet. Add your provider API key as a Streamlit secret named RAILWAY_API_KEY after choosing a provider.")
            st.markdown("### What will happen after API connection")
            st.write(f"- Search direct trains from **{source}** to **{destination}**.")
            st.write(f"- Check {travel_class} availability for **{passengers} passenger(s)** on **{journey_date:%d %b %Y}**.")
            st.write(f"- Search nearby dates within ±{date_window} day(s).")
            st.write(f"- Explore connecting routes with {min_transfer}–{max_transfer} hours transfer time.")
            st.write("- Verify both legs independently before ranking a connection.")
        else:
            try:
                result = client.search_journey(
                    source=source, destination=destination,
                    journey_date=journey_date.isoformat(),
                    travel_class=travel_class, passengers=int(passengers),
                    date_window=date_window,
                    min_transfer_hours=min_transfer,
                    max_transfer_hours=max_transfer,
                )
                st.json(result)
            except NotImplementedError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Railway provider request failed: {e}")

st.divider()
st.subheader("How alternative routes are evaluated")
st.markdown("""
1. Search direct trains first.
2. Discover practical interchange stations.
3. Search trains on both legs for the requested date.
4. Check availability separately for each leg and class.
5. Reject connections with insufficient or excessive transfer time.
6. Rank only verified options; label RAC and waitlist clearly.
""")

st.caption("Booking is not performed here. Use the official IRCTC website/app to verify and book.")
