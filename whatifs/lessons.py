"""THE LESSON BOOK (27 Dec 2026): learns from our own films, weekly market pairs and blind reader choices, trials each lesson on 5 films, and hands holding/trial lessons to the writer. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import statistics

from whatifs import filmlaws as FL
from whatifs.core import FAKE, S, iso, log, now_utc, parse_iso, scrub, store

KIND = "lesson"
OBS_KIND = "lesson_obs"
NOT_KNOWN = "not known"
WARNING_PREFIX = "lesson warning: "
PAIR_ROLE = "lesson_pair"

MIN_CURVE_VIEWS = 300
OURS_WINDOW, OURS_MIN_FILMS, OURS_NEED = 5, 3, 4
MARKET_WINDOW, MARKET_NEED, MARKET_EVERY_D = 5, 4, 7
READERS_WINDOW, READERS_NEED = 8, 6
TRIAL_FILMS, MAX_TRIAL_PER_FILM = 5, 2
STAY_LESS = 0.95      # the drop at the worst places must fall to this share of what it was: less is noise, not a lesson
LUCK_FILMS = 1        # so many of the five films may miss a step of the views that the five before reached: one breakout is luck
DROP_COOLDOWN_FILMS = 20
MAX_HOLDS = 8
MAX_WRITER_LINES = 12
MAX_WAITING_LESSONS = 3
MAX_SAY_WORDS = 25
STEP_PASSED = 1500
PUSHED_VIEWS = 20000
LONG_LOOK_S = 660

FEATURES = (
    "worry_gap_s",
    "laugh_gap_s",
    "place_gap_s",
    "loss_size",
    "talk_no_deed_s",
    "words_per_min",
    "rule_explain_s",
    "sad_stretch_s",
    "hero_alone_s",
    "big_moment_near",
    "last_danger_timing",
    "opening_three_steps_s",
    "guessed",
    "still_scene",
    "picture_gap_s",
    "figure_size",
    "sound_gap_s",
)
PICTURE = ("still_scene", "picture_gap_s", "figure_size")      # 1 Jan 2027: what the director can change, not the writer: such a lesson goes to him (flowplan.told); the sound's goes to both

# Plain writer instructions (<= 25 words each, plain ASCII, no channel words or moving figures).
SAY = {
    ("worry_gap_s", "low"): "Bring a new worry sooner; do not let long stretches pass without raising what can be lost.",
    ("worry_gap_s", "high"): "Let each worry breathe longer before introducing the next turn in what can be lost.",
    ("laugh_gap_s", "low"): "Place laughs closer together so the story never runs long without a release.",
    ("laugh_gap_s", "high"): "Space laughs further apart so the tension holds between them.",
    ("place_gap_s", "low"): "Move to a new place sooner instead of staying long in the same room.",
    ("place_gap_s", "high"): "Stay longer in one place so the scene builds before cutting away.",
    ("loss_size", "high"): "Raise what can be lost so the stakes feel heavier throughout the middle.",
    ("loss_size", "low"): "Keep early stakes smaller so the final danger stands taller.",
    ("talk_no_deed_s", "low"): "Cut stretches of talk without a visible deed; pair speech with action.",
    ("talk_no_deed_s", "high"): "Allow brief stretches of pure talk when the exchange carries the scene.",
    ("words_per_min", "high"): "Tighten the wording so more meaning lands each minute without dragging.",
    ("words_per_min", "low"): "Slow the word pace slightly so pictures and pauses have room to land.",
    ("rule_explain_s", "low"): "Shorten rule explanations; show how the rule works in action instead of explaining it.",
    ("rule_explain_s", "high"): "Give the rule a clearer beat of explanation so viewers follow the turn.",
    ("sad_stretch_s", "low"): "Keep sad stretches brief and lift them before viewers drift away.",
    ("sad_stretch_s", "high"): "Let a sad stretch sit a little longer before lifting it.",
    ("hero_alone_s", "low"): "Do not leave the hero alone for long stretches; bring another character into the scene.",
    ("hero_alone_s", "high"): "Give the hero a clear solo stretch when the choice belongs to them alone.",
    ("big_moment_near", "high"): "Anchor more stretches near a big moment so viewers feel payoff approaching.",
    ("big_moment_near", "low"): "Space big moments wider apart so each one hits harder.",
    ("last_danger_timing", "low"): "Start and decide the last danger slightly earlier so the climax feels urgent.",
    ("last_danger_timing", "high"): "Hold the last danger until later in the final third before deciding it.",
    ("opening_three_steps_s", "low"): "Finish the opening three steps sooner inside the first ten seconds.",
    ("opening_three_steps_s", "high"): "Let the opening three steps breathe across the full ten seconds.",
    ("guessed", "low"): "Hide the end until late: let the expected ending be tried in full and fail.",
    ("guessed", "high"): "Show the ending's road early, so viewers can guess it and wait for it.",
    ("still_scene", "low"): "Give every scene one big movement that really happens; viewers leave where a picture stands still.",
    ("still_scene", "high"): "A quiet, almost still picture may hold where the story holds its breath.",
    ("picture_gap_s", "low"): "Come to the next picture sooner; viewers leave where one scene is shown for long.",
    ("picture_gap_s", "high"): "Let a strong scene run on before the next picture comes.",
    ("figure_size", "high"): "Bring the people closer in the frame; viewers leave where they are small.",
    ("figure_size", "low"): "Show more of the place around the people; viewers stay where they see how big it is.",
    ("sound_gap_s", "low"): "Let something be heard happening more often; viewers leave where only the voice is left.",
    ("sound_gap_s", "high"): "Let the voice stand alone a little longer before the next sound.",
}

# Directions that would fight filmlaws.py if turned into warnings in comicwrite.counts.
_CONFLICTS_WITH_FILMLAWS = {
    ("worry_gap_s", "high"),
    ("place_gap_s", "high"),
    ("sad_stretch_s", "high"),
    ("opening_three_steps_s", "high"),
    ("last_danger_timing", "low"),
    ("last_danger_timing", "high"),
}

MARKET_FORM = (
    "{"
    "worry_gap_s: max seconds between new stakes/worries or 'not known', "
    "laugh_gap_s: max seconds between laughs/jokes or 'not known', "
    "place_gap_s: max seconds in one place or 'not known', "
    "loss_size: average stakes size 1-10 or 'not known', "
    "talk_no_deed_s: max seconds of talk without visible action or 'not known', "
    "words_per_min: spoken words per minute or 'not known', "
    "rule_explain_s: max seconds spent explaining a rule or 'not known', "
    "sad_stretch_s: max seconds of a sad stretch or 'not known', "
    "hero_alone_s: max seconds with hero alone or 'not known', "
    "big_moment_near: share 0 to 1 of video within 10s of a big moment or 'not known', "
    "last_danger_timing: average fraction 0 to 1 when last danger starts and ends or 'not known', "
    "opening_three_steps_s: seconds until the 3 opening steps finish or 'not known', "
    "guessed: share 0 to 1 of strangers who guessed the end from the first two thirds or 'not known'"
    "}"
)


def enabled():
    """Is the lesson book switched on (cell LESSON_BOOK_ON, shipped TRUE)?"""
    try:
        return bool(S("LESSON_BOOK_ON", bool))
    except Exception:
        return True


def is_warning(msg):
    """True when a comicwrite.counts message is a non-refusing holding-lesson warning."""
    return WARNING_PREFIX in str(msg or "")


def _num(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().lower()
    if not s or s == NOT_KNOWN:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _is_known(v):
    return _num(v) is not None


def _parse_sign(sign):
    if isinstance(sign, dict):
        f, d = str(sign.get("feature") or "").strip(), str(sign.get("direction") or "").strip().lower()
    else:
        parts = str(sign or "").split(":", 1)
        f = parts[0].strip() if parts else ""
        d = parts[1].strip().lower() if len(parts) > 1 else ""
    return (f, d) if f in FEATURES and d in ("high", "low") else ("", "")


def _make_sign(feature, direction):
    return f"{feature}:{direction}"


def _say_for(feature, direction):
    text = SAY.get((feature, direction)) or f"Keep {feature.replace('_', ' ')} {'higher' if direction == 'high' else 'lower'}."
    words = text.split()
    return " ".join(words[:MAX_SAY_WORDS])


def _lesson_id(feature, direction, source):
    return f"LSN-{feature}-{direction}-{source}"


def _waiting_key(feature, direction):
    """Figure-free key for longlearn.lessons() so waiting papers are mended once, never daily."""
    k = f"lesson:{feature}:{direction}"
    return re.sub(r"[0-9]+", "", k)


# ------------------------------------------------------------------ storage (tab Stories, kind "lesson")
def _load_json(row):
    try:
        d = json.loads(row.get("json") or "{}")
    except (TypeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def _rows(kind=KIND, st=None):
    st = st or store()
    return [r for r in st.rows("Stories") if r.get("kind") == kind]


def load_lessons(st=None):
    """Return list of (row_id, lesson_dict) from tab Stories, kind 'lesson'. Raises if tab unreadable."""
    out = []
    for r in _rows(KIND, st=st):
        d = _load_json(r)
        if not d:
            continue
        d.setdefault("for", [])
        d.setdefault("against", [])
        d.setdefault("tried_in", [])
        d.setdefault("state", "trying")
        d.setdefault("from", "ours")
        d.setdefault("since", str(r.get("ts") or ""))
        out.append((str(r.get("id") or ""), d))
    return out


def save_lesson(lid, data, now=None, st=None):
    """Write or update one lesson row on tab Stories, kind 'lesson'."""
    now = now or now_utc()
    st = st or store()
    f, d = _parse_sign(data.get("sign"))
    say = " ".join(str(data.get("say") or _say_for(f, d)).split()[:MAX_SAY_WORDS])
    rec = {
        "say": say,
        "sign": _make_sign(f, d) if f else str(data.get("sign") or ""),
        "from": str(data.get("from") or "ours"),
        "for": list(dict.fromkeys(str(x) for x in (data.get("for") or []))),
        "against": list(dict.fromkeys(str(x) for x in (data.get("against") or []))),
        "state": str(data.get("state") or "trying"),
        "since": str(data.get("since") or iso(now)),
        "tried_in": list(dict.fromkeys(str(x) for x in (data.get("tried_in") or []))),
    }
    for extra in ("dropped_at_n", "dropped_at", "held_at", "baseline_val", "baseline_stay", "taken_back"):      # taken_back: job 89, a lesson that held and later films spoke against
        if extra in data and data[extra] is not None:
            rec[extra] = data[extra]
    payload = json.dumps(rec, separators=(",", ":"), ensure_ascii=True)
    have = [r for r in _rows(KIND, st=st) if str(r.get("id")) == str(lid)]
    kw = {"title": rec["sign"][:80], "note": rec["state"], "json": payload}
    if have:
        st.update_where("Stories", {"kind": KIND, "id": str(lid)}, kw)
    else:
        st.append("Stories", [dict({"ts": iso(now), "kind": KIND, "id": str(lid)}, **kw)])
    return rec


def _save_obs(oid, obs, now=None, st=None):
    now = now or now_utc()
    st = st or store()
    payload = json.dumps(obs, separators=(",", ":"), ensure_ascii=True)
    have = [r for r in _rows(OBS_KIND, st=st) if str(r.get("id")) == str(oid)]
    kw = {"title": str(obs.get("from") or ""), "note": str(obs.get("ref") or "")[:80], "json": payload}
    if have:
        st.update_where("Stories", {"kind": OBS_KIND, "id": str(oid)}, kw)
    else:
        st.append("Stories", [dict({"ts": iso(now), "kind": OBS_KIND, "id": str(oid)}, **kw)])


def _load_obs(source=None, st=None):
    out = []
    for r in _rows(OBS_KIND, st=st):
        d = _load_json(r)
        if not d:
            continue
        if source and d.get("from") != source:
            continue
        d["_id"] = str(r.get("id") or "")
        d["_ts"] = str(r.get("ts") or "")
        out.append(d)
    out.sort(key=lambda x: str(x.get("ts") or x.get("_ts") or ""))
    return out


# ------------------------------------------------------------------ closed feature extraction (code only)
def _lines_and_clock(paper):
    from whatifs import comicwrite as CW
    if not isinstance(paper, dict):
        return [], [], 0.0, []
    lines = paper.get("lines") if isinstance(paper.get("lines"), list) else []
    if not lines:
        return [], [], 0.0, []
    clock = paper.get("clock")
    if not isinstance(clock, dict) or len(clock.get("lines") or []) != len(lines):
        clock = CW.estimate(lines)
    T, end = CW.times(clock)
    holds = [CW._hold(l) for l in lines]
    if T:
        end = max(end, max(t1 + h for (_t0, t1), h in zip(T, holds)))
    return lines, T, float(end), holds


def _loss_marks(lines, T):
    marks = []
    for i, l in enumerate(lines):
        v = l.get("loss")
        if not isinstance(v, dict):
            continue
        sz = _num(v.get("size"))
        way = str(v.get("way") or "").strip().lower()
        what = " ".join(str(v.get("what") or "").split()).lower()
        if sz is None or way not in ("up", "hold", "out"):
            continue
        marks.append({"i": i, "t": T[i][0], "what": what, "size": sz, "way": way})
    return marks


def _new_worry_times(marks):
    cur = None
    times = []
    for m in marks:
        if m["way"] == "out":
            continue
        if cur is None or m["what"] != cur["what"] or m["size"] >= cur["size"] + 2 - 1e-9:
            times.append(m["t"])
            cur = m
    return times


def _line_index_at(T, holds, t):
    for i, ((t0, t1), h) in enumerate(zip(T, holds)):
        if t0 - 1e-6 <= t <= t1 + h + 1e-6:
            return i
    best = 0
    for i, (t0, _t1) in enumerate(T):
        if t0 <= t:
            best = i
        else:
            break
    return best


def _run_span_at(flags, T, holds, idx):
    if not flags[idx]:
        return 0.0
    a = idx
    while a > 0 and flags[a - 1]:
        a -= 1
    b = idx
    while b + 1 < len(flags) and flags[b + 1]:
        b += 1
    return max(0.0, (T[b][1] + holds[b]) - T[a][0])


def _max_run_span(flags, T, holds):
    best = 0.0
    i = 0
    n = len(flags)
    while i < n:
        if not flags[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and flags[j + 1]:
            j += 1
        best = max(best, (T[j][1] + holds[j]) - T[i][0])
        i = j + 1
    return best


def _moment_times(paper, lines, T):
    ms = []
    raw = paper.get("moments") if isinstance(paper.get("moments"), list) else []
    for m in raw:
        if isinstance(m, dict):
            i = m.get("line")
            if isinstance(i, int) and 0 <= i < len(T):
                ms.append(T[i][0])
    for i, l in enumerate(lines):
        if l.get("moment") or l.get("big"):
            ms.append(T[i][0])
    return sorted(set(ms))


def _last_danger_scalar(marks, end):
    if not marks or end <= 0:
        return NOT_KNOWN
    biggest = max(m["size"] for m in marks)
    last3 = 2.0 * end / 3.0
    big_marks = [m for m in marks if m["size"] == biggest and m["t"] >= last3 - 1e-6] or [m for m in marks if m["size"] == biggest]
    big_what = big_marks[0]["what"]
    climb_start = next((m for m in marks if m["what"] == big_what and m["t"] >= last3 - 1e-6), None) or big_marks[0]
    climb_out = next((m for m in marks if m["what"] == big_what and m["way"] == "out" and m["i"] >= climb_start["i"]), None)
    if climb_out is None:
        outs = [m for m in marks if m["way"] == "out"]
        if not outs:
            return NOT_KNOWN
        climb_out = outs[-1]
    return round(0.5 * (climb_start["t"] / end + climb_out["t"] / end), 4)


def _opening_steps_scalar(paper, lines, T, holds):
    named = FL.named(lines)
    o = paper.get("opening") if isinstance(paper.get("opening"), dict) else {}
    if not o or not all(k in o for k in FL.STEPS):
        o = named.get("opening") or {}
    idxs = []
    for step in FL.STEPS:
        i = o.get(step)
        if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(lines):
            return NOT_KNOWN
        idxs.append(i)
    return round(float(T[idxs[-1]][1] + holds[idxs[-1]]), 3)


def _guessed_share(paper):
    """Share of the two strangers who guessed this film's ending (script["guessed"], comicwrite.guess_step): 0, 0.5 or 1 beside how long viewers stay; NOT_KNOWN where no guess was read, never 0."""
    if not isinstance(paper, dict): return NOT_KNOWN
    g = paper.get("guessed") if isinstance(paper.get("guessed"), dict) else ((paper.get("paper") or {}).get("guessed") if isinstance(paper.get("paper"), dict) else None)
    if not isinstance(g, dict): return NOT_KNOWN
    gs, rt = g.get("guesses"), g.get("right")
    if not isinstance(gs, list) or len(gs) != 2 or not isinstance(rt, list) or len(rt) != 2: return NOT_KNOWN
    return round(sum(1 for x in rt if x is True or str(x).strip().lower() in ("true", "yes", "1")) / 2, 3)


def _scenes(paper):
    """The film's painted scenes in order: [(it begins, it ends, 1 = it stands still or is soft, the size of its people: 0 far, 1 whole, 2 close, or None)]; [] = it has none on record."""
    from whatifs import flowplan as FP, worse as WS
    painted = paper.get("painted") if isinstance(paper, dict) and isinstance(paper.get("painted"), dict) else {}
    scenes = [s for s in (painted.get("flow") or {}).get("scenes") or () if isinstance(s, dict) and _num(s.get("t0")) is not None and _num(s.get("t1")) is not None]
    if not scenes: return []
    weak = {n for ns in WS._views(painted) for n in ns} if painted.get("plans") and isinstance(painted.get("alive"), dict) else None      # None = nobody knows how it moved
    shots = {(s.get("flow") or {}).get("n"): i + 1 for i, s in enumerate(painted.get("shots") or ()) if isinstance(s, dict) and isinstance(s.get("flow"), dict)}
    size = lambda s: next((k for k, x in enumerate(FP.SIZES) if str(s.get("view") or "").casefold().startswith(x.casefold())), None)
    return sorted((float(s["t0"]), float(s["t1"]), None if weak is None else float(shots.get(s.get("n"), s.get("n")) in weak), size(s)) for s in scenes)


def _sounds(paper):
    """The seconds at which something other than the voice is heard to begin; None = not on record."""
    got = paper.get("sounds") if isinstance(paper, dict) else None
    return sorted(float(x[0]) for x in got if isinstance(x, (list, tuple)) and x and _num(x[0]) is not None) if isinstance(got, list) else None


def _seen_heard_at(paper, t):
    """1 Jan 2027: the four features of picture and sound at second t, from what the film's record holds already."""
    out = {}
    if s := next((s for s in reversed(_scenes(paper)) if s[0] <= t + 1e-6), None):
        out["picture_gap_s"] = round(t - s[0], 3)
        if s[2] is not None: out["still_scene"] = s[2]
        if s[3] is not None: out["figure_size"] = float(s[3])
    if (ts := _sounds(paper)) is not None: out["sound_gap_s"] = round(t - max([x for x in ts if x <= t + 1e-6], default=0.0), 3)
    return out


def _seen_heard(paper, end):
    """The same four over the whole film: the share that stands still, the longest scene, the usual size, the longest time without a new sound."""
    out, scenes, ts = {}, _scenes(paper), _sounds(paper); all_ = sum(b - a for a, b, _s, _z in scenes)
    if scenes and all_ > 0:
        out["picture_gap_s"] = round(max(b - a for a, b, _s, _z in scenes), 3)
        if scenes[0][2] is not None: out["still_scene"] = round(sum((b - a) * s for a, b, s, _z in scenes) / all_, 3)
        if sized := [(b - a, z) for a, b, _s, z in scenes if z is not None]: out["figure_size"] = round(sum(d * z for d, z in sized) / max(1e-6, sum(d for d, _z in sized)), 3)
    if ts is not None: pts = [0.0, *ts, end]; out["sound_gap_s"] = round(max(b - a for a, b in zip(pts, pts[1:])), 3)
    return out


def features_at(paper, sec):
    """All closed features at film time sec (seconds). Any unmarked feature is 'not known', never 0."""
    from whatifs import comicwrite as CW
    out = {k: NOT_KNOWN for k in FEATURES}; share = _guessed_share(paper)
    if share != NOT_KNOWN: out["guessed"] = share
    lines, T, end, holds = _lines_and_clock(paper)
    if not lines or end <= 0:
        return out
    t = max(0.0, min(float(sec), end))
    idx = _line_index_at(T, holds, t)
    out.update(_seen_heard_at(paper, t))

    # 1. worry_gap_s & 4. loss_size & 11. last_danger_timing
    marks = _loss_marks(lines, T)
    if marks:
        wt = _new_worry_times(marks)
        if wt:
            prev = [x for x in wt if x <= t + 1e-6]
            out["worry_gap_s"] = round(t - prev[-1], 3) if prev else round(t, 3)
        prev_m = [m for m in marks if m["t"] <= t + 1e-6]
        if prev_m:
            last_m = prev_m[-1]
            out["loss_size"] = 0.0 if last_m["way"] == "out" else round(last_m["size"], 3)
        out["last_danger_timing"] = _last_danger_scalar(marks, end)

    # 2. laugh_gap_s
    jokes = [T[i][0] for i, l in enumerate(lines) if CW._int(l.get("joke")) > 0]
    if jokes:
        prev = [x for x in jokes if x <= t + 1e-6]
        out["laugh_gap_s"] = round(t - prev[-1], 3) if prev else round(t, 3)

    # 3. place_gap_s
    places = [CW._place_key(l.get("place")) for l in lines]
    if any(places):
        cur_p = places[idx]
        a = idx
        while a > 0 and places[a - 1] == cur_p:
            a -= 1
        out["place_gap_s"] = round(max(0.0, t - T[a][0]), 3)

    # 5. talk_no_deed_s
    deed_keys = ("seen", "shown", "to_hero", "deed", "strike", "moment")
    has_deed_marks = any(any(l.get(k) for k in deed_keys) for l in lines)
    if has_deed_marks:
        flags = [CW._spoken(l) > 0 and not any(l.get(k) for k in deed_keys) for l in lines]
        out["talk_no_deed_s"] = round(_run_span_at(flags, T, holds, idx), 3)

    # 6. words_per_min (local 30 s window around t)
    total_spoken = sum(CW._spoken(l) for l in lines)
    if total_spoken > 0:
        w0, w1 = max(0.0, t - 15.0), min(end, t + 15.0)
        if w1 > w0:
            wc = sum(CW._spoken(lines[i]) for i in range(len(lines)) if T[i][1] >= w0 and T[i][0] <= w1)
            out["words_per_min"] = round(wc / ((w1 - w0) / 60.0), 3)

    # 7. rule_explain_s
    if any(l.get("power") or l.get("rule") for l in lines):
        flags = [bool(l.get("power") or l.get("rule")) for l in lines]
        out["rule_explain_s"] = round(_run_span_at(flags, T, holds, idx), 3)

    # 8. sad_stretch_s
    if any("sad" in l for l in lines):
        flags = [bool(l.get("sad")) for l in lines]
        out["sad_stretch_s"] = round(_run_span_at(flags, T, holds, idx), 3)

    # 9. hero_alone_s
    has_who = any(("in_picture" in l) or str(l.get("who") or "").strip() for l in lines)
    if has_who:
        def _alone(l):
            if "in_picture" in l and isinstance(l.get("in_picture"), list):
                names = [str(x).strip().lower() for x in l["in_picture"] if str(x).strip()]
                return names == ["hero"]
            who = str(l.get("who") or "").strip().lower()
            return who in ("hero", "")
        flags = [_alone(l) for l in lines]
        out["hero_alone_s"] = round(_run_span_at(flags, T, holds, idx), 3)

    # 10. big_moment_near
    m_times = _moment_times(paper, lines, T)
    if m_times:
        out["big_moment_near"] = 1.0 if any(abs(mt - t) <= 10.0 for mt in m_times) else 0.0

    # 12. opening_three_steps_s
    out["opening_three_steps_s"] = _opening_steps_scalar(paper, lines, T, holds)
    return out


def paper_features(paper):
    """Whole-paper summary of all closed features. Any unmarked feature is 'not known', never 0."""
    from whatifs import comicwrite as CW
    out = {k: NOT_KNOWN for k in FEATURES}; share = _guessed_share(paper)
    if share != NOT_KNOWN: out["guessed"] = share
    lines, T, end, holds = _lines_and_clock(paper)
    if not lines or end <= 0:
        return out
    out.update(_seen_heard(paper, end))

    # 1. worry_gap_s & 4. loss_size & 11. last_danger_timing
    marks = _loss_marks(lines, T)
    if marks:
        wt = _new_worry_times(marks)
        if wt:
            pts = [0.0] + wt + [end]
            out["worry_gap_s"] = round(max(b - a for a, b in zip(pts, pts[1:])), 3)
        sizes = [m["size"] for m in marks if m["way"] != "out"]
        if sizes:
            out["loss_size"] = round(sum(sizes) / len(sizes), 3)
        out["last_danger_timing"] = _last_danger_scalar(marks, end)

    # 2. laugh_gap_s
    jokes = [T[i][0] for i, l in enumerate(lines) if CW._int(l.get("joke")) > 0]
    if jokes:
        pts = [0.0] + jokes + [end]
        out["laugh_gap_s"] = round(max(b - a for a, b in zip(pts, pts[1:])), 3)

    # 3. place_gap_s
    places = [CW._place_key(l.get("place")) for l in lines]
    if any(places):
        best = 0.0
        a = 0
        for i in range(1, len(places) + 1):
            if i == len(places) or places[i] != places[a]:
                best = max(best, (T[i - 1][1] + holds[i - 1]) - T[a][0])
                a = i
        out["place_gap_s"] = round(best, 3)

    # 5. talk_no_deed_s
    deed_keys = ("seen", "shown", "to_hero", "deed", "strike", "moment")
    if any(any(l.get(k) for k in deed_keys) for l in lines):
        flags = [CW._spoken(l) > 0 and not any(l.get(k) for k in deed_keys) for l in lines]
        out["talk_no_deed_s"] = round(_max_run_span(flags, T, holds), 3)

    # 6. words_per_min
    total_spoken = sum(CW._spoken(l) for l in lines)
    if total_spoken > 0:
        out["words_per_min"] = round(total_spoken / (end / 60.0), 3)

    # 7. rule_explain_s
    if any(l.get("power") or l.get("rule") for l in lines):
        flags = [bool(l.get("power") or l.get("rule")) for l in lines]
        out["rule_explain_s"] = round(_max_run_span(flags, T, holds), 3)

    # 8. sad_stretch_s
    if any("sad" in l for l in lines):
        flags = [bool(l.get("sad")) for l in lines]
        out["sad_stretch_s"] = round(_max_run_span(flags, T, holds), 3)

    # 9. hero_alone_s
    if any(("in_picture" in l) or str(l.get("who") or "").strip() for l in lines):
        def _alone(l):
            if "in_picture" in l and isinstance(l.get("in_picture"), list):
                names = [str(x).strip().lower() for x in l["in_picture"] if str(x).strip()]
                return names == ["hero"]
            who = str(l.get("who") or "").strip().lower()
            return who in ("hero", "")
        flags = [_alone(l) for l in lines]
        out["hero_alone_s"] = round(_max_run_span(flags, T, holds), 3)

    # 10. big_moment_near
    m_times = _moment_times(paper, lines, T)
    if m_times:
        samples = [end * k / 20.0 for k in range(21)]
        near = sum(1 for s in samples if any(abs(mt - s) <= 10.0 for mt in m_times))
        out["big_moment_near"] = round(near / len(samples), 3)

    # 12. opening_three_steps_s
    out["opening_three_steps_s"] = _opening_steps_scalar(paper, lines, T, holds)

    # 13. click_kept_by_10 (law 16): the film's record click_s read as kept by second 10
    c = (paper or {}).get("click_s")
    if isinstance(c, (int, float)): out["click_kept_by_10"] = "yes" if c <= 10 else "no"
    return out


# ------------------------------------------------------------------ curve helpers
def _curve_at(pts, dur, sec):
    x = max(0.0, min(1.0, sec / dur)) if dur > 0 else 0.0
    k = next((i for i, p in enumerate(pts) if p[0] >= x), len(pts) - 1)
    (a, b), (c, d) = pts[max(0, k - 1)], pts[k]
    return b + (d - b) * min(1.0, max(0.0, (x - a) / (c - a))) if c > a else d


def curve_places(curve, dur):
    """Return (drop_3_secs, stay_2_secs, rest_secs, drops_by_sec) from a watching curve."""
    if not curve or len(curve) < 10 or dur <= 0:
        return [], [], [], {}
    pts = sorted((float(a), float(b)) for a, b in curve)
    lead = 15.0 if dur >= 120 else min(10.0, dur * 0.1)
    end = dur * 0.95
    if end <= lead + 5.0:
        return [], [], [], {}
    step = max(5.0, (end - lead) / 20.0)
    spans = []
    t = lead
    while t + step <= end + 1e-6:
        mid = t + step * 0.5
        drop = _curve_at(pts, dur, t) - _curve_at(pts, dur, t + step)
        spans.append((mid, drop))
        t += step
    if len(spans) < 5:
        return [], [], [], {}
    by_drop = sorted(spans, key=lambda x: -x[1])
    drops = [s for s, _d in by_drop[:3]]
    stays = [s for s, _d in by_drop[-2:]]
    chosen = set(drops + stays)
    rest = [s for s, _d in spans if s not in chosen]
    return drops, stays, rest, {s: d for s, d in spans}


def _film_count(st=None):
    st = st or store()
    return sum(1 for r in st.rows("Specials") if r.get("kind") == "setfilm")


def _in_cooldown(feature, direction, cur_films, existing):
    sign = _make_sign(feature, direction)
    for _lid, l in existing:
        if l.get("sign") == sign and l.get("state") == "dropped":
            dn = l.get("dropped_at_n")
            if isinstance(dn, (int, float)) and cur_films - int(dn) < DROP_COOLDOWN_FILMS:
                return True
    return False


def _promote_from_obs(source, window, need, min_obs, now=None, st=None):
    """Promote any (feature, direction) that holds in >= need of the last window observations (never < min_obs)."""
    now = now or now_utc()
    st = st or store()
    obs = _load_obs(source, st=st)
    if len(obs) < min_obs:
        return []
    recent = obs[-window:]
    existing = load_lessons(st=st)
    cur_films = max(_film_count(st=st), len(_load_obs("ours", st=st)))
    created = []
    for lid, l in existing:      # job 89: a lesson that held is taken back when later films speak against it (need of the last window), kept with its proof
        feat, direction = _parse_sign(l.get("sign"))
        if l.get("state") != "holds" or l.get("from", source) != source or not feat: continue
        against_ids = [str(o.get("ref") or o.get("_id")) for o in recent if (o.get("votes") or {}).get(feat) not in (None, direction)]
        if len(against_ids) >= need:
            l.update(state="dropped", dropped_at=iso(now), dropped_at_n=cur_films, taken_back=True, against=list(dict.fromkeys([str(x) for x in (l.get("against") or [])] + against_ids)))
            save_lesson(lid, l, now=now, st=st); log(f"lesson book: {lid} is taken back: {len(against_ids)} of the last {len(recent)} films speak against it")
    existing = load_lessons(st=st); born = []      # job 89: one film gives birth to one lesson at most, the one most films vote for (the book's order breaks a tie)
    for feat in FEATURES:
        for direction in ("low", "high"):
            for_ids = [str(o.get("ref") or o.get("_id")) for o in recent if (o.get("votes") or {}).get(feat) == direction]
            against_ids = [str(o.get("ref") or o.get("_id")) for o in recent if (o.get("votes") or {}).get(feat) not in (None, direction)]
            if len(for_ids) < need:
                continue
            if _in_cooldown(feat, direction, cur_films, existing):
                continue
            lid = _lesson_id(feat, direction, source)
            have = next((l for i, l in existing if i == lid), None)
            if have and have.get("state") in ("trying", "holds"):
                # Refresh counts without resetting trial state
                have["for"] = list(dict.fromkeys(for_ids))
                have["against"] = list(dict.fromkeys(against_ids))
                save_lesson(lid, have, now=now, st=st)
                continue
            born.append((-len(for_ids), len(born), lid, feat, direction, for_ids, against_ids))
    for _n, _k, lid, feat, direction, for_ids, against_ids in sorted(born)[:1]:
        rec = save_lesson(lid, {
            "say": _say_for(feat, direction),
            "sign": _make_sign(feat, direction),
            "from": source,
            "for": for_ids,
            "against": against_ids,
            "state": "trying",
            "since": iso(now),
            "tried_in": [],
        }, now=now, st=st)
        created.append((lid, rec))
    return created


# ------------------------------------------------------------------ Teacher 1: OURS
def teach_ours(fid, curve, dur, paper=None, views=None, now=None, st=None):
    """After a film's day-7 leaving curve: compare features at 3 worst drop places and 2 best stay places vs rest of the same film.
    Under 300 views -> waits, nothing is claimed. >= 4 of last 5 films (never < 3) -> lesson to try."""
    if not enabled():
        return []
    now = now or now_utc()
    st = st or store()
    v = _num(views)
    if v is None or v < MIN_CURVE_VIEWS:
        return []
    if paper is None:
        try:
            from whatifs import comicfilm as CF
            paper = CF.paper_of(fid)
        except Exception as e:
            log(f"lesson book: paper_of({fid}) failed: {scrub(e)[:100]}", "WARN")
            return []
    if not paper or not isinstance(paper, dict):
        return []
    drops, stays, rest, _span_drops = curve_places(curve, float(dur or 0))
    if not drops or not stays or not rest:
        return []
    drop_f = [features_at(paper, s) for s in drops]
    stay_f = [features_at(paper, s) for s in stays]
    rest_f = [features_at(paper, s) for s in rest]

    votes = {}
    for feat in FEATURES:
        dv = [_num(x.get(feat)) for x in drop_f if _is_known(x.get(feat))]
        sv = [_num(x.get(feat)) for x in stay_f if _is_known(x.get(feat))]
        rv = [_num(x.get(feat)) for x in rest_f if _is_known(x.get(feat))]
        if not dv or not rv:
            continue
        dm = sum(dv) / len(dv)
        rm = sum(rv) / len(rv)
        sm = (sum(sv) / len(sv)) if sv else rm
        tol = max(1e-6, abs(rm) * 0.1)
        if dm > rm + tol and sm <= rm + tol:
            votes[feat] = "low"
        elif dm < rm - tol and sm >= rm - tol:
            votes[feat] = "high"

    pf = paper_features(paper)
    mean_drop = sum(_span_drops.values()) / max(1, len(_span_drops))
    drop_at_3 = sum(_span_drops[s] for s in drops) / len(drops)
    _save_obs(f"ours:{fid}", {
        "from": "ours",
        "ref": str(fid),
        "ts": iso(now),
        "views": int(v),
        "votes": votes,
        "paper": pf,
        "drop_top3": round(drop_at_3, 5),
        "drop_mean": round(mean_drop, 5),
    }, now=now, st=st)
    return _promote_from_obs("ours", OURS_WINDOW, OURS_NEED, OURS_MIN_FILMS, now=now, st=st)


# ------------------------------------------------------------------ Teacher 2: MARKET
class _booked_pair:
    """Book market-pair video watches on Cost_Log under PAIR_ROLE."""
    def __enter__(self):
        from whatifs import models as MDL
        self.m = MDL
        self.was = (getattr(MDL._CUR, "task", None), getattr(MDL._CALL, "task", None))
        MDL._CUR.task = MDL._CALL.task = PAIR_ROLE
        return self

    def __exit__(self, *exc):
        for o, v in ((self.m._CUR, self.was[0]), (self.m._CALL, self.was[1])):
            if v is None:
                o.__dict__.pop("task", None)
            else:
                setattr(o, "task", v)
        return False


def _pair_spent_week(now, st=None):
    st = st or store()
    since = now - dt.timedelta(days=MARKET_EVERY_D)
    total = 0.0
    for r in st.rows("Cost_Log"):
        if r.get("basis") == "summary":
            continue
        if str(r.get("role") or "") != PAIR_ROLE:
            continue
        t = parse_iso(r.get("ts"))
        if t and t >= since:
            try:
                total += float(r.get("inr") or 0)
            except (TypeError, ValueError):
                pass
    return total


def pick_market_pair(uploads, now=None):
    """From one channel's uploads, pick (hit, ordinary): a fresh long hit and an ordinary film of the same months and about the same length.
    A hit alone returns None."""
    now = now or now_utc()
    longs = [v for v in (uploads or []) if int(v.get("length_s") or 0) > 60 and v.get("video_id")]
    if len(longs) < 2:
        return None
    views = [float(v.get("views") or 0) for v in longs]
    med = statistics.median(views) if views else 0.0
    hits = [v for v in longs if float(v.get("views") or 0) >= max(med * 2.0, 1.0)]
    if not hits:
        return None
    hits.sort(key=lambda v: -float(v.get("views") or 0))
    for h in hits:
        ht = parse_iso(h.get("published"))
        hl = float(h.get("length_s") or 0)
        hv = float(h.get("views") or 0)
        cands = []
        for u in longs:
            if u["video_id"] == h["video_id"]:
                continue
            ul = float(u.get("length_s") or 0)
            uv = float(u.get("views") or 0)
            if hl > 0 and abs(ul - hl) / hl > 0.35:
                continue
            ut = parse_iso(u.get("published"))
            if ht and ut and abs((ht - ut).days) > 65:
                continue
            if uv > hv * 0.6:
                continue
            cands.append(u)
        if cands:
            # Pick the ordinary film closest in views to the channel median
            ord_v = min(cands, key=lambda u: abs(float(u.get("views") or 0) - med))
            return h, ord_v
    return None


def _parse_market_card(card):
    out = {k: NOT_KNOWN for k in FEATURES}
    if not isinstance(card, dict):
        return out
    for k in FEATURES:
        v = _num(card.get(k))
        if v is not None:
            out[k] = round(v, 4)
    return out


def teach_market(pair=None, ask_video_fn=None, now=None, st=None):
    """Once a week: watch ONE PAIR (fresh long hit + ordinary film from same channel, same months, ~same length)
    by link through ask_video with the SAME closed form of 13 features.
    Respects LESSON_PAIR_INR (default 60/week) and existing money doors; no room = no pair.
    No title, channel name or words of another channel ever stand in a lesson."""
    if not enabled():
        return []
    now = now or now_utc()
    st = st or store()
    from whatifs import governor as G
    from whatifs.models import ask_video, learn_paused
    if learn_paused("lesson market pair"):
        return []
    # Once a week gate
    since = now - dt.timedelta(days=MARKET_EVERY_D)
    obs = _load_obs("market", st=st)
    if any((parse_iso(o.get("ts") or o.get("_ts")) or dt.datetime.min.replace(tzinfo=dt.timezone.utc)) > since for o in obs):
        return []
    if pair is None:
        try:
            from whatifs import drift as DR, smallwatch as SW
            if not SW.entries() or not DR.yt_allowed("main"):
                return []
            pairs = SW.resolve(SW.entries())[0]
            DR.yt_spend("main", 2 * len(pairs), "small_watch")
            for _ring, _key, cid in pairs:
                try:
                    got = pick_market_pair(SW._read(cid, now), now=now)
                    if got:
                        pair = got
                        break
                except Exception as e:
                    log(f"lesson book: market channel read failed: {scrub(e)[:100]}", "WARN")
        except Exception as e:
            log(f"lesson book: market pair search failed: {scrub(e)[:100]}", "WARN")
            return []
    # A hit alone teaches nothing
    if not pair or not isinstance(pair, (tuple, list)) or len(pair) != 2 or not pair[0] or not pair[1]:
        return []
    hit_v, ord_v = pair
    if not hit_v.get("video_id") or not ord_v.get("video_id") or hit_v["video_id"] == ord_v["video_id"]:
        return []

    sec_h = min(int(hit_v.get("length_s") or LONG_LOOK_S), LONG_LOOK_S)
    sec_o = min(int(ord_v.get("length_s") or LONG_LOOK_S), LONG_LOOK_S)
    rate = S("OBS_WATCH_EST_INR", float)
    est_inr = rate * (sec_h + sec_o) / 60.0
    week_cap = S("LESSON_PAIR_INR", float)
    if week_cap <= 0 or _pair_spent_week(now, st=st) + est_inr > week_cap + 1e-9:
        log(f"lesson book: market pair waits: weekly cap Rs {week_cap:.0f} reached (est Rs {est_inr:.1f})")
        return []
    if G.monthly_cap_reached() or not G.fits(est_inr):
        log("lesson book: market pair waits: monthly money door has no room")
        return []
    ok, why = G.extras_allowed(est_inr, "outlier")
    if not ok:
        log(f"lesson book: market pair waits: {why}")
        return []

    watch = ask_video_fn or ask_video
    sys_prompt = (
        "You are a film structure counter. Watch the whole video and return ONLY numeric measurements "
        "or 'not known' for this exact closed JSON form, with NO titles, names, quotes, or prose: " + MARKET_FORM
    )
    with _booked_pair():
        c_hit = watch(sys_prompt, "Measure the 13 closed features of this film.", f"https://www.youtube.com/watch?v={hit_v['video_id']}", sec_h, max_tokens=1500, low=True)
        c_ord = watch(sys_prompt, "Measure the 13 closed features of this film.", f"https://www.youtube.com/watch?v={ord_v['video_id']}", sec_o, max_tokens=1500, low=True)

    f_hit = _parse_market_card(c_hit)
    f_ord = _parse_market_card(c_ord)
    votes = {}
    for feat in FEATURES:
        vh, vo = _num(f_hit.get(feat)), _num(f_ord.get(feat))
        if vh is None or vo is None:
            continue
        tol = max(1e-6, abs(vo) * 0.1)
        if vh > vo + tol:
            votes[feat] = "high"
        elif vh < vo - tol:
            votes[feat] = "low"

    pair_hash = "P" + hashlib.sha1(f"{hit_v['video_id']}|{ord_v['video_id']}".encode("utf-8")).hexdigest()[:10]
    _save_obs(f"market:{pair_hash}", {
        "from": "market",
        "ref": pair_hash,
        "ts": iso(now),
        "votes": votes,
    }, now=now, st=st)
    return _promote_from_obs("market", MARKET_WINDOW, MARKET_NEED, MARKET_NEED, now=now, st=st)


# ------------------------------------------------------------------ Teacher 3: READERS
def _load_draft_paper(work_dir, what, version_k):
    """Load draft k for 'words' (act1/act2/act3) or 'spine' from work_dir."""
    suf = "" if version_k == 1 else f"_{version_k}"
    if what == "words":
        lines = []
        for a in (1, 2, 3):
            p = os.path.join(work_dir, f"act{a}{suf}.json")
            if not os.path.exists(p):
                return None
            with open(p, encoding="utf-8") as h:
                d = json.load(h)
            if isinstance(d, dict) and isinstance(d.get("lines"), list):
                lines += d["lines"]
        return {"lines": lines} if lines else None
    if what == "spine":
        p = os.path.join(work_dir, f"spine{suf}.json")
        if not os.path.exists(p):
            return None
        with open(p, encoding="utf-8") as h:
            d = json.load(h)
        return d if isinstance(d, dict) else None
    return None


def teach_readers(work_dir, ep="", now=None, st=None):
    """After blind choices between drafts (write/choose_spine.json, write/choose_words.json and drafts beside them):
    compare features of the winner against losers. >= 6 of 8 choices -> lesson to try."""
    if not enabled():
        return []
    now = now or now_utc()
    st = st or store()
    created = []
    for what in ("words", "spine"):
        cpath = os.path.join(work_dir, f"choose_{what}.json")
        if not os.path.exists(cpath):
            continue
        try:
            with open(cpath, encoding="utf-8") as h:
                choice = json.load(h)
        except Exception:
            continue
        won = choice.get("won")
        reads = choice.get("reads") or []
        shown = set()
        for r in reads:
            for k in (r.get("order") or r.get("shown") or []):
                if isinstance(k, int):
                    shown.add(k)
        losers = sorted(k for k in shown if k != won)
        if not isinstance(won, int) or not losers:
            continue
        win_paper = _load_draft_paper(work_dir, what, won)
        lose_papers = [p for k in losers if (p := _load_draft_paper(work_dir, what, k))]
        if not win_paper or not lose_papers:
            continue
        wf = paper_features(win_paper)
        lfs = [paper_features(lp) for lp in lose_papers]
        votes = {}
        for feat in FEATURES:
            wv = _num(wf.get(feat))
            lv = [_num(x.get(feat)) for x in lfs if _is_known(x.get(feat))]
            if wv is None or not lv:
                continue
            lm = sum(lv) / len(lv)
            tol = max(1e-6, abs(lm) * 0.1)
            if wv > lm + tol:
                votes[feat] = "high"
            elif wv < lm - tol:
                votes[feat] = "low"
        if not votes:
            continue
        ref = f"{ep or os.path.basename(work_dir)}:{what}"
        _save_obs(f"readers:{ref}", {
            "from": "readers",
            "ref": ref,
            "ts": iso(now),
            "votes": votes,
        }, now=now, st=st)
        created += _promote_from_obs("readers", READERS_WINDOW, READERS_NEED, READERS_NEED, now=now, st=st)
    return created


# ------------------------------------------------------------------ Precedence & selection
def _ours_films_count(st=None):
    return len(_load_obs("ours", st=st))


def _source_rank(source, ours_n):
    if ours_n >= 5:
        return {"ours": 3, "market": 2, "readers": 1}.get(source, 0)
    return {"market": 3, "ours": 2, "readers": 1}.get(source, 0)


def _strength(lesson):
    f = len(lesson.get("for") or [])
    a = len(lesson.get("against") or [])
    tot = max(1, f + a)
    return (f / tot, f, str(lesson.get("since") or ""))


def select_active(lessons_list=None, ours_n=None, st=None):
    """Return (holds_list, trying_list) with precedence applied and NEVER two opposite lessons."""
    if lessons_list is None:
        lessons_list = load_lessons(st=st)
    if ours_n is None:
        ours_n = _ours_films_count(st=st)

    holds_raw = [(lid, l) for lid, l in lessons_list if l.get("state") == "holds"]
    trying_raw = [(lid, l) for lid, l in lessons_list if l.get("state") == "trying"]

    def _sort_key(item):
        _lid, l = item
        return (_source_rank(l.get("from"), ours_n), _strength(l))

    holds_raw.sort(key=_sort_key, reverse=True)
    trying_raw.sort(key=_sort_key, reverse=True)

    chosen_feat = set()
    holds = []
    for lid, l in holds_raw:
        feat, direction = _parse_sign(l.get("sign"))
        if not feat or feat in chosen_feat:
            continue
        chosen_feat.add(feat)
        holds.append((lid, l))

    trying = []
    for lid, l in trying_raw:
        feat, direction = _parse_sign(l.get("sign"))
        if not feat or feat in chosen_feat:
            continue
        chosen_feat.add(feat)
        trying.append((lid, l))

    return holds[:MAX_HOLDS], trying


# ------------------------------------------------------------------ Trial assignment & evaluation
def assign_trials(fid, st=None, now=None):
    """Pick at most 2 trying lessons for a new film when its writing begins, and record fid in each lesson's tried_in."""
    if not enabled():
        return []
    now = now or now_utc()
    st = st or store()
    try:
        _holds, trying = select_active(st=st)
    except Exception as e:
        log(f"lesson book: could not assign trial lessons for {fid}: {scrub(e)[:100]}", "WARN")
        return []
    picked = sorted(trying, key=lambda x: not x[1].get("tried_in"))[:MAX_TRIAL_PER_FILM]      # a trial that has begun goes on: a stronger newcomer waits, else none is ever judged
    ids = []
    for lid, l in picked:
        tried = list(l.get("tried_in") or [])
        if str(fid) not in tried:
            tried.append(str(fid))
            l["tried_in"] = tried
            save_lesson(lid, l, now=now, st=st)
        ids.append(lid)
    return ids


def _enforce_max_holds(now=None, st=None):
    """Keep at most MAX_HOLDS (8) holding lessons; a 9th pushes out the one with the weakest count."""
    now = now or now_utc()
    st = st or store()
    holds = [(lid, l) for lid, l in load_lessons(st=st) if l.get("state") == "holds"]
    if len(holds) <= MAX_HOLDS:
        return []
    # Sort strongest first; weakest last
    holds.sort(key=lambda x: _strength(x[1]), reverse=True)
    evicted = []
    cur_films = max(_film_count(st=st), len(_load_obs("ours", st=st)))
    for lid, l in holds[MAX_HOLDS:]:
        l["state"] = "dropped"
        l["dropped_at"] = iso(now)
        l["dropped_at_n"] = cur_films
        save_lesson(lid, l, now=now, st=st)
        evicted.append(lid)
    return evicted


def review_trials(now=None, st=None):
    """Evaluate every 'trying' lesson once 5 readable trial films exist (each >= 300 views).
    Checks:
      1) feature really changed in the papers vs 5 films before;
      2) viewers stay longer at such places than in the 5 films before (STAY_LESS);
      3) films do no worse against 1,500 and 20,000 views, one film of luck aside (LUCK_FILMS).
    Yes -> 'holds' (evicting weakest if > 8). No -> 'dropped' (20-film cooldown).
    Under 300 views -> waits and nothing is claimed."""
    if not enabled():
        return {"held": [], "dropped": [], "waiting": []}
    now = now or now_utc()
    st = st or store()
    obs_ours = _load_obs("ours", st=st)
    by_fid = {str(o.get("ref")): o for o in obs_ours}
    cur_films = max(_film_count(st=st), len(obs_ours))
    res = {"held": [], "dropped": [], "waiting": []}

    for lid, l in load_lessons(st=st):
        if l.get("state") != "trying":
            continue
        feat, direction = _parse_sign(l.get("sign"))
        if not feat:
            continue
        tried_ids = [str(x) for x in (l.get("tried_in") or [])]
        readable = [by_fid[fid] for fid in tried_ids if fid in by_fid and (_num(by_fid[fid].get("views")) or 0) >= MIN_CURVE_VIEWS]
        if len(readable) < TRIAL_FILMS:
            res["waiting"].append(lid)
            continue
        trial_5 = readable[:TRIAL_FILMS]
        trial_set = {str(o.get("ref")) for o in trial_5}
        first_trial_ts = str(trial_5[0].get("ts") or "")
        before = [o for o in obs_ours if str(o.get("ref")) not in trial_set and str(o.get("ts") or "") <= first_trial_ts and (_num(o.get("views")) or 0) >= MIN_CURVE_VIEWS]
        if len(before) < TRIAL_FILMS:
            before = [o for o in obs_ours if str(o.get("ref")) not in trial_set and (_num(o.get("views")) or 0) >= MIN_CURVE_VIEWS]
        before_5 = before[-TRIAL_FILMS:]
        if len(before_5) < TRIAL_FILMS:
            res["waiting"].append(lid)
            continue

        # 1. Did the feature really change in the papers?
        t_vals = [_num((o.get("paper") or {}).get(feat)) for o in trial_5 if _is_known((o.get("paper") or {}).get(feat))]
        b_vals = [_num((o.get("paper") or {}).get(feat)) for o in before_5 if _is_known((o.get("paper") or {}).get(feat))]
        if not t_vals or not b_vals:
            feat_ok = False
        else:
            tm, bm = sum(t_vals) / len(t_vals), sum(b_vals) / len(b_vals)
            feat_ok = (tm < bm - 1e-6) if direction == "low" else (tm > bm + 1e-6)

        # 2. Do viewers stay longer at such places than in the 5 films before? (smaller drop = stayed longer)
        t_drop = sum(float(o.get("drop_top3") or 0) for o in trial_5) / len(trial_5)
        b_drop = sum(float(o.get("drop_top3") or 0) for o in before_5) / len(before_5)
        stay_ok = b_drop > 0 and t_drop <= STAY_LESS * b_drop

        # 3. No worse against 1,500 and 20,000 views
        t_1500 = sum(1 for o in trial_5 if float(o.get("views") or 0) >= STEP_PASSED) / len(trial_5)
        b_1500 = sum(1 for o in before_5 if float(o.get("views") or 0) >= STEP_PASSED) / len(before_5)
        t_20k = sum(1 for o in trial_5 if float(o.get("views") or 0) >= PUSHED_VIEWS) / len(trial_5)
        b_20k = sum(1 for o in before_5 if float(o.get("views") or 0) >= PUSHED_VIEWS) / len(before_5)
        luck = LUCK_FILMS / TRIAL_FILMS + 1e-9; views_ok = t_1500 >= b_1500 - luck and t_20k >= b_20k - luck

        if feat_ok and stay_ok and views_ok:
            l["state"] = "holds"
            l["held_at"] = iso(now)
            save_lesson(lid, l, now=now, st=st)
            res["held"].append(lid)
        else:
            l["state"] = "dropped"
            l["dropped_at"] = iso(now)
            l["dropped_at_n"] = cur_films
            save_lesson(lid, l, now=now, st=st)
            res["dropped"].append(lid)

    if res["held"]:
        _enforce_max_holds(now=now, st=st)
    return res


# ------------------------------------------------------------------ Where it goes
def _format_writer_line(l):
    n_for = len(l.get("for") or [])
    n_tot = max(n_for, n_for + len(l.get("against") or []))
    src = l.get("from") or "ours"
    src_label = {"ours": "of our films", "market": "market pairs", "readers": "blind reader choices"}.get(src, src)
    state = l.get("state") or "trying"
    return f"LESSON ({state}, in {n_for} of {n_tot} {src_label}): {l.get('say') or ''}"


def writer_lines(trial_ids=None, max_lines=MAX_WRITER_LINES, st=None, picture=False):
    """Lines for the writer prompt: first what holds, then up to 2 on trial, each with its count. picture = those for the director: PICTURE, which the writer never gets, and the sound's.
    Never raises; logs one WARN line if unreadable and returns []."""
    if not enabled():
        return []
    try:
        holds, trying = select_active(st=st)
        if trial_ids is not None:
            want = set(str(x) for x in trial_ids)
            trying = [(lid, l) for lid, l in trying if lid in want]
        for_him = lambda f: f in PICTURE or f == "sound_gap_s" if picture else f not in PICTURE
        chosen = [x for x in holds + trying[:MAX_TRIAL_PER_FILM] if for_him(_parse_sign(x[1].get("sign"))[0])]
        return [_format_writer_line(l) for _lid, l in chosen[:max(0, max_lines)]]
    except Exception as e:
        log(f"lesson book: could not read lessons for writer ({scrub(e)[:100]})", "WARN")
        return []


def holding_for_waiting(st=None):
    """[(key, words)] for waiting papers (longlearn.lessons): ONLY what HOLDS, newest first, at most 3.
    Key names the lesson and holds NO figure."""
    if not enabled():
        return []
    try:
        holds, _trying = select_active(st=st)
        holds.sort(key=lambda x: str(x[1].get("held_at") or x[1].get("since") or ""), reverse=True)
        out = []
        seen = set()
        for _lid, l in holds:
            feat, direction = _parse_sign(l.get("sign"))
            if not feat:
                continue
            key = _waiting_key(feat, direction)
            if key in seen:
                continue
            seen.add(key)
            out.append((key, str(l.get("say") or _say_for(feat, direction))))
            if len(out) >= MAX_WAITING_LESSONS:
                break
        return out
    except Exception as e:
        log(f"lesson book: could not read holding lessons for waiting papers ({scrub(e)[:100]})", "WARN")
        return []


# Thresholds for holding-lesson warnings in comicwrite.counts (never against filmlaws.py)
_WARN_LIMITS = {
    ("worry_gap_s", "low"): ("gt", 45.0),
    ("laugh_gap_s", "low"): ("gt", 45.0),
    ("place_gap_s", "low"): ("gt", 60.0),
    ("loss_size", "high"): ("lt", 5.0),
    ("talk_no_deed_s", "low"): ("gt", 20.0),
    ("words_per_min", "high"): ("lt", 130.0),
    ("words_per_min", "low"): ("gt", 180.0),
    ("rule_explain_s", "low"): ("gt", 12.0),
    ("sad_stretch_s", "low"): ("gt", 10.0),
    ("hero_alone_s", "low"): ("gt", 20.0),
    ("big_moment_near", "high"): ("lt", 0.25),
    ("opening_three_steps_s", "low"): ("gt", 8.0),
}


def count_warnings(lines, clock, st=None):
    """Warnings from holding lessons for comicwrite.counts: returns [(sec, 'lesson warning: ...')].
    Never a law that refuses a paper, and never against filmlaws.py. Never raises."""
    if not enabled():
        return []
    try:
        holds, _trying = select_active(st=st)
    except Exception as e:
        log(f"lesson book: could not read holding lessons for counts ({scrub(e)[:100]})", "WARN")
        return []
    if not holds or not lines:
        return []
    paper = {"lines": lines, "clock": clock}
    pf = paper_features(paper)
    out = []
    for _lid, l in holds:
        feat, direction = _parse_sign(l.get("sign"))
        if not feat or (feat, direction) in _CONFLICTS_WITH_FILMLAWS:
            continue
        lim = _WARN_LIMITS.get((feat, direction))
        if not lim:
            continue
        val = _num(pf.get(feat))
        if val is None:
            continue
        op, thr = lim
        hit = (val > thr) if op == "gt" else (val < thr)
        if hit:
            say = str(l.get("say") or _say_for(feat, direction))
            out.append((0.0, f"{WARNING_PREFIX}{say}"))
    return out


def monthly_lines(st=None):
    """Two plain lines for the existing monthly look: what holds, what was dropped. Never sends its own notice."""
    if not enabled():
        return []
    try:
        rows = load_lessons(st=st)
    except Exception as e:
        log(f"lesson book: could not read monthly lines ({scrub(e)[:100]})", "WARN")
        return []
    held = [l.get("say") or l.get("sign") for _lid, l in rows if l.get("state") == "holds"]
    dropped = [l.get("say") or l.get("sign") for _lid, l in rows if l.get("state") == "dropped"]
    return [
        "Lesson book (holds): " + ("; ".join(held) if held else "none"),
        "Lesson book (dropped): " + ("; ".join(dropped) if dropped else "none"),
    ]
