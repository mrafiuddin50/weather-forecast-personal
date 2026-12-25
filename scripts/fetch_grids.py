"""Download the parts of each global model that cover India for one calendar day (18Z to 18Z, about 23:30 to 23:30 IST).
usage: fetch_grids.py 20261226   -> data/<day>/grid_<model>.npz and grid_status.json. Picks the newest run that covers the whole day, so never one that starts after the day has begun."""
import sys, json, time, datetime as dt, concurrent.futures as cf, pathlib, re
import numpy as np, requests, eccodes as ec
DAY = dt.datetime.strptime(sys.argv[1], "%Y%m%d"); ONLY = sys.argv[2].split(",") if len(sys.argv) > 2 else None
OUT = pathlib.Path(__file__).resolve().parents[1] / "data" / sys.argv[1]; OUT.mkdir(parents=True, exist_ok=True)
T0, T1 = DAY - dt.timedelta(hours=6), DAY + dt.timedelta(hours=18)
LAT, LON = np.arange(5, 38.01, .25), np.arange(66, 99.01, .25); NOW = dt.datetime.utcnow()
S = requests.Session(); S.headers["User-Agent"] = "forecast-research-client/1.0"; S.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=48))
ECMWF, COPY = "https://data.ecmwf.int/forecasts/", "https://storage.googleapis.com/ecmwf-open-data/"  # the same open data; ECMWF's own server is often overloaded just after a run comes out
def get(url, rng=None, tries=4):
    if url.startswith(ECMWF):
        try: b = get(url.replace(ECMWF, COPY), rng, 2)
        except IOError: b = None
        if b: return b
    for k in range(tries):
        try:
            r = S.get(url, headers={"Range": f"bytes={rng[0]}-{rng[1]}"} if rng else {}, timeout=60)
            if r.status_code in (200, 206): return r.content
            if r.status_code in (403, 404): return None
        except requests.RequestException: pass
        time.sleep(1.5 * (k + 1))
    raise IOError("gave up on " + url)
def decode(b):
    g = ec.codes_new_from_message(b)
    try:
        ni, nj = ec.codes_get(g, "Ni"), ec.codes_get(g, "Nj"); la0, la1 = ec.codes_get(g, "latitudeOfFirstGridPointInDegrees"), ec.codes_get(g, "latitudeOfLastGridPointInDegrees")
        lo0, d = ec.codes_get(g, "longitudeOfFirstGridPointInDegrees"), ec.codes_get(g, "iDirectionIncrementInDegrees"); ec.codes_set(g, "missingValue", 1e20)
        v = ec.codes_get_values(g).reshape(nj, ni); v = np.where(v > 1e19, np.nan, v)
    finally: ec.codes_release(g)
    la, lo = np.linspace(la0, la1, nj), (lo0 + d * np.arange(ni)) % 360
    o = np.argsort(lo); lo, v = lo[o], v[:, o]
    if la[0] > la[-1]: la, v = la[::-1], v[::-1]
    # bilinear to the common 0.25 degree grid (exact where the model already uses it)
    i = np.clip(np.searchsorted(la, LAT + 1e-6) - 1, 0, nj - 2); j = np.clip(np.searchsorted(lo, LON + 1e-6) - 1, 0, ni - 2)
    a, b_ = ((LAT - la[i]) / (la[i + 1] - la[i]))[:, None], ((LON - lo[j]) / (lo[j + 1] - lo[j]))[None]
    a, b_ = np.round(a, 4), np.round(b_, 4)
    return ((1 - a) * ((1 - b_) * v[np.ix_(i, j)] + b_ * v[np.ix_(i, j + 1)]) + a * ((1 - b_) * v[np.ix_(i + 1, j)] + b_ * v[np.ix_(i + 1, j + 1)])).astype("f4")
def runs(step=6, back=8):
    r = min(NOW, T0).replace(minute=0, second=0, microsecond=0); r -= dt.timedelta(hours=r.hour % step)
    return [r - dt.timedelta(hours=step * k) for k in range(back)]
hrs = lambda r, t: int((t - r).total_seconds() // 3600)
TIMES = [T0 + dt.timedelta(hours=3 * k) for k in range(9)]
def pull(jobs):  # {key: (url, range)} -> {key: field}
    with cf.ThreadPoolExecutor(32) as p: return {k: decode(b) for k, b in zip(jobs, p.map(lambda j: get(*jobs[j]), jobs)) if b}
def idx_ranges(txt):
    L = [l.split(":") for l in txt.strip().split("\n")]
    return [(":".join(l[3:6]), int(l[1]), int(L[i + 1][1]) - 1 if i + 1 < len(L) else int(l[1]) + 3_000_000) for i, l in enumerate(L)]
def stack(f, name): return np.stack([f[(name, t)] for t in TIMES])
def save(m, run, **a):
    np.savez_compressed(OUT / f"grid_{m}.npz", lat=LAT, lon=LON, times=np.array([t.strftime("%Y-%m-%dT%H:%M") for t in TIMES]), run=run.strftime("%Y-%m-%dT%H:%M"), **a); return run
# ---------- NOAA GFS, hourly ----------
def gfs():
    U = "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{0:%Y%m%d}/{0:%H}/atmos/gfs.t{0:%H}z.pgrb2.0p25.f{1:03d}"
    run = next(r for r in runs() if get(U.format(r, hrs(r, T1)) + ".idx"))
    H = [T0 + dt.timedelta(hours=k) for k in range(25)]
    want = {"t2": r"TMP:2 m above", "d2": r"DPT:2 m above", "u10": r"UGRD:10 m above", "v10": r"VGRD:10 m above", "vis": r"VIS:surface", "msl": r"PRMSL", "tcc": r"TCDC:entire atmosphere:(\d+ hour fcst|anl)", "gust": r"GUST:surface", "sno": r"SNOD:surface", "z500": r"HGT:500 mb", "u500": r"UGRD:500 mb", "v500": r"VGRD:500 mb"}
    with cf.ThreadPoolExecutor(16) as p: ix = dict(zip(H, p.map(lambda t: idx_ranges(get(U.format(run, hrs(run, t)) + ".idx").decode()), H)))
    J = {}
    for t in H:
        for n, pat in want.items():
            m = [x for x in ix[t] if re.search(pat, x[0])]
            if m: J[(n, t)] = (U.format(run, hrs(run, t)), m[0][1:])
        h = hrs(run, t)
        m = [x for x in ix[t] if re.search(rf"APCP:surface:0-{h} hour acc|APCP:surface:0-{h//24} day acc", x[0])]
        if m: J[("tp", t)] = (U.format(run, h), m[0][1:])
    f = pull(J); n = lambda k: np.stack([f[(k, t)] for t in H])
    if run == T0: f[("tp", T0)] = np.zeros_like(f[("t2", T0)])  # nothing has fallen yet when the run starts
    tp = n("tp"); a = {k: n(k) for k in want}; a["t2"] -= 273.15; a["d2"] -= 273.15
    np.savez_compressed(OUT / "grid_gfs_hourly.npz", lat=LAT, lon=LON, times=np.array([t.strftime("%Y-%m-%dT%H:%M") for t in H]), run=run.strftime("%Y-%m-%dT%H:%M"), rain=np.clip(np.diff(tp, axis=0), 0, None), **a)
    return save("gfs", run, t2=a["t2"][::3], u10=a["u10"][::3], v10=a["v10"][::3], msl=a["msl"][::3], rain=np.clip(np.diff(tp[::3], axis=0), 0, None), total=tp[-1] - tp[0], tmin=a["t2"].min(0), tmax=a["t2"].max(0))
# ---------- ECMWF IFS and AIFS ----------
def ecm(kind):
    d, st = {"ifs": ("ifs/0p25/{s}", None), "aifs": ("aifs-single/0p25/oper", 6)}[kind]
    def url(r, h, ext):
        for s in (["oper"] if kind == "aifs" or r.hour % 12 == 0 else ["oper", "scda"]):
            yield f"https://data.ecmwf.int/forecasts/{r:%Y%m%d}/{r:%H}z/{d.format(s=s)}/{r:%Y%m%d%H}0000-{h}h-{s}-fc.{ext}"
    def find(r, h):
        for u in url(r, h, "index"):
            b = get(u)
            if b: return u.replace(".index", ".grib2"), [json.loads(l) for l in b.decode().strip().split("\n")]
    run = next(r for r in runs() if find(r, hrs(r, T1)))
    TT = TIMES if kind == "ifs" else TIMES[::2]; J = {}
    want = {"2t": "t2", "2d": "d2", "10u": "u10", "10v": "v10", "msl": "msl", "tp": "tp", "sf": "sf", "tcc": "tcc", "mn2t3": "mn", "mx2t3": "mx", "10fg": "gust", "10fg3": "gust"}
    with cf.ThreadPoolExecutor(9) as p: F = dict(zip(TT, p.map(lambda t: find(run, hrs(run, t)), TT)))
    for t in TT:
        for x in F[t][1]:
            if x["levtype"] == "sfc" and x["param"] in want: J[(want[x["param"]], t)] = (F[t][0], (x["_offset"], x["_offset"] + x["_length"] - 1))
    f = pull(J); a = {}
    for k in ("t2", "d2", "u10", "v10", "msl", "tcc", "mn", "mx", "gust", "sf"):
        if all((k, t) in f for t in TT[1:]): a[k] = np.stack([f[(k, t)] for t in TT if (k, t) in f])
    for k in ("t2", "d2", "mn", "mx"):
        if k in a: a[k] -= 273.15
    tp = np.stack([f[("tp", t)] for t in TT]); u = 1000 if np.nanmax(tp) < 5 else 1  # metres -> mm for IFS
    if "sf" in a: s = a.pop("sf"); a["snow"] = (s[-1] - s[0]) * (1000 if np.nanmax(s) < 5 else 1)
    return save(kind, run, rain=np.clip(np.diff(tp, axis=0), 0, None) * u, total=(tp[-1] - tp[0]) * u, tmin=np.minimum(a["t2"].min(0), a["mn"][-8:].min(0)) if "mn" in a else a["t2"].min(0), tmax=np.maximum(a["t2"].max(0), a["mx"][-8:].max(0)) if "mx" in a else a["t2"].max(0), step=st or 3, **{k: v for k, v in a.items() if k not in ("mn", "mx")})
# ---------- ECMWF ensemble: 50 members and control ----------
def ens():
    U = "https://data.ecmwf.int/forecasts/{0:%Y%m%d}/{0:%H}z/ifs/0p25/enfo/{0:%Y%m%d%H}0000-{1}h-enfo-ef.{2}"
    run = next(r for r in runs() if get(U.format(r, hrs(r, T1), "index")))
    J, TT = {}, TIMES[::2]
    with cf.ThreadPoolExecutor(5) as p: IX = dict(zip(TT, p.map(lambda t: [json.loads(l) for l in get(U.format(run, hrs(run, t), "index")).decode().strip().split("\n")], TT)))
    for t in TT:
        for x in IX[t]:
            if x["levtype"] != "sfc" or x["param"] not in ("tp", "2t"): continue
            if x["param"] == "tp" and t not in (T0, T1): continue
            J[(x["param"], t, int(x.get("number", 0)))] = (U.format(run, hrs(run, t), "grib2"), (x["_offset"], x["_offset"] + x["_length"] - 1))
    f = pull(J); M = sorted({k[2] for k in f if k[0] == "tp"})
    tp = np.stack([f[("tp", T1, m)] - f[("tp", T0, m)] for m in M]); u = 1000 if np.nanmax(tp) < 5 else 1
    t2 = np.stack([[f[("2t", t, m)] for t in TT] for m in M]) - 273.15
    return save("ens", run, total=np.clip(tp, 0, None) * u, tmin=t2.min(1), tmax=t2.max(1), members=np.array(M))
# ---------- NOAA GEFS: 30 members and control ----------
def gefs():
    U = "https://noaa-gefs-pds.s3.amazonaws.com/gefs.{0:%Y%m%d}/{0:%H}/atmos/pgrb2sp25/ge{1}.t{0:%H}z.pgrb2s.0p25.f{2:03d}"
    M = ["c00"] + [f"p{k:02d}" for k in range(1, 31)]
    run = next(r for r in runs() if get(U.format(r, "p30", hrs(r, T1)) + ".idx")); TT = [T0 + dt.timedelta(hours=6 * k) for k in range(1, 5)]
    K = [(m, t) for m in M for t in TT]
    with cf.ThreadPoolExecutor(32) as p: IX = dict(zip(K, p.map(lambda k: idx_ranges(get(U.format(run, k[0], hrs(run, k[1])) + ".idx").decode()), K)))
    J = {}
    for k in K:
        h = hrs(run, k[1])
        for n, pat in {"tp": rf"APCP:surface:{h-6}-{h} hour acc", "mn": r"TMIN:2 m", "mx": r"TMAX:2 m"}.items():
            x = [y for y in IX[k] if re.search(pat, y[0])]
            if x: J[(n,) + k] = (U.format(run, k[0], h), x[0][1:])
    f = pull(J); g = lambda n: np.stack([[f[(n, m, t)] for t in TT] for m in M])
    return save("gefs", run, total=g("tp").sum(1), tmin=g("mn").min(1) - 273.15, tmax=g("mx").max(1) - 273.15, members=np.array(M))
# ---------- Environment Canada GEM ----------
def gem():
    def base(r, h): return f"https://dd.weather.gc.ca/{r:%Y%m%d}/WXO-DD/model_gdps/15km/{r:%H}/{h:03d}/"
    for r in runs(12, 4):
        b = get(base(r, hrs(r, T1)))
        if b and b"grib2" in b: run = r; break
    names = re.findall(r'href="([^"]+grib2)"', b.decode()); (OUT / "gem_names.txt").write_text("\n".join(names))
    want = {"t2": r"_(TMP|AirTemp)_(AGL-2m|TGL_2)", "u10": r"_(UGRD|WindU)_(AGL-10m|TGL_10)", "v10": r"_(VGRD|WindV)_(AGL-10m|TGL_10)", "msl": r"_(PRMSL|Pressure)_MSL", "tp": r"GDPS_(Precip-Accum_Sfc|APCP_Sfc)"}
    pick = {k: next((n for n in names if re.search(p, n)), None) for k, p in want.items()}
    if not all(pick.values()): raise KeyError(str(pick))
    h1 = hrs(run, T1); J = {(k, t): (base(run, hrs(run, t)) + n.replace(f"PT{h1:03d}H", f"PT{hrs(run, t):03d}H").replace(f"P{h1:03d}", f"P{hrs(run, t):03d}"), None) for k, n in pick.items() for t in TIMES}
    f = pull(J); t2 = stack(f, "t2") - 273.15; tp = stack(f, "tp")
    return save("gem", run, t2=t2, u10=stack(f, "u10"), v10=stack(f, "v10"), msl=stack(f, "msl"), rain=np.clip(np.diff(tp, axis=0), 0, None), total=tp[-1] - tp[0], tmin=t2.min(0), tmax=t2.max(0))
def one(n):
    t = time.time()
    try: r = ALL[n](); return n, {"ok": True, "run": r.strftime("%Y-%m-%dT%H:%MZ"), "seconds": round(time.time() - t)}
    except Exception as e: import traceback; traceback.print_exc(); return n, {"ok": False, "why": repr(e)[:200], "seconds": round(time.time() - t)}
ALL = {"gfs": gfs, "ifs": lambda: ecm("ifs"), "aifs": lambda: ecm("aifs"), "ens": ens, "gefs": gefs, "gem": gem}
if __name__ == "__main__":
    P = OUT / "grid_status.json"; st = json.loads(P.read_text()) if P.exists() else {}
    with cf.ThreadPoolExecutor(6) as p:
        for n, s in p.map(one, ONLY or ALL): st[n] = s; print(n, s, flush=True)
    P.write_text(json.dumps(st, indent=1))
    for n in ONLY or ALL:
        q = OUT / f"grid_{n}.npz"
        if q.exists():
            z = np.load(q); print(n, {k: (z[k].shape, round(float(np.nanmin(z[k])), 1), round(float(np.nanmax(z[k])), 1)) for k in z.files if z[k].dtype.kind == "f" and k not in ("lat", "lon")})
