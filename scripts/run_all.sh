#!/bin/bash
# One full run for a day: run_all.sh 20261226     (about 1 minute, plus about 4 the first time, for Open-Meteo's free limit)
set -u; cd "$(dirname "$0")/.."; PY=${PY:-python3}; DAY=${1:-$(TZ=Asia/Kolkata date -d tomorrow +%Y%m%d)}; mkdir -p data/$DAY
$PY -W ignore scripts/fetch_grids.py $DAY > data/$DAY/grids.log 2>&1 & A=$!
$PY -W ignore scripts/fetch_official.py $DAY > data/$DAY/official.log 2>&1 || { echo "official sources failed"; tail -3 data/$DAY/official.log; wait; exit 1; }
$PY -W ignore scripts/fetch_points.py $DAY ${2:-} > data/$DAY/points.log 2>&1 || { echo "point forecasts failed"; tail -3 data/$DAY/points.log; wait; exit 1; }
wait $A; grep "'ok'" data/$DAY/grids.log; tail -1 data/$DAY/points.log
$PY -W ignore scripts/build_data.py $DAY | head -1
