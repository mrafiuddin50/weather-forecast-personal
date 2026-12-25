"""Four-panel weather charts from charts_<model>.npz (see scripts/fetch_charts.py).
usage: draw_charts.py <data folder> <font folder> <model: ifs|gfs> <time index: 0|1> <output png> [web folder]"""
import sys, datetime as dt, pathlib
import numpy as np, geopandas as gpd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.patheffects as pe
from matplotlib import font_manager as fm
from scipy.ndimage import gaussian_filter as gs, minimum_filter, maximum_filter
D, FONT, MODEL, I, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]).resolve(), sys.argv[3], int(sys.argv[4]), sys.argv[5]; WEB = pathlib.Path(sys.argv[6]) if len(sys.argv) > 6 else None  # with a web folder: four separate panels without titles or keys, larger lettering
for f in FONT.glob("*.ttf"): fm.fontManager.addfont(str(f))
fm.fontManager.ttflist = [f for f in fm.fontManager.ttflist if f.name != "Familjen Grotesk" or pathlib.Path(f.fname).resolve().parent == FONT]
plt.rcParams.update({"font.family": "Familjen Grotesk", "font.size": 13 if WEB else 11}); print(fm.findfont("Familjen Grotesk", fallback_to_default=False).split("/")[-1])
z = np.load(D / f"charts_{MODEL}.npz"); lat, lon = z["lat"], z["lon"]; g = lambda k: z[k][I].astype(float); KT = 1.94384
coast = gpd.read_file(pathlib.Path.home() / ".local/share/cartopy/shapefiles/natural_earth/physical/ne_50m_coastline.shp").cx[35:115, -5:55]
sub = gpd.read_file(D / "subdivisions.geojson"); sub = sub[~sub.SUBDIV.isin(["Lakshdweep", "Andaman & Nicobar Islands"])].copy(); sub["geometry"] = sub.buffer(.02); india = gpd.GeoSeries([sub.union_all().buffer(-.02).simplify(.03)])
INK, GREY = "#1d2b33", "#8b979e"; high = gs(g("sp"), 1) < 85000; halo = [pe.withStroke(linewidth=2.5, foreground="white")]
fig, ax = plt.subplots(2, 2, figsize=(10.4, 9.8) if WEB else (15, 13.2)); fig.subplots_adjust(left=.03, right=.985, top=.925, bottom=.065, wspace=.16 if WEB else .05, hspace=.2)
def base(a, title, sub_):
    coast.plot(ax=a, color=GREY, lw=.7, zorder=3); india.boundary.plot(ax=a, color=INK, lw=1.1, zorder=4); a.set_xlim(45, 105); a.set_ylim(3, 45); a.set_aspect(1.08)
    a.set_xticks(range(50, 105, 10), [f"{x}°E" for x in range(50, 105, 10)]); a.set_yticks(range(10, 45, 10), [f"{y}°N" for y in range(10, 45, 10)]); a.tick_params(length=0, colors="#5b6870"); [s.set_color("#c5ced3") for s in a.spines.values()]
    if WEB: return
    a.set_title(title, loc="left", fontsize=14, fontweight=600, color=INK, pad=22); a.text(0, 1.012, sub_, transform=a.transAxes, color="#4a5860", fontsize=11, va="bottom")
def barbs(a, u, v, mask=None, n=9 if WEB else 6):
    s = (slice(None, None, n), slice(None, None, n)); u, v = u * KT, v * KT
    if mask is not None: u, v = np.where(mask, np.nan, u), np.where(mask, np.nan, v)
    a.barbs(lon[s[1]], lat[s[0]], u[s], v[s], length=4.6, linewidth=.55, color="#38464e", zorder=5)
def lines(a, f, lev, col=INK, lw=1.1, ls="-", fmt="%d"):
    c = a.contour(lon, lat, f, lev, colors=col, linewidths=lw, linestyles=ls, zorder=6); t = a.clabel(c, fmt=fmt, fontsize=11 if WEB else 9.5); plt.setp(t, path_effects=halo)
def bar(a, m, label, ticks=None):
    if WEB: return
    p = a.get_position(); c = fig.colorbar(m, cax=fig.add_axes([p.x0, p.y0 - .030, p.width * .55, .009]), orientation="horizontal", ticks=ticks, format="%g"); c.outline.set_visible(False); c.ax.tick_params(length=0, labelsize=10); fig.text(p.x0 + p.width * .565, p.y0 - .0255, label, fontsize=10.5, va="center", color="#4a5860")
BL = ["#cfeefb", "#8fd6f5", "#3fb1e5", "#0f7fc0", "#0a4f86", "#f0592b"]
fig.canvas.draw()
# 1 surface
a = ax[0, 0]; base(a, "Surface", "Sea-level pressure (hPa, every 2), rain and snow in past 6 hours, 10 m wind. Grey: high ground"); hs = gs(g("sp"), 3) < 88500; a.contourf(lon, lat, hs.astype(float), [.5, 1.5], colors=["#eceff1"], zorder=.5); p = g("msl") / 100; ps = gs(p, 1.6)
m = a.contourf(lon, lat, g("rain6"), [.5, 2, 5, 10, 20, 40, 200], colors=BL, zorder=1); barbs(a, g("u10"), g("v10"), hs); lines(a, np.where(hs, np.nan, ps), np.arange(980, 1060, 2)); fig.canvas.draw(); bar(a, m, "mm of water in 6 hours", [.5, 2, 5, 10, 20, 40])
for f, s, c in ((minimum_filter, "L", "#d1392b"), (maximum_filter, "H", "#0a4f86")):
    for j, i in zip(*np.where((f(ps, 25) == ps) & ~high)):
        if 47 < lon[i] < 103 and 5 < lat[j] < 43: a.text(lon[i], lat[j], s, color=c, fontsize=19, fontweight=700, ha="center", va="center", path_effects=halo, zorder=8); a.text(lon[i], lat[j] - 1.5, f"{ps[j, i]:.0f}", color=c, fontsize=9.5, ha="center", va="center", path_effects=halo, zorder=8)
# 2 850 hPa
a = ax[0, 1]; base(a, "850 hPa, about 1.5 km up", "Relative humidity, wind, height (m, every 20). Grey: ground is above this level")
m = a.contourf(lon, lat, np.where(high, np.nan, np.clip(g("r850"), 0, 100)), [60, 70, 80, 90, 100.1], colors=["#dff3e4", "#a9dcb6", "#5fb97c", "#1f8a4c"], zorder=1); a.contourf(lon, lat, high.astype(float), [.5, 1.5], colors=["#e3e7ea"], zorder=1)
barbs(a, g("u850"), g("v850"), high); lines(a, np.where(high, np.nan, gs(g("gh850"), 1.2)), np.arange(1300, 1700, 20)); bar(a, m, "relative humidity, %", [60, 70, 80, 90, 100])
# 3 500 hPa
a = ax[1, 0]; base(a, "500 hPa, about 5.5 km up", "Spin of the air (vorticity), wind, height (m, every 40), temperature (°C, dashed)")
la = np.deg2rad(lat)[:, None]; R = 6.371e6; dx = np.deg2rad(.5) * R; vo = np.gradient(g("v500"), axis=1) / (dx * np.cos(la)) - np.gradient(g("u500") * np.cos(la), axis=0) / (dx * np.cos(la)); vo = gs(vo * 1e5, 1)
m = a.contourf(lon, lat, vo, [4, 8, 12, 16, 24, 60], colors=["#fdeccd", "#fbcb85", "#f79a3e", "#e5601f", "#a82e12"], zorder=1); barbs(a, g("u500"), g("v500")); lines(a, gs(g("gh500"), 1), np.arange(5000, 6000, 40)); lines(a, gs(g("t500") - 273.15, 1.2), np.arange(-45, 0, 5), "#c23b6b", .9, "--"); bar(a, m, "vorticity, per 100,000 seconds", [4, 8, 12, 16, 24])
# 4 200 hPa
a = ax[1, 1]; base(a, "200 hPa, about 12 km up", "Jet stream speed, wind, height (m, every 80)"); sp = np.hypot(g("u200"), g("v200")) * KT
m = a.contourf(lon, lat, sp, [60, 80, 100, 120, 140, 220], colors=["#dfe5f7", "#b3c0ec", "#7f8fdc", "#5257bd", "#33257f"], zorder=1); barbs(a, g("u200"), g("v200")); lines(a, gs(g("gh200"), 1), np.arange(10800, 12800, 80)); bar(a, m, "wind speed, knots", [60, 80, 100, 120, 140])
t = dt.datetime.fromisoformat(str(z["times"][I])); r = dt.datetime.fromisoformat(str(z["run"])); ist = t + dt.timedelta(hours=5.5); NAME = {"ifs": "ECMWF IFS", "gfs": "NOAA GFS"}[MODEL]
fig.text(.03, .982, f"{NAME} forecast for {ist:%H:%M} IST, {ist:%A} {ist.day} {ist:%B %Y}", fontsize=19, fontweight=700, color=INK, va="top")
fig.text(.03, .012, f"Run started {r:%H:%M} UTC, {r.day} {r:%B}. Wind barbs: short line 5 knots, long line 10, triangle 50. India outline from IMD's public map layer; other national borders are not drawn.", fontsize=11, color="#4a5860")
if WEB:
    [x.set_visible(False) for x in fig.texts]; fig.canvas.draw(); WEB.mkdir(parents=True, exist_ok=True)
    for n, a in enumerate(ax.flat):
        fig.savefig(WEB / f"{MODEL}{I}_{n}.webp", dpi=200, facecolor="white", bbox_inches=a.get_tightbbox().transformed(fig.dpi_scale_trans.inverted()).padded(.05), pil_kwargs={"quality": 86})
else: fig.savefig(OUT, dpi=130, facecolor="white")
b = (lat >= 29.5) & (lat <= 32.5); q = (lon >= 74) & (lon <= 77); w = np.ix_(b, q); print(MODEL, t, "Punjab box: rh850 %.0f  u850 %.1f v850 %.1f m/s  rh700 %.0f  gh500 %.0f  max vort %.0f  max200 %.0f kt  rain6 %.1f" % (np.nanmean(np.where(high, np.nan, g("r850"))[w]), g("u850")[w].mean(), g("v850")[w].mean(), g("r700")[w].mean(), g("gh500")[w].mean(), vo[w].max(), sp[(lat > 20) & (lat < 40)][:, (lon > 65) & (lon < 95)].max(), g("rain6")[w].mean()))
row = np.argmin(abs(lat - 32.5)); k = (lon >= 55) & (lon <= 85); h = gs(g("gh500"), 1)[row][k]; print("500 trough at 32.5N lies near", lon[k][np.argmin(h)], "E", round(h.min()))
