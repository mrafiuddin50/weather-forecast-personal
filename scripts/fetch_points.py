"""Ten global models and CAMS air quality from Open-Meteo, for a grid of points over India and for the WMO cities.
usage: fetch_points.py 20261226   (needs subdivisions.geojson and official.json from fetch_official.py). Keeps under Open-Meteo's free limit of 600 calls a minute. By our own count one run costs about 2,900 of the 5,000 allowed an hour and
10,000 a day, so no more than three runs a day. If the hourly limit is reached it waits once for the next hour; a run that was stopped carries on from the last finished file."""
import sys, json, time, pathlib, datetime as dt, numpy as np, requests, geopandas as gpd, concurrent.futures as cf
DAY = dt.datetime.strptime(sys.argv[1], "%Y%m%d"); OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / sys.argv[1]; S = requests.Session(); S.headers["User-Agent"] = "forecast-research-client/1.0"
MODELS = {"ecmwf_ifs025": "ecmwf_ifs025", "ecmwf_aifs025_single": "ecmwf_aifs025_single", "gfs_global": "ncep_gfs025", "ncep_aigfs025": "ncep_aigfs025", "icon_global": "dwd_icon", "gem_global": "cmc_gem_gdps_15km", "jma_gsm": "jma_gsm", "ukmo_global_deterministic_10km": "ukmo_global_deterministic_10km", "meteofrance_arpege_world": "meteofrance_arpege_world025", "cma_grapes_global": "cma_grapes_global"}
D0, D1 = f"{DAY - dt.timedelta(days=1):%Y-%m-%d}", f"{DAY + dt.timedelta(days=1):%Y-%m-%d}"; TOD = f"{DAY:%Y-%m-%d}"; spent = []; waited = []
def ask(url, par, cost):
    while sum(c for t, c in spent if time.time() - t < 62) + cost > 560: time.sleep(1)
    spent.append((time.time(), cost))
    for k in range(5):
        r = S.get(url, params=par, timeout=90)
        if r.status_code == 429 and "Hourly" in r.text and not waited:  # the limit goes by internet address, and GitHub's machines share theirs with other people
            waited.append(1); s = 3600 - time.time() % 3600 + 60; print(f"hourly limit reached, waiting {s / 60:.0f} minutes for the next hour", flush=True); time.sleep(s); spent.append((time.time(), cost)); r = S.get(url, params=par, timeout=90)
        if r.status_code == 200: j = r.json(); return j if isinstance(j, list) else [j]
        if r.status_code == 429 and any(w in r.text for w in ("Hourly", "Daily", "Monthly")): raise IOError("Open-Meteo's free limit is used up: " + r.text[:200])
        if r.status_code == 429: time.sleep(20)
        else: time.sleep(3)
    raise IOError(r.text[:300])
def many(url, pts, base, cost1, n):
    out = []
    for i in range(0, len(pts), n):
        q = pts[i:i + n]; out += ask(url, base | {"latitude": ",".join(f"{a:.3f}" for a, _ in q), "longitude": ",".join(f"{b:.3f}" for _, b in q)}, cost1 * len(q))
    return out
FC, AQ = "https://api.open-meteo.com/v1/forecast", "https://air-quality-api.open-meteo.com/v1/air-quality"
N = [OUT / f for f in ("cities_models.json", "cities_air.json", "grid_air.json", "grid_models.json")]
kept = lambda f: "force" not in sys.argv and f.exists() and time.time() - f.stat().st_mtime < 5 * 3600
if all(map(kept, N)): print("point forecasts are under 5 hours old, kept (add force to fetch again)"); sys.exit()
g = gpd.read_file(OUT / "subdivisions.geojson")[["SUBDIV", "geometry"]]; g["geometry"] = g.buffer(0); land = g.union_all()
mk = lambda la, lo: [(float(a), float(b)) for a in la for b in lo]
near = lambda P, geom: [p for p, ok in zip(P, gpd.GeoSeries(gpd.points_from_xy([b for _, b in P], [a for a, _ in P])).intersects(geom)) if ok]
grid = near(mk(np.arange(7.5, 38, 1), np.arange(68.5, 98, 1)), land.buffer(.35)); nw = near(mk(np.arange(28, 37.1, .5), np.arange(72, 81.6, .5)), land); pts = sorted(set(grid) | set(nw)); aq = near(mk(np.arange(6, 38, 1), np.arange(67, 99, 1)), land.buffer(1.2))
cities = [w for w in json.loads((OUT / "official.json").read_text("utf8"))["wmo"]]; cp = [(c["lat"], c["lon"]) for c in cities]
print("points", len(pts), "air", len(aq), "cities", len(cp), flush=True)
nm = len(MODELS); M = ",".join(MODELS); st = {}; T = {"timezone": "Asia/Kolkata"}
def meta(k):
    try: j = S.get(f"https://api.open-meteo.com/data/{MODELS[k]}/static/meta.json", timeout=30).json(); return k, dt.datetime.utcfromtimestamp(j["last_run_initialisation_time"]).strftime("%Y-%m-%dT%H:%MZ")
    except Exception as e: return k, None
with cf.ThreadPoolExecutor(6) as p: runs = dict(p.map(meta, MODELS))
print(runs, flush=True)
HV = "temperature_2m,precipitation,visibility"
if not kept(N[0]):
  c = many(FC, cp, T | {"models": M, "hourly": HV, "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum", "start_date": D0, "end_date": D1}, 6 * nm / 10, 20)
  (OUT / "cities_models.json").write_text(json.dumps({"cities": cities, "models": list(MODELS), "runs": runs, "data": c})); print("cities done", flush=True)
if not kept(N[1]): a = many(AQ, cp, T | {"hourly": "pm2_5", "start_date": D0, "end_date": D1}, 1, 80); (OUT / "cities_air.json").write_text(json.dumps(a))
if not kept(N[2]): a = many(AQ, aq, T | {"hourly": "pm2_5", "start_date": TOD, "end_date": TOD}, 1, 100); (OUT / "grid_air.json").write_text(json.dumps({"points": aq, "data": [x["hourly"] for x in a]})); print("air done", flush=True)
if kept(N[3]): sys.exit()
r = many(FC, pts, T | {"models": M, "daily": "temperature_2m_min,temperature_2m_max,precipitation_sum", "start_date": TOD, "end_date": TOD}, 3 * nm / 10, 40)
(OUT / "grid_models.json").write_text(json.dumps({"points": pts, "models": list(MODELS), "data": [x["daily"] for x in r]})); print("grid done", flush=True)
for k in MODELS: v = [x["daily"].get("precipitation_sum_" + k, [None])[0] for x in r]; print(k, "missing", sum(q is None for q in v), "max", max([q for q in v if q is not None], default=None))
