# CropXGB

CropXGB is a local crop recommendation dashboard for Indian districts. It ranks crops using historical district production and presents a top recommendation with up to two alternatives.

## P.S. 
It only works locally

## How recommendations work

Select an Indian state and district, then choose **Recommend Crops**. The ranking uses total recorded production across seasons in 2010–2014. It uses the bundled district dataset and does not run an XGBoost model.

Historical production is an indicator of past cultivation. It does not guarantee current suitability or profitability for an individual farm. Districts without matching records receive no recommendation. Soil and weather panels provide context and do not affect the ranking.

## Run locally

Install Python 3, Node.js and npm. Open PowerShell in the project folder.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). The Node launcher starts the Python service on port 8000 and serves the dashboard on port 5173. Press **Ctrl+C** to stop it. Set `PYTHON` again in a new PowerShell session if you want to use the same virtual environment.

## Dashboard

- Search for a location, use GPS, or select **Edit District** to enter a state and district.
- Select **Recommend Crops** to see the recommended crop and alternatives.
- The soil panel can request an estimated pH from ISRIC SoilGrids. Estimates and sample values are labeled in the dashboard.
- The market chart uses reported modal prices from `market_prices.csv` when present. It shows historical observations in rupees per quintal.

Location, weather and soil services require internet access. The district ranking works from the bundled CSV.

## Market data

Replace `market_prices.csv` with a UTF-8 CSV using the AGMARKNET headers:

```text
State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_x0020_Price,Max_x0020_Price,Modal_x0020_Price
```

Dates can be DD/MM/YYYY or YYYY-MM-DD. State, district and commodity names should match the selected values. The simplified headers `state,commodity,market,arrival_date,modal_price` are also supported.

To use the data.gov.in API instead, move or rename the local CSV and set your API key before starting the app.

```powershell
$env:DATA_GOV_IN_API_KEY = Read-Host "Enter data.gov.in API key"
npm run dev
```

An optional `DATA_GOV_IN_RESOURCE_ID` environment variable overrides the default resource ID. Do not commit API keys.

## Project files

| File | Purpose |
| --- | --- |
| `icarus.html` | Dashboard and browser interactions |
| `server.py` | Flask application and recommendation endpoint |
| `serve.cjs` | Local Node launcher and dashboard server |
| `location_data.py` | Soil and market data endpoints |
| `production_history.py` | District production ranking |
| `district_production.csv` | Historical production extract |
| `market_prices.csv` | Local market price data |
| `build_production.cjs` | Historical extract builder |
| `test_production_history.py` | Ranking tests |

## Data sources and tests

The production extract is based on [district-wise, season-wise crop production statistics](https://data.gov.in/catalog/district-wise-season-wise-crop-production-statistics-0). Coverage, units and limitations are described in [PRODUCTION_RANKING.md](PRODUCTION_RANKING.md). Market and soil details are in [LOCATION_DATA_README.md](LOCATION_DATA_README.md).

Run the ranking tests after installing dependencies.

```powershell
.\.venv\Scripts\python.exe -m unittest test_production_history
```

