"""Compare every source and write the one file the page reads.
usage: build_data.py 20261226   -> data/<day>/page.json (+ comparison.csv, cities.csv)"""
import sys, json, re, gzip, base64, pathlib, datetime as dt, warnings, numpy as np, pandas as pd, geopandas as gpd
from shapely import contains_xy; from scipy.interpolate import griddata
warnings.filterwarnings("ignore"); import airports as AP
DAY = dt.datetime.strptime(sys.argv[1], "%Y%m%d"); O = pathlib.Path(__file__).resolve().parents[1] / "data" / sys.argv[1]; L = lambda n: json.loads((O / n).read_text("utf8"))
off, C, air, gair, gm, gs = L("official.json"), L("cities_models.json"), L("cities_air.json"), L("grid_air.json"), L("grid_models.json"), L("grid_status.json")
g = gpd.read_file(O / "subdivisions.geojson")[["SUBDIV", "geometry"]]; g["geometry"] = g.buffer(0); r1 = lambda x, n=1: None if x is None or not np.isfinite(x) else round(float(x), n)
NAME = {"ecmwf_ifs025": "ECMWF IFS", "ecmwf_aifs025_single": "ECMWF AIFS (AI)", "gfs_global": "NOAA GFS", "ncep_aigfs025": "NOAA AIGFS (AI)", "icon_global": "DWD ICON", "gem_global": "Canada GEM", "jma_gsm": "JMA GSM", "ukmo_global_deterministic_10km": "UK Met Office", "meteofrance_arpege_world": "Météo-France ARPEGE", "cma_grapes_global": "CMA GRAPES"}; M = C["models"]
NICE = {"Costal Karnataka": "Coastal Karnataka", "Tamilnadu & Puducherry": "Tamil Nadu & Puducherry", "Lakshdweep": "Lakshadweep", "Chattisgarh": "Chhattisgarh", "N. M. M. & T.": "Nagaland, Manipur, Mizoram & Tripura", "S.H. West Bengal & Sikkim": "Sub-Himalayan West Bengal & Sikkim", "Haryana, Chd & Delhi": "Haryana, Chandigarh & Delhi", "Jammu and Kashmir and Ladakh": "Jammu & Kashmir and Ladakh"}
P = {"day": f"{DAY:%Y-%m-%d}", "built": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "models": [NAME[m] for m in M], "runs": {NAME[m]: C["runs"][m] for m in M}, "grid_status": gs, "imd": off["imd"], "analysis": off["analysis"], "status": off["status"], "fetched": off["fetched"], "jtwc": off["jtwc"], "missing": off["missing"], "district_date": off["district_date"]}
# ---- IMD warnings by subdivision, read from the bulletin text ----
COV = {"Jammu and Kashmir and Ladakh": "JAMMU", "Haryana, Chd & Delhi": "HARYANA", "N. M. M. & T.": "NAGALAND", "S.H. West Bengal & Sikkim": "HIMALAYAN WEST", "Costal Karnataka": "COASTAL KARN", "Lakshdweep": "LAKSHADW", "Chattisgarh": "CHHATT", "Andaman & Nicobar Islands": "ANDAMAN", "Tamilnadu & Puducherry": "TAMIL", "Marathwada": "MARATHA", "Coastal Andhra Pradesh": "COASTAL ANDHRA"}
WHERE = {"Jammu and Kashmir and Ladakh": "Jammu|Kashmir|Ladakh", "Haryana, Chd & Delhi": "Haryana|Chandigarh|Delhi", "N. M. M. & T.": "Nagaland|Manipur|Mizoram|Tripura", "S.H. West Bengal & Sikkim": "Sub-? ?Himalayan|Sikkim|(?<!Gangetic )West Bengal(?! & Sikkim)", "Gangetic West Bengal": "(?<!Himalayan )West Bengal", "Assam & Meghalaya": "Assam|Meghalaya", "Costal Karnataka": "Coastal Karnataka|(?<!Interior )Karnataka", "North Interior Karnataka": "North Interior|(?<!South )Interior Karnataka|(?<!Interior )(?<!Coastal )Karnataka", "South Interior Karnataka": "South Interior|(?<!North )Interior Karnataka|(?<!Interior )(?<!Coastal )Karnataka", "Chattisgarh": "Chh?attisgarh", "Andaman & Nicobar Islands": "Andaman|Nicobar", "Tamilnadu & Puducherry": "Tamil|Puducherry|Karaikal", "Kerala": "Keral|Mahe\\b", "Lakshdweep": "Lakshadweep", "Marathwada": "Marath(?:a)?wada|(?<!Madhya )Maharashtra", "Vidarbha": "Vidarbha|(?<!Madhya )Maharashtra", "Konkan & Goa": "Konkan|Goa|(?<!Madhya )Maharashtra", "Madhya Maharashtra": "Maharashtra", "Coastal Andhra Pradesh": "Coastal Andhra|(?<!Coastal )Andhra|Yanam", "Rayalaseema": "Rayalas[ei]+ma|(?<!Coastal )Andhra", "Gujarat Region": "Gujarat", "Saurashtra & Kutch": "Saurashtra|Kutch|Gujarat(?! Region)"}
for st_ in ("Rajasthan", "Uttar Pradesh", "Madhya Pradesh"):
    for a_, b_ in (("East", "West"), ("West", "East")): WHERE[f"{a_} {st_}"] = f"{a_} {st_}|{a_} (?:&|and) {b_} {st_}|(?<!East )(?<!West ){st_}"
SNOWY = ("Jammu and Kashmir and Ladakh", "Himachal Pradesh", "Uttarakhand", "S.H. West Bengal & Sikkim", "Arunachal Pradesh")
H = [("extremely heavy", "Extremely heavy rain", 4, "rain"), ("heavy to very heavy|very heavy rain", "Heavy to very heavy rain", 3, "rain"), ("heavy (?:rainfall/)?snow", "Heavy snow", 2, "rain"), ("heavy rain", "Heavy rain", 2, "rain"), ("severe heat ?wave", "Severe heat wave", 3, "heat"), ("heat ?wave", "Heat wave", 2, "heat"), ("warm night", "Warm night", 1, "heat"), ("hot (?:&|and) humid", "Hot and humid weather", 1, "heat"),
     ("severe cold ?wave", "Severe cold wave", 3, "cold"), ("cold ?wave", "Cold wave", 2, "cold"), ("severe cold day", "Severe cold day", 3, "cold"), ("cold day", "Cold day", 1, "cold"), ("frost", "Ground frost", 1, "cold"), ("very dense fog", "Very dense fog", 3, "fog"), ("dense fog", "Dense fog", 1, "fog"),
     ("hail", "Hail", 2, "storm"), ("thunder ?squall", "Thundersquall", 3, "storm"), ("thunder", "Thunderstorm", 2, "storm"), ("lightning", "Lightning", 2, "storm"), ("dust ?storm|dust raising", "Dust storm", 2, "wind"), ("squall", "Squally wind", 2, "wind"), ("(?:strong|gusty).{0,20}wind", "Strong wind", 2, "wind")]
unk = []; warn = {s: [] for s in g.SUBDIV}
for it in off["imd"]["items"]:
    if re.match(r"(?:no\b.{0,40}warning|nil\b)", it, re.I): continue
    lead = re.split(r"\b(?:very )?likely\b|\bat (?:isolated|a few|few|many|most)\b|\bover\b", it)[0]; h = next((x for x in H if re.search(x[0], lead, re.I)), None); w = [s for s in warn if re.search(WHERE.get(s, re.escape(s)), it)]
    if not h or not w: unk.append(it); continue
    pl = re.search(r"\b(?:at|in) ((?:isolated|a few|few|many|most)(?: to (?:isolated|a few|few|many|most))? (?:places|pockets|parts))", it); gu = re.search(r"gusting to (\d+)", it)
    for s in w: warn[s].append([h[1] + (" or snow" if h[1] in ("Heavy to very heavy rain", "Heavy rain") and s in SNOWY and DAY.month in (10, 11, 12, 1, 2, 3, 4) else "") + (f" with gusts to {gu[1]} km/h" if gu else ""), h[2], pl[1].replace("few places", "a few places").replace("a a ", "a ") if pl else "", h[3]])
# IMD's own key to its map codes: mausam.imd.gov.in/responsive/subDivisionWiseWarningGIS.php
CODE = {"2": ("Heavy rain", 2, "rain"), "3": ("Heavy snow", 2, "rain"), "16": ("Heavy to very heavy rain", 3, "rain"), "17": ("Extremely heavy rain", 4, "rain"), "5": ("Hail", 2, "storm"), "6": ("Dust storm", 2, "wind"), "7": ("Dust-raising winds", 2, "wind"), "8": ("Strong wind", 2, "wind"), "9": ("Heat wave", 2, "heat"), "91": ("Severe heat wave", 3, "heat"), "10": ("Hot day", 1, "heat"), "11": ("Warm night", 1, "heat"), "18": ("Hot and humid weather", 1, "heat"),
        "12": ("Cold wave", 2, "cold"), "121": ("Severe cold wave", 3, "cold"), "13": ("Cold day", 1, "cold"), "131": ("Severe cold day", 3, "cold"), "14": ("Ground frost", 1, "cold"), "15": ("Fog", 1, "fog"), "151": ("Dense fog", 1, "fog"), "152": ("Very dense fog", 3, "fog")} | {c: ("Thunderstorm", 2, "storm") for c in ("4", "41", "42", "43", "44", "45", "46")}
for s, cs in off["imd"].get("codes", {}).items():
    for c in cs:
        if c == "1": continue
        if c not in CODE or s not in warn: unk.append(f"code {c} for {s}"); continue
        n_, v_, k_ = CODE[c]; warn[s].append([n_ + (" or snow" if c in ("2", "16") and s in SNOWY and DAY.month in (10, 11, 12, 1, 2, 3, 4) else ""), v_, "", k_])
P["unread_warnings"] = unk; cov = {s: next((v for k, v in off["imd"]["cover"].items() if COV.get(s, s.upper()) in k), None) for s in warn}
# ---- rain by subdivision ----
lo, la = np.meshgrid(np.arange(66, 99.01, .25), np.arange(5, 38.01, .25)); wt = np.cos(np.deg2rad(la)); G = {n: np.load(O / f"grid_{n}.npz") for n in ("gfs", "ifs", "aifs", "gem", "ens", "gefs") if gs.get(n, {}).get("ok") and (O / f"grid_{n}.npz").exists()}; DET = [n for n in ("ifs", "aifs", "gfs", "gem") if n in G]; MAP = [n for n in ("ifs", "gfs", "gem") if n in G]
if not MAP: sys.exit("no model grids: ECMWF, GFS and GEM all failed")
for n in ("gfs", "ifs", "aifs", "gem", "ens", "gefs"):
    if n not in G: P["missing"]["grid " + n] = gs.get(n, {}).get("why", "no file")
pt = np.array(gm["points"]); RP = np.array([[(d.get("precipitation_sum_" + m) or [None])[0] for m in M] for d in gm["data"]], float); SUB = []
for r in g.itertuples():
    k = contains_xy(r.geometry, lo, la); q = contains_xy(r.geometry, pt[:, 1], pt[:, 0]); d = {"id": r.SUBDIV, "name": NICE.get(r.SUBDIV, r.SUBDIV), "warn": sorted(warn[r.SUBDIV], key=lambda x: -x[1]), "cover": cov[r.SUBDIV], "n": int(q.sum())}
    if q.sum(): w = np.cos(np.deg2rad(pt[q, 0])); d["rain"] = [r1(np.average(RP[q, j], weights=w)) for j in range(len(M))]
    if k.sum() > 2:
        d["raw"] = {n: r1(np.average(G[n]["total"][k], weights=wt[k])) for n in DET}; d["rawmax"] = {n: r1(G[n]["total"][k].max(), 0) for n in DET}; t_ = G["ifs"]["total"][k].sum() if "ifs" in G and "snow" in G["ifs"] else 0; d["snow"] = r1(100 * min(1, G["ifs"]["snow"][k].sum() / t_), 0) if t_ / k.sum() > .5 else None
        for n in [n for n in ("ens", "gefs") if n in G]: z = G[n]["total"][:, k]; a = np.average(z, axis=1, weights=wt[k]); d[n] = {"p64": r1((z.max(1) >= 64.5).mean() * 100, 0), "p115": r1((z.max(1) >= 115.6).mean() * 100, 0), "med": r1(np.median(a)), "lo": r1(np.percentile(a, 10)), "hi": r1(np.percentile(a, 90))}
    ge = r.geometry.simplify(.025).buffer(0); parts = [p for p in (ge.geoms if ge.geom_type == "MultiPolygon" else [ge]) if p.area > .004 or r.SUBDIV in ("Lakshdweep", "Andaman & Nicobar Islands")]
    d["geo"] = [[[round(x, 2), round(y, 2)] for x, y in p.exterior.coords] for p in parts]; SUB.append(d)
land = g[~g.SUBDIV.isin(["Lakshdweep", "Andaman & Nicobar Islands"])].buffer(.02).union_all().buffer(-.02).simplify(.025); P["land"] = [[[round(x, 2), round(y, 2)] for x, y in p.exterior.coords] for p in (land.geoms if land.geom_type == "MultiPolygon" else [land]) if p.area > .01]
P["sub"] = SUB; P["ens_n"] = [int(G[n]["total"].shape[0]) if n in G else None for n in ("ens", "gefs")]
# ---- cities ----
sy = list(L("raw/synop_min.json").values()) if (O / "raw/synop_min.json").exists() else []  # 03:00 UTC readings of the day before
CT, E = [], []; pts_ = gpd.GeoSeries(gpd.points_from_xy([w["lon"] for w in C["cities"]], [w["lat"] for w in C["cities"]])); home = [g.SUBDIV.iloc[int(np.argmin(g.distance(q).values))] for q in pts_]; tc = G["ifs"]["tcc"][:3].mean(0) * 100 if "ifs" in G and "tcc" in G["ifs"] else None  # cloud at 23:30, 02:30 and 05:30 IST
for w, d, a in zip(C["cities"], C["data"], air):
    dd, hh = d["daily"], d["hourly"]; A = lambda v, i: np.array([(dd[f"{v}_{m}"][i] if dd[f"{v}_{m}"][i] is not None else np.nan) for m in M], float)
    T = np.array([[np.nan if x is None else x for x in hh["temperature_2m_" + m][24:48]] for m in M], float); vis = [x for x in hh.get("visibility_gfs_global", [])[24:48] if x is not None]
    b = min(sy, key=lambda s: (float(s["latitude1"]) - w["lat"]) ** 2 + (float(s["longitude1"]) - w["lon"]) ** 2, default=None); km = np.hypot(float(b["latitude1"]) - w["lat"], (float(b["longitude1"]) - w["lon"]) * .9) * 111 if b else 999; pm = np.array([np.nan if x is None else x for x in a["hourly"]["pm2_5"][24:48]], float)
    bad = w["tmin"] is None or w["tmax"] is None or (w["tmin"] == 0 and w["tmax"] == 0); mn, mx = A("temperature_2m_min", 1), A("temperature_2m_max", 1); rn = A("precipitation_sum", 1)
    x = {"name": {"New Delhi (SFD)": "Delhi (Safdarjung)", "New Delhi (Palam)": "Delhi (Palam)", "Bangalore": "Bengaluru", "Mysore": "Mysuru", "Bhubaneshwar": "Bhubaneswar", "Hissar": "Hisar", "Mangalore": "Mangaluru", "Nasik": "Nashik", "Aizwal": "Aizawl"}.get(w["name"], w["name"]), "sub": home[len(CT)], "cloud": None if tc is None else r1(tc[int(round((w["lat"] - 5) * 4)), int(round((w["lon"] - 66) * 4))], 0), "lat": round(w["lat"], 2), "lon": round(w["lon"], 2), "elev": d["elevation"], "min": [r1(v) for v in mn], "max": [r1(v) for v in mx], "rain": [r1(v) for v in rn], "minm": r1(np.nanmedian(mn)), "maxm": r1(np.nanmedian(mx)), "min0": r1(np.nanmedian(A("temperature_2m_min", 0))), "max0": r1(np.nanmedian(A("temperature_2m_max", 0))),
         "t": [[r1(v) for v in np.nanmin(T, 0)], [r1(v) for v in np.nanmedian(T, 0)], [r1(v) for v in np.nanmax(T, 0)]], "pm": [r1(v, 0) for v in pm], "pmm": r1(np.nanmean(pm), 0), "gfsvis": min(vis) if vis else None, "norm": [w["norm_min"], w["norm_max"]], "imd": None if bad else [w["tmin"], w["tmax"], w["wx"], w["issued"][:10]], "obs": [b["min"], b["visibility"], b["station"]] if km < 20 else None}
    CT.append(x)
    if km < 20: E.append([x["name"], d["elevation"], b["min"]] + list(A("temperature_2m_min", 0)))
P["cities"] = CT; P["check"] = None
if len(E) >= 10: e = pd.DataFrame(E, columns=["city", "elev", "obs"] + M); err = e[M].sub(e.obs, axis=0); P["check"] = {"n": len(e), "mae": {NAME[m]: r1(err[m].abs().mean(), 2) for m in M}, "bias": {NAME[m]: r1(err[m].mean(), 2) for m in M}, "med_mae": r1((e[M].median(axis=1) - e.obs).abs().mean(), 2), "med_bias": r1((e[M].median(axis=1) - e.obs).mean(), 2)}
# ---- airports, alerts, Delhi air ----
vis = {}
for k, v in off["taf"].items():
    c = min(CT, key=lambda c: (c["lat"] - v["lat"]) ** 2 + (c["lon"] - v["lon"]) ** 2); m = off["metar_min"].get(k); vis[k] = {"name": v["name"], "issued": v["issued"], "taf": v["vis"], "fog": v["fg"], "raw": v["raw"], "obs": m[:2] if m else None, "gfs": c["gfsvis"] if np.hypot(c["lat"] - v["lat"], c["lon"] - v["lon"]) < .5 else None, "lat": v["lat"], "lon": v["lon"]}
    vis[k]["rows"], vis[k]["end"], bad = AP.decode(v["raw"], DAY); inday = [r["vis"] for r in vis[k]["rows"] if r.get("vis")]; vis[k]["taf"] = min(inday) if inday else v["vis"]; vis[k]["fog"] = any("FG" in x for r in vis[k]["rows"] for x in r.get("wx") or [])  # only the hours inside the day
    if bad: print("airport forecast parts not read", k, bad)
P["airports"] = vis; P["alerts"] = off["alerts"]; ist = lambda ms: dt.datetime.utcfromtimestamp(ms / 1000) + dt.timedelta(hours=5.5)
D = [(ist(t), v) for t, v in (off["iitm_delhi"] or {}).get("pm25", [])]; D = [[t.hour + t.minute / 60, r1(v, 0)] for t, v in D if t.date() == DAY.date() and v is not None]; P["iitm"] = {"base": off["iitm_delhi"]["base"], "pm": D} if len(D) >= 12 else None; P["wmo_issued"] = [w["issued"] for w in C["cities"] if w.get("tmin") is not None]; P["synop"] = len(sy)
# ---- animation layers, one byte a cell ----
B, layers = [], {}
def put(n, a, f):
    q = np.clip(np.round(f(np.nan_to_num(a, nan=0))), 0, 255).astype("u1"); layers[n] = {"o": sum(len(x) for x in B), "s": list(q.shape)}; B.append(q.tobytes())
sq = lambda a: np.sqrt(np.clip(a, 0, None)) * 20
for n in MAP: put("rain_" + n, G[n]["rain"], sq); put("t_" + n, G[n]["t2"], lambda a: (a + 45) * 2.5); put("u_" + n, G[n]["u10"], lambda a: (a + 32) * 4); put("v_" + n, G[n]["v10"], lambda a: (a + 32) * 4)
for n in DET: put("tot_" + n, G[n]["total"], sq)
ap = np.array(gair["points"]); av = np.array([[np.nan if x is None else x for x in d["pm2_5"]] for d in gair["data"]], float); gy, gx = np.mgrid[6:38, 67:99]
put("pm", np.stack([griddata(ap, av[:, h], (gy, gx), "nearest") for h in range(24)]), lambda a: np.sqrt(np.clip(a, 0, None)) * 8)
P["layers"] = layers; P["bin"] = base64.b64encode(gzip.compress(b"".join(B), 9)).decode()
import chart_facts, words; P["charts"] = chart_facts.facts(O, g); words.write(P)
(O / "page.json").write_text(json.dumps(P, ensure_ascii=False, separators=(",", ":")), "utf8")
pd.DataFrame([[s["name"], s["cover"], "; ".join(w[0] for w in s["warn"])] + (s.get("rain") or [None] * len(M)) + [s.get("ens", {}).get("p64"), s.get("gefs", {}).get("p64")] for s in SUB], columns=["subdivision", "imd_rain_coverage", "imd_warnings"] + [f"rain_mm_{NAME[m]}" for m in M] + ["chance_64mm_ecmwf_ens", "chance_64mm_gefs"]).to_csv(O / "subdivisions.csv", index=False)
pd.DataFrame([[c["name"], c["lat"], c["lon"], c["obs"] and c["obs"][0], c["min0"], c["minm"], np.nanmin(np.array(c["min"], float)), np.nanmax(np.array(c["min"], float)), c["maxm"], np.nanmin(np.array(c["max"], float)), np.nanmax(np.array(c["max"], float)), c["norm"][0], c["norm"][1], c["pmm"]] for c in CT], columns=["city", "lat", "lon", "observed_min_today", "model_min_today", "min_median", "min_lowest", "min_highest", "max_median", "max_lowest", "max_highest", "december_mean_min", "december_mean_max", "pm25_cams"]).to_csv(O / "cities.csv", index=False)
print("bytes", (O / "page.json").stat().st_size, "unread", unk, "IITM", P["iitm"], "check", P["check"])
for s in SUB:
    if s["warn"] or max([x or 0 for x in s.get("rain") or [0]]) >= 1: print(s["name"], s["cover"], s["n"], [w[0] for w in s["warn"]], "| rain", s.get("rain"), s.get("ens"), s.get("gefs"), s.get("rawmax"))
print({k: (v["name"], v["obs"], v["taf"], v["gfs"]) for k, v in vis.items()})
