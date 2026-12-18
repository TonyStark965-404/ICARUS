// Usage: node build_production.cjs path/to/crop-production.csv
const fs = require("node:fs");
const path = require("node:path");
function parse(line) {
  return (line.match(/("(?:[^"]|"")*"|[^,]*)(,|$)/g) || [])
    .filter((v,i,a) => v !== "" || i < a.length-1)
    .map(v => {
      if (v.endsWith(",")) v = v.slice(0,-1);
      return v.startsWith('"') ? v.slice(1,-1).replace(/""/g,'"') : v;
    });
}
// Individual crops reported in tonnes. Exclude aggregates and crops with
// unverified or incompatible units, including coconut (count of nuts).
const names = {
  "arecanut":"Arecanut", "arhar/tur":"Arhar", "bajra":"Bajra",
  "banana":"Banana", "barley":"Barley", "bean":"Bean", "black pepper":"Black pepper",
  "blackgram":"Urad", "brinjal":"Brinjal", "cashewnut":"Cashew",
  "castor seed":"Castor", "colocosia":"Colocasia", "coriander":"Coriander",
  "cowpea(lobia)":"Cowpea", "drum stick":"Drumstick", "dry chillies":"Dry chillies",
  "dry ginger":"Dry ginger", "garlic":"Garlic", "ginger":"Ginger",
  "gram":"Gram", "grapes":"Grapes", "groundnut":"Groundnut",
  "guar seed":"Guar seed", "horse-gram":"Horse gram", "jack fruit":"Jackfruit",
  "jowar":"Jowar", "khesari":"Khesari", "lemon":"Lemon", "lentil":"Lentil",
  "linseed":"Linseed", "maize":"Maize", "mango":"Mango", "masoor":"Lentil",
  "moong(green gram)":"Green gram", "moth":"Moth", "niger seed":"Niger seed",
  "onion":"Onion", "orange":"Orange", "papaya":"Papaya", "perilla":"Perilla",
  "pineapple":"Pineapple", "pome granet":"Pomegranate", "potato":"Potato",
  "pump kin":"Pumpkin", "ragi":"Ragi", "rajmash kholar":"Rajmash",
  "rapeseed &mustard":"Rapeseed and mustard", "rice":"Rice",
  "ricebean (nagadal)":"Rice bean", "safflower":"Safflower", "sapota":"Sapota",
  "sesamum":"Sesamum", "soyabean":"Soybean", "sugarcane":"Sugarcane",
  "sunflower":"Sunflower", "sweet potato":"Sweet potato", "tapioca":"Tapioca",
  "tobacco":"Tobacco", "tomato":"Tomato", "turmeric":"Turmeric",
  "urad":"Urad", "wheat":"Wheat", "cabbage":"Cabbage", "cardamom":"Cardamom"
};
// Cotton is in 170 kg bales and jute/mesta in 180 kg bales.
const bales = {"cotton(lint)":["Cotton",0.17], "jute":["Jute",0.18], "mesta":["Mesta",0.18]};
const raw = fs.readFileSync(process.argv[2],"utf8").replace(/^\uFEFF/,"").split(/\r?\n/);
const groups = new Map();
for (const line of raw.slice(1)) {
  if (!line) continue;
  const [state,district,ys,season,crop,,production] = parse(line);
  const year = Number(ys), key = (crop || "").trim().toLowerCase();
  if (year < 2010 || year > 2014 || !state || !district || !production) continue;
  const name = names[key] || bales[key]?.[0], multiplier = bales[key]?.[1] ?? 1;
  const quantity = Number(production) * multiplier;
  if (!name || !Number.isFinite(quantity) || quantity <= 0) continue;
  const id = JSON.stringify([state.trim(),district.trim(),name,year]);
  if (!groups.has(id)) groups.set(id,new Map());
  const seasons = groups.get(id), s = season.trim();
  // Some synonymous crop names occur together. Avoid summing overlapping labels.
  seasons.set(s,Math.max(seasons.get(s) || 0,quantity));
}
const escape = s => '"' + String(s).replace(/"/g,'""') + '"';
const output = ["state,district,crop,year,tonnes"];
for (const [id,seasons] of groups) {
  const [state,district,crop,year] = JSON.parse(id);
  // Whole Year is an annual total when present. Avoid double counting seasons.
  const tonnes = seasons.has("Whole Year") ? seasons.get("Whole Year") :
    [...seasons.values()].reduce((a,b) => a+b,0);
  output.push([escape(state),escape(district),escape(crop),year,Number(tonnes.toFixed(4))].join(","));
}
fs.writeFileSync(path.join(__dirname,"district_production.csv"),output.join("\n")+"\n","utf8");
console.log("Wrote",output.length-1,"district/crop/year records");
