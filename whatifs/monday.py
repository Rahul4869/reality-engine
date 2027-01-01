"""Monday's choice: every paper carries a wish label and once a week the next four films are chosen out of what lies ready. See docs/CURRENT/SYSTEM.md."""
# 1 Jan 2027; cell MONDAY_ON. Two of the wishes strangers stayed for longest, one of another kind, one never tried. It only ORDERS (order): no paper is written, bought or dropped here, and nothing it writes is public.
import datetime as dt
import json
import re

from whatifs import core
from whatifs.core import S, iso, log, now_utc, parse_iso, scrub, store

KIND = "monday"                                   # its rows on tab Stories: one a week, id MON<the Monday>
STRANGERS, FILM_LEAST, RIPE_D = 300, 100, 7       # under so many strangers in all nothing is ranked; a film speaks from day 7 and so many strangers on
MONTH_MOST, HOT_D = 2, 6                          # films of one wish in a month, but for what answers a hit; so many days a hit waits for a paper from the shelf
LOW_N, LOW_D, LOW_VIEWS = 5, 14, 1000             # so many films in a row, each so old and under so many views: opening, cover and kind are changed first
UNSEEN_N, SEEN = 5, 50                            # so many Shorts sent by the program in a row under so many views from the Shorts feed in their first two days: YouTube does not show them
READ_MOST = 60                                    # the newest films asked about in one week

# the wishes, the ones men spoke of most first (a tie goes to the first): label -> the words it is known by (a star = any ending)
WISHES = {
    "missed": ("ignor*", "miss me", "missed", "credit", "heard", "believed", "notice", "valued", "unseen", "overlooked", "sorry", "never said", "respect", "remember", "forgotten"),
    "stays": ("love", "stays", "friend", "lonely", "alone", "marry", "married", "forgot you", "kiss", "wife", "husband"),
    "strongest": ("strong", "beat", "fight", "champion", "weakest", "brilliant", "genius", "underestimat*", "best in", "first try", "unbeat*"),
    "justice": ("revenge", "stole", "steal", "taken", "betray", "cruel", "framed", "justice", "guilty", "wronged", "pay for"),
    "people_back": ("bring back", "back the one", "dead", "goodbye", "last day with", "mother", "father", "brother", "sister", "daughter", "grand", "moment from ending", "people you love", "protect", "family"),
    "undo": ("undo", "yesterday", "past", "restart", "one day ahead", "tomorrow", "lost day", "future", "as a child", "warn", "relive", "loop"),
    "never_die": ("die", "death", "immortal", "live forever", "thousand years", "ageing", "aging", "how it ends", "it all ends"),
    "truth": ("truth", "liar", "lies", "really think", "thoughts", "mind", "secret", "read people", "knew what", "know what"),
    "power": ("power", "obey", "command", "rule", "king", "queen", "kneel", "country", "army", "throne", "god", "crown", "end a war"),
    "free": ("rich", "money", "boss", "free", "escape", "prison", "locked", "debt", "say no", "treasure", "find everything", "own story"),
    "survive": ("surviv*", "last one", "be hurt", "afraid", "fear", "danger", "hunt", "trapped"),
    "chosen": ("chosen", "famous", "fame", "crowd", "everyone knew", "star of"),
    "unknown": ("nobody has seen", "nobody may open", "door", "planet", "moon", "ocean", "sea", "animal", "dream", "space", "monster", "world"),
    "other_self": ("face", "tall", "small", "giant", "invisible", "body", "fly", "two places", "anywhere", "sleep", "one second", "stop time", "with your hands", "mend"),
}
_FORM = {"power": "power", "survive": "survive", "plan": "free", "rule": "power", "limit": "stays", "known": "undo", "only_you": "truth", "rise": "strongest", "free": "unknown"}      # no word of the lists: by the film's form


def on(): return S("MONDAY_ON", bool)


# ------------------------------------------------------------------ the wish label
def _plan(d): return dict(d.get("plan") or {}, title=(d.get("plan") or {}).get("title") or d.get("title")) if isinstance(d.get("plan"), dict) else d


def _hits(text): return {k: sum(1 for w in ws if re.search(r"(?<![a-z])" + re.escape(w.strip("*")) + ("" if w[-1] == "*" else r"(?:s|es|d|ed|ing|er|est)?(?![a-z])"), text)) for k, ws in WISHES.items()}


def label(d):
    """The wish label of an idea or a paper: the one it carries; a hit's follow-up has its film's; else by the words of its wish, then of its title, then by its form. Always one of WISHES."""
    p = _plan(d); got = str(d.get("wish_label") or p.get("wish_label") or "")
    if got in WISHES: return got
    if p.get("hit") and (w := label_of(p["hit"], follow=False)): return w
    for text in (p.get("wish"), p.get("title"), p.get("premise")):
        n = _hits(" ".join(str(text or "").lower().split())); best = max(n, key=n.get)
        if n[best]: return best
    return _FORM.get(str(p.get("form") or ""), "unknown")


def _papers():
    """[(row, the paper)] of tab Stories: every film that was written."""
    from whatifs import comicfilm as CF
    return [(r, dict(d, id=str(r.get("id")))) for r, d in CF.papers()]


def label_of(fid, follow=True):
    """The wish label of one film of ours, "" = no film of that id."""
    d = next((d for _r, d in _papers() if d["id"] == str(fid)), None)
    if d is None:
        r = next((r for r in store().rows("Specials") if str(r.get("id")) == str(fid)), None)
        return label({"title": r.get("title"), "wish": r.get("premise")}) if r else ""
    if not follow: d = dict(d, plan={k: v for k, v in _plan(d).items() if k != "hit"})
    return label(d)


def kind(d): p = _plan(d); return str(p.get("tell_kind") or p.get("form") or p.get("world") or "")


def _begun():
    """The films begun, the oldest first: (when, its paper). One given up or laid back is none."""
    out = []
    for r, d in _papers():
        s = str(r.get("short_id") or "")
        if s and not s.startswith("made") or d.get("ahead") and not d.get("begun"): continue
        if t := parse_iso(d.get("begun")) or parse_iso(r.get("ts")): out.append((t, d))
    return sorted(out, key=lambda x: x[0])


# ------------------------------------------------------------------ what strangers stayed for
def _stay(yt, pub, now):
    """(strangers, seconds each of them stayed) of one film, by YouTube's own split of viewers who follow the channel and who do not; None = no answer."""
    if core.FAKE: return None
    try:
        import requests
        from whatifs import brain as BR
        from whatifs.publish import gheaders
        a = requests.get("https://youtubeanalytics.googleapis.com/v2/reports", headers=gheaders(), timeout=30, params={"ids": "channel==MINE", "startDate": BR.pacific_date(pub).isoformat(), "endDate": now.strftime("%Y-%m-%d"),
                         "filters": f"video=={yt}", "dimensions": "subscribedStatus", "metrics": "views,estimatedMinutesWatched"}).json()
        got = next((r for r in a.get("rows") or [] if r[0] == "UNSUBSCRIBED"), None)
        return (int(got[1]), 60 * float(got[2]) / int(got[1])) if got and int(got[1]) > 0 else None
    except Exception as e: log(f"Monday's choice: who stayed was not read: {scrub(e)[:100]}", "WARN"); return None


def stayed(now):
    """[(label, strangers, seconds)] of our films from day RIPE_D and FILM_LEAST strangers on. Without YouTube's split every viewer counts as a stranger."""
    from whatifs import longcold as LC
    out = []
    for r, t in LC._films(now)[-READ_MOST:]:
        if (now - t).total_seconds() < RIPE_D * 86400: continue
        got = _stay(str(r.get("yt_id")), t, now)
        if not got:
            m = LC._metric(r, t, now); sec = LC._n(r.get("sec"))
            got = (int(m["views"]), sec * m["watched"] / 100) if m["views"] and m["watched"] is not None and sec else None
        if got and got[0] >= FILM_LEAST: out.append((label_of(r.get("id")), got[0], got[1]))
    return out


def ranked(seen):
    """The labels, the one strangers stayed for longest first; [] under STRANGERS in all. A wish few people saw is drawn to the middle of all, so that one small film never beats a proven one by luck."""
    n = sum(v for _w, v, _s in seen)
    if n < STRANGERS: return []
    mid = sum(v * s for _w, v, s in seen) / n; by = {}
    for w, v, s in seen: a, b = by.get(w, (0, 0.0)); by[w] = (a + v, b + v * s)
    return sorted(by, key=lambda w: -(by[w][1] + STRANGERS * mid) / (by[w][0] + STRANGERS))


# ------------------------------------------------------------------ the choice, once a week
def _weeks():
    from whatifs import longlearn as LL, storyshort as ST
    return sorted(((str(r.get("id")), LL._load(r)) for r in ST.rows(KIND)), key=lambda x: x[0])


def choice():
    """The newest choice, {} = none yet."""
    w = _weeks(); return w[-1][1] if w else {}


def turn():
    """How often in a row LOW_N films stayed low and opening, cover and kind were changed; 0 = never."""
    try: return int(choice().get("turn") or 0) if on() else 0
    except Exception: return 0


def other_cover(): return turn() % 2 == 1      # the cover has two ways only: the other one, then the first again


def _low(old, now):
    """Did the newest LOW_N films made since the last change, all LOW_D days old, stay under LOW_VIEWS, and no younger one pass it?"""
    from whatifs import longcold as LC
    since = parse_iso(old.get("turned")); begun = {d["id"]: t for t, d in _begun()}
    ms = [LC._metric(r, t, now) for r, t in LC._films(now) if not since or begun.get(str(r.get("id")), t) >= since]
    ripe = [m for m in ms if m["age"] >= LOW_D][-LOW_N:]; young = [m for m in ms if m["age"] < LOW_D]
    return len(ripe) == LOW_N and all(m["views"] is not None and m["views"] < LOW_VIEWS for m in ripe) and not any((m["views"] or 0) >= LOW_VIEWS for m in young)


def _month(begun, now):
    """{label: films of it begun this month}; what answers a hit is not counted."""
    n = {}
    for t, d in begun:
        if t.strftime("%Y-%m") == now.strftime("%Y-%m") and not _plan(d).get("hit"): n[label(d)] = n.get(label(d), 0) + 1
    return n


def _choose(ready, begun, rank, month, wide):
    """The four places: [{"why", "wish", "paper"}]. No wish twice, none that had its films this month."""
    out, used, tried = [], set(), [label(d) for _t, d in begun]; kinds = {kind(d) for _t, d in begun[-4:]}; left = [p for p in ready if month.get(label(p), 0) < MONTH_MOST]
    def take(why, ok):
        p = next((p for p in left if label(p) not in used and ok(p)), None)
        if p: left.remove(p); used.add(label(p)); out.append({"why": why, "wish": label(p), "paper": p["id"]})
        return bool(p)
    def best():
        for w in rank:
            if w not in used and month.get(w, 0) < MONTH_MOST and take("strangers stayed", lambda p: label(p) == w): return
        w = next((w for w in rank if w not in used and month.get(w, 0) < MONTH_MOST), "")
        if w: used.add(w); out.append({"why": "strangers stayed", "wish": w, "paper": ""})      # nothing of it lies ready: the next paper of it takes the place
        else: take("in turn", lambda p: True)
    def other(): take("another kind", lambda p: kind(p) not in kinds) or take("in turn", lambda p: True)
    def new(): take("never tried", lambda p: label(p) not in tried) or take("longest ago", lambda p: label(p) not in tried[-6:]) or take("in turn", lambda p: True)
    for f in (other, new, other, new) if wide else (best, other, best, new): f()
    return out


def weekly(now=None):
    """The tick: once a week, on Monday or at the first tick after it, the next four films are chosen. Returns the choice, None = nothing to do."""
    from whatifs import comicfilm as CF, setplan as SPL
    now = now or now_utc(); key = f"MON{(now - dt.timedelta(days=now.weekday())):%Y-%m-%d}"
    if not on() or any(k == key for k, _d in _weeks()): return None
    old = choice(); begun = _begun(); low = _low(old, now); n = int(old.get("turn") or 0) + low; seen = stayed(now); rank = ranked(seen)
    got = {"at": iso(now), "four": _choose(CF._open("ready"), begun, rank, _month(begun, now), low), "strangers": sum(v for _w, v, _s in seen), "ranked": rank, **({"turn": n} if n else {}), **({"turned": iso(now)} if low else {"turned": old["turned"]} if old.get("turned") else {})}
    SPL._row(KIND, key, now, title="the next four films", json=SPL._js(got))
    log(f"Monday's choice: {', '.join(x['wish'] + ' (' + x['why'] + ')' for x in got['four']) or 'no paper lies ready'}" + ("" if rank else "; too few strangers yet to rank the wishes") + ("; opening, cover and kind are changed" if low else ""))
    return got


# ------------------------------------------------------------------ the order of what lies ready
def _hot(ready, begun, now):
    """(label, world) of a film that runs now and waits for its sister from the shelf: its follow-up was ordered within HOT_D days, no paper of that order lies ready, and no film of its wish was begun since. None = none."""
    from whatifs import longlearn as LL, storyshort as ST, worlds as W
    for r in ST.rows(LL.IDEA):
        d = LL._load(r); t = parse_iso(d.get("ordered")); fid = str(d.get("hit") or "")
        if not fid or d.get("goes_on") or not t or not dt.timedelta(0) <= now - t <= dt.timedelta(days=HOT_D) or any(str(_plan(p).get("hit") or "") == fid for p in ready): continue
        w = label_of(fid)
        if any(b >= t and label(x) == w for b, x in begun): continue
        return w, W.of(_plan(next((x for _r, x in _papers() if x["id"] == fid), {})))
    return None


def _open_places(got, begun):
    """The places of the week's choice that no film has taken yet: a film begun since takes the first that names it, else the first of its wish."""
    left = list(got.get("four") or []); at = parse_iso(got.get("at"))
    for t, d in begun:
        if not at or t < at or _plan(d).get("hit"): continue
        x = next((x for x in left if x.get("paper") == d["id"]), None) or next((x for x in left if x["wish"] == label(d)), None)
        if x: left.remove(x)
    return left


def order(papers, now=None):
    """THE ONE FUNCTION comicfilm._ready calls: the same papers, none dropped, in the order they are filmed. First what a running film put first (a Part 2, a sister); then a paper of a running film's wish in another world; then the
    open places of the week's choice; then the rest as it came (so the caller's own order, the better story first, decides among equals). A wish that had MONTH_MOST films this month goes last; the same wish never twice in a row
    while another lies ready."""
    ps = sorted(papers, key=lambda d: 0 if d.get("first") else 1)
    if not on() or len(ps) < 2: return ps
    try:
        from whatifs import worlds as W
        now = now or now_utc(); begun = _begun(); month = _month(begun, now); last = begun[-1][1] if begun else {}
        top = [p for p in ps if p.get("first")]; rest = [p for p in ps if not p.get("first")]; line = []
        def move(ok):
            p = next((p for p in rest if ok(p)), None)
            if p: rest.remove(p); line.append(p)
            return p
        hot = move(lambda p: label(p) == h[0] and W.of(_plan(p)) != h[1]) if (h := _hot(ps, begun, now)) else None
        for x in _open_places(choice(), begun): move(lambda p: p["id"] == x.get("paper")) or move(lambda p: label(p) == x["wish"])
        line += rest; free, full = [], []
        for p in line:
            w = label(p); ok = p is hot or month.get(w, 0) < MONTH_MOST; (free if ok else full).append(p)
            if ok and p is not hot: month[w] = month.get(w, 0) + 1
        out, prev = [], label(last) if last else ""
        if hot: out.append(hot); free.remove(hot); prev = label(hot)
        for part in (free, full):
            while part: p = next((p for p in part if label(p) != prev), part[0]); part.remove(p); out.append(p); prev = label(p)
        if top and last and not _plan(top[0]).get("goes_on") and label(top[0]) == label(last) and str(_plan(top[0]).get("hit") or "") != last["id"]:
            i = next((i for i, p in enumerate(out) if label(p) != label(last)), None)      # its sister from the shelf was just made: one other film between
            if i is not None: top.insert(0, out.pop(i))
        return top + out
    except Exception as e: log(f"Monday's choice: the papers keep their old order: {scrub(e)[:120]}", "WARN"); return ps


# ------------------------------------------------------------------ a film's second Short and YouTube
NOT_HERE = "YouTube has not shown our last Shorts: this second one goes to Instagram and Facebook only"


def unseen():
    """Did YouTube show none of the newest UNSEEN_N Shorts the program sent, as far as their first two days are read? One that is shown ends it."""
    from whatifs import handback as HB
    ledger = HB._ledger(); got = [r for r in HB._rows() if HB._read(r) and not HB._by_person(r, ledger)][-UNSEEN_N:]
    return len(got) == UNSEEN_N and all(HB._feed(r, HB.FIRST_DAYS) < SEEN for r in got)


def _elsewhere():
    from whatifs import release as REL
    return any(not REL.connected(p) for p in ("instagram", "facebook"))


def second_ok():
    """May a film's second Short be made at all? Not while YouTube shows none and it could go nowhere else."""
    try: return not on() or _elsewhere() or not unseen()
    except Exception as e: log(f"Monday's choice: the last Shorts were not read: {scrub(e)[:100]}", "WARN"); return True


def off_youtube(row):
    """Asked before a Short goes to YouTube: the reason why this one does not, "" = it goes. Only a film's second scene or a later one, never the next scene of a Short that took off, and only while another platform takes it."""
    try:
        from whatifs import scenecut as SC
        lid = SC.scene_of(row)
        if not on() or not lid or "follow_up=" in str(row.get("turns") or ""): return ""
        good = [str(x.get("ep")) for x in SC._state(lid)["made"] if not x.get("failed")]
        return NOT_HERE if str(row.get("id")) in good[1:] and _elsewhere() and unseen() else ""
    except Exception as e: log(f"Monday's choice: a second Short goes to YouTube too: {scrub(e)[:100]}", "WARN"); return ""
