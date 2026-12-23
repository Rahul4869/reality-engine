"""Do winners on OLD accounts carry an unrelated past? (help desk 4, 23 Dec 2026, item 1221: is our channel's past a lock?)

Read only: the official YouTube Data API (channels, playlistItems, videos; 1 unit each), nothing is written anywhere. The list of accounts comes in with the
start of the job ("|@handle|@handle|..."; an empty first name = our own channel, the control: Studio says how big its hidden past is) and is never printed:
an account is a number in the log, a figure is rounded to two digits, no title is shown.
THE PAST of an account = the views of its lifetime that no listed film holds, and the views of listed films from before its present series (its films after the
last break of BREAK_D days or more).
"""
import datetime as dt, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PASS, BREAK_D, FIRST_N, LIMIT = 900, 180, 10, 700      # views of a passed first test | days without a film that end a series | its first films | units of the day's 10,000 at most

class Stop(Exception): pass

def count(names, get, now, limit=LIMIT):
    from whatifs.smallwatch import dur_s
    r = {"at": now, "units": 0, "stopped": False, "rows": [], "why": set()}
    def call(what, **q):
        if r["units"] + 1 > limit: raise Stop
        r["units"] += 1; return get(what, **q)
    def one(name):
        it = (call("channels", part="id,snippet,statistics,contentDetails", **({"forHandle": name} if name else {"mine": "true"})).get("items") or [None])[0]
        if not it: return None
        up = ((it.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads"); life = int((it.get("statistics") or {}).get("viewCount") or 0); ids, tok = [], None
        while up:
            p = call("playlistItems", part="contentDetails", playlistId=up, maxResults=50, **({"pageToken": tok} if tok else {}))
            ids += [x["contentDetails"]["videoId"] for x in p.get("items") or []]; tok = p.get("nextPageToken")
            if not tok: break
        films = []
        for a in range(0, len(ids), 50):
            for v in call("videos", part="snippet,statistics,contentDetails", id=",".join(ids[a:a + 50])).get("items") or []:
                films.append((str(v["snippet"]["publishedAt"])[:10], int((v.get("statistics") or {}).get("viewCount") or 0), dur_s((v.get("contentDetails") or {}).get("duration")), str(v["snippet"].get("categoryId") or "")))
        films.sort(key=lambda f: f[0]); day = lambda f: dt.date.fromisoformat(f[0]); at = max([i for i in range(1, len(films)) if (day(films[i]) - day(films[i - 1])).days >= BREAK_D] or [0]); now_ = films[at:]; ripe = [f for f in now_ if (now.date() - day(f)).days >= 2]
        listed = sum(f[1] for f in films)
        return {"opened": str(it["snippet"]["publishedAt"])[:7], "life": life, "listed": listed, "gone": life - listed, "all": len(films), "oldest": films[0][0][:7] if films else "-", "kinds": sorted({f[3] for f in films[:at]}),
                "before_n": at, "before": sum(f[1] for f in films[:at]), "start": now_[0][0][:7] if now_ else "-", "films": len(ripe), "pass": sum(f[1] >= PASS for f in ripe), "first": sum(f[1] >= PASS for f in ripe[:FIRST_N]),
                "first_n": len(ripe[:FIRST_N]), "best": max([f[1] for f in ripe] or [0])}
    for name in names:
        try: r["rows"].append(one(name))
        except Stop: r["stopped"] = True; break
        except Exception as e: r["rows"].append(None); m = re.search(r"HTTP \d{3}", str(e)); r["why"].add(m[0] if m else type(e).__name__)      # never its words: they can hold the name
    return r

def _two(n):
    """Rounded to two digits: 51,234 -> 51,000."""
    n = int(n); k = max(0, len(str(abs(n))) - 2); return f"{round(n, -k):,}"

def report(r):
    out = [f"PAST COUNT read {r['at']:%Y-%m-%d %H:%M} UTC, {r['units']} units" + (" - STOPPED at its own limit" if r["stopped"] else "") + (f", not read for: {', '.join(sorted(r['why']))}" if r["why"] else ""),
           f"number | opened | lifetime views | in listed films | in films that are gone | listed films, first one | before its present series: films, views, YouTube categories | series since: films, over {PASS}, of its first {FIRST_N}, best"]
    for k, x in enumerate(r["rows"]):
        out.append(f"{k:2d} | not read" if x is None else f"{k:2d} | {x['opened']} | {_two(x['life'])} | {_two(x['listed'])} | {_two(x['gone'])} | {x['all']}, {x['oldest']} | {x['before_n']}, {_two(x['before'])}, {' '.join(x['kinds']) or '-'} | {x['start']}: {x['films']}, {x['pass']}, {x['first']} of {x['first_n']}, {_two(x['best'])}")
    return "\n".join(out)

def ask(what, **q):
    import requests
    from whatifs.core import gheaders
    a = requests.get("https://www.googleapis.com/youtube/v3/" + what, params=q, headers=gheaders(), timeout=30)
    if a.status_code == 404: return {}
    if a.status_code >= 300: raise RuntimeError(f"HTTP {a.status_code}")
    return a.json() or {}

def main():
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f: text = ((json.load(f).get("inputs") or {}).get("accounts") or "")
    names = [x.strip() for x in text.split("|")]
    if len(names) < 2 or any(n and not n.startswith("@") for n in names): sys.exit("no list of accounts came in with the start")
    print(report(count(names, ask, dt.datetime.now(dt.timezone.utc))))

if __name__ == "__main__": main()
