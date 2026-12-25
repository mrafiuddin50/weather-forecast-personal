#!/bin/bash
# make_page.sh <data folder for one day> <chart style folder> [output folder]     draws the weather charts and builds the page
# The data folder needs page.json, subdivisions.geojson and charts_ifs.npz / charts_gfs.npz, all made by scripts/run_all.sh.
set -eu; D=$(cd "$1" && pwd); K=$(cd "$2" && pwd); H=$(cd "$(dirname "$0")" && pwd); PY=${PY:-python3}; O=${3:-$H/out}; mkdir -p "$O/charts"; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT; P=()
for m in ifs gfs; do [ -f "$D/charts_$m.npz" ] || continue; for t in 0 1; do $PY -W ignore "$H/draw_charts.py" "$D" "$K/assets/fonts" $m $t - "$W/charts" > "$W/$m$t.log" 2>&1 & P+=($!); done; done
for p in "${P[@]:-}"; do [ -z "$p" ] || wait "$p" || { cat "$W"/*.log; echo "a weather chart could not be drawn"; exit 1; }; done
cp "$H/page.src.html" "$H/page.js" "$D/page.json" "$W/"; $PY "$H/build_page.py" "$W" "$K"
rm -f "$O"/charts/*.webp; [ ! -d "$W/charts" ] || cp "$W"/charts/*.webp "$O/charts/"; cp "$W/out/index.html" "$O/index.html"; ls "$O/charts" | wc -l
