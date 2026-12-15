# Smart Train Finder AI — Version 3 (free)

## Features
- RailCore station search and canonical station resolution.
- Direct journey search using `GET /v1/journeys/search`.
- Search on the selected date and following days.
- Two-leg alternatives via user-editable interchange station codes.
- Class filtering for both legs.
- Transfer-time limits and ranking by total scheduled journey time.
- Streamlit caching for station and route lookups (30 minutes).

## Free-plan constraints
RailCore Free is currently listed as 500 requests/month, 100 requests/day and 60 requests/minute. It excludes seat availability and PNR. Keep interchange count and date range modest.

## Important limitations
- No live seat availability, RAC or waitlist checks.
- No booking, fare guarantee, cancellation status or missed-connection protection.
- Connecting routes are timetable candidates only. Verify both legs and leave a generous transfer buffer.
- Free plan is for evaluation and personal projects according to RailCore's published terms.

## Required Streamlit Secret
Keep this in Streamlit Community Cloud → App settings → Secrets:
```toml
RAILWAY_API_KEY = "your_private_api_key"
```
The key needs `stations:read` and `journeys:read`. Do not put it in GitHub.

## Deploy
Replace the existing `app.py`, `railway_api.py`, `route_engine.py`, `requirements.txt`, and `README.md` in your GitHub repository with these files, then commit to `main`. Streamlit should redeploy automatically.
