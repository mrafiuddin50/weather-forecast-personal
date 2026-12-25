"""Pressure-level fields for the weather charts, ECMWF IFS and NOAA GFS, 40-110E 0-50N.
usage: fetch_charts.py 20261226   -> data/<day>/charts_ifs.npz and charts_gfs.npz (00Z and 12Z of the day, 05:30 and 17:30 IST)"""
import re, json, datetime as dt, concurrent.futures as cf
import numpy as np
import fetch_grids as F
F.LAT, F.LON = np.arange(0, 50.01, .5), np.arange(40, 110.01, .5)
VT = [F.DAY, F.DAY + dt.timedelta(hours=12)]; NEED = VT + [t - dt.timedelta(hours=6) for t in VT]
LEV = {850: "u v gh r t", 700: "r", 500: "u v gh t", 200: "u v gh"}
def pack(name, run, f):
    a = {}
    for k in sorted({k[0] for k in f}):
        if k == "tp": u = 1000 if name == "ifs" and max(np.nanmax(v) for q, v in f.items() if q[0] == "tp") < 5 else 1; a["rain6"] = np.stack([np.clip(f[("tp", t)] - f[("tp", t - dt.timedelta(hours=6))], 0, None) * u for t in VT])
        else: a[k] = np.stack([f[(k, t)] for t in VT])
    want = {"rain6", "msl", "sp", "u10", "v10"} | {p + str(l) for l, s in LEV.items() for p in s.split()}
    if want - set(a): raise KeyError(f"{name} missing {want - set(a)}")
    np.savez_compressed(F.OUT / f"charts_{name}.npz", lat=F.LAT, lon=F.LON, run=run.strftime("%Y-%m-%dT%H:%M"), times=np.array([t.strftime("%Y-%m-%dT%H:%M") for t in VT]), **a)
    print(name, "run", run, {k: (round(float(np.nanmin(v)), 1), round(float(np.nanmax(v)), 1)) for k, v in a.items()}, flush=True)
def ifs():
    def find(r, t):
        h = F.hrs(r, t)
        for s in (["oper"] if r.hour % 12 == 0 else ["scda", "oper"]):
            u = f"https://data.ecmwf.int/forecasts/{r:%Y%m%d}/{r:%H}z/ifs/0p25/{s}/{r:%Y%m%d%H}0000-{h}h-{s}-fc."; b = F.get(u + "index")
            if b: return u + "grib2", [json.loads(l) for l in b.decode().strip().split("\n")]
    run = next(r for r in F.runs() if find(r, VT[-1])); J = {}
    sfc = {"msl": "msl", "sp": "sp", "10u": "u10", "10v": "v10", "tp": "tp"}
    for t in NEED:
        u, ix = find(run, t)
        for x in ix:
            rng = (x["_offset"], x["_offset"] + x["_length"] - 1)
            if x["levtype"] == "sfc" and x["param"] in sfc and (t in VT or x["param"] == "tp"): J[(sfc[x["param"]], t)] = (u, rng)
            if x["levtype"] == "pl" and t in VT and x["param"] in LEV.get(int(x["levelist"]), "").split(): J[(x["param"] + str(x["levelist"]), t)] = (u, rng)
    pack("ifs", run, F.pull(J))
def gfs():
    U = "https://noaa-gfs-bdp-pds.s3.amazonaws.com/gfs.{0:%Y%m%d}/{0:%H}/atmos/gfs.t{0:%H}z.pgrb2.0p25.f{1:03d}"
    run = next(r for r in F.runs() if F.get(U.format(r, F.hrs(r, VT[-1])) + ".idx")); J = {}
    pat = {"msl": "PRMSL:mean sea", "sp": "PRES:surface", "u10": "UGRD:10 m above", "v10": "VGRD:10 m above"} | {p + str(l): {"u": "UGRD", "v": "VGRD", "gh": "HGT", "r": "RH", "t": "TMP"}[p] + f":{l} mb" for l, s in LEV.items() for p in s.split()}
    for t in NEED:
        h = F.hrs(run, t); ix = F.idx_ranges(F.get(U.format(run, h) + ".idx").decode())
        for k, p in ({} if t not in VT else pat).items():
            m = [x for x in ix if x[0].startswith(p)]
            if m: J[(k, t)] = (U.format(run, h), m[0][1:])
        m = [x for x in ix if re.search(rf"APCP:surface:0-{h} hour acc|APCP:surface:0-{h//24} day acc", x[0])]
        if m: J[("tp", t)] = (U.format(run, h), m[0][1:])
    f = F.pull(J)
    if run in NEED: f[("tp", run)] = np.zeros((len(F.LAT), len(F.LON)), "f4")  # nothing has fallen yet when the run starts
    pack("gfs", run, f)
if __name__ == "__main__":
    bad = 0
    with cf.ThreadPoolExecutor(2) as p:
        for n, x in [(f.__name__, p.submit(f)) for f in (ifs, gfs)]:
            try: x.result()
            except Exception as e: bad = 1; (F.OUT / f"charts_{n}.npz").unlink(missing_ok=True); print("NOT MADE:", n, repr(e)[:200], flush=True)
    raise SystemExit(bad)
