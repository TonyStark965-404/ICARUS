"""Location estimates and reported Indian mandi prices for I.C.A.R.U.S."""
import json
import csv
import math
import os
import time
from collections import defaultdict
from functools import lru_cache
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError
from datetime import datetime
from pathlib import Path
from threading import Lock

from flask import Blueprint, jsonify, request

location_api = Blueprint("location_data", __name__)
soil_calls = []
soil_lock = Lock()


class SoilUnavailable(Exception):
    pass


class SoilRateLimited(Exception):
    pass


def get_json(url):
    req = Request(url, headers={"User-Agent": "CropXGB/1.0", "Accept": "application/json"})
    with urlopen(req, timeout=10) as response:
        return json.load(response)


@lru_cache(maxsize=256)
def soil_estimate(lat, lon, cache_hour):
    with soil_lock:
        now = time.monotonic()
        soil_calls[:] = [t for t in soil_calls if now - t < 60]
        if len(soil_calls) >= 5:
            raise SoilRateLimited()
        soil_calls.append(now)
    query = urlencode({"lat": lat, "lon": lon, "property": "phh2o"})
    result = get_json("https://rest.isric.org/soilgrids/v2.0/properties/query?" + query)
    layers = result["properties"]["layers"]
    for depth in layers[0]["depths"]:
        value = depth["values"].get("mean")
        if value is not None and 0 < float(value) <= 140:
            return round(float(value) / 10, 1), depth["label"]
    raise SoilUnavailable()


@location_api.get("/api/soil")
def soil():
    try:
        lat, lon = float(request.args["lat"]), float(request.args["lon"])
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError()
    except (KeyError, ValueError):
        return jsonify(error="Valid coordinates required"), 400
    try:
        # Round to reduce calls and respect the approximate 250 m grid.
        ph, depth = soil_estimate(round(lat, 3), round(lon, 3), int(time.time() // 3600))
        return jsonify(ph=ph, source="ISRIC SoilGrids", depth=depth, estimated=True)
    except SoilUnavailable:
        return jsonify(error="No SoilGrids pH estimate at these coordinates. Enter a soil-test pH."), 404
    except SoilRateLimited:
        return jsonify(error="SoilGrids request limit reached. Retry in one minute."), 429
    except (URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError):
        return jsonify(error="SoilGrids could not be reached or returned an invalid response. Try again later."), 503


COMMODITIES = {
    "wheat": "Wheat", "rice": "Rice", "maize": "Maize", "potato": "Potato",
    "mustard": "Mustard", "jute": "Jute", "green gram": "Green Gram",
    "cucumber": "Cucumber", "watermelon": "Water Melon",
}
RESOURCE = "9ef84268-d588-465a-a308-a864a43d0070"
LOCAL_MARKET = Path(__file__).resolve().parent / "market_prices.csv"


def parse_date(value):
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(str(value).strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def summarize_prices(records):
    rows = []
    for r in records:
        date = parse_date(r.get("arrival_date"))
        try:
            price = float(str(r.get("modal_price", "")).replace(",", ""))
        except (TypeError, ValueError):
            continue
        if date and math.isfinite(price) and price > 0 and r.get("market"):
            rows.append((date, str(r["market"]), price))
    if not rows:
        return {"points": [], "mode": "none"}
    # Use dates only when the source actually contains multiple dates.
    dates = sorted({r[0] for r in rows})
    if len(dates) > 1:
        groups = defaultdict(list)
        for date, market, price in rows:
            groups[date].append(price)
        points = [{"label": d, "price": round(sum(groups[d]) / len(groups[d]), 2)} for d in dates[-12:]]
        return {"points": points, "mode": "daily mean of reported modal prices"}
    groups = defaultdict(list)
    for date, market, price in rows:
        groups[market].append(price)
    points = [{"label": m, "price": round(sum(groups[m]) / len(groups[m]), 2)}
              for m in sorted(groups)[:20]]
    return {"points": points, "mode": "market comparison", "date": dates[-1]}


@lru_cache(maxsize=128)
def market_prices(state, commodity, key, cache_period):
    query = urlencode({
        "api-key": key, "format": "json", "limit": 1000,
        "filters[state]": state, "filters[commodity]": commodity,
    })
    resource = os.environ.get("DATA_GOV_IN_RESOURCE_ID", RESOURCE)
    result = get_json("https://api.data.gov.in/resource/" + resource + "?" + query)
    return summarize_prices(result.get("records", []))


def local_prices(state, commodity, district=""):
    records = [r for r in read_local_market(LOCAL_MARKET.stat().st_mtime_ns)
               if state_key(r.get("state", "")) == state_key(state)
               and (not district or r.get("district", "").casefold() == district.casefold())
               and r.get("commodity", "").casefold() == commodity.casefold()]
    return summarize_prices(records)


def state_key(value):
    name = value.strip().casefold()
    return {"keralam": "kerala", "orissa": "odisha"}.get(name, name)


@lru_cache(maxsize=4)
def read_local_market(modified):
    with LOCAL_MARKET.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        records = []
        for row in reader:
            normalized = {str(k).strip().casefold().replace("_x0020_", "_"): (v or "").strip()
                          for k, v in row.items() if k is not None}
            if "modal_price" not in normalized:
                continue
            records.append(normalized)
        return records


@location_api.get("/api/market-options")
def market_options():
    state = request.args.get("state", "").strip()
    district = request.args.get("district", "").strip()
    if not state or len(state) > 80:
        return jsonify(commodities=[])
    if LOCAL_MARKET.exists():
        try:
            rows = [r for r in read_local_market(LOCAL_MARKET.stat().st_mtime_ns)
                    if state_key(r.get("state", "")) == state_key(state)]
            districts = {r["district"] for r in rows if r.get("district")}
            names = {r["commodity"] for r in rows if r.get("commodity")
                     and (not district or r.get("district", "").casefold() == district.casefold())}
            return jsonify(commodities=sorted(names, key=str.casefold), districts=sorted(districts, key=str.casefold))
        except (OSError, csv.Error):
            return jsonify(error="Could not read market CSV"), 503
    return jsonify(commodities=list(COMMODITIES.values()), districts=[])


@location_api.get("/api/market")
def market():
    state = request.args.get("state", "").strip()
    crop = request.args.get("crop", "").strip().lower()
    district = request.args.get("district", "").strip()
    if not state or len(state) > 80 or not crop or len(crop) > 100:
        return jsonify(error="Indian state and supported crop required"), 400
    key = os.environ.get("DATA_GOV_IN_API_KEY", "").strip()
    if not key and not LOCAL_MARKET.exists():
        return jsonify(error="Set DATA_GOV_IN_API_KEY to enable AGMARKNET prices"), 503
    try:
        if LOCAL_MARKET.exists():
            result = local_prices(state, crop, district)
            source = "Local market CSV"
        else:
            api_crop = next((v for k, v in COMMODITIES.items() if crop in (k, v.casefold())), None)
            if not api_crop:
                return jsonify(error="Unsupported API commodity"), 400
            result = market_prices(state, api_crop, key, int(time.time() // 900))
            source = "AGMARKNET / data.gov.in"
        return jsonify(**result, crop=crop.title(), state=state, source=source, unit="₹/quintal")
    except Exception:
        return jsonify(error="AGMARKNET prices unavailable"), 503
