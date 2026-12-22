import math
import os
import httpx

def haversine_km(a, b):
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    dlat, dlon = lat2-lat1, lon2-lon1
    h = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return 6371 * 2 * math.asin(math.sqrt(h))

class ChargingStationService:
    async def nearby(self, lat, lon, radius_km=25, connector="CCS"):
        """
        Uses Open Charge Map when OCM_API_KEY is configured; otherwise returns
        clearly labelled demo stations around the requested point.
        """
        key = os.getenv("OCM_API_KEY")
        if key:
            params = {"key": key, "latitude": lat, "longitude": lon,
                      "distance": radius_km, "distanceunit": "KM",
                      "maxresults": 30, "compact": "true", "verbose": "false"}
            async with httpx.AsyncClient(timeout=12) as client:
                response = await client.get("https://api.openchargemap.io/v3/poi/", params=params)
                response.raise_for_status()
                raw = response.json()
            stations = []
            for item in raw:
                addr = item.get("AddressInfo") or {}
                connections = item.get("Connections") or []
                types = [((c.get("ConnectionType") or {}).get("Title") or "") for c in connections]
                if connector and types and not any(connector.lower() in t.lower() for t in types):
                    continue
                stations.append({
                    "id": str(item.get("ID")),
                    "name": addr.get("Title") or "Charging station",
                    "lat": addr.get("Latitude"), "lon": addr.get("Longitude"),
                    "address": addr.get("AddressLine1") or "",
                    "distance_km": round(haversine_km((lat, lon), (addr.get("Latitude"), addr.get("Longitude"))), 1),
                    "status": "Live data; availability may be delayed",
                    "connectors": types, "source": "Open Charge Map"
                })
            return {"stations": stations, "source": "Open Charge Map"}
        demo = []
        offsets = [(0.018,0.012),(-0.025,0.01),(0.035,-0.018),(-0.04,-0.025),(0.01,-0.045)]
        for i, (dlat, dlon) in enumerate(offsets, 1):
            slat, slon = lat+dlat, lon+dlon
            demo.append({"id": f"demo-{i}", "name": f"Demo charging point {i}",
                         "lat": slat, "lon": slon, "address": "Illustrative location",
                         "distance_km": round(haversine_km((lat,lon),(slat,slon)),1),
                         "status": "Demo only — not live availability",
                         "connectors": [connector], "source": "Demo data"})
        return {"stations": demo, "source": "Demo data",
                "notice": "Set OCM_API_KEY to query Open Charge Map. Demo stations are not real locations."}

class RouteService:
    async def get_route(self, slat, slon, elat, elon):
        # OSRM public demo endpoint. For production, use a contracted routing provider.
        url = f"https://router.project-osrm.org/route/v1/driving/{slon},{slat};{elon},{elat}"
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.get(url, params={"overview":"full","geometries":"geojson","steps":"false"})
            r.raise_for_status()
            data = r.json()
        if not data.get("routes"):
            raise ValueError("No driving route found")
        route = data["routes"][0]
        coords = route["geometry"]["coordinates"]
        return {"distance_km": round(route["distance"]/1000,1),
                "duration_min": round(route["duration"]/60),
                "coordinates": [[lat,lon] for lon,lat in coords],
                "source": "OSRM public demo routing"}

    def recommend_stops(self, route, station_result, range_km):
        stations = station_result.get("stations", [])
        route_coords = route["coordinates"]
        # Rank charging points by distance to sampled route points, then route progress.
        sampled = route_coords[::max(1, len(route_coords)//80)]
        ranked = []
        for station in stations:
            point = (station["lat"], station["lon"])
            nearest = min(haversine_km(point, p) for p in sampled)
            if nearest <= 20:
                progress = min(range(len(sampled)-1),
                               key=lambda i: haversine_km(point, sampled[i]))
                ranked.append({**station, "route_deviation_km": round(nearest,1),
                               "route_progress": progress})
        ranked.sort(key=lambda x: (x["route_deviation_km"], x["route_progress"]))
        return {"suggested_stations": ranked[:8],
                "range_check": "Route exceeds the stated single-charge range; plan charging stops."
                    if route["distance_km"] > range_km else
                    "Route is within the stated single-charge range (reserve not included)."}
