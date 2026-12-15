# Smart Train Finder AI

A Streamlit starter app for Indian train search and alternative-route planning.

## Current status
- UI and journey inputs: implemented.
- Safe API adapter boundary: created.
- Connecting-route transfer validation structure: created.
- Live train search, schedules, fares and seat availability: not yet connected.
- Booking: intentionally handed off to official IRCTC.

## Run locally (optional)
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud
1. Push this repository to GitHub.
2. Open https://share.streamlit.io/
3. Select the repository and `app.py`.
4. Deploy.

## Railway API configuration
Do not put API keys in source code or commit them to GitHub.
After selecting a provider and implementing its documented adapter, add secrets in
Streamlit Cloud -> App -> Settings -> Secrets:

```toml
RAILWAY_API_KEY = "your_key_here"
```

A provider must explicitly support the required endpoints: station lookup,
trains between stations, train schedule, seat availability by date/class/quota,
and fare. Confirm API terms and free-tier limits before use.
