"""Write every heading and sentence on the page from the data, for any day.
write(P) adds P["text"] (slots in page.src.html), P["sources"] (the source table) and P["focus"] (which regions and cities the charts show).
Rules: each sentence rests on a number or an IMD line in the data; causes are named only when IMD names them; a missing source is stated, never filled in.
usage on its own: words.py page.json   (rewrites the text in that file and prints it)"""
import re, math, datetime as dt
MON = "January February March April May June July August September October November December".split()
NUM = "no one two three four five six seven eight nine ten".split()
IST = dt.timedelta(hours=5.5)
ZONE = {"north-west India": ["Jammu and Kashmir and Ladakh", "Himachal Pradesh", "Uttarakhand", "Punjab", "Haryana, Chd & Delhi", "West Uttar Pradesh", "East Uttar Pradesh", "West Rajasthan", "East Rajasthan"],
        "central India": ["West Madhya Pradesh", "East Madhya Pradesh", "Vidarbha", "Chattisgarh"], "eastern India": ["Bihar", "Jharkhand", "Odisha", "Gangetic West Bengal", "S.H. West Bengal & Sikkim"],
        "the north-east": ["Arunachal Pradesh", "Assam & Meghalaya", "N. M. M. & T."], "western India": ["Gujarat Region", "Saurashtra & Kutch", "Konkan & Goa", "Madhya Maharashtra", "Marathwada"],
        "southern India": ["Coastal Andhra Pradesh", "Telangana", "Rayalaseema", "Tamilnadu & Puducherry", "Coastal Karnataka", "Costal Karnataka", "North Interior Karnataka", "South Interior Karnataka", "Kerala"], "the islands": ["Lakshdweep", "Andaman & Nicobar Islands"]}
OF = {s: z for z, L in ZONE.items() for s in L}
SHORT = {"Jammu and Kashmir and Ladakh": "Jammu & Kashmir", "Haryana, Chd & Delhi": "Haryana and Delhi", "S.H. West Bengal & Sikkim": "north Bengal and Sikkim", "N. M. M. & T.": "Nagaland to Tripura"}
COVER = {"DRY": "dry weather", "ISOL": "rain at isolated places", "SCT": "rain at some places", "FWS": "rain at many places", "WS": "rain at most places"}
NORTH = ["Amritsar", "Ludhiana", "Chandigarh", "Hisar", "Delhi (Palam)", "Dehradun", "Bareilly", "Jaipur", "Jodhpur", "Bikaner", "Lucknow", "Kanpur", "Varanasi", "Gorakhpur", "Patna"]
APN = {"VIDP": "Delhi", "VEPT": "Patna", "VECC": "Kolkata", "VOHS": "Hyderabad", "VEIM": "Imphal", "VEGT": "Guwahati", "VEBS": "Bhubaneswar", "VERC": "Ranchi", "VOVZ": "Visakhapatnam", "VOBL": "Bengaluru", "VOML": "Mangaluru", "VOCI": "Kochi", "VANP": "Nagpur", "VOTR": "Tiruchirappalli", "VOMM": "Chennai", "VABB": "Mumbai", "VAAH": "Ahmedabad", "VILK": "Lucknow", "VIJP": "Jaipur", "VIAR": "Amritsar", "VISR": "Srinagar", "VIJU": "Jammu", "VOTV": "Thiruvananthapuram", "VOCB": "Coimbatore", "VOMD": "Madurai", "VEBN": "Varanasi", "VAPO": "Pune", "VOGO": "Goa", "VEAT": "Agartala", "VEBD": "Bagdogra", "VAID": "Indore", "VABP": "Bhopal", "VILH": "Leh"}
lst = lambda a: "".join(a) if len(a) < 2 else ", ".join(a[:-1]) + " and " + a[-1]
def num(n): return NUM[n] if 0 <= n <= 10 else str(n)
cap = lambda s: s[:1].upper() + s[1:]
def n0(x): return f"{math.floor(x + .5):,}".replace("-", "\u2212")
def n1(x): return f"{x:.1f}".replace("-", "\u2212")
def mm(x): return n0(x) if x >= 10 else n1(x)
def med(a):
    a = sorted(x for x in a if x is not None); return None if not a else a[len(a) // 2] if len(a) % 2 else (a[len(a) // 2 - 1] + a[len(a) // 2]) / 2
def hm(h): return f"{int(h) % 24:02d}:{round(h % 1 * 60):02d}"
def dm(d): return f"{d.day} {MON[d.month - 1]}"
def utc(s): return dt.datetime.strptime(s[:16].replace(" ", "T"), "%Y-%m-%dT%H:%M")
def part_of_day(h): return "before dawn" if h < 5.5 else "in the morning" if h < 12 else "in the afternoon" if h < 16.5 else "in the evening"
def places(a, n=4):  # keeps long lists readable
    return lst(a) if len(a) <= n else ", ".join(a[:n - 1]) + f" and {num(len(a) - n + 1)} more"
def side(d): return ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"][round(d / 45) % 8]
HILLS = ("Jammu and Kashmir and Ladakh", "Himachal Pradesh", "Uttarakhand", "S.H. West Bengal & Sikkim", "Arunachal Pradesh")
LN = {"Jammu and Kashmir and Ladakh": "Jammu & Kashmir/Ladakh"}
def reading(e, R, fog, wet, SUB, month):
    """what each of the four panels shows, for one model and one time: surface, 850, 500 and 200 hPa"""
    p, t, winter = e["p"], [], month in (10, 11, 12, 1, 2, 3); n_ = lambda i: SHORT.get(i, SUB[i]["name"])
    t.append(f"Over low ground in India, pressure runs from {p['lo'][0]:.0f} hPa ({n_(p['lo'][1])}) to {p['hi'][0]:.0f} hPa ({n_(p['hi'][1])})."); d = p["north"] - p["south"]
    if d >= 2: t.append("It is higher in the north than in the south" + (", the usual winter pattern." if winter else "."))
    elif d <= -2: t.append("It is lower in the north than in the south" + (", the usual summer pattern, which draws moist sea air inland." if month in (5, 6, 7, 8, 9) else "."))
    else: t.append("North and south differ by less than 2 hPa.")
    a = e["plains"]; slack = a["dp"] <= 5 and a["kmh"] <= 12; t.append(f"Across the plains from Punjab to Bihar it changes by {a['dp']:.0f} hPa and the wind averages {a['kmh']} km/h" + (". Weak pressure differences and light winds let fog form and stay where the air is moist." if slack and fog else "."))
    s, w = max((v["max"], k) for k, v in e["sea"].items()); q = e["sea"][w]
    if s >= 30: t.append(f"The strongest wind at sea is about {s} km/h, over {w}, " + (f"where it blows mainly from the {side(q['from'])}." if q["kmh"] >= .5 * s else "with no single main direction."))
    if e["lowsea"]: x = e["lowsea"]; t.append(f"A low of {x['v']:.0f} hPa sits near {x['lat']:.0f}°N, {x['lon']:.0f}°E.")
    out = [" ".join(t)]
    # 850 hPa: the rainy regions where this level is above ground
    L = [r for r in R if r["med"] >= 2 and r["s"]["id"] in e["w850"]][:2] or [r for r in R if r["s"]["id"] == "Punjab" and "Punjab" in e["w850"]]; t = []
    for r in L:
        i = r["s"]["id"]; v, h = e["w850"][i], e["rh850"][i]; f = v["from"]; lower = "the lower parts of " if i in HILLS else ""; t.append(f"Over {lower}{n_(i)}, humidity averages {h}% and the wind " + (f"blows from the {side(f)} at {v['kmh']} km/h." if v["kmh"] >= 8 else "is light.") + ((" That is moist air moving in, which feeds " + ("rain and snow." if i in HILLS and winter else "rain.")) if h >= 70 and v["kmh"] >= 8 and r["med"] >= 5 else (f" That is fairly dry air at this height, although most models forecast {'rain and snow' if i in HILLS and winter else 'rain'} there." if r["med"] >= 5 else " That is fairly dry air, which limits rain.") if h < 60 else ""))
    out.append(" ".join(t) or "No region with much rain is low enough for this chart to describe."); t = []
    x = e["trough"]
    if x: t.append(f"The lines dip south in a trough near {x['lon']:.0f}°E, about {5 * round(x['depth'] / 5)} m lower than on either side" + (f", with a closed low near {e['low500']['lat']:.0f}°N, {e['low500']['lon']:.0f}°E." if e["low500"] else ".")); t.append("Air usually rises on the eastern side of a trough, and north-west India is on that side." if 52 <= x["lon"] <= 72 else "Air usually rises on its eastern side and sinks on its western side.")
    else: t.append("There is no marked trough over or west of northern India.")
    t.append(f"Over central and southern India the wind at this height averages {e['south500']} km/h."); out.append(" ".join(t)); t = []
    j = e["jet"]; t.append(f"The strongest wind over and near northern India is about {5 * round(j['kt'] / 5)} knots ({10 * round(5 * round(j['kt'] / 5) * .1852)} km/h), near {j['lat']:.0f}°N, {j['lon']:.0f}°E." if j["kt"] >= 60 else "There is no strong jet stream over northern India.")
    if wet and wet["s"]["id"] in e["div200"]:
        v = e["div200"][wet["s"]["id"]]; nm_ = n_(wet["s"]["id"]); t.append(f"Over {nm_} the air spreads apart at this height, which helps draw air up from below." if v >= 1 else f"Over {nm_} the air comes together at this height, which does not help air to rise." if v <= -1 else f"Over {nm_} the air neither spreads apart nor comes together much at this height.")
    out.append(" ".join(t)); return out
def zones(ids):
    c = {}
    for i in ids: c[OF.get(i, "other regions")] = c.get(OF.get(i, "other regions"), 0) + 1
    return sorted(c, key=lambda z: -c[z])

def write(P):
    D = dt.datetime.strptime(P["day"], "%Y-%m-%d"); B = D - dt.timedelta(days=1); got = utc(P["fetched"]) + IST; m = D.month; day, before = dm(D), dm(B); wd = f"{D:%A}"; T = P["text"] = {}; F = P["focus"] = {}
    gotday = "that day" if got.date() == D.date() else dm(got); S = {s["id"]: s for s in P["sub"]}; nm = lambda s: s["name"]; imd = P["imd"]; ok_imd = bool(imd["issued"]); bymap = imd.get("by") == "map"; miss = P.get("missing", {}); nmod = len(P["models"]); tens = num(nmod)
    T["title"] = f"India weather, {day} {D.year}"; T["top"] = f"India weather, {wd} {day} {D.year}"; T["day"] = day; T["describe"] = f"Forecast analysis for India on {day} {D.year} from global weather models, IMD warnings, airport forecasts and air quality models"
    # ---------------- rain ----------------
    R = []
    for s in P["sub"]:
        v = [(x, n) for x, n in zip(s.get("rain") or [], P["models"]) if x is not None]
        if len(v) >= max(3, nmod // 2): R.append({"s": s, "v": v, "lo": min(v)[0], "hi": max(v)[0], "med": med([x for x, _ in v])})
    R.sort(key=lambda r: -r["med"]); main = R[0]; ms = main["s"]; name = nm(ms); k = len(main["v"]); allk = f"all {num(k)}"; W = lambda s, c, n=1: [w for w in s["warn"] if w[3] == c and w[1] >= n]
    sn = ms.get("snow"); form = "snow and rain" if sn is not None and sn >= 60 else "rain and snow" if sn is not None and sn >= 25 else "rain"
    p64, p115 = (ms.get("ens") or {}).get("p64"), (ms.get("ens") or {}).get("p115"); heavy = (p64 or 0) >= 50 or (sum(x >= 64.5 for x in (ms.get("rawmax") or {}).values()) * 2 > len(ms.get("rawmax") or {}) > 0)
    agree = main["lo"] >= 5 and main["hi"] <= 2.2 * main["lo"]; an = " ".join(P["analysis"]); wdist = "western disturbance" in an.lower() and m in (10, 11, 12, 1, 2, 3, 4, 5) and OF.get(ms["id"]) == "north-west India"
    if main["med"] >= 5: T["h-rain"] = (f"Heavy {form}" if heavy else cap(form)) + f" for {name}" + (", and the models agree" if agree else ", but the models differ on how much" if main["hi"] > 3 * max(main["lo"], .1) else "")
    elif main["med"] >= 1: T["h-rain"] = f"Little rain anywhere: {name} gets the most"
    else: T["h-rain"] = "Almost no rain is forecast anywhere in India"
    t = []
    if wdist and main["med"] >= 1: t.append("IMD's analysis names a western disturbance, a storm system that arrives from the west in winter.")
    if main["med"] < 1: t.append(f"No region averages 1 mm or more in the middle of the {tens} models. The highest is {name}, at {n1(main['med'])} mm.")
    else: t.append(f"The {num(k)} models put the average over {name} between {mm(main['lo'])} and {mm(main['hi'])} mm.")
    if p64 is not None and main["med"] >= 1: t.append(f"In ECMWF's ensemble, {p64:.0f}% of runs pass 64.5 mm somewhere in the region" + (f" and {p115:.0f}% pass 115.6 mm." if p115 else "."))
    hv = sorted([s for s in P["sub"] if W(s, "rain")], key=lambda s: (-W(s, "rain")[0][1], s["id"] != ms["id"]))
    if ok_imd and hv:
        top = W(hv[0], "rain")[0][1]; hi_, lo_ = {}, {}
        for s in hv: w = W(s, "rain")[0]; (hi_ if w[1] == top else lo_).setdefault((w[0][0].lower() + w[0][1:], w[2] if w[1] == top else ""), []).append(LN.get(s["id"], nm(s)))
        say = lambda G: "; ".join(f"{n}{' at ' + p if p else ''} in {places(L, 5)}" for (n, p), L in G.items()) if len(G) > 2 else " and ".join(f"{n}{' at ' + p if p else ''} in {places(L, 5)}" for (n, p), L in G.items())
        t.append(f"IMD warns of {say(hi_)}" + (f", and of {say(lo_)}." if lo_ else "."))
    elif ok_imd: t.append(f"IMD's {'warning map' if bymap else 'bulletin'} has no heavy rain or snow warning for this day.")
    if sn is not None and sn >= 5 and main["med"] >= 1: t.append(f"In ECMWF's run about {sn:.0f}% of the total in {name} falls as snow.")
    T["t-rain"] = " ".join(t)
    split = sorted([r for r in R if r["hi"] >= 10 and r["lo"] < 5 and r["hi"] - r["lo"] >= 10], key=lambda r: -(r["hi"] - r["lo"])); c = split[0] if split else None
    if c:
        cn = nm(c["s"]); hi, lo = [n for x, n in sorted(c["v"], reverse=True) if x >= 10], [n for x, n in sorted(c["v"]) if x < 5]; cw = W(c["s"], "rain"); cv = c["s"]["cover"]; T["h-split"] = f"{cn} is where the models disagree most"
        g = lambda L, a, b: f"{lst(L)} {'gives' if len(L) == 1 else 'give'} {a if len(L) > 1 else b}"
        t = f"{g(hi, cn + ' 10 mm or more on average', cn + ' 10 mm or more on average')}. {g(lo, 'it less than 5 mm', 'it less than 5 mm')}."
        if ok_imd:
            extra = [w[0][0].lower() + w[0][1:] for w in c["s"]["warn"] if w[3] in ("rain", "storm")]; tab = f"its table expects {COVER[cv]}" if cv else ""; wtx = f"it warns of {lst(extra)}" if extra else ""; both = " and ".join(x for x in (tab, wtx) if x)
            if both and bymap: t += f" IMD warns of {lst(extra)} there."
            elif both: t += (" IMD is closer to the wetter group: " if cv in ("FWS", "WS") or cw else " IMD is closer to the drier group: " if cv in ("DRY", "ISOL") and not cw else " IMD falls between them: ") + both + "."
        T["t-split"] = t
    else:
        w = max(R, key=lambda r: r["hi"] - r["lo"]); T["h-split"] = "The models broadly agree on where it rains"; T["t-split"] = "Every model keeps every region nearly dry on average: none differs from another by more than 2 mm." if w["hi"] < 2 else f"In no region do some models give 10 mm or more while others give less than 5 mm. The widest gap is over {nm(w['s'])}, from {n1(w['lo'])} to {n1(w['hi'])} mm."
    # charts: regions for the picker, the four small maps and the ensemble bars
    F["reg"] = (c or main)["s"]["id"]; L = [r["s"] for r in R if r["med"] >= 1 and r["s"].get("raw")][:3]
    if c and c["s"].get("raw") and c["s"] not in L: L = L[:2] + [c["s"]]
    box = lambda s: (min(q[0] for r in s["geo"] for q in r), min(q[1] for r in s["geo"] for q in r), max(q[0] for r in s["geo"] for q in r), max(q[1] for r in s["geo"] for q in r)); used = []; bb = None
    for s in L:
        b = box(s); u = b if bb is None else (min(bb[0], b[0]), min(bb[1], b[1]), max(bb[2], b[2]), max(bb[3], b[3]))
        if bb is None or (u[2] - u[0] <= 15 and u[3] - u[1] <= 14): bb = u; used.append(s)
    if bb:
        cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2; w, h = max(10.5, bb[2] - bb[0] + 1), max(9.7, bb[3] - bb[1] + .8); cx, cy = min(max(cx, 66.2 + w / 2), 98.8 - w / 2), min(max(cy, 5.2 + h / 2), 37.8 - h / 2); F["map"] = {"box": [round(x, 2) for x in (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)], "ids": [s["id"] for s in used], "name": OF.get(used[0]["id"], "India")}
    else: F["map"] = {"box": [68, 6.4, 97.6, 37.2], "ids": [s["id"] for s in [r["s"] for r in R if r["s"].get("raw")][:2]], "name": "India"}
    E = sorted([r for r in R if r["s"].get("ens") or r["s"].get("gefs")], key=lambda r: (-max((r["s"].get(q) or {}).get("p64") or 0 for q in ("ens", "gefs")), -r["med"]))[:4]; F["ens"] = [r["s"]["id"] for r in E]
    en = [f"{n}: {c_} runs." for n, c_ in zip(("ECMWF", "NOAA GEFS"), P["ens_n"]) if c_]; T["ens"] = " ".join(["Share of ensemble runs with at least 64.5 mm at any point in the region (0.25° grid)."] + en + ["These chances have not been corrected against past observations."]) if E and en else ""
    if T["ens"] and not any((r["s"].get(q) or {}).get("p64") for r in E for q in ("ens", "gefs")): T["ens"] = "No run in either ensemble reaches 64.5 mm in any region. " + T["ens"]
    rs = S[F["reg"]]; dif = [(abs(rs["raw"][q] - x), n, x, rs["raw"][q]) for q, n in (("ifs", "ECMWF IFS"), ("gfs", "NOAA GFS"), ("gem", "Canada GEM")) for x, n2 in zip(rs["rain"], P["models"]) if n2 == n and x is not None and (rs.get("raw") or {}).get(q) is not None]
    T["n-map"] = f"Total rain and melted snow, 23:30 IST on {before} to 23:30 IST on {day}. 64.5 mm is where IMD's \"heavy\" class starts, and 115.6 mm is \"very heavy\"."
    T["n-reg"] = "Average over the region, midnight to midnight IST, through Open-Meteo. It uses sample points 0.5° apart in the north-west and 1° apart elsewhere, and the maps at the top of this tab use every 0.25° cell, so the two sets of averages differ." + (f" For {nm(rs)}, {max(dif)[1]} is {n1(max(dif)[2])} mm here and {n1(max(dif)[3])} mm on the map." if dif and max(dif)[0] >= 1 else "")
    # ---------------- weather charts ----------------
    C = P.get("charts") or {}; N = {"ifs": "ECMWF", "gfs": "GFS"}; have = [q for q in ("ifs", "gfs") if q in C]; T["charts"] = "1" if have else ""; T["nocharts"] = "" if have else "1"; F["charts"] = [[q, N[q], f"{N[q]} run started {C[q]['run'][11:16]} UTC on {dm(utc(C[q]['run']))}."] for q in have]
    if have:
        t, head = [], "The weather charts"; q0 = have[0]; e = [C[q]["t"][1] for q in have]; tr = [x["trough"] for x in e]; same = None
        if len(e) == 2:
            if all(tr): dx = abs(tr[0]["lon"] - tr[1]["lon"]); same = dx <= 2.5; t.append("ECMWF and GFS place the trough almost identically." if dx <= 1 else f"ECMWF and GFS place the trough within {dx:.1f}° of longitude of each other." if same else f"GFS places the trough {dx:.0f}° of longitude away from ECMWF, near {tr[1]['lon']:.0f}°E.")
            elif any(tr): same = False; t.append(f"ECMWF has a trough near {tr[0]['lon']:.0f}°E; GFS has no marked trough." if tr[0] else f"ECMWF has no marked trough; GFS has one near {tr[1]['lon']:.0f}°E.")
            else: same = True
        wm = main if main["med"] >= 5 else None; fogday = any(w[3] == "fog" for s in P["sub"] for w in s["warn"]) or sum(v["taf"] <= 1000 for v in P["airports"].values()) >= 3
        F["read"] = {q: [reading(x, R, fogday, wm, S, m) for x in C[q]["t"]] for q in have}; e0, e1 = C[q0]["t"]; u = []; 
        if e1["lowsea"]: x = e1["lowsea"]; u.append(f"The main feature is a low at sea, near {x['lat']:.0f}°N, {x['lon']:.0f}°E, with pressure down to {x['v']:.0f} hPa in {N[q0]} at 17:30 IST.")
        if e0["trough"] and e1["trough"]:
            x0, x1 = e0["trough"]["lon"], e1["trough"]["lon"]; u.append((f"There is also a trough at 500 hPa. In {N[q0]} it " if e1["lowsea"] else f"The main feature is the trough at 500 hPa. In {N[q0]} it ") + (f"moves east from {x0:g}°E to {x1:g}°E between 05:30 and 17:30 IST." if .5 < x1 - x0 <= 12 else f"stays near {x1:g}°E through the day." if abs(x1 - x0) <= .5 else f"is near {x1:g}°E at 17:30 IST."))
        if wm:
            i = wm["s"]["id"]; why = []; nw = OF.get(i) == "north-west India"
            if e1["trough"] and nw and 52 <= e1["trough"]["lon"] <= 72: why.append("it lies east of the trough, where air usually rises")
            if (e1["div200"].get(i) or 0) >= 1: why.append("air spreads apart above it at jet-stream height, which helps draw air up")
            z = e1["w850"].get(i) or (e1["w850"].get("Punjab") if nw else None); h = e1["rh850"].get(i) or (e1["rh850"].get("Punjab") if nw else None)
            if z and h and h >= 65: why.append(f"moist air ({h}% humidity at 1.5 km) " + (f"{('reaches its lower parts' if i in HILLS else 'reaches it') if i in e1['w850'] else 'moves over Punjab, just to its south,'} from the {side(z['from'])}" if z["kmh"] >= 8 else "lies over it"))
            b = box(wm["s"]); near = e1["lowsea"] and math.hypot(max(b[0] - e1["lowsea"]["lon"], 0, e1["lowsea"]["lon"] - b[2]), max(b[1] - e1["lowsea"]["lat"], 0, e1["lowsea"]["lat"] - b[3])) <= 5
            if near: why.insert(0, "it is within about 500 km of the low at sea")
            if why: u.append(f"The charts fit the {form} forecast for {SHORT.get(i, name)}: {why[0] if len(why) == 1 else ', and '.join(why) if len(why) == 2 else '; '.join(why[:-1]) + '; and ' + why[-1]}." + (f" One thing fits less well: the air over it at 1.5 km is fairly dry ({h}% humidity)." if h and h < 60 and i in e1["rh850"] else ""))
        a = e0["plains"]
        u2 = []
        if fogday: u2.append(f"For fog, look at the lines on the surface chart: at 05:30 IST pressure changes by only {a['dp']:.0f} hPa from Punjab to Bihar and the wind averages {a['kmh']} km/h. Winds that light let fog form and stay where the air is moist." if a["dp"] <= 5 and a["kmh"] <= 12 else f"At 05:30 IST the wind across the plains averages {a['kmh']} km/h, which is not calm enough for fog to be widespread there." if a["kmh"] > 15 else f"At 05:30 IST pressure changes by {a['dp']:.0f} hPa from Punjab to Bihar and the wind averages {a['kmh']} km/h.")
        s3 = [r for r in R if OF.get(r["s"]["id"]) in ("central India", "southern India")]
        if s3 and max(r["med"] for r in s3) < 2 and e1["south500"] <= 45: u2.append(f"Over central and southern India no trough or strong wind shows at 500 hPa (average {e1['south500']} km/h), which fits the mostly dry forecast there.")
        if not e1["trough"]: u.insert(1 if e1["lowsea"] else 0, f"{N[q0]} shows no marked trough at 500 hPa over or west of northern India at 17:30 IST.")
        T["t-read"] = " ".join(u or u2); T["t-read2"] = " ".join(u2) if u else ""; sea = [x["lowsea"] for x in e]
        if len(e) == 2 and any(sea): t.append(f"Both have the low at sea; GFS puts it near {sea[1]['lat']:.0f}°N, {sea[1]['lon']:.0f}°E, at {sea[1]['v']:.0f} hPa." if all(sea) else f"Only {'ECMWF' if sea[0] else 'GFS'} has a low at sea.")
        T["t-charts"] = " ".join(t); t2 = ""; wet = None
        if len(have) == 2:
            G = lambda s, n: dict(zip(P["models"], s.get("rain") or [])).get(n); cand = []
            for r in R:
                a, b = G(r["s"], "ECMWF IFS"), G(r["s"], "NOAA GFS"); h = [C[q]["t"][1]["rh850"].get(r["s"]["id"]) for q in have]
                if None not in (a, b, *h) and abs(a - b) >= 5: cand.append((abs(a - b), a - b, h, nm(r["s"]), a, b))
            if cand:
                _, d, h, w, a, b = max(cand); t2 = f"The two differ most on rain over {w}: {mm(a)} mm on average in ECMWF and {mm(b)} mm in GFS. At 17:30 IST, humidity at 850 hPa there averages {h[0]}% in ECMWF and {h[1]}% in GFS."
                if (h[0] - h[1]) * d > 0 and abs(h[0] - h[1]) >= 8: wet = w; t2 += " That may be part of the reason they disagree, though we have not tested it."
            head = "What the weather charts mean" if len(have) < 2 or not any(tr) else "The weather charts: " + ("same large pattern in both models" if same else "the two models differ on the large pattern") + (f", different moisture over {wet}" if wet else "")
        T["h-charts"] = head; T["t-charts"] = (T["t-charts"] + " " + t2).strip()
    # ---------------- IMD warnings ----------------
    T["h-imd"] = f"What IMD has warned of for {day}"; iss = utc(imd["issued"]) if ok_imd else None; T["unread"] = (("Codes on IMD's map that we could not read: " if bymap else "Also in the bulletin, but not on the map: ") + "; ".join(P["unread_warnings"]) + ".") if P["unread_warnings"] else ""
    if ok_imd:
        t = [f"From IMD's regional warning map of {dm(iss)}, because its bulletin could not be reached. The map gives no rain table and does not say how widespread each warning is." if bymap else f"From the national bulletin issued at {iss:%H:%M} IST on {dm(iss)}."]; groups = {}
        for s in P["sub"]:
            for w in s["warn"]: groups.setdefault((w[1], w[0].split(" with gusts")[0].replace(" or snow", ""), w[3]), []).append(LN.get(s["id"], nm(s)))
        for (sv, w, _), L in sorted(groups.items(), key=lambda q: -q[0][0]):
            if sv >= 3: t.append(f"{w}: {places(L, 6)}.")
        if groups: t.append("Choose a type of warning, or tap a region to see everything said about it.")
        else: t.append("It has no warnings for this day." if not P["unread_warnings"] else "None of its warning lines could be placed on the map.")
        T["t-imd"] = " ".join(t)
    else: T["t-imd"] = "IMD's bulletin could not be read for this day, so the map is empty. Please open it on the IMD website."
    T["n-alerts"] = "NDMA's alerts could not be read." if P["alerts"] is None else "" if P["alerts"] else "None in force."
    # ---------------- airports ----------------
    A = P["airports"]; an_ = lambda q: APN.get(q, A[q]["name"].split(" Intl")[0].split(" Arpt")[0]); T["air"] = "1" if A else ""; T["noair"] = "" if A else "1"; kmh = lambda q: round(q * 1.852); foggy = sorted([q for q in A if A[q]["taf"] <= 1000], key=lambda q: A[q]["taf"]); fogmain = None
    codes = lambda q: [x for r in A[q]["rows"] for x in r.get("wx") or []]; bare = lambda x: re.sub(r"^(\+|-|VC)", "", x); has = lambda f: [q for q in A if any(f(bare(x)) for x in codes(q))]
    def lowest(q):  # when the lowest visibility is expected
        r = next((r for r in A[q]["rows"] if r.get("vis") == A[q]["taf"]), None); return None if r is None else r["a"] if r["k"] == "start" else (r["a"] + r["b"]) / 2
    if A:
        fg, mifg = sorted(map(an_, has(lambda x: x == "FG"))), sorted(map(an_, [q for q in has(lambda x: x in ("MIFG", "BCFG", "PRFG")) if q not in has(lambda x: x == "FG")])); wet = has(lambda x: re.search("RA|DZ|SN|GR|GS", x)); ts = has(lambda x: x.startswith("TS")); sn_ = has(lambda x: "SN" in x); ra_ = has(lambda x: re.search("RA|DZ|GR|GS", x)); fall = "thunderstorms" if ts else "snow" if sn_ and not ra_ else "rain or snow" if sn_ else "rain"; any_ = "rain or snow" if m in (10, 11, 12, 1, 2, 3, 4) else "rain"
        gust, gq = max(((r["wind"][2] or r["wind"][1]), q) for q in A for r in A[q]["rows"] if r.get("wind")); gk = kmh(gust); ht = []
        if fg or mifg or foggy: when = [h for h in map(lowest, foggy) if h is not None]; few = sorted(set(fg + mifg) | set(map(an_, foggy))); ht.append(("fog" if fg or mifg else "poor visibility") + (f" at {lst(few)}" if len(few) <= 2 else " " + part_of_day(med(when)) if when else ""))
        ht.append((f"{fall} at {lst(sorted(map(an_, ts or wet)))}" if len(ts or wet) <= 2 else f"{fall} at {num(len(ts or wet))} airports") if wet or ts else "no rain"); ht.append("light winds" if gk < 30 else f"winds up to {gk} km/h at {an_(gq)}"); T["h-air"] = "Airports: " + lst(ht)
        t = [(f"{cap(num(len(foggy)))} of the {len(A)} Indian airports whose forecasts reach this day {'expects' if len(foggy) == 1 else 'expect'} visibility of 1,000 m or less." if foggy else f"None of the {len(A)} Indian airports whose forecasts reach this day expects visibility of 1,000 m or less.")]
        if fg: t.append(f"{lst(fg)} {'expects' if len(fg) == 1 else 'expect'} fog.")
        if mifg: t.append(f"{lst(mifg)} {'expects' if len(mifg) == 1 else 'expect'} shallow or patchy fog.")
        ob = sorted([(A[q]["obs"][0], an_(q)) for q in A if A[q]["obs"] and A[q]["obs"][0] <= 1000])[:3]
        if ob: t.append(f"In the 14 hours before we gathered the data, reports went down to {lst([f'{n0(v)} m at {n}' for v, n in ob])}.")
        T["t-fog"] = " ".join(t); WXN = {"RA": "rain", "DZ": "drizzle", "SN": "snow", "TS": "thunderstorms", "TSRA": "thunderstorms with rain", "SHRA": "showers", "TSGR": "thunderstorms with hail"}
        t = [f"Winds are light: none of these forecasts goes above {gk} km/h." if gk < 30 else f"The strongest wind or gust forecast is {gk} km/h, at {an_(gq)}."]
        if 0 < len(wet + ts) and len(set(wet + ts)) <= 2:
            for q in sorted(set(wet + ts)):
                r = next(r for r in A[q]["rows"] if any(re.search("RA|DZ|SN|TS|GR", x) for x in r.get("wx") or [])); x = next(x for x in r["wx"] if re.search("RA|DZ|SN|TS|GR", x)); y = {"-": "light ", "+": "heavy "}.get(x[0], "") + WXN.get(bare(x), "rain or storms"); cl = [z for z in r.get("cloud") or [] if z[0] in ("BKN", "OVC") and z[1]]
                t.append(f"{an_(q)} expects {y}" + {"start": f" from {hm(r['a'])}" if r["a"] else " from midnight", "change": f", setting in between {hm(r['a'])} and {hm(r['b'])}", "times": f" at times between {hm(r['a'])} and {hm(r['b'])}", "maybe": f" possibly, between {hm(r['a'])} and {hm(r['b'])}"}[r["k"]] + (f", with {'overcast' if cl[0][0] == 'OVC' else 'broken'} cloud at about {n0(round(cl[0][1] * .3048 / 50) * 50)} m" if cl else "") + ".")
            t.append(f"No other airport here expects {any_}.") if len(A) > 2 else None
        elif wet or ts: t.append(f"Rain or storms are expected at {places(sorted(map(an_, set(wet + ts))), 8)}.")
        else: t.append(f"None of them expects {any_}.")
        T["t-wind"] = " ".join(t); iss_ = sorted({utc(v["issued"]) + IST for v in A.values()}); ends = sorted({v["end"] for v in A.values()}); bg = sorted({v["rows"][0]["a"] for v in A.values()}); at = lambda d: f"{d:%H:%M} IST on {dm(d)}"
        T["n-air"] = "From official airport forecasts (TAFs) issued " + (f"at {at(iss_[0])}" if len(iss_) == 1 else f"between {at(iss_[0])} and {at(iss_[-1])}") + ". " + ("" if not bg[-1] else f"They start at {hm(bg[0])} IST on {day}, so earlier hours are not covered. " if len(bg) == 1 else f"Some start as late as {hm(bg[-1])} IST on {day}, so earlier hours are not covered there. ") + (("" if bg[-1] else "They cover the whole day. ") if min(ends) >= 24 else (f"They end at {hm(ends[0])} IST on {day}, so later hours are not covered. " if len(ends) == 1 else f"Some end as early as {hm(ends[0])} IST on {day}, so later hours are not covered there. ")) + "Weather and cloud list everything expected at some point in that time; wind is the strongest. Cloud heights are above the airport. \"Seen before\" is the lowest visibility reported in the 14 hours before we gathered the data."
        gf = [q for q in foggy if A[q]["gfs"] is not None]; mis = [q for q in gf if A[q]["gfs"] >= 24000]
        if len(gf) >= 3 and "NOAA GFS" in P["models"]:
            T["h-gfs"] = "The American model misses the fog completely" if len(mis) == len(gf) else "The American model misses some of the fog" if mis else "The American model does see reduced visibility"
            T["t-gfs"] = (f"NOAA's GFS shows no reduced visibility at any of the {num(len(gf))} foggy or misty airports we could compare: its lowest value there is 24,140 m, the highest it ever gives. Here, fog has to come from airport forecasts and local observations, not from this model." if len(mis) == len(gf) else f"Of the {num(len(gf))} foggy or misty airports we could compare, NOAA's GFS shows no reduced visibility at {num(len(mis))}. At the others its lowest value is {n0(min(A[q]['gfs'] for q in gf))} m.")
        fogmain = "VIDP" if "VIDP" in foggy else foggy[0] if foggy else None
    for q in A: A[q]["city"] = an_(q)
    T["gfs"] = "1" if T.get("t-gfs") else ""
    # ---------------- temperature ----------------
    X = {x["name"]: x for x in P["cities"]}; cold = m in (11, 12, 1, 2); mo = MON[m - 1]; dep = lambda x, i: None if x["norm"][i] is None or x["minm" if i == 0 else "maxm"] is None else x["minm" if i == 0 else "maxm"] - x["norm"][i]
    fair = lambda x: x["name"] != "Dharamsala" and not (x["obs"] and x["min0"] is not None and abs(x["min0"] - x["obs"][0]) > 5)  # Dharamsala: the model point is over 1 km higher than the town
    nc = [X[n] for n in NORTH if n in X and dep(X[n], 0) is not None]; hot = sorted([x for x in P["cities"] if x["maxm"] is not None], key=lambda x: -x["maxm"]); t = []; dl = X.get("Delhi (Palam)"); pal = "Delhi's Palam airport"
    warm_c, cold_c = sorted([x for x in P["cities"] if dep(x, 1) is not None and fair(x)], key=lambda x: -dep(x, 1)), sorted([x for x in P["cities"] if dep(x, 1) is not None and fair(x)], key=lambda x: dep(x, 1)); fmt = lambda x, i: f"{n0(x['maxm' if i else 'minm'])} °C in {x['name']} ({mo} average {n0(x['norm'][i])} °C)"
    if cold and len(nc) >= 5:
        d = med([dep(x, 0) for x in nc]); cl = med([x["cloud"] for x in nc]); F["temp"] = {"k": "min", "names": [x["name"] for x in nc]}; word = "Mild" if d >= 1.5 else "Cold" if d <= -1.5 else "Near-average"; T["h-temp"] = f"{word} nights across the north"; far = [x for x in cold_c if dep(x, 1) <= -4]; zz = zones([x["sub"] for x in far])[:2]; cc = [x for z_ in zz for x in [y for y in far if OF.get(y["sub"]) == z_][:2]]; T["h-temp"] += f", cooler days than usual in {lst(zz)}" if len(far) >= 3 else ""
        t.append(f"At the {len(nc)} northern cities charted here, the forecast low is typically {n1(abs(d))} °C {'above' if d > 0 else 'below'} the {mo} average." if abs(d) >= .5 else f"At the {len(nc)} northern cities charted here, forecast lows are typically close to the {mo} average.")
        if cl is not None and d >= 1.5 and cl >= 50: t.append(f"ECMWF has about {cl:.0f}% cloud cover over a typical one of them overnight, and cloud slows cooling.")
        if cl is not None and d <= -1.5 and cl <= 20: t.append(f"ECMWF has only about {cl:.0f}% cloud cover over a typical one of them overnight, and clear skies let the ground cool quickly.")
        if dl and dl["minm"] is not None:
            t.append(f"{pal} is forecast a low of about {n0(dl['minm'])} °C" + (f", against a {mo} average of {n1(dl['norm'][0])} °C." if dl["norm"][0] is not None else "."))
            if P["check"] and dl["obs"] and dl["min0"] is not None:
                b = dl["min0"] - dl["obs"][0]
                if abs(b) >= 1: t.append(f"The models ran {n1(abs(b))} °C too {'warm' if b > 0 else 'cold'} there on the morning of {before}, so it may be a little {'cooler' if b > 0 else 'warmer'}.")
        if cc: t.append(f"Days are well below average in places: about {lst([fmt(x, 1) for x in cc])}.")
    else:
        F["temp"] = {"k": "max", "names": [x["name"] for x in hot if x["norm"][1] is not None][:15]}; h40 = [x for x in hot if x["maxm"] >= 40]; T["h-temp"] = f"{cap(num(len(h40)))} {'city is' if len(h40) == 1 else 'cities are'} forecast 40 °C or more" if h40 else f"No city is forecast 40 °C; {hot[0]['name']} is the hottest"
        t.append(f"The middle of the {tens} models has {hot[0]['name']} hottest at about {n0(hot[0]['maxm'])} °C, followed by {lst([x['name'] for x in hot[1:4]])}."); u, v = [x for x in warm_c if dep(x, 1) >= 3][:3], [x for x in cold_c if dep(x, 1) <= -3][:3]
        if u: t.append(f"Furthest above average: about {lst([fmt(x, 1) for x in u])}.")
        if v: t.append(f"Furthest below average: about {lst([fmt(x, 1) for x in v])}.")
        if dl and dl["maxm"] is not None: t.append(f"{pal} is forecast a high of about {n0(dl['maxm'])} °C.")
    q = next((x for x in imd["temperature"] if re.search("north-? ?west", x, re.I)), imd["temperature"][0] if imd["temperature"] else None)
    if q: t.append(f"IMD's bulletin says: \"{q}\"")
    T["t-temp"] = " ".join(t); T["n-city"] = f"Hourly temperature on {day} for the city chosen above. The three lines are the lowest, middle and highest of the {tens} models at each hour."
    # ---------------- air quality ----------------
    Q = sorted([x for x in P["cities"] if x["pmm"] is not None], key=lambda x: -x["pmm"]); dirty = [x for x in Q if x["pmm"] > 60]; T["pm"] = "1" if len(Q) >= 5 else ""; I = P["iitm"]
    if T["pm"]:
        top = Q[:5]; z = zones([x["sub"] for x in top]); nz = sum(OF.get(x["sub"]) == z[0] for x in top); T["h-air2"] = "No city is forecast above India's daily PM2.5 limit" if not dirty else f"The dirtiest air is forecast over {z[0]}" if nz >= 4 else f"The dirtiest air is forecast over {z[0]} and {z[1]}" if len(z) == 2 else f"The dirtiest air is forecast in {lst([x['name'] for x in top[:3]])}"
        fl = math.floor((top[4]["pmm"] - .01) / 10) * 10; t = [f"The European CAMS model puts the highest daily averages in {lst([x['name'] for x in top])}, all above {n0(fl)} µg/m³."]
        if dl and dl["pmm"] is not None:
            t.append(f"It gives Delhi {n0(dl['pmm'])} µg/m³.")
            if I: v = [p[1] for p in I["pm"]]; a = sum(v) / len(v); pk = max(I["pm"], key=lambda p: p[1])[0]; r = a / dl["pmm"]; t.append(f"IITM's Delhi model, run by the Ministry of Earth Sciences, " + (f"is higher at {n0(a)} µg/m³" if r > 1.1 else f"is lower at {n0(a)} µg/m³" if r < .9 else f"gives a similar {n0(a)} µg/m³") + f", with its peak around {round(pk) % 24:02d}:00.")
        T["t-air"] = " ".join(t + ["India's daily limit is 60 µg/m³."])
    else: T["h-air2"] = "Air quality forecasts could not be read"; T["t-air"] = "The CAMS forecast was not available when we gathered the data."
    b = re.search(r"(\d+)Z (\d+)([A-Za-z]{3})(\d{4})", I["base"].replace("  ", " ")) if I else None; ib = dt.datetime.strptime(f"{b[2]} {b[3]} {b[4]} {b[1]}", "%d %b %Y %H") if b else None
    T["n-del"] = (f"IITM's forecast on this page started on {dm(ib)}, the newest it had published. " if ib else "" if I else "IITM's Delhi forecast could not be read for this day. ") + "CAMS works on squares of about 40 km, so it misses local peaks."
    # ---------------- check against station readings ----------------
    K = P["check"]; T["check"] = "1" if K else ""; T["h-chk"] = f"How far to trust the models: the check for {before}"
    if K: bst = sorted((v, n) for n, v in K["mae"].items() if v is not None); T["t-chk"] = f"We compared each model's minimum temperature for the morning of {before} with {K['n']} city readings in IMD's station data. The middle of the {tens} models missed by {K['med_mae']} °C on average and ran {abs(K['med_bias'])} °C too {'warm' if K['med_bias'] >= 0 else 'cold'}. {bst[0][1]} and {bst[1][1]} were closest. One morning is a small test, so do not rank the models on it."
    # ---------------- top of the page ----------------
    H = []; sh = lambda s: SHORT.get(s["id"], s["name"]); sv = lambda c_, n: [s for s in P["sub"] if any(w[3] == c_ and w[1] >= n for w in s["warn"])]
    def where(L): z = zones([s["id"] for s in L]); return lst([sh(s) for s in L]) if len(L) <= 2 else lst(z) if len(z) <= 2 else f"{num(len(L))} regions"
    J = P["jtwc"]; storm = re.search(r"(?:very severe |severe |extremely severe |super )?cyclonic storm|deep depression|depression", an, re.I)
    if J and J["cyclone"]: H.append("a cyclone in the north Indian Ocean")
    elif storm: H.append(f"a {storm[0].lower()} in IMD's analysis")
    if main["med"] >= 5: H.append(f"{'heavy ' if heavy else ''}{form} for {sh(ms)}")
    elif sv("rain", 2): H.append(f"heavy rain warnings for {where(sv('rain', 2))}")
    fr = sv("fog", 1)
    if fr: H.append(("very dense" if len(sv("fog", 3)) == len(fr) else "dense") + f" fog in {where(fr)}")
    elif A and len(foggy) >= 3: H.append(f"fog at {num(len(foggy))} airports")
    if sv("heat", 2): H.append(f"a heat wave in {where(sv('heat', 2))}")
    if sv("cold", 2): H.append(f"severe cold in {where(sv('cold', 2))}")
    if sv("storm", 2): H.append(f"storms in {where(sv('storm', 2))}")
    if sv("wind", 2): H.append(f"strong winds in {where(sv('wind', 2))}")
    T["h1"] = cap(", ".join(H[:2])) if H else ("A quiet day: little rain and no IMD warnings" if ok_imd and not P["unread_warnings"] else "A mostly dry day in the models" if main["med"] < 1 else "Light rain in places")
    src = (["IMD"] if ok_imd else []) + [f"{tens} global models"] + ([{1: "one ensemble", 2: "two ensembles"}[sum(map(bool, P["ens_n"]))]] if any(P["ens_n"]) else []) + (["airport forecasts"] if A else []) + ([("two air quality models" if I else "an air quality model")] if T["pm"] else [])
    T["lead"] = f"India's weather on {wd} {day} {D.year}, from every forecast source we could reach by {got:%H:%M} IST on {gotday}: {lst(src)}."
    fc = []
    if main["med"] >= 1: fc.append([f"{mm(main['lo'])}–{mm(main['hi'])} mm", f"of {'rain and melted snow' if 'snow' in form else 'rain'} on average across {name}." + (f" {cap(allk)} models agree on 5 mm or more." if main["lo"] >= 5 else "")])
    else: fc.append(["Under 1 mm", f"of rain on average in every region, in the middle of the {tens} models."])
    if c and c is not main: fc.append([f"{mm(c['lo'])}–{mm(c['hi'])} mm", f"on average in {nm(c['s'])}, depending on the model. This is the biggest disagreement."])
    if fogmain: h = lowest(fogmain); fc.append([f"{n0(A[fogmain]['taf'])} m", f"lowest visibility expected at {an_(fogmain)} airport" + (f", {'around midnight' if h == 0 else part_of_day(h)}." if h is not None else ".")])
    if cold and len(nc) >= 5: x = min((x for x in P["cities"] if x["minm"] is not None and fair(x)), key=lambda x: x["minm"]); tf = [f"{n0(x['minm'])} °C", f"lowest minimum among the {len(P['cities'])} cities, in {x['name']}."]
    else: tf = [f"{n0(hot[0]['maxm'])} °C", f"highest maximum among the {len(P['cities'])} cities, in {hot[0]['name']}."]
    pf = [[f"{len(dirty)} of {len(Q)}", "cities forecast above India's daily PM2.5 limit of 60 µg/m³."]] if T["pm"] else []; tf[0] = tf[0].replace("-", "\u2212")
    F["facts"] = (fc + pf if len(fc + pf) >= 4 else fc + [tf] + pf)[:4]
    # ---------------- sources ----------------
    old = lambda d: "old" if d < got - IST - dt.timedelta(hours=36) else "ok"; gz = P["grid_status"]; z = lambda s: "Not known" if not s else f"{utc(s).day} {MON[utc(s).month - 1][:3]}, {utc(s):%H:%M} UTC"; sd = lambda d: f"{d.day} {MON[d.month - 1][:3]}"; bad = lambda n, w: [n, w, "–", "bad"]; V = []
    def add(good, n, w, when, st, url): V.append([n, w, when, st, url] if good else [n, w, "Could not be read", "bad", url])
    add(ok_imd and not bymap, "IMD national bulletin", "Warnings and rain by region", f"{sd(iss)}, {iss:%H:%M} IST" if ok_imd else "", old(iss - IST) if ok_imd else "", "https://mausam.imd.gov.in/responsive/all_india_forcast_bulletin.php");
    if bymap: add(True, "IMD regional warning map", "Warnings by region", sd(iss), "ok", "https://mausam.imd.gov.in/responsive/subDivisionWiseWarningGIS.php")
    add(P["alerts"] is not None, "NDMA SACHET", "Disaster alerts", "Live", "ok", "https://sachet.ndma.gov.in/")
    ai = max((utc(v["issued"]) for v in A.values()), default=None); V.append(["Indian airport forecasts and reports", "Visibility, weather, cloud and wind", f"{sd(ai)}, {ai:%H:%M} UTC", old(ai), "https://aviationweather.gov/data/api/"] if ai else ["Indian airport forecasts and reports", "Visibility, weather, cloud and wind", "None reaches this day" if "airport forecasts" not in miss else "Could not be read", "bad", "https://aviationweather.gov/data/api/"])
    V.append(["IMD station readings", "Morning minimums" + ("" if P["check"] else f" ({P['synop']} stations, too few for a check)"), f"{sd(B)}, 03:00 UTC", "ok", "https://mausam.imd.gov.in/"] if P["synop"] else ["IMD station readings", "Morning minimums", f"None for {sd(B)}", "bad", "https://mausam.imd.gov.in/"])
    wi = sorted(utc(x) for x in P["wmo_issued"] if x and x[:2] == "20"); V.append(["IMD city forecasts, through WMO", f"City minimum and maximum, {mo} averages", f"Mostly {sd(wi[len(wi) // 2])}" if wi else "None reaches this day", old(wi[len(wi) // 2]) if wi else "bad", "https://worldweather.wmo.int/en/country.html?countryCode=66"])
    add(I, "IITM Delhi air quality", "Hourly PM2.5", f"{sd(ib)}, {ib:%H:%M} UTC" if ib else "Not known", old(ib) if ib else "ok", "https://ews.tropmet.res.in/10_days_forecast.php")
    dd = P["district_date"]; V.append(["IMD district warnings", "Warnings by district", f"Mostly {sd(dt.datetime.strptime(dd[:10], '%Y-%m-%d'))}" if dd else "Could not be read", "unused", "https://mausam.imd.gov.in/responsive/districtWiseWarningGIS.php"])
    for k_, n, w, u in (("ifs", "ECMWF IFS", "Maps and points", "https://www.ecmwf.int/en/forecasts/datasets/open-data"), ("ens", "ECMWF ensemble", f"{P['ens_n'][0]} runs", "https://www.ecmwf.int/en/forecasts/datasets/open-data"), ("aifs", "ECMWF AIFS (AI)", "Maps and points", "https://www.ecmwf.int/en/forecasts/datasets/open-data"), ("gfs", "NOAA GFS", "Maps, points and visibility", "https://registry.opendata.aws/noaa-gfs-bdp-pds/"), ("gefs", "NOAA GEFS ensemble", f"{P['ens_n'][1]} runs", "https://registry.opendata.aws/noaa-gefs/"), ("gem", "Canada GEM", "Maps and points", "https://eccc-msc.github.io/open-data/msc-data/nwp_gdps/readme_gdps_en/")):
        g_ = gz.get(k_, {}); r = g_.get("run") if g_.get("ok") else None; add(r, n, w if r else "Maps", z(r), old(utc(r)) if r else "", u)
    for n, u in (("NOAA AIGFS (AI)", "gfs-api"), ("DWD ICON", "dwd-api"), ("JMA GSM", "jma-api"), ("UK Met Office", "ukmo-api"), ("Météo-France ARPEGE", "meteofrance-api"), ("CMA GRAPES", "cma-api")): r = P["runs"].get(n); V.append([n + ", through Open-Meteo", "Points", z(r), old(utc(r)) if r else "ok", "https://open-meteo.com/en/docs/" + u])
    V.append(["CAMS air quality, through Open-Meteo", "PM2.5", "Newest available", "ok", "https://open-meteo.com/en/docs/air-quality-api"])
    if J: jd = next((got - dt.timedelta(days=n_) for n_ in range(0, 28) if (got - dt.timedelta(days=n_)).day == J["day"]), got); add(True, "JTWC", "Cyclone notice in force" if J["cyclone"] else "A disturbance being watched, no cyclone" if J["disturbance"] else "No cyclone in the north Indian Ocean", f"{sd(jd)}, {J['hour']:02d}:00 UTC", "ok", "https://www.metoc.navy.mil/jtwc/jtwc.html")
    else: add(False, "JTWC", "Cyclone notices", "", "", "https://www.metoc.navy.mil/jtwc/jtwc.html")
    V += [["NCMRWF", "No open data address found", "–", "no", "https://nwp.ncmrwf.gov.in/"], ["Google, AccuWeather, The Weather Company", "Need a paid key", "–", "no", ""]]; P["sources"] = V
    T["foot"] = f"ECMWF data: CC BY 4.0. {mo} averages are the ones IMD gives to WMO, from older periods that differ by city. Data gathered {got:%H:%M} IST on {dm(got)} {got.year}. Headings and text are written by a program from the data, without human editing."
    for k_, v in T.items():
        assert not re.search(r"\bNone\b|\bnan\b|\{|\}", v.replace("None in force", "").replace("None of", "").replace("None ", "", 0)), (k_, v)
    return P
if __name__ == "__main__":
    import sys, json
    P = json.load(open(sys.argv[1], encoding="utf8")); write(P)
    if "dry" not in sys.argv: json.dump(P, open(sys.argv[1], "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":"))
    for k, v in P["text"].items(): print(f"[{k}] {v}")
    print({k: v for k, v in P["focus"].items()}); print(*P["sources"], sep="\n")
