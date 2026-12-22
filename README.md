# VoltWise — EV Battery Intelligence & Charging Optimisation

VoltWise is a Python-powered EV battery intelligence prototype that estimates battery State of Health (SOH), forecasts energy needs, and helps drivers explore charging options along a journey.

## Features

- **Battery health analysis:** Uses temperature, voltage, cycle count and battery capacity to estimate SOH with a scikit-learn Random Forest model.
- **Range and charging estimates:** Calculates an illustrative remaining-range estimate and energy requirement for a planned daily distance.
- **Charging station discovery:** Connects to the Open Charge Map API when an API key is configured; otherwise, clearly labelled demo stations are used.
- **Route planning:** Uses OSRM routing and displays candidate charging points on an interactive Leaflet map.
- **REST API:** FastAPI endpoints with interactive Swagger documentation.

## Tech stack

**Frontend:** HTML, CSS, JavaScript, Leaflet  
**Backend:** Python, FastAPI, HTTPX  
**Data & ML:** Pandas, NumPy, scikit-learn  
**Maps & EV charging:** OpenStreetMap, OSRM, Open Charge Map

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open **http://127.0.0.1:8000** for the web app and **http://127.0.0.1:8000/docs** for the API documentation.

## Optional live charging-station data

Copy `.env.example` to `.env`, add your Open Charge Map API key as `OCM_API_KEY`, and restart the server. The application loads `.env` through `python-dotenv`. Without a key, it returns demo stations clearly marked as non-live.

## API endpoints

- `GET /api/health`
- `POST /api/battery/analyze`
- `GET /api/stations/nearby?lat=18.5204&lon=73.8567&radius_km=25&connector=CCS`
- `POST /api/route/recommend`

## Prototype limitations

The SOH model is trained on **synthetic demonstration data**, not validated vehicle telemetry. Range uses a simplified energy-efficiency assumption. Station data may not include real-time occupancy, and the current route recommender ranks stations by proximity to sampled route points. Treat all outputs as estimates, not safety-critical or certified battery diagnostics. Production use requires real labelled battery data, model validation, provider-specific live availability, stronger route optimisation, authentication, persistent storage and operational monitoring.

## Project structure

```text
app/
  main.py       # FastAPI routes and request models
  ml.py         # Battery SOH model and energy estimates
  services.py   # Charging-station and route integrations
static/
  index.html    # Dashboard layout
  styles.css    # Responsive visual design
  app.js        # Dashboard interactions and map display
requirements.txt
.env.example
```


## Demonstratation


https://github.com/user-attachments/assets/ada16c26-9422-465c-a99d-88678d2750a7

