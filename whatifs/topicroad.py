"""The road of a Short's topic: 30 found, 8 kept by free code, the proven judge or a live hit of others decides, and no family twice in five. See docs/CURRENT/SYSTEM.md."""
# List 2, rows 4 and 5 (23 Dec 2026, ruling 3: reach is the idea). shorts2.pick_topic asks `sift` for a bench topic and `slate_ok` for a row of the launch slate. The judge is the topic
# gate as it was proven (whatifs/topicgate.py, version() untouched); it holds a topic only when its own 15 pairs AND the ten held-out pairs below passed (`holds`). Until then it is not
# paid and a topic is made only beside a NEAR live hit. Never asked of: a winner's follow-up, a topic he sent, a refused film's second telling, the trial Short. Cell TOPIC_ROAD_ON.
from __future__ import annotations
import datetime as dt, json, os, re, time

from whatifs.core import FAKE, S, cost_mark, iso, log, now_utc, parse_iso, safe_rows, scrub, store

FOUND, ASKED = 30, 8                 # topics looked at a Short, and how many of them the judge reads
FIRST = 5                            # the first Shorts after his Resume: their hit has over BIG views
BIG, BIG_DAYS, SMALL_DAYS = 1_000_000, 60, 14
FAMILY_N, FAMILY_WAIT_D = 5, 2       # no family twice in five Shorts; a topic waits for that at most two days after the last Short, or nothing would ever be made again
STOP = set("what would happen happened happens your yours you're if if's this that there with from have were they them then than into when where which while will could should does just only ever never about after before every "
           "suddenly really actually stopped started became become turned made make".split())
# The launch slate: the hit the desk named beside each row (BRIEFS/LAUNCH_SLATE_22DEC.md section 2: public ids) and its family.
SLATE = {"1-thundercloud": {"near": "2FGshBIdFjs", "family": "F06_nature"}, "2-space-leak": {"near": "rPViU0TCdZI", "family": "F09_space"}, "3-ten-times-taller": {"near": "2d6Ciu3INeA", "family": "F03_scale"},
         "4-elevator": {"near": "5OHrckRlwOY", "family": "F05_tech"}, "5-corn-silo": {"near": "9_WNQtFkz3U", "family": "F07_places"}}
# THE HELD-OUT PAIRS: ten (high, low) films of one channel, posted within days of each other (the study of 23 Dec 2026). No pair of topicgate.PAIRS is among them. Titles are read at run time, never kept.
HELD_OUT = (("9AXOjHwur_w", "eNvwXCSCi3k"), ("O8W5uq0RzPg", "tBKPY0ja5w4"), ("4TXBRQ-3oZw", "i1Ndrv4PjLA"), ("IrsHFsVhL8o", "sef1XT9uDO8"), ("MCgVP8OKo5c", "R86MuZAmdM8"),
            ("BoHBOOExqds", "Gi4El225vKE"), ("XlN1Ms4T6NU", "p_Sw0ZGn_rw"), ("gyOZv_ckZQU", "QQCgvUtiIvc"), ("ob4_mDwWkM0", "ZAgoY0dzP2U"), ("ZQnJl6rQs50", "FbJsxhgeDyU"))
HELD = "heldout"                     # its row on Feature_Ledger, beside topicgate.CALIBRATED
HELD_CLOCK_S = 5 * 60
LEARN_JOB_MIN, PROOF_MIN = 60, 18    # the learning job's hour (learn.yml), and what the first proof needs of it: its own clock, the held-out pairs', and a last call each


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
    """The ids of the live hits a topic must stand near to now, for the bench's weekly refill (premise._cold_fresh): a bench full of far topics would stop every Short. Empty: road off, or a proven judge."""
    return set() if not on() or holds() else {h["id"] for h in live(now, big=first_five(now))}


# ---- THE FAMILIES AND THE COUNT ------------------------------------------------------------------------------------------------------------------------
def _made(now):
    from whatifs import shorts2 as SH
    return [r for r in SH._rows() if SH._made(r) and not SH._row_no(r)]


def first_five(now=None):
    """Are we inside the first FIRST Shorts since his Resume (cell JUDGE_FROM, written by lifetime.keep_from)? Before it: yes."""
    t0 = parse_iso(S("JUDGE_FROM")); return not t0 or sum(1 for r in _made(now) if (parse_iso(r.get("made")) or t0) > t0) < FIRST


def _families(now):
    """(the families of the newest FAMILY_N - 1 made Shorts, hours since the last one)."""
    fam = {str(b.get("premise") or "").strip().lower(): str(b.get("family") or "") for b in safe_rows("Premise_Bench")}; rows = _made(now)[-(FAMILY_N - 1):]
    of = lambda r: SLATE.get(str(r.get("slate") or ""), {}).get("family") or fam.get(str(r.get("premise") or "").strip().lower()) or ""
    t = parse_iso(rows[-1].get("made")) if rows else None
    return {of(r) for r in rows} - {""}, t


# ---- THE ROAD ------------------------------------------------------------------------------------------------------------------------------------------
def holds():
    """May the topic judge pass and refuse topics? Its own proof is good for the version in use, and so are the held-out pairs (cell TOPIC_HELDOUT_MIN; 0 = not asked)."""
    from whatifs import topicgate as TPG
    if not TPG.ready()[0]: return False
    if S("TOPIC_HELDOUT_MIN", int) <= 0: return True
    rs = [r for r in TPG._rows(HELD) if TPG._ev(r).get("version") == TPG.version()]
    return bool(rs) and rs[-1].get("status") == "pass"


def sieve0(rows, now=None):
    """The free half: of the first FOUND topics those step 0 lets through, at most ASKED - beside a live hit first, then by the code's own score, else in the bench's order."""
    from whatifs import topicgate as TPG
    hits = live(now); got = []
    for i, b in enumerate(rows[:FOUND]):
        why, score = TPG.step0(str(b.get("headline") or ""), "", str(b.get("premise") or ""))
        if not why: got.append((not near(b, hits), -score, i, b))
    return [g[3] for g in sorted(got, key=lambda g: g[:3])[:ASKED]]


def sift(rows, now=None):
    """The bench topics a Short may be made from, best first. Proven judge: it reads the ASKED and those it passes come, highest first. No proof: nothing is paid, and only a topic beside a
    near live hit comes, in the bench's order (the first FIRST Shorts: a hit over BIG). A family of the last four Shorts waits, at most FAMILY_WAIT_D days after the last one."""
    from whatifs import topicgate as TPG
    now = now or now_utc(); fams, last = _families(now); late = [b for b in rows if str(b.get("family") or "") in fams]; waits = last is not None and now - last < dt.timedelta(days=FAMILY_WAIT_D)
    new = [b for b in rows if b not in late]; out = []
    for some in ([new] if waits else [new, late]):
        if holds():
            for b in sieve0(some, now):
                st, why = TPG.judge(str(b["premise"]), "", "short", title=str(b.get("headline") or ""), family=str(b.get("family") or ""))
                if st == "pass": out.append((-sum(int(x) for x in re.findall(r"\d+", why)[:2]), len(out), b))
            out.sort(key=lambda g: g[:2]); got = [g[2] for g in out]
        else:
            hits = live(now, big=first_five(now)); keep = {id(b) for b in sieve0(some, now)} if len(some) > ASKED else None
            got = [dict(b, near=near(b, hits)) for b in some[:FOUND] if near(b, hits) and (keep is None or id(b) in keep) and not TPG.step0(str(b.get("headline") or ""), "", str(b.get("premise") or ""))[0]]
        if got: return got
    log(f"topic road: none of {min(len(rows), FOUND)} topics is made now" + (" - the judge passed none" if holds() else f": no live hit {'over a million views ' if first_five(now) else ''}stands near one") + (f"; {len(late)} wait, their family was told in the last four Shorts" if late and waits else ""), "WARN")
    return []


def why_none(now=None):
    """Why no topic may be told now, in his words (shorts2._no_topic_told)."""
    if not on(): return "the list has no topic left that no Short has used."
    if holds(): return "the topic check passed none of the topics on the list."
    return ("your first five Shorts are made only about a topic close to another channel's film with over a million views in the last 60 days, and none on the list is close to one now." if first_five(now) else
            "a Short is made only about a topic close to a film of another channel that is doing well now, and none on the list is close to one.")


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
def titles(ids):
    from whatifs import topicgate as TPG
    return {i: f"Stand-in {'Hit' if any(i == h for h, _f in HELD_OUT) else 'Flop'} {n}" for n, i in enumerate(ids)} if FAKE else TPG.titles(ids)


def heldout(room):
    """The ten held-out pairs, titles only, by the judge as it is, straight after its own proof passed: a row of its own, pass from TOPIC_HELDOUT_MIN pairs on (a tie against). It spends at most
    `room` rupees, what the proof left of its one bound. Returns (the row, what it cost)."""
    from whatifs import topicgate as TPG
    need, spent, t0, tot, why = S("TOPIC_HELDOUT_MIN", int), 0.0, time.time(), {}, ""; worst = TPG.EST_INR / TPG.RUNS
    try:
        T = titles([i for p in HELD_OUT for i in p])
        with cost_mark(TPG.COST_MARK):
            for i in [i for p in HELD_OUT for i in p if str(T.get(p[0]) or "").strip() and str(T.get(p[1]) or "").strip()]:
                got = []
                for run in range(TPG.RUNS):
                    if spent + worst > room: why = why or "the money of the proof ran out"; break
                    if time.time() - t0 > HELD_CLOCK_S: why = why or "its clock ran out"; break
                    got.append(TPG._score(TPG.card(T[i], "", ""), run, None)); c = TPG._spent_inr(); spent += c; worst = max(worst, c)
                if len(got) == TPG.RUNS and all(g is not None for g in got): tot[i] = sum(g[0] for g in got)
    except Exception as e: why = f"it broke: {scrub(str(e))[:120]}"
    n = sum(1 for h, f in HELD_OUT if h in tot and f in tot and tot[h] > tot[f]); why = why or ("" if n >= need else f"the higher film scored above the lower in {n} of {len(HELD_OUT)} pairs, under {need}")
    row = {"ts": iso(), "episode_id": TPG.CALIB_ID, "stage": TPG.STAGE, "feature": HELD, "status": "fail" if why else "pass", "promise": "",
           "evidence": json.dumps({"version": TPG.version(), "pairs": f"{n} of {len(HELD_OUT)}", "need": need, "rupees": round(spent, 2), "why": why, "run": os.environ.get("GITHUB_RUN_ID", "")}, sort_keys=True)}
    store().append("Feature_Ledger", [row]); return row, spent


def first_proof():
    """The daily learning job: the topic judge that was NEVER proven is proven once, when he said yes to its price (his cell TOPIC_EXAM_OK), the film judge is ready and the month's growth room can pay (its own money door is asked again inside).
    A row, whatever it says, and this never starts it again. Never raises."""
    from whatifs import filmjudge as FJ, governor as G, publicdoor as PD, shorts2 as SH, topicgate as TPG
    from whatifs.manage import paused
    try:
        if not S("TOPIC_EXAM_OK", bool): return None      # his yes first (23 Dec 2026): nothing starts and nothing is written
        if not on() or paused() or TPG._rows(TPG.CALIBRATED) or not PD.judge_ready(SH.FMT.SLATE_FORMS[0])[0]: return None
        t0 = float(os.environ.get("WI_JOB_T0") or 0)
        if t0 and LEARN_JOB_MIN - (time.time() - t0) / 60 < PROOF_MIN: log("topic gate: its first proof waits for a day whose learning job has room for it"); return None      # row 19 (23 Dec 2026): it ran the job over its hour in the test life
        most = FJ.run_bound()
        if most <= 0 or not G.extras_allowed(most, kind="extra")[0]: return None
        log(f"topic gate: its first proof starts (at most Rs {most:.0f})"); return TPG.calibrate()
    except Exception as e: log(f"topic gate: its first proof was not started: {scrub(str(e))[:160]}", "WARN"); return None
