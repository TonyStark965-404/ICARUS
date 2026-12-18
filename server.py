from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from location_data import location_api
from production_history import ranking

BASE = Path(__file__).resolve().parent
app = Flask(__name__)
CORS(app)
app.register_blueprint(location_api)

@app.get("/api/health")
def health():
    return jsonify(status="ready", app="CropXGB", version="production-history-v1")

@app.get("/")
def dashboard():
    return send_from_directory(BASE, "icarus.html")

@app.post("/api/predict")
def predict():
    data = request.get_json(silent=True) or {}
    loc = data.get("location") or {}
    if not isinstance(loc, dict):
        return jsonify(error="Choose an Indian state and district."), 400
    state, district = str(loc.get("state") or "").strip(), str(loc.get("district") or "").strip()
    if (loc.get("country") != "IN" or loc.get("sample") or
        str(loc.get("precision", "")).upper() == "IP" or
        not state or not district or district.lower() == "unknown"):
        return jsonify(error="Select or enter your state and district first."), 400
    rows = ranking(state, district)
    if not rows:
        return jsonify(error=f"No recorded production found for {district}, {state}. Check the district name."), 404
    first = rows[0]
    tied = len(rows) > 1 and rows[1]["tonnes"] == first["tonnes"]
    if tied:
        summary = (f"According to historical data, {first['crop']} is among the top "
                   f"recommended crops for {district}, {state}.")
    else:
        summary = (f"According to historical data, {first['crop']} is the top "
                   f"recommended crop for {district}, {state}.")
    return jsonify(method="district-production", summary=summary, ranking=rows,
                   period="2010–2014", state=state, district=district)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
