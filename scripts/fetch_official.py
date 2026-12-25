"""Official Indian forecasts and warnings for one day: IMD bulletin and warning areas, NDMA alerts, WMO city forecasts, airport forecasts, IITM Delhi air quality, JTWC.
usage: fetch_official.py 20261226   -> data/<day>/official.json, subdivisions.geojson, raw/"""
import sys, json, re, time, pathlib, subprocess, datetime as dt, concurrent.futures as cf, requests
DAY = dt.datetime.strptime(sys.argv[1], "%Y%m%d"); OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / sys.argv[1]; RAW = OUT / "raw"; RAW.mkdir(parents=True, exist_ok=True)
S = requests.Session(); S.headers["User-Agent"] = "Mozilla/5.0 (forecast research client)"
WFS = "https://reactjs.imd.gov.in/geoserver/ows?service=WFS&version=1.1.0&request=GetFeature&srsname=EPSG:4326&outputFormat=application/json&maxFeatures=3000&typename=imd:"
SRC = {"bulletin.pdf": "https://city.imd.gov.in/mausam_admin/api/v1/latest/nwfc/aiwfb", "subdiv.json": WFS + "subdiv_warnings_now", "synop.json": WFS + "synop_data_layer", "imd_metar.json": WFS + "metar_data_layer",
       "district.json": WFS + "district_warnings_india&propertyName=Date,District", "sachet.json": "https://sachet.ndma.gov.in/cap_public_website/FetchAllAlertDetails", "taf.json": "https://aviationweather.gov/api/data/taf?bbox=6,68,37,98&format=json",
       "metar.json": "https://aviationweather.gov/api/data/metar?bbox=6,68,37,98&format=json&hours=14", "iitm_delhi.html": "https://ews.tropmet.res.in/10_days_forecast.php", "jtwc.txt": "https://www.metoc.navy.mil/jtwc/products/abioweb.txt",
       "wmo_list.txt": "https://worldweather.wmo.int/en/json/full_city_list.txt"}
def get(k, url=None):
    for n in range(3):
        try:
            r = S.get(url or SRC[k], timeout=50); r.raise_for_status(); (RAW / k).write_bytes(r.content); return k, len(r.content)
        except Exception as e: err = repr(e)[:160]; time.sleep(2)
    return k, err
st = {}
with cf.ThreadPoolExecutor(12) as p:
    for k, r in p.map(get, SRC): st[k] = {"ok": isinstance(r, int), "note": r}
J = lambda k: json.loads((RAW / k).read_text("utf8")); R = {}
# IMD bulletin: issue time, the section for the day, and rain coverage by subdivision
subprocess.run(["pdftotext", "-layout", RAW / "bulletin.pdf", RAW / "bulletin.txt"], check=True); subprocess.run(["pdftotext", "-raw", RAW / "bulletin.pdf", RAW / "bulletin_raw.txt"], check=True)
t = (RAW / "bulletin_raw.txt").read_text("utf8"); one = re.sub(r"\s+", " ", t)
m = re.search(r"Date: ?(.{6,30}?) Time of Issue: ?(\d{3,4}) ?hours", one); d = re.search(r"(\d+)\w* (\w+) (\d{4})", m[1]); issued = dt.datetime.strptime(" ".join(d.groups()) + m[2].zfill(4), "%d %B %Y%H%M")
n = (DAY.date() - issued.date()).days + 1
sec = re.search(rf"{DAY.day}\w\w {DAY:%B} \(Day {n}\)(.*?)(?=\d+\w\w \w+ \(Day {n+1}\)|7 Days Rainfall)", one)[1]
items = [re.sub(r"\s+", " ", x).strip(" .") for x in re.split(r"[❖•▪]|\uf076", sec) if len(x.strip()) > 12]
tab = one[one.index("Day6 Day7") if "Day6 Day7" in one else one.index("7 Days Rainfall Forecast"):one.index("Impact expected due to")]
cover = {k.strip(): v.split() for k, v in re.findall(r"([A-Z][A-Z&, ]+?) ((?:(?:DRY|ISOL|SCT|FWS|WS) ?){7})", tab)}
R["imd"] = {"issued": issued.strftime("%Y-%m-%dT%H:%M"), "day": n, "items": items, "cover": {k: v[n - 1] for k, v in cover.items()}, "temperature": re.findall(r"❖ ((?:Gradual|No significant)[^❖]*?temperature[^❖]*)", one)[:8]}
R["analysis"] = [x.strip() for x in re.split("❖", re.search(r"Meteorological Analysis(.*?)25th|Meteorological Analysis(.*?)\(Day 1\)", one)[0])[1:9]]
g = J("subdiv.json"); (OUT / "subdivisions.geojson").write_text(json.dumps(g)); R["subdiv_layer_date"] = max(f["properties"]["updat"] for f in g["features"])
R["district_layer_dates"] = sorted({f["properties"]["Date"] for f in J("district.json")["features"]})[-3:] if st["district.json"]["ok"] else None
P = lambda s: dt.datetime.strptime(re.sub(r" IST", "", s), "%a %b %d %H:%M:%S %Y")
R["alerts"] = [{k: a[k] for k in ("severity", "disaster_type", "area_description", "warning_message", "centroid", "alert_source", "severity_color")} | {"from": P(a["effective_start_time"]).isoformat(), "to": P(a["effective_end_time"]).isoformat()} for a in J("sachet.json") if P(a["effective_start_time"]) < DAY + dt.timedelta(days=1) and P(a["effective_end_time"]) > DAY]
# WMO: the city forecasts IMD submits
I = [l.replace('"', "").strip().split(";") for l in (RAW / "wmo_list.txt").read_text("utf8").splitlines() if l.startswith(('India;', '"India"'))]
def city(l):
    for _ in range(3):
        try: return S.get(f"https://worldweather.wmo.int/en/json/{l[2]}_en.json", timeout=40).json()["city"]
        except Exception: time.sleep(1)
with cf.ThreadPoolExecutor(12) as p: C = [c for c in p.map(city, I) if c]
(RAW / "wmo.json").write_text(json.dumps(C)); W = []
f_ = lambda x: float(x) if x not in (None, "", "N/A") else None
for c in C:
    day = next((q for q in (c.get("forecast") or {}).get("forecastDay", []) if q["forecastDate"] == f"{DAY:%Y-%m-%d}"), None); cl = next((q for q in (c.get("climate") or {}).get("climateMonth") or [] if q["month"] == DAY.month), {})
    W.append({"name": c["cityName"], "id": c["cityId"], "lat": float(c["cityLatitude"]), "lon": float(c["cityLongitude"]), "issued": (c.get("forecast") or {}).get("issueDate"), "tmin": f_(day["minTemp"]) if day else None, "tmax": f_(day["maxTemp"]) if day else None, "wx": day["weather"] if day else None, "norm_min": f_(cl.get("minTemp")), "norm_max": f_(cl.get("maxTemp")), "norm_years": [c.get("climate", {}).get("datab"), c.get("climate", {}).get("datae")]})
R["wmo"] = W
# airports: worst visibility in the forecast and the hours it holds; lowest visibility seen last night
IN = ("VA", "VE", "VI", "VO"); A = {}
for x in J("taf.json"):
    if not x["icaoId"].startswith(IN): continue
    raw = x["rawTAF"]; v = re.findall(r"(?:^| )(\d{4})(?= |$)(?!Z)", re.sub(r"\d{4}/\d{4}", "", raw)); end = dt.datetime.utcfromtimestamp(x["validTimeTo"])
    if end < DAY + dt.timedelta(hours=4): continue
    A[x["icaoId"]] = {"name": x["name"], "lat": x["lat"], "lon": x["lon"], "issued": x["issueTime"], "valid_to": end.isoformat(), "vis": min(int(q) for q in v), "raw": raw, "fg": bool(re.search(r"\b(MI|BC|PR|\+|-)?(FZ)?FG\b", raw))}
obs = {}
for x in J("metar.json"):
    q = re.search(r" (\d{4})(?:NDV)?(?= )(?!Z)", re.sub(r"\d{6}Z", "", x["rawOb"])); 
    if q and x["icaoId"].startswith(IN): obs.setdefault(x["icaoId"], []).append((int(q[1]), x["reportTime"], x["name"], x["lat"], x["lon"]))
R["taf"] = A; R["metar_min"] = {k: min(v) for k, v in obs.items()}; R["metar_n"] = {k: len(v) for k, v in obs.items()}
s = (RAW / "iitm_delhi.html").read_text("utf8", "ignore"); i = s.index("DATA"); i = s.index("{", i); D, _ = json.JSONDecoder().raw_decode(s[i:]); R["iitm_delhi"] = {"base": re.sub(r"<[^>]+>", " ", re.search(r"based on\s*([^<]*(?:<[^>]+>[^<]*)?)", s)[1]).strip(), "pm25": D["fc25"], "keys": list(D)}
R["jtwc"] = (RAW / "jtwc.txt").read_text("utf8", "ignore"); R["status"] = st; R["fetched"] = dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")
(OUT / "official.json").write_text(json.dumps(R, ensure_ascii=False, indent=1), "utf8")
if __name__ == "__main__":
    print(st); print(json.dumps(R["imd"], ensure_ascii=False, indent=0)); print("ANALYSIS", R["analysis"][:7]); print(len(R["alerts"]), [a["area_description"] + "|" + a["disaster_type"] for a in R["alerts"]])
    print(len(W), sum(w["tmin"] is not None for w in W), sum(w["norm_min"] is not None for w in W)); print({k: (v["vis"], v["fg"]) for k, v in A.items()}); print({k: v[:2] for k, v in R["metar_min"].items()}, R["metar_n"]); print(R["iitm_delhi"]["base"], R["iitm_delhi"]["keys"], D["fc25"][-1], R["district_layer_dates"], R["subdiv_layer_date"])
