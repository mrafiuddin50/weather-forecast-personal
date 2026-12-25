"""Turn one warning line of IMD's national bulletin into warnings by region.
A line can hold several warnings, each with its own regions ("X at isolated places over A and Y at a few places over B"), or two strengths for the same
regions ("heavy at a few places with very heavy at isolated places over A"). Each is read separately. A line that cannot be read in full is reported, never dropped."""
import re
HAZ = [("extremely heavy", "Extremely heavy rain", 4, "rain"), ("very heavy", "Heavy to very heavy rain", 3, "rain"), ("heavy snow", "Heavy snow", 2, "rain"), ("heavy (?:rain|falls?|precipitation)", "Heavy rain", 2, "rain"),
       ("severe heat ?wave", "Severe heat wave", 3, "heat"), ("heat ?wave", "Heat wave", 2, "heat"), ("warm night", "Warm night", 1, "heat"), ("hot (?:&|and) humid", "Hot and humid weather", 1, "heat"),
       ("severe cold ?wave", "Severe cold wave", 3, "cold"), ("cold ?wave", "Cold wave", 2, "cold"), ("severe cold day", "Severe cold day", 3, "cold"), ("cold day", "Cold day", 1, "cold"), ("frost", "Ground frost", 1, "cold"), ("very dense fog", "Very dense fog", 3, "fog"), ("dense fog", "Dense fog", 1, "fog"),
       ("hail", "Hail", 2, "storm"), ("thunder ?squall", "Thundersquall", 3, "storm"), ("thunder", "Thunderstorm", 2, "storm"), ("lightning", "Lightning", 2, "storm"), ("dust ?storm|dust raising", "Dust storm", 2, "wind"), ("squall", "Squally wind", 2, "wind"), ("(?:strong|gusty).{0,20}wind", "Strong wind", 2, "wind")]
START = re.compile(r"\b(?:isolated |scattered )?(?:heavy to (?=very heavy|extremely heavy)|" + "|".join(h[0] for h in HAZ) + ")", re.I)
STRONGER = re.compile(r"\bwith (?=(?:isolated )?(?:very|extremely) heavy)", re.I)
PLACES = re.compile(r"\b(?:at|in) ((?:isolated|a few|few|many|most)(?: to (?:isolated|a few|few|many|most))? (?:places|pockets|parts))")
def clauses(line):
    """[(what, regions)], both as text"""
    p = re.split(r"\bover\b", line)
    if len(p) == 1: return [(line, line)]
    out, what = [], p[0]
    for i, s in enumerate(p[1:], 1):
        m = START.search(s); last = i == len(p) - 1
        if not m: out.append([what, s]); continue          # only regions; if another "over" follows, it carries on with the same warning
        where, rest = s[:m.start()], s[m.start():]; out.append([what, where])
        if re.search(r"\bwith\s*$", where):                # "over A with very heavy at isolated places [and Y ... over B]"
            q = re.search(r"\band\s+(?=" + START.pattern + ")", rest, re.I) if not last else None
            out.append([rest[:q.start()] if q else rest, where]); what = rest[q.end():] if q else rest
        elif last: out.append([rest, where])
        else: what = rest
    return out
def read(line, regions, snowy=()):
    """({region: [[name, strength, how widespread, kind]]}, read in full?)   regions: {id: pattern}; snowy: regions where the bulletin's rain may fall as snow"""
    got, ok = {}, True
    for what, where in clauses(line):
        ids = [r for r, pat in regions.items() if re.search(pat, where)]
        for part in STRONGER.split(what):
            lead = re.split(r"\b(?:very )?likely\b|\bat (?:isolated|a few|few|many|most)\b", part)[0]; h = next((x for x in HAZ if re.search(x[0], lead, re.I)), None) or next((x for x in HAZ if re.search(x[0], part, re.I)), None)
            if not h or not ids: ok = False; continue
            pl = PLACES.search(part); gu = re.search(r"gusting to (\d+)", part); snow = h[3] == "rain" and h[2] < 4 and h[1] != "Heavy snow"
            for r in ids:
                w = [h[1] + (" or snow" if snow and (r in snowy or re.search(r"/ ?snow", part, re.I)) else "") + (f" with gusts to {gu[1]} km/h" if gu else ""), h[2], re.sub(r"(?<!a )few places", "a few places", pl[1]) if pl else "", h[3]]
                if w not in got.setdefault(r, []): got[r].append(w)
    top = max((w[1] for L in got.values() for w in L if w[3] == "rain"), default=0); need = 4 if re.search("extremely heavy", line, re.I) else 3 if re.search("very heavy", line, re.I) else 0
    return got, ok and bool(got) and top >= need
