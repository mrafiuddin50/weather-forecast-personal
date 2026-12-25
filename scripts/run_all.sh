#!/bin/bash
# One full run for a day: run_all.sh 20261226 [force]     (1 to 2 minutes, plus about 4 the first time, for Open-Meteo's free limit)
# A source that fails is listed under NOT READ and named on the page; only the point forecasts and the region shapes are essential.
set -u; cd "$(dirname "$0")/.."; PY=${PY:-python3}; DAY=${1:-$(TZ=Asia/Kolkata date -d tomorrow +%Y%m%d)}; O=data/$DAY; mkdir -p $O
$PY -W ignore scripts/fetch_grids.py $DAY > $O/grids.log 2>&1 & A=$!
$PY -W ignore scripts/fetch_charts.py $DAY > $O/charts.log 2>&1 || echo "weather charts: a model failed, see $O/charts.log" & C=$!
$PY -W ignore scripts/fetch_official.py $DAY > $O/official.log 2>&1 || { echo "official sources failed"; tail -3 $O/official.log; wait; exit 1; }
cat $O/official.log
$PY -W ignore scripts/fetch_points.py $DAY ${2:-} > $O/points.log 2>&1 || { echo "point forecasts failed"; tail -3 $O/points.log; wait; exit 1; }
wait $A $C; grep "'ok'" $O/grids.log; tail -1 $O/points.log
$PY -W ignore scripts/build_data.py $DAY > $O/build.log 2>&1 || { echo "comparison failed"; tail -5 $O/build.log; exit 1; }
head -1 $O/build.log | cut -c1-200; echo "ready: $O/page.json"
