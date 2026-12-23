"""Craft cards (D10, F-309): the four fields of every card that contests, the computed PROXY mark, and the blind jury replayed on our own aired pairs behind an exact coin line. See docs/CURRENT/SYSTEM.md."""
import math, datetime as dt
from whatifs.core import S, TABS, store, iso, now_utc, parse_iso, set_setting, scrub, log
from whatifs.org import learning as LRN

TAB = "Cards"
FIELDS = ("expert_move", "raw_material", "method", "outside_judge")
JUDGE_KINDS = ("code", "audience")             # the word "model" is not in it, on purpose (02 item 128)
TEXT_OF = {}        # card -> the reader of its aired text: fn(yt_id, st) -> str (a card with no row here says "no aired text on record")
RUBRIC = "Two {card} texts from one YouTube channel. Rank first the one more likely to do better on: {label}. Judge the text only."

SEED = [
    {"card": "hook", "kind": "long", "judge_kind": "audience", "metric": "ret30",
     "expert_move": "A trailer editor opens on the moment of highest stake, before any explanation, and cuts the first sentence until a stranger must know what happens next.",
     "raw_material": "Our own aired opening lines beside their kept-at-30-seconds numbers, and the opening lines of the reference channels' outliers as spoken, never a summary of them.",
     "method": "Several drafts from two model families, cut by the code measures (words before the first stake, banned openers), then ranked blind in both orders.",
     "outside_judge": "Kept at 30 seconds on the videos that aired the line, read from Analytics after the processed days."},
    {"card": "title", "kind": "long", "judge_kind": "audience", "metric": "ctr",
     "expert_move": "A newspaper sub-editor writes the title last, from the finished piece, and promises exactly one thing the video pays inside its first minute.",
     "raw_material": "Our aired titles beside their measured click-through where impressions are known, and the outlier titles of the reference channels as published.",
     "method": "A second title set from the challenger joins the packager's set before the ordering; the validation of titles stays as it is.",
     "outside_judge": "Click-through rate with real impressions from Analytics; a proxy number never counts. YouTube's own Test and Compare is the better judge once code can read it."},
    {"card": "short", "kind": "short", "judge_kind": "audience", "metric": "stayed",
     "expert_move": "A Shorts editor makes the first line land inside the first second and name the viewer's own stake, so the thumb stops before it swipes.",
     "raw_material": "Our aired first lines beside the share of viewers that stayed past the first seconds, Short by Short.",
     "method": "After the jury chose the script, the first line alone is drafted again by both makers and ranked blind in both orders.",
     "outside_judge": "Stayed past the first seconds, from each Short's own numbers."},
    {"card": "depth", "kind": "long", "judge_kind": "audience", "metric": "avg_view_pct",
     "expert_move": "An investigative producer answers four questions before a word is written: the expert's move, the rawest material, the methods, and who outside will judge.",
     "raw_material": "The primary studies and datasets behind the premise, read before any digest of them.",
     "method": "The frozen and hashed addendum rides in k of the room's drafts; the blind jury picks as on any other day.",
     "outside_judge": "Share watched on the videos whose aired draft carried the addendum against those whose draft did not."},
    {"card": "format", "kind": "short", "judge_kind": "audience", "metric": "engaged_views",
     "expert_move": "A showrunner keeps a format only while it still wins against the others on the same premise.",
     "raw_material": "The three finished scripts of one Short side by side, and each aired Short's engaged views.",
     "method": "Three scripts by one writer, one a format, ranked blind; the winner airs.",
     "outside_judge": "Engaged views of the aired Short in its first seven days against the channel's usual number."},
    {"card": "first30", "kind": "long", "judge_kind": "audience", "metric": "ret30",
     "expert_move": "A documentary editor spends the first half minute paying the opening line's promise with one concrete stake, and holds back every explanation that can wait.",
     "raw_material": "Our aired first half minutes as timed lines beside each video's kept-at-30-seconds number and its retention curve over those lines.",
     "method": "One challenger passage of the writer's length, passed by the script's own gates, then ranked blind against the writer's passage.",
     "outside_judge": "Kept at 30 seconds on the videos that aired the passage, read from Analytics after the processed days."},
    {"card": "pacing", "kind": "long", "judge_kind": "audience", "metric": "avg_view_pct",
     "expert_move": "A story editor orders the beats so that each one opens a question the next one pays, and places the turn before attention sags.",
     "raw_material": "The timed outlines of our aired videos beside each video's retention curve, dip by dip.",
     "method": "One challenger map in the outline's own shape, passed by the outline's validator, ranked blind before the script is written.",
     "outside_judge": "Share watched on the videos written from the map, read from Analytics after the processed days."},
]


def family(card):
    """A card's family on this tab: the format ids of the Shorts Studio (formats.SHORTS) are one card, "format"; every other card is its own."""
    from whatifs import formats as FMT
    return "format" if card in getattr(FMT, "SHORTS", {}) else card


def get(card, st=None):
    """The newest version of a card's row (a later version is a NEW row, never an overwrite), or None."""
    rows = [r for r in (st or store()).rows(TAB) if r.get("card") == card]
    return max(rows, key=lambda r: int(r.get("version") or 0)) if rows else None


def seed(st=None, now=None):
    """Append each SEED card that has no row at all, as version 1 by "build". Never overwrites. Nothing is written with the loop switched off."""
    if not LRN.on(): return 0
    st = st or store(); now = now or now_utc(); have = {r.get("card") for r in st.rows(TAB)}
    new = [dict({c: "" for c in TABS[TAB]}, ts=iso(now), version=1, by="build", **s) for s in SEED if s["card"] not in have]
    if new: st.append(TAB, new)
    return len(new)


def missing(row):
    """The fields of a card row that are no field: an empty cell, "tbd" or two words is none."""
    return [f for f in FIELDS if len(str(row.get(f) or "").split()) < S("CARD_FIELD_MIN_WORDS", int)]


def contesting(st=None, now=None):
    """The cards (through family) with a blind contest in the last 28 days on tab Card_Contests (B8 step 14) or on salvo's own tab Contests (V4b's
    challenger log): a card that contests in either needs its four fields (the coordinator's ruling on GJ-J8, the stricter reading)."""
    st = st or store(); now = now or now_utc(); out = set()
    for tab in (LRN.CONTESTS, "Contests"):
        for r in st.rows(tab):
            t = parse_iso(r.get("ts"))
            if t is not None and now - t <= dt.timedelta(days=28) and r.get("card"): out.add(family(str(r["card"])))
    return sorted(out)


def issues(st=None, now=None):
    """Plain sentences for check card_fields: a card that contests without its four fields, with a field under the least words, or whose outside
    judge is a model (or an audience number that is no number of the table)."""
    st = st or store(); now = now or now_utc(); out = []
    for c in contesting(st, now):
        row = get(c, st)
        if row is None: out.append(f"card '{c}' contests with no four fields"); continue
        for f in missing(row): out.append(f"card '{c}': its field '{f}' is under {S('CARD_FIELD_MIN_WORDS', int)} words")
        if row.get("judge_kind") not in JUDGE_KINDS:
            out.append(f"card '{c}': its outside judge is neither a code measure nor an audience number")
        elif row.get("judge_kind") == "audience" and row.get("metric") not in LRN.METRICS:
            out.append(f"card '{c}': its outside judge names no number of the table")
    return out


def mark(card, st=None, now=None):
    """(word, why): MEASURED (a code measure judges), CALIBRATED (the newest heard case of the audience HELD, and not older than the days), PROXY
    (only the blind jury judges), NO CARD. Computed from the docket, never set."""
    st = st or store(); now = now or now_utc(); row = get(card, st)
    if row is None: return "NO CARD", "no four fields on record"
    if row.get("judge_kind") == "code": return "MEASURED", "its outside judge is a code measure"
    heard = sorted((r for r in st.rows(LRN.TAB) if str(r.get("ref", "")).startswith(f"calib:{card}:") and r.get("verdict") in ("held", "failed")),
                   key=lambda r: str(r.get("heard") or ""))
    last = heard[-1] if heard else None
    if last and last["verdict"] == "held" and (now - parse_iso(last["heard"])).days <= S("CARD_CALIB_VALID_DAYS", int):
        return "CALIBRATED", f"heard {str(last['heard'])[:10]}: {last['why']}"
    if card not in TEXT_OF: return "PROXY", "no aired text on record"
    if last and last["verdict"] == "failed": return "PROXY", str(last["why"])
    if last: return "PROXY", f"its last calibration is older than {S('CARD_CALIB_VALID_DAYS', int)} days"
    return "PROXY", "judged only by the blind jury; no case heard yet"


def lines(st=None, now=None):
    """The lines of the weekly report (learning.summary adds them): a card pass that failed, the count of cards with all four fields and of PROXY
    cards, then one line a card that has a row on Cards or has contested."""
    if not LRN.on(): return []
    st = st or store(); now = now or now_utc()
    cards = sorted({str(r.get("card")) for r in st.rows(TAB) if r.get("card")} | set(contesting(st, now)))
    marks = {c: mark(c, st, now) for c in cards}
    k = sum(1 for c in cards if get(c, st) is not None and not missing(get(c, st)))
    err = str(S("CARD_CALIB_ERROR") or "")
    out = [f"card pass failed: {err}"] if err else []
    out.append(f"craft cards with all four fields: {k} of {len(cards)}; PROXY: {sum(1 for w, _ in marks.values() if w == 'PROXY')}")
    return out + [f"card {c}: {w} - {y}" for c, (w, y) in marks.items()]


# ------------------------------------------------------------------ step 3: the replay (the blind jury ranks two aired texts and never sees a number)
def _num(x):
    """A number, or None for "" and None - never 0."""
    try: return None if x in (None, "") else float(x)
    except (TypeError, ValueError): return None


def _analytics(yt_id, st):
    return next((r for r in st.rows("Analytics") if r.get("yt_id") == yt_id), {})


VALUE_OF = {"ret30": lambda a: _num(a.get("ret30")),
            "ctr": lambda a: None if str(a.get("ctr_kind") or "").startswith("proxy") else _num(a.get("ctr"))}      # a click-through that is itself a proxy calibrates nothing


def _title_of(yt_id, st):
    return next((str(r.get("title") or "") for r in st.rows("Episodes") if r.get("yt_id") == yt_id), "")


def _opening_of(yt_id, st):
    ep = next((r.get("episode_id") for r in st.rows("Episodes") if r.get("yt_id") == yt_id), None)
    hk = next((str(r.get("line") or "") for r in st.rows("Hook_Candidates") if ep and r.get("episode_id") == ep and str(r.get("applied")).upper() == "TRUE"), "")      # FX-E (MG-E SF 5): the hook lab's APPLIED line is the first line the viewer heard (hooks.apply_to_script puts it first)
    return hk or next((str(r.get("opening_line") or "") for r in st.rows("Show_Log") if ep and r.get("episode_id") == ep), "")


TEXT_OF["title"] = _title_of          # tab Episodes: yt_id, title
TEXT_OF["hook"] = _opening_of         # tab Show_Log: opening_line (room.py writes it) of the episode that went up as yt_id
# no TEXT_OF row for "short" (no reader of an aired Short's first line is on record), "depth", "format", "first30", "pacing": each stays PROXY, "no aired text on record"


def _aired(card, row, st, since):
    """[(published, yt_id, text, value)] of the videos of the card's kind made public AFTER the case was filed (B8's law: the claim before its numbers)."""
    from whatifs import lifetime as LIFE
    out = []; read = TEXT_OF[card]; val = VALUE_OF.get(row.get("metric")); book = LIFE.films(st)      # TINY NUMBERS: of two films YouTube never tested neither is the better text
    for v in st.rows("Monitor48"):
        if v.get("kind") != row["kind"] or not v.get("published"): continue
        if parse_iso(v["published"]) < since or not LIFE.counts(v.get("yt_id"), row["kind"], book): continue
        y = v.get("yt_id"); a = _analytics(y, st)
        out.append((iso(parse_iso(v["published"])), y, read(y, st), val(a) if val and a else None))
    return out


def pairs(vids, used, gap):
    """Pure: neighbours in time, each video in ONE pair for ever, fixed by code before any judge reads; a near-tie of the audience teaches nothing."""
    vs = sorted(v for v in vids if v[2] and v[3] is not None)
    vs = [v for v in vs if v[1] not in used]
    out = []
    for a, b in zip(vs[0::2], vs[1::2]):
        if a[3] == b[3] or abs(a[3] - b[3]) < gap * max(abs(a[3]), abs(b[3])): continue      # FX-E (MG-E CR 5): two equal numbers (0 and 0 too) are no pair
        out.append((a, b))
    return out


def replay(st=None, now=None):
    """One pass: for each card with an open case and readers, rank pairs of its aired texts by the blind jury (both orders, the number never shown) and
    write one row a pair on tab Replays; at most CARD_CALIB_DAY a day (counted from the tab) and CARD_CALIB_PAIRS a case, each call behind the governor."""
    st = st or store(); now = now or now_utc(); out = []
    if not (LRN.on() and S("CARD_CALIB_ON", bool)): return out
    from whatifs import room2 as R2, governor as GOV, models as MDL
    left = S("CARD_CALIB_DAY", int) - sum(1 for r in st.rows("Replays") if str(r.get("ts") or "")[:10] == iso(now)[:10])
    for card in sorted(TEXT_OF):
        case = _open_case(card, st); row = get(card, st)
        if case is None or row is None or row.get("judge_kind") != "audience": continue
        used = {x for r in st.rows("Replays") if r.get("card") == card for x in (r.get("a"), r.get("b"))}
        done = sum(1 for r in st.rows("Replays") if r.get("case") == case["id"])
        for a, b in pairs(_aired(card, row, st, parse_iso(case["filed"])), used, S("CARD_CALIB_GAP", float)):
            if done >= S("CARD_CALIB_PAIRS", int): break
            if left <= 0: return out
            ok, why = GOV.extras_allowed(S("CARD_CALIB_EST_INR", float), "card_replay")
            if not ok: log(f"card replay paused: {why}", "WARN"); return out      # FX-E (MG-E SF 8): a refused replay is said, never silent
            with MDL.cost_as("card_replay"): _, info = R2.jury([a[2], b[2]], RUBRIC.format(card=card, label=LRN.METRICS[row["metric"]]), "", "", f"calib:{card}", orders=2)
            sc = info.get("scores") or []
            pick = "" if info.get("failed") or len(sc) != 2 or sum(sc) != 2 * len(R2.JURY) or sc[0] == sc[1] else ("a" if sc[0] > sc[1] else "b")
            r = {"ts": iso(now), "card": card, "case": case["id"], "a": a[1], "b": b[1], "a_value": a[3], "b_value": b[3], "pick": pick,
                 "agree": "" if not pick else int(pick == ("a" if a[3] > b[3] else "b"))}
            st.append("Replays", [r]); out.append(r); left -= 1; done += 1
    return out


# ------------------------------------------------------------------ step 4: the case is filed first; an exact coin line decides; code writes the verdict
def coin_line(n, alpha):
    """The share a jury must be ABOVE to beat a coin at level alpha over n pairs (exact binomial tail): 12 -> 0.75, 20 -> 0.7, 8 -> 0.75."""
    tail = 0.0
    for k in range(n, -1, -1):
        tail += math.comb(n, k) / 2 ** n
        if tail > alpha: return k / n
    return 0.0


def _read_replay(case, st, now):
    """READINGS["replay"]: the counted pairs (the jury named a text) of this case and the share on which it agreed with the audience."""
    got = [int(r["agree"]) for r in st.rows("Replays") if r.get("case") == case["id"] and r.get("agree") in (0, 1, "0", "1")]
    if not got: return {"n": 0, "value": None, "base": None, "why": "no counted pair yet"}
    n = len(got); base = coin_line(n, S("CARD_CALIB_ALPHA", float))
    return {"n": n, "value": sum(got) / n, "base": base, "why": f"{sum(got)} of {n} aired pairs; a coin reaches {round(base * n)}"}


def _open_case(card, st):
    """The card's case on the Docket that has no verdict yet, or None."""
    return next((r for r in st.rows(LRN.TAB) if str(r.get("ref", "")).startswith(f"calib:{card}:") and not r.get("verdict")), None)


def file_cases(st=None, now=None):
    """File one case for each card with a reader and an audience judge that has no open case: the claim before its numbers. A LearnError is not caught
    here: it reaches daily's except and stands in the summary."""
    st = st or store(); now = now or now_utc(); n = 0
    for card in sorted(TEXT_OF):
        row = get(card, st)
        if row is None or row.get("judge_kind") != "audience" or _open_case(card, st) is not None: continue
        before = len(st.rows(LRN.TAB))
        LRN.file("question", f"calib:{card}:{iso(now)[:10]}", f"the blind jury of card {card} names the aired text the audience kept ({LRN.METRICS[row['metric']]}) more often than a coin",
                 "replay", "up", "replay", S("CARD_CALIB_MIN_N", int), now + dt.timedelta(days=S("CARD_CALIB_DAYS", int)), st=st, now=now)
        n += len(st.rows(LRN.TAB)) - before
    return n


def daily(st=None, now=None):
    """The cards' part of learning.daily: seed, then file the cases and replay in ONE try - a fault is named in CARD_CALIB_ERROR (the summary says it)
    and the safe state of every fault is PROXY."""
    st = st or store(); now = now or now_utc(); out = {"seeded": seed(st, now)}
    try:
        out["filed"] = file_cases(st, now); out["pairs"] = len(replay(st, now)); set_setting("CARD_CALIB_ERROR", "")
    except Exception as e:
        set_setting("CARD_CALIB_ERROR", scrub(e)[:200])
    return out


LRN.METRICS.setdefault("ctr", "click-through rate on real impressions")
LRN.METRICS["replay"] = "blind jury and audience agree on aired pairs"
LRN.READINGS["replay"] = _read_replay
