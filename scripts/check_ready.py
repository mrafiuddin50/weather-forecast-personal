"""Is the page complete enough to publish?  usage: check_ready.py 20261226 [sources]
Stops with an error, so that the page already online stays, when something essential is missing. Lesser gaps are listed; the page names them itself.
"sources" only prints what was and was not read."""
import sys, json, os, pathlib, datetime as dt
H = pathlib.Path(__file__).resolve().parents[1]; O = H / "data" / sys.argv[1]; f = O / "page.json"
if "sources" in sys.argv:
    o = json.loads((O / "official.json").read_text("utf8")) if (O / "official.json").exists() else {}
    for k, v in (o.get("status") or {}).items(): print("ok     " if v["ok"] else "NOT OK ", k, v["note"])
    print("could not be read:", o.get("missing")); sys.exit()
if not f.exists(): sys.exit("NOT READY: there is no page.json")
P = json.loads(f.read_text("utf8")); bad, note = [], []; out = H / "out"; D = dt.datetime.strptime(sys.argv[1], "%Y%m%d")
if P["day"] != f"{D:%Y-%m-%d}": bad.append(f"the data is for {P['day']}")
full = sum(sum(x is not None for x in s.get("rain") or []) >= 8 for s in P["sub"])
if full < 30: bad.append(f"only {full} regions have rain from eight or more models")
if len(P["cities"]) < 75: bad.append(f"only {len(P['cities'])} cities")
if sum(c["maxm"] is None for c in P["cities"]) > 5: bad.append("temperatures are missing for many cities")
if P["imd"].get("by") == "map": note.append("IMD's warnings are from its regional map, not the bulletin")
if not P["imd"]["issued"]: bad.append("IMD's warnings could not be read")
else:
    h = (dt.datetime.strptime(P["fetched"][:16], "%Y-%m-%dT%H:%M") + dt.timedelta(hours=5.5) - dt.datetime.strptime(P["imd"]["issued"][:16], "%Y-%m-%dT%H:%M")).total_seconds() / 3600
    if h > 30: bad.append(f"IMD's bulletin is {h:.0f} hours old")
C = P.get("charts") or {}; pics = len(list((out / "charts").glob("*.webp")))
if not C: bad.append("no weather charts")
elif len(C) < 2: note.append(f"weather charts from {list(C)[0]} only")
if pics != 8 * len(C): bad.append(f"{pics} chart pictures, {8 * len(C)} expected")
page = out / "index.html"
if not page.exists() or page.stat().st_size < 1_500_000 or P["text"]["title"] not in page.read_text("utf8")[:3000]: bad.append("the built page is missing, too small or for another day")
note += [f"{k}: {v.get('why', 'failed')}" for k, v in P["grid_status"].items() if not v.get("ok")] + [f"not read: {k}" for k in P.get("missing") or {}] + [f"IMD line not understood: {x}" for x in P["unread_warnings"]]
t = [("NOT READY: " + "; ".join(bad)) if bad else f"READY: {P['text']['title']}. {P['text']['h1']}"] + ["also: " + x for x in note]
(O / "ready.txt").write_text("\n".join(t), "utf8"); print(*t, sep="\n")
if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8").write("\n\n".join(t) + "\n")
sys.exit(1 if bad else 0)
