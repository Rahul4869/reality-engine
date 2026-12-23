"""How many Shorts of small channels pass YouTube's first test: early December beside 19-23 December (help desk 4, 23 Dec 2026).

Read only: three calls of the official YouTube Data API (channels, playlistItems, videos; 1 unit each), nothing is written anywhere. The list of channels
comes in with the start of the job ("@handle:subscribers|@handle|...") and is never printed: the log holds counts only, a channel is a number there.
A film counts when it is at most 3 minutes long, was posted in one of the two windows and is at least two days old. The size of a channel is the number on
the list (read 12-13 December, before the films of window B); only a channel without one is asked today: no channel is judged by what a hit made of it.
"""
import datetime as dt, json, os, re, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WINDOWS = {"A": (1, 12), "B": (19, 23)}      # days of December 2026, both ends included, UTC
FIRST = "2026-12-01"; LAST = "2026-12-23"
PASS, NONE = 900, 20                         # views: the first test is passed; nobody was shown the film
BIG, TINY = 20_000, 100                      # subscribers
OLD_H, SHORT_S = 48, 180
LIMIT = 700                                  # units of the day's 10,000 this count may take at most

class Stop(Exception): pass

def count(chans, get, now, limit=LIMIT):
    from whatifs.smallwatch import dur_s
    r = {"at": now, "asked": len(chans), "read": 0, "gone": 0, "refused": 0, "big": 0, "unsaid": 0, "young": 0, "units": 0, "stopped": False, "films": [], "tiny": set()}
    def call(what, **q):
        if r["units"] + 1 > limit: raise Stop
        r["units"] += 1; return get(what, **q)
    def one(k, handle, subs):
        it = (call("channels", part="id,statistics,contentDetails", forHandle=handle).get("items") or [None])[0]
        up = (((it or {}).get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
        if not up: r["gone"] += 1; return
        if subs is None: subs = float((it.get("statistics") or {}).get("subscriberCount") or 0)
        if subs >= BIG: r["big"] += 1; return
        ids, tok, more = [], None, True
        while more:
            p = call("playlistItems", part="contentDetails", playlistId=up, maxResults=50, **({"pageToken": tok} if tok else {}))
            for x in p.get("items") or []:
                c = x.get("contentDetails") or {}; day = str(c.get("videoPublishedAt") or "")
                if day[:10] < FIRST: more = False; break
                if day[:10] <= LAST and c.get("videoId"): ids.append((c["videoId"], day))
            tok = p.get("nextPageToken"); more = more and bool(tok)
        when = dict(ids); got = []
        for a in range(0, len(ids), 50):
            for v in call("videos", part="statistics,contentDetails", id=",".join(i for i, _ in ids[a:a + 50])).get("items") or []:
                s = dur_s((v.get("contentDetails") or {}).get("duration")); n = (v.get("statistics") or {}).get("viewCount"); t = dt.datetime.fromisoformat(when[v["id"]].replace("Z", "+00:00"))
                if not 0 < s <= SHORT_S: continue
                if (now - t).total_seconds() < OLD_H * 3600: r["young"] += 1; continue
                if n is None: r["unsaid"] += 1; continue
                got.append((k, t.day, int(n)))
        r["films"] += got; r["read"] += 1
        if subs < TINY: r["tiny"].add(k)
    for k, (handle, subs) in enumerate(chans, 1):
        try: one(k, handle, subs)
        except Stop: r["stopped"] = True; break
        except Exception as e:
            r["refused"] += 1; m = re.search(r"HTTP \d{3}", str(e)); r.setdefault("why", m[0] if m else type(e).__name__)      # never its words: they can hold the address with the name in it
    for name, ok in (("all", lambda k: True), ("under100", lambda k: k in r["tiny"])):
        r[name] = {w: _sum([v for k, d, v in r["films"] if ok(k) and a <= d <= b]) for w, (a, b) in WINDOWS.items()}
    return r

def _sum(views): return {"n": len(views), "pass": sum(v >= PASS for v in views), "none": sum(v < NONE for v in views)}

def report(r):
    def line(s): return f"{s['pass']} of {s['n']} passed {PASS} views" + (f" ({s['pass'] / s['n']:.0%}); {s['none']} under {NONE} views ({s['none'] / s['n']:.0%})" if s["n"] else "")
    out = [f"NICHE COUNT read {r['at']:%Y-%m-%d %H:%M} UTC, {r['units']} units" + (f" - STOPPED at its own limit, the list is not finished" if r["stopped"] else ""),
           f"channels: asked {r['asked']}, read {r['read']}, {BIG:,} subscribers or more {r['big']}, gone {r['gone']}, refused {r['refused']}" + (f" ({r['why']})" if r.get("why") else ""),
           f"films left out: {r['young']} under {OLD_H} hours old, {r['unsaid']} without a number"]
    for name, words in (("all", f"under {BIG:,} subscribers"), ("under100", f"under {TINY} subscribers")):
        out.append(words); out += [f"  {a:2d}-{b} December: {line(r[name][w])}" for w, (a, b) in WINDOWS.items()]
    both = {k for k, d, _ in r["films"] if d <= WINDOWS["A"][1]} & {k for k, d, _ in r["films"] if d >= WINDOWS["B"][0]}
    out.append(f"the {len(both)} channels that posted in both windows"); out += [f"  {a:2d}-{b} December: {line(_sum([v for k, d, v in r['films'] if k in both and a <= d <= b]))}" for a, b in WINDOWS.values()]
    out.append("day by day (all, then under 100 subscribers)")
    for d in range(1, 24):
        x, y = (_sum([v for k, e, v in r["films"] if e == d and (all_ or k in r["tiny"])]) for all_ in (True, False))
        out.append(f"  {d:2d} December: {x['pass']}/{x['n']} passed, {x['none']} under {NONE} | {y['pass']}/{y['n']}, {y['none']}")
    out.append("channel by channel (number on the list: passed/films, early December, then 19-23 December, middle views of each)")
    for k in sorted({k for k, _, _ in r["films"]}):
        a, b = ([v for j, d, v in r["films"] if j == k and lo <= d <= hi] for lo, hi in WINDOWS.values())
        out.append(f"  {k:3d}{' tiny' if k in r['tiny'] else '     '} {_sum(a)['pass']}/{len(a)}  {_sum(b)['pass']}/{len(b)}  {int(statistics.median(a)) if a else '-'}  {int(statistics.median(b)) if b else '-'}")
    return "\n".join(out)

def ask(what, **q):
    import requests
    from whatifs.core import gheaders
    a = requests.get("https://www.googleapis.com/youtube/v3/" + what, params=q, headers=gheaders(), timeout=30)
    if a.status_code == 404: return {}
    if a.status_code >= 300: raise RuntimeError(f"HTTP {a.status_code}")
    return a.json() or {}

def main():
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f: text = ((json.load(f).get("inputs") or {}).get("channels") or "")
    chans = [(h.strip(), float(s) if s.strip() else None) for h, _, s in (x.partition(":") for x in text.split("|")) if h.strip().startswith("@")]
    if not chans: sys.exit("no channel came in with the start")
    r = count(chans, ask, dt.datetime.now(dt.timezone.utc)); print(report(r))
    if not r["read"]: sys.exit("no channel could be read")

if __name__ == "__main__": main()
