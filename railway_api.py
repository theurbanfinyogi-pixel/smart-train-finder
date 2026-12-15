import os

class RailwayDataClient:
    """
    Provider adapter placeholder.

    Set RAILWAY_API_KEY in Streamlit secrets only after selecting a railway
    data provider and confirming its API terms, endpoint, pricing and quota.

    This intentionally does not scrape IRCTC/eRail/RailMitra or fabricate
    availability. Implement the provider-specific endpoints here.
    """
    def __init__(self):
        self.api_key = None
        try:
            import streamlit as st
            self.api_key = st.secrets.get("RAILWAY_API_KEY", None)
        except Exception:
            self.api_key = os.getenv("RAILWAY_API_KEY")

    def is_configured(self):
        return bool(self.api_key)

    def search_journey(self, **kwargs):
        raise NotImplementedError(
            "API key detected, but the provider adapter is not implemented. "
            "Choose a provider and configure its documented API endpoints first."
        )
