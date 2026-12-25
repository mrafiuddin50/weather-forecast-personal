"""Read wind, visibility, weather and cloud out of airport forecasts (TAFs) for one calendar day in India.
decode(raw, day) -> list of rows inside the day: {"k": "start" | "change" | "times" | "maybe", "a": hour, "b": hour (IST), "wind": [from degrees | "VRB", knots, gust | None], "vis": metres, "wx": [codes], "cloud": [[cover, feet]]}
"start": what holds at midnight, or at hour a if the forecast only begins later that day. "change": becomes this between a and b. "times": at times between a and b. "maybe": 30 or 40% chance."""
import re, datetime as dt
IST = dt.timedelta(hours=5.5)
WIND, VIS, CLOUD = re.compile(r"^(\d{3}|VRB)(\d{2,3})(?:G(\d{2,3}))?KT$"), re.compile(r"^\d{4}$"), re.compile(r"^(FEW|SCT|BKN|OVC)(\d{3})(CB|TCU)?$")
WX = re.compile(r"^(\+|-|VC)?(MI|BC|PR|DR|BL|SH|TS|FZ)?(DZ|RA|SN|SG|PL|GR|GS|BR|FG|FU|VA|DU|SA|HZ|PO|SQ|FC|SS|DS)*$")
def groups(tok):
    """only the parts that are given; anything unknown is returned so it is never dropped silently"""
    o, bad = {}, []
    for t in tok:
        if m := WIND.match(t): o["wind"] = [m[1] if m[1] == "VRB" else int(m[1]), int(m[2]), int(m[3]) if m[3] else None]
        elif VIS.match(t): o["vis"] = 10000 if t == "9999" else int(t)
        elif t == "CAVOK": o.update(vis=10000, wx=[], cloud=[])
        elif t in ("NSC", "SKC"): o["cloud"] = []
        elif t == "NSW": o["wx"] = []
        elif t.startswith("VV"): o.setdefault("cloud", []).append(["VV", None if "/" in t else int(t[2:]) * 100])
        elif m := CLOUD.match(t): o.setdefault("cloud", []).append([m[1], int(m[2]) * 100] + ([m[3]] if m[3] else []))
        elif re.match(r"^T[XN]M?\d", t) or t == "/": pass
        elif WX.match(t): o.setdefault("wx", []).append(t)
        else: bad.append(t)
    # mist, haze, smoke or fog cannot remain once visibility is given as 6 km or more with no weather
    if o.get("vis", 0) >= 6000 and "wx" not in o: o["wx"] = []
    return o, bad
def decode(raw, day):
    head = re.match(r"^TAF (?:AMD |COR )?(\w{4}) \d{6}Z (\d{4})/(\d{4}) ", raw); issue = day - dt.timedelta(days=1)
    def when(s, minute=0):
        d, h = int(s[:2]), int(s[2:4]); c = [issue + dt.timedelta(days=k) for k in range(-2, 4)]; return next(x for x in c if x.day == d) + dt.timedelta(hours=h, minutes=minute) + IST
    lo, hi = day, min(day + dt.timedelta(days=1), when(head[3])); body = raw[head.end():]
    parts = re.split(r"\s(?=(?:PROB\d\d TEMPO|PROB\d\d|TEMPO|BECMG|FM\d{6})\b)", " " + body); rows, bad = [], []; now, b = groups(parts[0].split()); bad += b
    now = {"wind": None, "vis": None, "wx": [], "cloud": [], **now}; start = dict(now); later = []
    for p in parts[1:]:
        t = p.split(); prob = t.pop(0) if t[0].startswith("PROB") else None; kind = t.pop(0) if t[0] in ("TEMPO", "BECMG") or t[0].startswith("FM") else "TEMPO"
        if kind.startswith("FM"): a = z = when(kind[2:6], int(kind[6:8]))
        else: x, y = t.pop(0).split("/"); a, z = when(x), when(y)
        g, b = groups(t); bad += b
        if kind == "TEMPO": later.append(("maybe" if prob else "times", a, z, {**g}))
        else:
            now = {**({"wind": None, "vis": None, "wx": [], "cloud": []} if kind.startswith("FM") else now), **g}
            if z <= lo: start = dict(now)
            else: later.append(("change", a, z, dict(now)))
    hr = lambda t: round((min(max(t, lo), hi) - lo).total_seconds() / 3600, 2); a0 = hr(when(head[2])); rows.append({"k": "start", "a": a0, "b": a0, **start})
    for k, a, z, g in sorted(later, key=lambda r: (r[1], r[2])):
        if z > lo and a < hi: rows.append({"k": k, "a": hr(a), "b": hr(z), **g})
    return rows, hr(hi), bad
if __name__ == "__main__":
    import sys, json, pathlib
    D = dt.datetime.strptime(sys.argv[1], "%Y%m%d"); T = json.loads((pathlib.Path(__file__).resolve().parents[1] / "data" / sys.argv[1] / "official.json").read_text("utf8"))["taf"]
    for k, v in T.items():
        r, end, bad = decode(v["raw"], D); m = min(x["vis"] for x in r if x.get("vis")); print(k, "ends", end, "min vis", m, "earlier method", v["vis"], "OK" if m == v["vis"] else "DIFFERENT", "unread", bad); print("   ", v["raw"])
        for x in r: print("     ", x)
