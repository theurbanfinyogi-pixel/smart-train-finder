Smart Train Finder AI v2
Included
RailCore station lookup (`stations:read`)
Direct train search (`journeys:read`)
Nearby-date search
Candidate two-leg connections via selected interchange stations
Timetable and class filtering
Not included
Fresh seat availability: RailCore documents this as Starter plan or higher and it requires `availability:read`.
Booking or ticketing.
Guaranteed missed-connection protection.
Update your GitHub repository
Extract this ZIP.
Open each corresponding file in GitHub and replace its full contents with the file from this folder, then commit to `main`.
Streamlit Cloud should redeploy automatically.
Streamlit Secrets
Keep the API key only in Streamlit Cloud Secrets:
```toml
RAILWAY_API_KEY = "your_private_key"
```
The key needs `stations:read` and `journeys:read`. Never commit it to GitHub.
Free quota
A search can make multiple successful API calls. Start with date window 0 and 2 interchange stations to conserve your monthly and daily quota.
