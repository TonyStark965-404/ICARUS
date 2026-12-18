# District production ranking

The recommendation uses the selected Indian state and district. It ranks crops
by the sum of their recorded production in 2010–2014, across seasons, in tonnes.
The first crop is the recommendation and the next two are alternatives.
The dashboard shows each crop's number of recorded years. Missing years are
not estimated. Ties are displayed alphabetically and identified in the summary.

Source: [District-wise, season-wise crop production statistics, Government of India](https://data.gov.in/catalog/district-wise-season-wise-crop-production-statistics-0).
The bundled file contains a historical extract. It does not reflect current
production or recent district boundary changes. Some districts, including Kolkata,
have no matching records in this extract. No state-level or sample recommendation
is substituted for a missing district.

The builder includes individual crops with comparable production units.
It excludes aggregate categories and crops with unverified or incompatible units,
including coconut. Cotton bales are converted at 170 kg and jute/mesta bales
at 180 kg. See the [official agricultural estimates](https://desagri.gov.in/wp-content/uploads/2021/04/APY_Normal_Estimates_2018-19.pdf).
Where a Whole Year record exists, it is used instead of adding seasonal records.
Synonymous crop labels are combined without summing overlapping entries.

Production volume is a historical indicator, not a measure of expected profit,
yield per hectare, or suitability for an individual field. Soil, weather and
season do not affect this ranking. The other dashboard panels remain contextual.

To rebuild the extract, obtain the source CSV with columns State_Name,
District_Name, Crop_Year, Season, Crop, Area and Production, then run
`node build_production.cjs path/to/source.csv`. Review unit conventions and crop
names before changing the source or period.

To run the dashboard from this folder, use `npm run dev` and open
`http://127.0.0.1:5173`. Stop any older running copy with Ctrl+C first.
