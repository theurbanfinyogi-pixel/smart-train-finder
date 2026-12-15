import requests
import re

BASE_URL = "https://ir.railcore.tech/v1"

class RailCoreError(Exception):
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code

class RailCoreClient:
    def __init__(self, api_key):
        self.key = api_key
        if not self.key or len(self.key.strip()) < 10:
            raise RailCoreError("The RailCore API key is missing or appears invalid.")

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
            error = body.get("error") or {}
            message = error.get("message") or error.get("code") or str(body)
            raise RailCoreError(f"{message} (HTTP {response.status_code})", response.status_code)

        return body.get("data", body)

    def resolve_station(self, raw):
        match = re.search(r"\(([A-Za-z0-9]{2,6})\)\s*$", raw.strip())
        query = match.group(1) if match else raw.strip()
        data = self.get("/stations/search", {"q": query, "limit": 8})
        results = data.get("results", [])
        if not results:
            raise RailCoreError(f"No station matched '{raw}'. Try the official station code.")
        exact = [item for item in results if item.get("station_code", "").upper() == query.upper()]
        return exact[0] if exact else results[0]

    def journey_search(self, from_code, to_code, journey_date, match="city"):
        data = self.get("/journeys/search", {
            "from": from_code,
            "to": to_code,
            "date": journey_date,
            "match": match,
        })
        return data.get("trains", [])
