"""Rank recorded district production in tonnes, 2010–2014."""
import csv
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

def normalize(value):
    text = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9]+", " ", text).strip()
    return re.sub(r"\s+district$", "", text).strip()

def district_key(state, district):
    key = normalize(district)
    aliases = {("maharashtra", "raigarh"): "raigad",
               ("maharashtra", "chhatrapati sambhajinagar"): "aurangabad",
               ("maharashtra", "dharashiv"): "osmanabad",
               ("karnataka", "mysuru"): "mysore",
               ("karnataka", "belagavi"): "belgaum",
               ("karnataka", "kalaburagi"): "gulbarga",
               ("karnataka", "vijayapura"): "bijapur",
               ("karnataka", "shivamogga"): "shimoga",
               ("uttar pradesh", "prayagraj"): "allahabad",
               ("west bengal", "24 parganas south"): "south 24 parganas",
               ("west bengal", "24 parganas north"): "north 24 parganas",
               ("west bengal", "24 paraganas south"): "south 24 parganas",
               ("west bengal", "24 paraganas north"): "north 24 parganas",
               ("west bengal", "coochbehar"): "cooch behar",
               ("west bengal", "dinajpur dakshin"): "dakshin dinajpur",
               ("west bengal", "dinajpur uttar"): "uttar dinajpur",
               ("west bengal", "medinipur east"): "purba medinipur",
               ("west bengal", "medinipur west"): "paschim medinipur",
               ("west bengal", "maldah"): "malda"}
    return aliases.get((normalize(state), key), key)



INDEX = defaultdict(lambda: defaultdict(dict))
with Path(__file__).resolve().with_name("district_production.csv").open(encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        key = (normalize(row["state"]), district_key(row["state"], row["district"]))
        INDEX[key][row["crop"]][int(row["year"])] = float(row["tonnes"])

def ranking(state, district):
    crops = INDEX.get((normalize(state), district_key(state, district)), {})
    rows = [{"crop": crop, "tonnes": round(sum(years.values()), 4),
             "years": sorted(years)} for crop, years in crops.items()]
    return sorted(rows, key=lambda r: (-r["tonnes"], r["crop"]))[:3]
