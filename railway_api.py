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
            raise RailCoreError(
                f"RailCore returned a non-JSON response (HTTP {response.status_code}).",
                response.status_code,
            )

        if not response.ok or body.get("success") is False:
            error = body.get("error") or {}
            message = error.get("message") or error.get("code") or str(body)
            raise RailCoreError(f"{message} (HTTP {response.status_code})", response.status_code)

        return body.get("data", body)

    @staticmethod
    def _extract_results(payload):
        """Accept common list/envelope response shapes without assuming one wrapper."""
        if isinstance(payload, list):
            return payload
        if not isinstance(payload, dict):
            return []
        for key in ("results", "stations", "items"):
            value = payload.get(key)
            if isinstance(value, list):
                return value
        return []

    @staticmethod
    def _station_code(item):
        for key in ("station_code", "code", "stationCode", "stationCode"):
            value = item.get(key) if isinstance(item, dict) else None
            if value:
                return str(value).strip().upper()
        return ""

    @staticmethod
    def _station_name(item):
        if not isinstance(item, dict):
            return ""
        for key in ("display_name", "station_name", "name", "stationName", "long_name"):
            value = item.get(key)
            if value:
                return str(value).strip()
        return ""

    def _search_station_query(self, query):
        # RailCore's station search accepts a q parameter for station name or code.
        payload = self.get("/stations/search", {"q": query, "limit": 20})
        return self._extract_results(payload)

    def resolve_station(self, raw):
        """
        Accept all of:
          Bhagalpur
          BGP
          Bhagalpur (BGP)
        Resolve to the canonical station_code/display_name shape used by the app.
        """
        original = str(raw or "").strip()
        if not original:
            raise RailCoreError("Enter a station name or station code.")

        # If user supplied 'Name (CODE)', prefer the explicit code.
        bracket = re.match(r"^(.*?)\s*\(([A-Za-z0-9]{2,6})\)\s*$", original)
        if bracket:
            name_part = bracket.group(1).strip()
            code_part = bracket.group(2).strip().upper()
            queries = [code_part]
            if name_part:
                queries.append(name_part)
        else:
            # A short all-alphanumeric input is treated as a station code.
            token = original.strip()
            is_code = bool(re.fullmatch(r"[A-Za-z0-9]{2,6}", token)) and (
                any(ch.isdigit() for ch in token) or token.isupper()
            )
            if is_code:
                queries = [token.upper(), token.lower()]
            else:
                cleaned = re.sub(
                    r"\b(railway station|junction|jn\.?|station)\b",
                    " ",
                    token,
                    flags=re.IGNORECASE,
                )
                cleaned = re.sub(r"\s+", " ", cleaned).strip()
                queries = [token]
                if cleaned and cleaned.casefold() != token.casefold():
                    queries.append(cleaned)

        # Query variants: use the first exact code/name match, otherwise the best first result.
        collected = []
        last_error = None
        for query in queries:
            try:
                found = self._search_station_query(query)
                if found:
                    collected.extend(found)
                    # Prefer an exact code match for code-like queries.
                    upper = query.upper()
                    exact_code = [x for x in found if self._station_code(x) == upper]
                    if exact_code:
                        chosen = exact_code[0]
                        return {
                            **chosen,
                            "station_code": self._station_code(chosen),
                            "display_name": self._station_name(chosen) or self._station_code(chosen),
                        }

                    # Prefer exact or starts-with station-name match for name queries.
                    qnorm = re.sub(r"\s+", " ", query).casefold()
                    exact_name = [
                        x for x in found
                        if self._station_name(x).casefold() == qnorm
                    ]
                    starts_name = [
                        x for x in found
                        if self._station_name(x).casefold().startswith(qnorm)
                    ]
                    chosen = (exact_name or starts_name or found)[0]
                    code = self._station_code(chosen)
                    name = self._station_name(chosen)
                    if code:
                        return {**chosen, "station_code": code, "display_name": name or code}
            except RailCoreError as exc:
                last_error = exc
                if exc.status_code not in (400, 404):
                    raise

        if last_error and not collected:
            raise last_error

        if collected:
            # Last-resort first result, but require a usable station code.
            chosen = collected[0]
            code = self._station_code(chosen)
            if code:
                name = self._station_name(chosen)
                return {**chosen, "station_code": code, "display_name": name or code}

        raise RailCoreError(
            f"Could not identify '{original}'. Try the official station name or 2–6 character station code."
        )

    def journey_search(self, from_code, to_code, journey_date, match="city"):
        data = self.get("/journeys/search", {
            "from": from_code,
            "to": to_code,
            "date": journey_date,
            "match": match,
        })
        return data.get("trains", [])
