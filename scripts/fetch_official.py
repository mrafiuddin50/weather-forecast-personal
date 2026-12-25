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
# The service gives each airport's newest forecast only. Indian airports issue 30-hour forecasts about every 6 hours and 9-hour ones in between, so the ones in force 3 and 6 hours ago are fetched too.
TAFS = {f"taf_{h}h.json": SRC["taf.json"] + f"&date={dt.datetime.utcnow() - dt.timedelta(hours=h):%Y%m%d_%H%M}" for h in (3, 6)}; SRC |= TAFS
def get(k, url=None):
    for n in range(2 if k == "bulletin.pdf" else 3):
        try:
            r = S.get(url or SRC[k], timeout=(12, 50)); r.raise_for_status(); (RAW / k).write_bytes(r.content); return k, len(r.content)
        except Exception as e: err = repr(e)[:160]; time.sleep(2)
    return k, err
def bulletin_from_page():  # IMD's bulletin page links to the same PDF on another IMD address
    p = "https://mausam.imd.gov.in/responsive/all_india_forcast_bulletin.php"; k, n = get("bulletin.html", p)
    if not isinstance(n, int): return n
    m = re.search(r'href=["\'](?:\.\./)?/?(backend/assets/aiwfb_pdf/[\w-]+\.pdf)', (RAW / k).read_text("utf8", "ignore")); return get("bulletin.pdf", "https://mausam.imd.gov.in/" + m[1])[1] if m else "no link to the bulletin on IMD's page"
st = {}
with cf.ThreadPoolExecutor(12) as p:
    for k, r in p.map(get, SRC): st[k] = {"ok": isinstance(r, int), "note": r}
if not st["bulletin.pdf"]["ok"]: n = bulletin_from_page(); st["bulletin.pdf"] = {"ok": isinstance(n, int), "note": n if isinstance(n, int) else f"{st['bulletin.pdf']['note']}; second address: {n}"}; print("bulletin from IMD's page:", n)
J = lambda k: json.loads((RAW / k).read_text("utf8")); R = {}
miss = {}; TH = r"(?:st|nd|rd|th)"
def part(name, f, other=None):
    try: return f()
    except Exception as e: miss[name] = repr(e)[:200]; print("NOT READ:", name, miss[name], flush=True); return other
def last(n):  # the same file from the newest other day
    c = [q for q in OUT.parent.glob("*/" + n) if q.parent != OUT]; return max(c, key=lambda q: q.stat().st_mtime) if c else None
# IMD bulletin: issue time, the section for the day, and rain coverage by subdivision
def bulletin():
    for a, b in (("-layout", "bulletin.txt"), ("-raw", "bulletin_raw.txt")): subprocess.run(["pdftotext", a, RAW / "bulletin.pdf", RAW / b], check=True)
    one = re.sub(r"\s+", " ", (RAW / "bulletin_raw.txt").read_text("utf8"))
    m = re.search(r"Date: ?(.{6,30}?) Time of Issue: ?(\d{3,4}) ?hours", one); d = re.search(r"(\d+)\w* (\w+) (\d{4})", m[1]); issued = dt.datetime.strptime(" ".join(d.groups()) + m[2].zfill(4), "%d %B %Y%H%M")
    n = (DAY.date() - issued.date()).days + 1; sec = re.search(rf"{DAY.day}{TH} {DAY:%B} \(Day {n}\)(.*?)(?=\d+{TH} \w+ \(Day {n+1}\)|7 Days Rainfall)", one)
    if not sec: raise ValueError(f"bulletin of {issued} has no section for {DAY:%d %B}")
    items = [re.sub(r"\s+", " ", x).strip(" .") for x in re.split(r"[❖•▪]|\uf076", sec[1]) if len(x.strip()) > 12]
    def cover():
        tab = one[one.index("Day6 Day7") if "Day6 Day7" in one else one.index("7 Days Rainfall Forecast"):]; tab = tab[:tab.index("Impact expected due to")] if "Impact expected due to" in tab else tab
        return {k.strip(): v.split()[n - 1] for k, v in re.findall(r"([A-Z][A-Z&, ]+?) ((?:(?:DRY|ISOL|SCT|FWS|WS) ?){7})", tab)}
    deg = lambda x: re.sub(r"(\d)0C\b", r"\1 °C", re.sub(r"(\d)-(\d+0C)", "\\1\u2013\\2", x)).strip(" .") + "."
    temp = [deg(re.sub(r"\s*(?:Fisherm[ae]n|Heavy|Main).{0,30}:\s*$", "", x)) for x in re.findall(r"❖ ((?:Gradual|No significant|Rise|Fall)[^❖]*?temperature[^❖]*)", one)[:8]]
    def analysis(): return [x.strip() for x in re.split("❖", re.search(rf"Meteorological Analysis(.*?)\d+{TH} \w+ \(Day 1\)", one)[1])[1:9]]
    return {"issued": issued.strftime("%Y-%m-%dT%H:%M"), "day": n, "items": items, "cover": part("IMD rain table", cover, {}), "temperature": temp}, part("IMD analysis", analysis, [])
R["imd"], R["analysis"] = part("IMD bulletin", bulletin, ({"issued": None, "day": None, "items": [], "cover": {}, "temperature": []}, []))
# IMD's regional warning map holds the same warnings as the bulletin, as number codes. Compared on 25 December 2026 for three days and 36 regions: 105 of 108 had the
# same kinds of warning, and column Day_1 was 25 December although "Date" said the 24th (midnight in India is the evening before in UTC). Used only when the bulletin cannot be read.
def warning_map():
    q = [x["properties"] for x in J("subdiv.json")["features"]]; first = dt.datetime.strptime(max(x["Date"] for x in q)[:10], "%Y-%m-%d") + dt.timedelta(days=1)
    n = (DAY - first).days + 1; age = ((dt.datetime.utcnow() + dt.timedelta(hours=5.5)).date() - first.date()).days
    if not 0 <= age <= 1 or not 1 <= n <= 7: raise ValueError(f"the map starts on {first:%d %B}, {age} days ago")
    return {"issued": f"{first:%Y-%m-%d}T08:00", "day": n, "items": [], "cover": {}, "temperature": [], "by": "map", "codes": {x["SUBDIV"]: [c.strip() for c in (x[f"Day_{n}"] or "1").split(",") if c.strip()] for x in q}}
if not R["imd"]["issued"]: R["imd"] = part("IMD regional warning map", warning_map) or R["imd"]
# region shapes do not change, so an earlier day's will do
g = part("IMD region shapes", lambda: J("subdiv.json")) or json.loads(last("subdivisions.geojson").read_text()); (OUT / "subdivisions.geojson").write_text(json.dumps(g)); R["subdiv_layer_date"] = max(f["properties"]["updat"] for f in g["features"])
def stations():
    f = RAW / "synop_min.json"; d = json.loads(f.read_text("utf8")) if f.exists() else {}; prev = f"{DAY - dt.timedelta(days=1):%Y-%m-%d}Z"
    try:
        for p in (x["properties"] for x in J("synop.json")["features"]):
            if p["dat"] == prev and p["utc"] == 3 and p["min"] is not None and p["latitude1"]: d.setdefault(str(p["station_id"]), p)
    finally: f.write_text(json.dumps(d), "utf8")
    return len(d)
R["synop_n"] = part("IMD station readings", stations, 0)
def district():
    d = [f["properties"]["Date"] for f in J("district.json")["features"]]; return max(set(d), key=d.count)
R["district_date"] = part("IMD district warnings", district)
P = lambda s: dt.datetime.strptime(re.sub(r" IST", "", s), "%a %b %d %H:%M:%S %Y")
R["alerts"] = part("NDMA alerts", lambda: [{k: a[k] for k in ("severity", "disaster_type", "area_description", "warning_message", "centroid", "alert_source", "severity_color")} | {"from": P(a["effective_start_time"]).isoformat(), "to": P(a["effective_end_time"]).isoformat()} for a in J("sachet.json") if P(a["effective_start_time"]) < DAY + dt.timedelta(days=1) and P(a["effective_end_time"]) > DAY])
# WMO: the city forecasts IMD submits, and monthly averages
f_ = lambda x: float(x) if x not in (None, "", "N/A") else None
def city(l):
    for _ in range(3):
        try: return S.get(f"https://worldweather.wmo.int/en/json/{l[2]}_en.json", timeout=40).json()["city"]
        except Exception: time.sleep(1)
def wmo():
    I = [l.replace('"', "").strip().split(";") for l in (RAW / "wmo_list.txt").read_text("utf8").splitlines() if l.startswith(('India;', '"India"'))]; W = []
    with cf.ThreadPoolExecutor(12) as p: C = [c for c in p.map(city, I) if c]
    (RAW / "wmo.json").write_text(json.dumps(C))
    for c in C:
        day = next((q for q in (c.get("forecast") or {}).get("forecastDay", []) if q["forecastDate"] == f"{DAY:%Y-%m-%d}"), None); cl = next((q for q in (c.get("climate") or {}).get("climateMonth") or [] if q["month"] == DAY.month), {})
        W.append({"name": c["cityName"], "id": c["cityId"], "lat": float(c["cityLatitude"]), "lon": float(c["cityLongitude"]), "issued": (c.get("forecast") or {}).get("issueDate"), "tmin": f_(day["minTemp"]) if day else None, "tmax": f_(day["maxTemp"]) if day else None, "wx": day["weather"] if day else None, "norm_min": f_(cl.get("minTemp")), "norm_max": f_(cl.get("maxTemp")), "norm_years": [c.get("climate", {}).get("datab"), c.get("climate", {}).get("datae")]})
    if len(W) < 60: raise ValueError(f"only {len(W)} cities")
    return W
def old_cities():  # places only; averages too when the month is the same
    q = last("official.json"); same = q.parent.name[4:6] == f"{DAY:%m}"; return [w | {"issued": None, "tmin": None, "tmax": None, "wx": None} | ({} if same else {"norm_min": None, "norm_max": None}) for w in json.loads(q.read_text("utf8"))["wmo"]]
R["wmo"] = W = part("WMO city forecasts", wmo) or old_cities()
# airports: worst visibility in the forecast; lowest visibility reported in the past 14 hours
IN = ("VA", "VE", "VI", "VO")
def taf():
    A = {}; X = J("taf.json"); full = DAY + dt.timedelta(hours=18, minutes=30)
    for k in TAFS: X += part("earlier airport forecasts", lambda: J(k), [])
    reach = lambda x: (min(dt.datetime.utcfromtimestamp(x["validTimeTo"]), full), x["issueTime"])  # furthest into the day, then newest; the loop below keeps the last one of each airport
    for x in sorted(X, key=reach):
        end = dt.datetime.utcfromtimestamp(x["validTimeTo"])
        if not x["icaoId"].startswith(IN) or end < DAY + dt.timedelta(hours=4): continue
        raw = x["rawTAF"]; v = [int(q) for q in re.findall(r"(?:^| )(\d{4})(?= |$)(?!Z)", re.sub(r"\d{4}/\d{4}", "", raw))]
        A[x["icaoId"]] = {"name": x["name"], "lat": x["lat"], "lon": x["lon"], "issued": x["issueTime"], "valid_to": end.isoformat(), "vis": min([10000 if q == 9999 else q for q in v], default=10000), "raw": raw, "fg": bool(re.search(r"\b(MI|BC|PR|\+|-)?(FZ)?FG\b", raw))}
    return A
def metar():
    obs = {}
    for x in J("metar.json"):
        q = re.search(r" (\d{4})(?:NDV)?(?= )(?!Z)", re.sub(r"\d{6}Z", "", x["rawOb"]))
        if q and x["icaoId"].startswith(IN): obs.setdefault(x["icaoId"], []).append((int(q[1]), x["reportTime"], x["name"], x["lat"], x["lon"]))
    return {k: min(v) for k, v in obs.items()}
R["taf"] = A = part("airport forecasts", taf, {}); R["metar_min"] = part("airport reports", metar, {})
def iitm():
    s = (RAW / "iitm_delhi.html").read_text("utf8", "ignore"); i = s.index("DATA"); i = s.index("{", i); D, _ = json.JSONDecoder().raw_decode(s[i:]); return {"base": re.sub(r"<[^>]+>", " ", re.search(r"based on\s*([^<]*(?:<[^>]+>[^<]*)?)", s)[1]).strip(), "pm25": D["fc25"]}
def jtwc():
    s = (RAW / "jtwc.txt").read_text("utf8", "ignore"); north = re.search(r"1\. NORTH INDIAN OCEAN.*?(?=\n2\. )", s, re.S)[0]; h = re.search(r"PGTW (\d\d)(\d\d)(\d\d)", s)
    return {"cyclone": "TROPICAL CYCLONE SUMMARY: NONE" not in north, "disturbance": "TROPICAL DISTURBANCE SUMMARY: NONE" not in north, "day": int(h[1]), "hour": int(h[2]), "text": north}
R["iitm_delhi"] = part("IITM Delhi air quality", iitm); R["jtwc"] = part("JTWC", jtwc); R["status"] = st; R["missing"] = miss; R["fetched"] = dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")
(OUT / "official.json").write_text(json.dumps(R, ensure_ascii=False, indent=1), "utf8")
if __name__ == "__main__":
    print({k: v["note"] for k, v in st.items() if not v["ok"]} or "all files fetched"); print("bulletin", R["imd"]["issued"], "day", R["imd"]["day"], len(R["imd"]["items"]), "warning lines,", len(R["imd"]["cover"]), "regions in the rain table"); print("alerts", R["alerts"] and len(R["alerts"]), "cities", len(W), "with IMD forecast", sum(w["tmin"] is not None for w in W), "airports", len(A), "missing", list(miss))
