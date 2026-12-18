# Location-based soil and market data

Run the existing Python server and Node frontend from this folder in separate PowerShell windows:

    py server.py

    npm run dev

Open http://localhost:5173 and select a location. The Python server must be restarted after changing its files.

## Soil

The app requests the ISRIC SoilGrids predicted mean pH for the selected coordinates. It uses the shallowest depth with a value and displays the depth. Coverage and service availability vary. The estimate is a regional grid prediction, not a field measurement. IP location can be inaccurate. If no estimate is available, the app retains a labeled sample until you enter a value. The soil panel shows the reason and offers a retry.

Use CALIBRATE SOIL to enter field-test pH and N, P, K in kg/ha. These values take precedence until the location changes. SoilGrids pH cannot determine plant-available N, P, or K. The app retains explicitly labeled sample NPK values until you enter all three. Check that your test units and nutrient definitions match the training dataset.

## Market chart

Select an Indian state, district and crop. The chart shows reported modal wholesale prices in rupees per quintal. Multiple dates produce a daily mean of the returned records. A single date produces a comparison by market. The API request is limited to 1,000 records, so the chart may not cover all markets or dates. Demand and future prices are not estimated.

To use the data.gov.in API, obtain an API key and set it in the same PowerShell window before starting Python:

    $env:DATA_GOV_IN_API_KEY = Read-Host "Enter data.gov.in API key"
    py server.py

The default resource ID is the commonly referenced AGMARKNET daily prices resource. The portal may require requesting API access or a replacement resource. If needed, set DATA_GOV_IN_RESOURCE_ID to the current resource ID before starting the server.

Alternatively, place a UTF-8 file named market_prices.csv in this folder. It takes precedence over the API. The original downloaded headers are supported:

    State,District,Market,Commodity,Variety,Grade,Arrival_Date,Min_x0020_Price,Max_x0020_Price,Modal_x0020_Price

The simplified format is also supported:

    state,commodity,market,arrival_date,modal_price

Use actual reported prices in ₹/quintal and dates as DD/MM/YYYY or YYYY-MM-DD. State and commodity names must match the app's selections. The commodity name for Watermelon is Water Melon. The app rereads the file when the chart is refreshed. Remove or rename the file to return to API data.

Sources

- https://rest.isric.org/
- https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html
- https://data.gov.in/catalog/current-daily-price-various-commodities-various-markets-mandi
