# India weather forecast comparison

Pulls the openly available forecasts for India for one day, compares them and builds one web page.

**This is a research comparison, not an official forecast or warning.** For decisions, use the [India Meteorological Department](https://mausam.imd.gov.in/). Check every source before reusing a figure.

## Run it

Needs Python 3 with `numpy pandas requests eccodes geopandas shapely scipy matplotlib pillow` and the `pdftotext` command.

1. `PY=python3 scripts/run_all.sh 20261226` downloads and compares everything for that day (leave the date out for tomorrow; add `force` after the date to fetch the point forecasts again). Results go in `data/<day>/`.
2. `python3 scripts/fetch_charts.py 20261226` downloads the fields for the weather charts.
3. `draw_charts.py` draws them. With `out/charts` as the last value it writes the panels the page uses; run it for `ifs` and `gfs`, times `0` and `1`.
4. Copy `data/<day>/page.json` next to `page.src.html`, then `python3 build_page.py . <chart style folder>`. The page is `out/index.html`. The chart style folder (chart theme, font, Chart.js and D3) is not in this repository.
5. `./publish.sh "what changed"` sends the source to `main` and the built page to `gh-pages`.

| Script | What it does |
|---|---|
| `fetch_grids.py` | GFS, GEFS, ECMWF IFS, AIFS and ensemble, GEM: only the parts over India, newest run that covers the day |
| `fetch_official.py` | IMD bulletin and station readings, NDMA alerts, WMO city forecasts, airport forecasts, IITM Delhi air quality, JTWC |
| `fetch_points.py` | Ten models and CAMS air quality for 81 cities and 555 grid points, through Open-Meteo |
| `airports.py` | Reads wind, visibility, weather and cloud out of the airport forecasts (TAFs) |
| `build_data.py` | Compares them; also writes `cities.csv` and `subdivisions.csv` |

## Before each new day

Most numbers in the text update themselves, but the headings and the sentences around them were written for 26 December 2026. Read and rewrite them. IMD can change the layout of its bulletin; `build_data.py` prints any warning line it could not read.

## Sources and terms

- [ECMWF open data](https://www.ecmwf.int/en/forecasts/datasets/open-data), CC BY 4.0
- [Open-Meteo](https://open-meteo.com/), CC BY 4.0; its free service is for non-commercial use
- NOAA GFS and GEFS, Environment Canada GEM
- [IMD](https://mausam.imd.gov.in/): bulletin, station readings and region shapes
- [NDMA SACHET](https://sachet.ndma.gov.in/), [WMO city forecasts](https://worldweather.wmo.int/), [IITM](https://ews.tropmet.res.in/10_days_forecast.php), [Aviation Weather Center](https://aviationweather.gov/data/api/)

The full list, with the time each forecast was issued, is on the page under "Checks and sources".
