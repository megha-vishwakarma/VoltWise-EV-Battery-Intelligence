from pathlib import Path
from typing import Optional
import os
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()

from app.ml import BatteryIntelligence
from app.services import ChargingStationService, RouteService

BASE_DIR = Path(__file__).resolve().parent.parent
app = FastAPI(title="VoltWise | EV Battery Intelligence", version="1.0.0",
              description="Battery health analytics and route-aware charging recommendations.")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

battery_model = BatteryIntelligence()
station_service = ChargingStationService()
route_service = RouteService()

class BatteryInput(BaseModel):
    temperature_c: float = Field(ge=-20, le=100)
    voltage_v: float = Field(gt=0, le=1000)
    cycle_count: int = Field(ge=0, le=10000)
    current_capacity_kwh: float = Field(gt=0, le=500)
    original_capacity_kwh: float = Field(gt=0, le=500)
    state_of_charge_pct: float = Field(ge=0, le=100)
    daily_distance_km: float = Field(ge=0, le=2000)

class RouteInput(BaseModel):
    start_lat: float
    start_lon: float
    end_lat: float
    end_lon: float
    range_km: float = Field(gt=0, le=2000)
    connector: Optional[str] = "CCS"

@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE_DIR / "static" / "index.html").read_text(encoding="utf-8")

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "VoltWise"}

@app.post("/api/battery/analyze")
def analyze_battery(payload: BatteryInput):
    result = battery_model.analyze(payload.model_dump())
    return result

@app.get("/api/stations/nearby")
async def nearby_stations(lat: float, lon: float, radius_km: int = 25, connector: str = "CCS"):
    if not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise HTTPException(400, "Invalid coordinates")
    return await station_service.nearby(lat, lon, radius_km, connector)

@app.post("/api/route/recommend")
async def recommend_route(payload: RouteInput):
    try:
        route = await route_service.get_route(
            payload.start_lat, payload.start_lon, payload.end_lat, payload.end_lon
        )
        stations = await station_service.nearby(
            payload.start_lat, payload.start_lon, 100, payload.connector
        )
        recommendations = route_service.recommend_stops(route, stations, payload.range_km)
        return {"route": route, "recommendations": recommendations,
                "message": "Recommendations are estimates; verify station status before departure."}
    except Exception as exc:
        raise HTTPException(502, f"Route recommendation unavailable: {exc}")
