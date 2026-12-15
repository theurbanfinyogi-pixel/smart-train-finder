import streamlit as st
import requests
import re

BASE_URL = "https://ir.railcore.tech/v1"

class RailCoreError(Exception):
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code

class RailCoreClient:
    def __init__(self):
        try:
            self.key = st.secrets["RAILWAY_API_KEY"]
        except Exception:
            raise RuntimeError("RAILWAY_API_KEY is missing. Add it in Streamlit Cloud → App settings → Secrets.")
        if not self.key or len(self.key.strip()) < 10:
            raise RuntimeError("RAILWAY_API_KEY appears empty or invalid.")

    def get(self, path, params=None):
        try:
            response = requests.get(
                BASE_URL + path,
                headers={"X-RailCore-Key": self.key},
                params=params or {},
                timeout=25,
            )
        except requests.RequestException as exc:
            raise RailCoreError(f"Network error contacting RailCore: {exc}")
        try:
            body = response.json()
        except ValueError:
            raise RailCoreError(f"RailCore returned a non-JSON response (HTTP {response.status_code}).", response.status_code)
        if not response.ok or body.get("success") is False:
            error = body.get("error", {})
            message = error.get("message") or error.get("code") or str(body)
            raise RailCoreError(f"{message} (HTTP {response.status_code})", response.status_code)
        return body.get("data", body)

    def resolve_station(self, raw):
        match = re.search(r"\(([A-Za-z0-9]{2,6})\)\s*$", raw.strip())
        query = match.group(1) if match else raw.strip()
        data = self.get("/stations/search", {"q": query, "limit": 8})
        results = data.get("results", [])
        if not results:
            raise RailCoreError(f"No station matched '{raw}'. Try its official station code.")
        exact = [x for x in results if x.get("station_code", "").upper() == query.upper()]
        return exact[0] if exact else results[0]

    def trains_between(self, from_code, to_code, journey_date, match="city"):
        data = self.get("/routes/trains", {
            "from": from_code, "to": to_code, "date": journey_date,
            "quota": "GN", "match": match
        })
        return data.get("trains", [])
