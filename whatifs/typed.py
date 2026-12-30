"""Weekly YouTube autocomplete suggestions for what-if wishes, kept on tab Stories. See docs/CURRENT/SYSTEM.md."""
import datetime as dt, json, re, time
import requests
from whatifs import core

KIND, ROW, URL = "typedwords", "TW", "https://suggestqueries.google.com/complete/search"
WEEK_D, KEEP_D, MAX, TIMEOUT_S, WAIT_S = 7, 21, 60, 8, 2
STARTS = ("what if you could", "what if you had", "what if you were", "what if you became", "what if you woke up",
          "what if you never", "what if your", "what if everyone", "what if nobody", "what if time", "what if animals", "what if one")
_WORD = re.compile(r"^[a-z]+(?: [a-z]+){3,13}$")

def on(): return core.S("TYPED_WORDS_ON", bool)

def _load():
    rows = [r for r in core.safe_rows("Stories") if r.get("kind") == KIND]
    try: d = json.loads(rows[-1].get("json") or "{}") if rows else {}
    except (TypeError, ValueError): d = {}
    return d if isinstance(d, dict) else {}

def _save(st, now):
    from whatifs import setplan as SPL
    SPL._row(KIND, ROW, now, title="What people type into YouTube this week", note=f"{len(st.get('lines') or [])} typed line(s)", json=json.dumps(st, separators=(",", ":")))

def _clean(line):
    w = " ".join(str(line or "").split()).lower()
    from whatifs import comicidea as CI
    return w if _WORD.fullmatch(w) and not CI.unsafe(line=w) else ""

def _fake():
    from whatifs import fakes
    return [{"q": q, "line": w} for q, w in zip(STARTS, fakes.TYPED_WORDS) if _clean(w)]

def _ask(get):
    if core.FAKE and get is None: return _fake()
    fresh, seen = [], set()
    for k, q in enumerate(STARTS):
        if k: time.sleep(WAIT_S)
        r = (get or requests.get)(URL, params={"client": "firefox", "ds": "yt", "hl": "en", "gl": "us", "q": q}, timeout=TIMEOUT_S)
        if r.status_code != 200: raise ValueError(f"HTTP {r.status_code}")
        d = r.json()
        if not isinstance(d, list) or len(d) < 2 or not isinstance(d[1], list): raise ValueError("unreadable reply")
        for raw in d[1]:
            w = _clean(raw)
            if w and w not in seen:
                seen.add(w); fresh.append({"q": q, "line": w})
                if len(fresh) >= MAX: break
        if len(fresh) >= MAX: break
    if not fresh: raise ValueError("no clean lines")
    return fresh

def week(now=None, get=None):
    if not on(): return []
    now = now or core.now_utc()
    st = _load(); last = core.parse_iso(str(st.get("week") or ""))
    if last and now < last + dt.timedelta(days=WEEK_D): return []
    try: fresh = _ask(get)
    except Exception as e:
        st["week"] = core.iso(now); _save(st, now)
        core.log(f"typed words: no new lines ({core.scrub(type(e).__name__ + ': ' + str(e))[:100]})", "WARN")
        return []
    st = {"week": core.iso(now), "at": core.iso(now), "lines": fresh}; _save(st, now)
    return [x["line"] for x in fresh]

def lines(most=24):
    if not on() or not isinstance(most, int) or isinstance(most, bool) or most <= 0: return []
    st = _load(); at = core.parse_iso(str(st.get("at") or ""))
    if not at or (core.now_utc() - at) > dt.timedelta(days=KEEP_D): return []
    groups = {q: [x.get("line") for x in st.get("lines") or [] if isinstance(x, dict) and x.get("q") == q and x.get("line")] for q in STARTS}
    out = []
    while len(out) < most and any(groups.values()):
        for q in STARTS:
            if groups[q] and len(out) < most: out.append(groups[q].pop(0))
    return out
