"""Measure on the pressure-level fields what the weather chart text says: sea-level pressure, winds, western trough, jet stream, lows at sea, humidity and wind by region.
facts(folder, regions) -> {"ifs": {"run", "t": [morning, evening]}, "gfs": ...}, or {} when a model's file is missing. Times are 05:30 and 17:30 IST."""
import numpy as np
from scipy.ndimage import gaussian_filter as gs
from shapely import contains_xy
PLAINS = ("Punjab", "Haryana, Chd & Delhi", "West Uttar Pradesh", "East Uttar Pradesh", "Bihar")
SOUTH = ("Telangana", "Rayalaseema", "Tamilnadu & Puducherry", "Costal Karnataka", "North Interior Karnataka", "South Interior Karnataka", "Kerala", "Coastal Andhra Pradesh", "Marathwada", "Vidarbha", "Madhya Maharashtra", "Chattisgarh")
def wind(u, v):  # mean wind: speed in km/h and the direction it blows from
    u, v = float(np.mean(u)), float(np.mean(v)); return {"kmh": round(np.hypot(u, v) * 3.6), "from": round(float(np.degrees(np.arctan2(-u, -v))) % 360)}
def one(z, i, reg):
    lat, lon = z["lat"], z["lon"]; f = lambda k: z[k][i].astype(float); lo, la = np.meshgrid(lon, lat); o = {}
    # trough at 500 hPa along 32.5N: lowest point that has higher heights within 20 degrees on both sides
    gh = gs(f("gh500"), 1); row = gh[np.argmin(abs(lat - 32.5))]; best = (0, None)
    for j in np.where((lon >= 48) & (lon <= 92))[0]:
        d = min(row[max(0, j - 40):j].max(initial=-1), row[j + 1:j + 41].max(initial=-1)) - row[j]
        if d > best[0] and row[j] == row[max(0, j - 4):j + 5].min(): best = (d, float(lon[j]))
    o["trough"] = {"lon": best[1], "depth": round(float(best[0]))} if best[0] >= 40 else None
    def low(a, box, r, need):  # deepest point whose whole surrounding ring is higher by at least "need"
        k = (la >= box[0]) & (la <= box[1]) & (lo >= box[2]) & (lo <= box[3]); v = np.where(k, a, np.inf)
        for n in np.argsort(v, axis=None)[:60]:
            y, x = np.unravel_index(n, a.shape); d2 = np.hypot(la - lat[y], (lo - lon[x]) * np.cos(np.deg2rad(lat[y]))); q = abs(d2 - r) < .4
            if np.isfinite(v[y, x]) and a[y, x] == a[d2 <= 2].min() and a[q].min() - a[y, x] >= need: return {"lat": float(lat[y]), "lon": float(lon[x]), "v": round(float(a[y, x]), 1)}
    o["low500"] = low(gh, (24, 44, 50, 92), 5, 20); p = gs(f("msl") / 100, 1); high = gs(f("sp"), 1) < 95000
    o["lowsea"] = low(np.where(high, 1100, p), (6, 25, 58, 96), 5, 3)
    s = np.hypot(f("u200"), f("v200")) * 1.94384; k = (la > 20) & (la < 40) & (lo > 65) & (lo < 95); n = np.argmax(np.where(k, s, -1)); y, x = np.unravel_index(n, s.shape); o["jet"] = {"kt": round(float(s[y, x])), "lat": float(lat[y]), "lon": float(lon[x])}
    # sea-level pressure, only where the ground is low enough for it to mean something
    flat = ~high; ind = {r: q & flat for r, q in reg.items() if (q & flat).sum() >= 4}; every = np.any(list(ind.values()), 0); ps = lambda q, k: k(p[q])
    top, bot = np.where(every, p, -1), np.where(every, p, 9999); who = lambda n: next(r for r, q in ind.items() if q.flat[n]); o["p"] = {"hi": [round(float(top.max()), 1), who(top.argmax())], "lo": [round(float(bot.min()), 1), who(bot.argmin())]}
    bx = lambda a, b, c, d: (la >= a) & (la <= b) & (lo >= c) & (lo <= d) & flat; o["p"]["north"], o["p"]["south"] = round(float(p[bx(25, 30, 74, 88)].mean()), 1), round(float(p[bx(8, 13, 75, 80)].mean()), 1)
    pl = np.any([ind[r] for r in PLAINS if r in ind], 0); o["plains"] = {"dp": round(float(np.ptp(p[pl])), 1), "kmh": round(float(np.hypot(f("u10"), f("v10"))[pl].mean() * 3.6))}
    big = np.where((gs(f("sp"), 3) >= 88500) & (la >= 25), gs(f("msl") / 100, 1.6), -1); y, x = np.unravel_index(big.argmax(), big.shape); o["high"] = {"v": round(float(big.max())), "lat": float(lat[y]), "lon": float(lon[x])}
    o["sea"] = {}
    for n, b in {"the Arabian Sea": (8, 22, 60, 72), "the Bay of Bengal": (8, 20, 82, 93)}.items():
        q = bx(*b); s10 = np.where(q, gs(np.hypot(f("u10"), f("v10")), 1), -1); o["sea"][n] = wind(f("u10")[q], f("v10")[q]) | {"max": round(float(s10.max() * 3.6))}
    m = gs(f("sp"), 1) < 85000; o["w850"] = {r: wind(f("u850")[q & ~m], f("v850")[q & ~m]) for r, q in reg.items() if (q & ~m).sum() >= 4}
    # spreading of air at 200 hPa over each region (positive: air leaves, so it has to be replaced from below)
    dx = np.deg2rad(.5) * 6.371e6; c = np.cos(np.deg2rad(lat))[:, None]; dv = np.gradient(gs(f("u200"), 2), axis=1) / (dx * c) + np.gradient(gs(f("v200"), 2) * c, axis=0) / (dx * c)
    o["div200"] = {r: round(float(dv[q].mean() * 1e5), 1) for r, q in reg.items() if q.sum() >= 4}; so = np.any([reg[r] for r in SOUTH if r in reg], 0); o["south500"] = round(float(np.hypot(f("u500"), f("v500"))[so].mean() * 3.6))
    o["rh850"] = {r: round(float(f("r850")[q & ~m].mean())) for r, q in reg.items() if (q & ~m).sum() >= 4}  # only where the level is above ground
    return o
def facts(folder, g):
    out = {}
    for n in ("ifs", "gfs"):
        try:
            z = np.load(folder / f"charts_{n}.npz"); lo, la = np.meshgrid(z["lon"], z["lat"]); reg = {r.SUBDIV: contains_xy(r.geometry.buffer(.25), lo, la) for r in g.itertuples()}
            out[n] = {"run": str(z["run"]), "t": [one(z, i, reg) for i in (0, 1)]}
        except Exception as e: print("chart facts not made for", n, repr(e)[:160])
    return out
if __name__ == "__main__":
    import sys, pathlib, json, geopandas as gpd
    O = pathlib.Path(__file__).resolve().parents[1] / "data" / sys.argv[1]; g = gpd.read_file(O / "subdivisions.geojson")[["SUBDIV", "geometry"]]; g["geometry"] = g.buffer(0)
    for n, v in facts(O, g).items():
        for t in v["t"]: print(n, {k: x for k, x in t.items() if k not in ("rh850", "w850", "div200")}, "| J&K spreading", t["div200"].get("Jammu and Kashmir and Ladakh"), "Punjab", t["w850"].get("Punjab"), t["rh850"].get("Punjab"))
