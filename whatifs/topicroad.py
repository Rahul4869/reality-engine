"""The road of a Short's topic: 30 found, 8 kept by free code, the proven judge decides; until it is proven a live hit of others comes first and nothing is held. See docs/CURRENT/SYSTEM.md."""
# List 2, rows 4 and 5 (23 Dec 2026, ruling 3: reach is the idea). shorts2.pick_topic asks `sift` for a bench topic and `slate_ok` for a row of the launch slate. The judge is the topic
# gate as it was proven (whatifs/topicgate.py, version() untouched); it holds a topic only when its one exam of 40 pairs passed (`holds`; topicgate.PAIRS, 23 Dec 2026). Until then it is not
# paid and holds nothing: a topic beside a NEAR live hit comes first, then the bench's order (his item 1146: more posts; the test life of 23 Dec stood still under the older rule). Never asked of: a winner's follow-up, a topic he sent, a refused film's second telling, the trial Short. Cell TOPIC_ROAD_ON.
from __future__ import annotations
import datetime as dt, json, os, re, time

from whatifs.core import FAKE, S, iso, log, now_utc, parse_iso, safe_rows, scrub

FOUND, ASKED = 30, 8                 # topics looked at a Short, and how many of them the judge reads
FIRST = 5                            # the first Shorts after his Resume: a hit over BIG views comes before a small channel's
BIG, BIG_DAYS, SMALL_DAYS = 1_000_000, 60, 14
FAMILY_N = 5                         # a family told in the last four Shorts comes last; it never makes a Short wait
STOP = set("what would happen happened happens your yours you're if if's this that there with from have were they them then than into when where which while will could should does just only ever never about after before every "
           "suddenly really actually stopped started became become turned made make".split())
# The launch slate: the hit the desk named beside each row (BRIEFS/LAUNCH_SLATE_22DEC.md section 2: public ids) and its family.
SLATE = {"1-thundercloud": {"near": "2FGshBIdFjs", "family": "F06_nature"}, "2-space-leak": {"near": "rPViU0TCdZI", "family": "F09_space"}, "3-ten-times-taller": {"near": "2d6Ciu3INeA", "family": "F03_scale"},
         "4-elevator": {"near": "5OHrckRlwOY", "family": "F05_tech"}, "5-corn-silo": {"near": "9_WNQtFkz3U", "family": "F07_places"}}
LEARN_JOB_MIN, PROOF_MIN = 60, 18    # the learning job's hour (learn.yml), and what the first proof needs of it: its own clock, the last calls and the two readings of the titles


def on(): return S("TOPIC_ROAD_ON", bool)


# ---- A LIVE HIT OF OTHERS -------------------------------------------------------------------------------------------------------------------------------
def _num(x):
    try: return float(x or 0)
    except (TypeError, ValueError): return 0.0


def _young(when, days, now):
    t = parse_iso(str(when or "")); return bool(t) and dt.timedelta(0) <= now - t <= dt.timedelta(days=days)


def live(now=None, big=False):
    """The hits of others that are live now, biggest first: a film over BIG views of the last BIG_DAYS days, and (not with `big`) a small channel's of the last SMALL_DAYS (tabs Small_Watch,
    Demand_Signals; their titles are deleted after three weeks, so is this). Rs 0."""
    now = now or now_utc(); out = {}
    for tab in ("Small_Watch", "Demand_Signals"):
        for r in safe_rows(tab):
            vid, v = str(r.get("video_id") or ""), _num(r.get("views"))
            if not vid or r.get("purged") or r.get("ring") == "reference": continue
            if (v >= BIG and _young(r.get("published"), BIG_DAYS, now)) or (not big and tab == "Small_Watch" and _young(r.get("published"), SMALL_DAYS, now)):
                out[vid] = {"id": vid, "title": str(r.get("title") or ""), "views": v}
    return sorted(out.values(), key=lambda h: -h["views"])


def _key(text): return {w.rstrip("s") for w in re.findall(r"[a-z]{3,}", str(text or "").lower()) if w not in STOP}


def near(row, hits):
    """The live hit this topic is near to, or None: the one its bench row was found by (demand), else one that shares at least half of its telling words and changes one of them (all the same = the hit's own film)."""
    try: d = json.loads(row.get("demand_json") or "{}")
    except (TypeError, ValueError): d = {}
    vid = str(d.get("video_id") or "") if isinstance(d, dict) else ""; k = _key(row.get("premise"))
    for h in hits:
        if vid and h["id"] == vid: return h
    for h in hits:
        t = _key(h["title"]); both = k & t
        if both and len(both) * 2 >= min(len(k), len(t)) and k != t: return h
    return None


def wanted(now=None):
    """The ids of the live hits a topic should stand near to now, for the bench's refill (premise._cold_fresh). Empty: road off, or a proven judge."""
    return set() if not on() or holds() else {h["id"] for h in live(now, big=first_five(now))}


# ---- THE FAMILIES AND THE COUNT ------------------------------------------------------------------------------------------------------------------------
def _made(now):
    from whatifs import shorts2 as SH
    return [r for r in SH._rows() if SH._made(r) and not SH._row_no(r)]


def first_five(now=None):
    """Are we inside the first FIRST Shorts since his Resume (cell JUDGE_FROM, written by lifetime.keep_from)? Before it: yes."""
    t0 = parse_iso(S("JUDGE_FROM")); return not t0 or sum(1 for r in _made(now) if (parse_iso(r.get("made")) or t0) > t0) < FIRST


def _families(now):
    """The families of the newest FAMILY_N - 1 made Shorts."""
    fam = {str(b.get("premise") or "").strip().lower(): str(b.get("family") or "") for b in safe_rows("Premise_Bench")}
    of = lambda r: SLATE.get(str(r.get("slate") or ""), {}).get("family") or fam.get(str(r.get("premise") or "").strip().lower()) or ""
    return {of(r) for r in _made(now)[-(FAMILY_N - 1):]} - {""}


# ---- THE ROAD ------------------------------------------------------------------------------------------------------------------------------------------
def holds():
    """May the topic judge pass and refuse topics? Its exam is passed, for the version in use."""
    from whatifs import topicgate as TPG
    return TPG.ready()[0]


def unrefused(rows):
    """The bench rows the proven judge has not refused (its newest verdict under the version in use). A refused topic stays READY: without this the same best ASKED would be kept at every
    try and the ninth never read (the reader of 23 Dec 2026). No proven judge: every row."""
    from whatifs import topicgate as TPG
    return [b for b in rows if TPG._newest(str(b.get("premise") or "")) != "fail"] if holds() else list(rows)


def sieve0(rows, now=None):
    """The free half: of the first FOUND topics those step 0 lets through, at most ASKED - beside a live hit first, then by the code's own score, else in the bench's order."""
    from whatifs import topicgate as TPG
    hits = live(now); got = []
    for i, b in enumerate(rows[:FOUND]):
        why, score = TPG.step0(str(b.get("headline") or ""), "", str(b.get("premise") or ""))
        if not why: got.append((not near(b, hits), -score, i, b))
    return [g[3] for g in sorted(got, key=lambda g: g[:3])[:ASKED]]


def sift(rows, now=None):
    """The bench topics a Short may be made from, best first; a family of the last four Shorts comes last. Proven judge: it reads the ASKED and those it passes come, highest first. No proof:
    nothing is paid and nothing is held - a topic beside a near live hit comes first (in the first FIRST Shorts one over BIG before a small channel's), then the others in the bench's order;
    only what the free check keeps away from (topicgate.STAY_AWAY) is left out."""
    from whatifs import topicgate as TPG
    now = now or now_utc(); hits = live(now); fams = _families(now); rows = unrefused(rows); out = []
    late = [b for b in rows if str(b.get("family") or "") in fams]
    for some in ([b for b in rows if b not in late], late):
        if holds():
            for b in sieve0(sorted(some, key=lambda b: not near(b, hits)), now):      # beside a live hit first, before the list is cut at FOUND
                st, why = TPG.judge(str(b["premise"]), "", "short", title=str(b.get("headline") or ""), family=str(b.get("family") or ""))
                if st == "pass": out.append((-sum(int(x) for x in re.findall(r"\d+", why)[:2]), len(out), b))
            if out: return [g[2] for g in sorted(out, key=lambda g: g[:2])]
        else:
            top = live(now, big=True) if first_five(now) else hits
            beside = [(0 if near(b, top) else 1 if h else 2, dict(b, near=h) if h else b) for b in some if not TPG.step0(str(b.get("headline") or ""), "", str(b.get("premise") or ""))[0] for h in [near(b, hits)]]
            out += [b for _k, b in sorted(beside, key=lambda g: g[0])]
    if not out: log(f"topic road: none of {len(rows)} topics is made now - the {'judge passed none' if holds() else 'free check keeps away from all of them'}", "WARN")
    return out


def why_none(now=None):
    """Why no topic may be told now, in his words (shorts2._no_topic_told)."""
    return "the topic check passed none of the topics on the list." if on() and holds() else "the list has no topic left that no Short has used."


# ---- THE LAUNCH SLATE ----------------------------------------------------------------------------------------------------------------------------------
def read(ids):
    """{id: {id, title, views, published}} of public films, read now (one free request); a film that is gone is missing. Raises when YouTube does not answer."""
    if FAKE: return {v: {"id": v, "title": "", "views": 2.0 * BIG, "published": iso(now_utc() - dt.timedelta(days=9))} for v in ids}
    import requests
    from whatifs.core import gheaders
    r = requests.get("https://www.googleapis.com/youtube/v3/videos", headers=gheaders(), params={"part": "snippet,statistics", "id": ",".join(ids)}, timeout=30); r.raise_for_status()
    return {str(x["id"]): {"id": str(x["id"]), "title": str((x.get("snippet") or {}).get("title") or ""), "views": _num((x.get("statistics") or {}).get("viewCount")), "published": (x.get("snippet") or {}).get("publishedAt")} for x in r.json().get("items", [])}


def slate_ok(row, now=None):
    """(may it be told now, why not): the proven judge passes it, or - no proof - its named hit still stands with over BIG views, however old, or another live one stands near it. A no burns nothing: the row stays open."""
    from whatifs import topicgate as TPG
    if not on(): return True, ""
    now = now or now_utc(); prem, mark = str(row.get("premise") or ""), SLATE.get(str(row.get("id") or ""), {})
    if holds():
        st, why = TPG.judge(prem, "", "short", title=str(row.get("title") or ""), family=mark.get("family", "")); return st == "pass", f"the topic judge: {why}"
    if near({"premise": prem}, live(now, big=True)): return True, ""
    if not mark.get("near"): return False, "no live hit stands near it"
    try: h = read([mark["near"]]).get(mark["near"])
    except Exception as e: return False, f"its near hit could not be read ({scrub(e)[:80]})"
    if not h: return False, "its near hit is gone"
    if h["views"] < BIG: return False, f"its near hit has {h['views']:,.0f} views: not over a million"      # its age refuses nothing (the desk, 23 Dec 2026): the five were judged one by one before, the 60 days are for new topics
    return True, ""


# ---- A THING THE VIEWER HAS TOUCHED THIS WEEK (ruling 7, move 7: the weakest bet - noted by code, asked of nothing, read at TOUCH_N Shorts) ------------
TOUCH_N = 20
TOUCH = set("bottle phone pill finger hand foot skin hair nail tooth teeth tongue eye ear nose egg backyard yard garden spinner shower bath bathtub toilet sink tap bed pillow blanket shoe sock shirt jacket jean car bus bike door "
            "window elevator lift stair mirror fridge oven stove kettle microwave cup glass plate spoon fork knife coffee tea water soda soap key chair table couch sofa desk lamp bulb switch battery charger screen laptop keyboard "
            "tv remote coin money bag backpack umbrella bread rice salt sugar milk ice cheese pizza apple banana chocolate candy gum toothbrush toothpaste towel pen pencil paper book ball balloon dog cat dust sand rain".split())

def touched(text):
    """"yes" when the premise names a thing most people touch every week, else "no"."""
    ws = set(re.findall(r"[a-z]+", str(text or "").lower())); return "yes" if ws & TOUCH or {w[:-1] for w in ws if w.endswith("s")} & TOUCH else "no"

def touch_line(now=None):
    """The weekly mail's one line once TOUCH_N of our Shorts have their 48-hour views: with such a thing against without. It changes nothing. [] before, and when one side has under five."""
    import statistics
    from whatifs import lifetime as LIFE, shorts2 as SH
    life = {str(r.get("video_key") or ""): r for r in safe_rows(LIFE.TAB)}; mark = {str(b.get("premise") or "").strip().lower(): str(b.get("touched") or "") for b in safe_rows("Premise_Bench")}; got = {"yes": [], "no": []}
    for r in SH._rows():
        x = life.get(str(r.get("id"))) or {}; v = LIFE.step(LIFE._js(x.get("marks")), LIFE._js(x.get("days") or "[]"), int(_num(x.get("covered"))), 0)["views"]
        if v != "": got[mark.get(str(r.get("premise") or "").strip().lower()) or touched(r.get("premise"))].append(_num(v))
    y, n = got["yes"], got["no"]
    if len(y) + len(n) < TOUCH_N or min(len(y), len(n)) < 5: return []
    return [f"A side look, nothing changes by it: {len(y)} of your {len(y) + len(n)} Shorts were about a thing people touch every week. Half of those got over {statistics.median(y):,.0f} views in 48 hours, half of the others over {statistics.median(n):,.0f}."]


# ---- THE PROOF -----------------------------------------------------------------------------------------------------------------------------------------
def first_proof():
    """The daily learning job: the topic judge that was NEVER proven is proven once, when he said yes to its price (his cell TOPIC_EXAM_OK), the film judge is ready and the month's growth room can pay (its own money door is asked again inside).
    A row, whatever it says, and this never starts it again. Never raises."""
    from whatifs import filmjudge as FJ, governor as G, publicdoor as PD, shorts2 as SH, topicgate as TPG
    from whatifs.manage import paused
    try:
        from whatifs import storyshort as STY
        if not S("TOPIC_EXAM_OK", bool) or STY.on(): return None      # his yes first (23 Dec 2026): nothing starts and nothing is written; no story is asked of this judge
        if not on() or paused() or TPG._rows(TPG.CALIBRATED) or not PD.judge_ready(SH.FMT.SLATE_FORMS[0])[0]: return None
        t0 = float(os.environ.get("WI_JOB_T0") or 0)
        if t0 and LEARN_JOB_MIN - (time.time() - t0) / 60 < PROOF_MIN: log("topic gate: its first proof waits for a day whose learning job has room for it"); return None      # row 19 (23 Dec 2026): it ran the job over its hour in the test life
        most = TPG.EXAM_MOST_INR
        if FJ.run_bound() < most or not G.extras_allowed(most, kind="extra")[0]: return None
        log(f"topic gate: its first proof starts (at most Rs {most:.0f})"); return TPG.calibrate()
    except Exception as e: log(f"topic gate: its first proof was not started: {scrub(str(e))[:160]}", "WARN"); return None
