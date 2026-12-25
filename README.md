# India weather forecast comparison

Pulls the openly available forecasts for India for one day, compares them and builds one web page.

**This is a research comparison, not an official forecast or warning.** For decisions, use the [India Meteorological Department](https://mausam.imd.gov.in/). Check every source before reusing a figure.

## Run it

Needs Python 3 with `numpy pandas requests eccodes geopandas shapely scipy matplotlib pillow` and the `pdftotext` command.

1. `PY=python3 scripts/run_all.sh 20261226` downloads and compares everything for that day and writes the text (leave the date out for tomorrow; add `force` after the date to fetch the point forecasts again). Results go in `data/<day>/`. The first run for a day takes about six minutes, because Open-Meteo's free service limits how fast it can be used; later runs take one to two. That service allows 5,000 calls an hour and 10,000 a day; by our count a run uses about 2,900, so run it at most three times a day. If the hourly limit is used up, a run waits once for the next hour. A run that was stopped carries on where it left off.
2. `PY=python3 ./make_page.sh data/20261226 <chart style folder>` draws the weather charts and builds `out/index.html`. The chart style folder (chart theme, font, Chart.js and D3) is not in this repository.
3. Read the page, then `./publish.sh "what changed"` sends the source to `main` and the built page to `gh-pages`.

### From GitHub, without this computer

On GitHub, open Actions, choose "Update the page", then "Run workflow". It does steps 1 to 3 on GitHub's computers. Leave the day empty for tomorrow.

- With "publish" off, the result and the logs go to the branch `actions-test-output`, and the live page is not touched.
- With "publish" on, the page goes live only if `check_ready.py` finds it complete. Otherwise the page already online stays.

IMD's bulletin does not answer GitHub's computers. The page then takes the warnings from IMD's regional warning map and says so; it has no rain table, no IMD analysis and no temperature outlook in that case. The map can lag the bulletin: on 25 December 2026 it did not yet show the changes in the 14:00 bulletin ten minutes after that was issued. GitHub's computers share internet addresses with other users, so the hourly limit of Open-Meteo can be used up by others; the run then takes up to an hour longer.

IMD's 14:00 bulletin carries its rain table as a picture, so a page built from it has no rain table. The 08:20 one has it as text.

There is no schedule: the page changes only when someone runs one of these. The chart style files are taken from the page that is already online (`unpack_style.py`). `seed/` holds region shapes and city places, used only when IMD's or WMO's own cannot be read.

| Script | What it does |
|---|---|
| `fetch_grids.py` | GFS, GEFS, ECMWF IFS, AIFS and ensemble, GEM: only the parts over India, newest run that covers the day |
| `fetch_official.py` | IMD bulletin and station readings, NDMA alerts, WMO city forecasts, airport forecasts, IITM Delhi air quality, JTWC |
| `fetch_charts.py` | Pressure, wind, humidity and rain fields for the weather charts, ECMWF and GFS |
| `fetch_points.py` | Ten models and CAMS air quality for about 95 cities and 555 grid points, through Open-Meteo |
| `airports.py` | Reads wind, visibility, weather and cloud out of the airport forecasts (TAFs) |
| `bulletin.py` | Reads the warning lines of IMD's bulletin: which warning, how strong, how widespread, which regions |
| `build_data.py` | Compares them; also writes `cities.csv` and `subdivisions.csv` |
| `chart_facts.py` | Measures the weather charts: troughs, lows, pressure differences, winds, humidity, jet stream |
| `words.py` | Writes every heading and sentence, the reading of each weather chart and the source table |
| `draw_charts.py` | Draws the weather charts |

## How the text is written

`words.py` writes all of it from the data, by fixed rules, with no language model. Each sentence rests on a number or a line in IMD's bulletin. A cause is named only when IMD names it. A source that could not be read is listed as missing, and its part of the page says so.

Read the page before you publish it. The rules have been tried on real data for 25 to 28 December 2026 and on made-up monsoon, heat wave, cyclone and missing-data cases, but not yet on real days in other seasons. IMD can change the layout of its bulletin; any warning line that could not be read is shown under the warnings map.

Airport forecasts look about 30 hours ahead, so that part is empty for days further away.

## Sources and terms

- [ECMWF open data](https://www.ecmwf.int/en/forecasts/datasets/open-data), CC BY 4.0
- [Open-Meteo](https://open-meteo.com/), CC BY 4.0; its free service is for non-commercial use
- NOAA GFS and GEFS, Environment Canada GEM
- Coastlines (`coast.geojson`): Natural Earth, public domain
- [IMD](https://mausam.imd.gov.in/): bulletin, station readings and region shapes
- [NDMA SACHET](https://sachet.ndma.gov.in/), [WMO city forecasts](https://worldweather.wmo.int/), [IITM](https://ews.tropmet.res.in/10_days_forecast.php), [Aviation Weather Center](https://aviationweather.gov/data/api/)

The full list, with the time each forecast was issued, is on the page under "Checks and sources".
