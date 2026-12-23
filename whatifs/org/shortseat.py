"""Audience (D13): the viewer's seat for a Short - the first frame, the hook, plain words, the shape and the loop are measured by code and repaired by code before any picture is paid. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import re
from whatifs.core import S, log
from whatifs import formats as FMT
from whatifs.org import audience as AUD, layman as LAY

CLIP_S = 5.0               # with the clip market off (CLIP_VALUE_ON FALSE): one clip of the hero model is this long ...
STRETCH_MAX = 1.3          # ... and may be played up to this much slower to cover its shot. v12 V2d: with the market on a clip is bought as long as its shot

def clip_max():
    """The longest shot ONE paid clip covers: the hero model's longest clip (at most 10 s) while clips are bought by the second, else 5 s played 30% slower."""
    from whatifs import clips as CL
    return CL.longest()
LEAD_S = 0.25              # the guide's first word is heard this long after the first frame (THE BEAT SHEET, 22 Dec 2026: beat.head cuts the voice job's silent head to it, cell SHORT_BEAT_ON) ...
HEAD_S = 0.35              # ... and this long with that cell off: the silence the voice job itself leaves (voice.narrate)
CAPTION_MIN = 0.30         # captions sit at least this share of the height above the bottom edge (the platform's buttons and title cover the lowest part)
ANIMATED = ("kling",)      # the one shot type a Short is made of: a made picture animated by the hero model
SOURCES = ("picture", "chain", "loop")      # a clip starts on its own picture, on the last frame of the clip before, or it is the first clip returning
# What code can RECOGNISE as an ask or a greeting (a Short has neither). Ordinary sentences never match: "you would like it", "follow the light".
ASK_RX = re.compile(r"\b(subscrib\w*|follow (?:us|me|for more|the channel|this channel)|like (?:and|this video|the video|this short)|hit (?:the|that) (?:like|bell|button)\w*|"
                    r"smash\w* (?:the|that)|comment (?:below|down|your)|in the comments|link in (?:the |my |our )?(?:bio|description)|(?:the )?full (?:video|episode|trial|story)|"
                    r"on (?:our|my|this) channel|share this|turn on notifications|for part (?:two|2)|watch (?:the )?next)\b", re.I)
# three-letter words that carry no picture (a hand-back needs a CONTENT word: "sun", "sky", "sea", "ice", "cat" count; these do not)
_STOP3 = frozenset("the and you for are but not its was has had all can her his him she out now who how why too any our off own yet did got get let may nor one two if".split())
GREET_RX = re.compile(r"^\W*(?:hi|hey|hello|welcome|what'?s up|good (?:morning|evening))\b|\b(?:welcome (?:back )?to|in this (?:video|short)|today we|my name is)\b", re.I)

# PR14: what code can RECOGNISE as the viewer's own body in a sentence or a sight (hands are a sight like any other: only where a line is about them)
BODY_RX = re.compile(r"\b(hands?|arms?|fingers?|fingertips?|palms?|wrists?|fists?|knuckles?|forearms?|elbows?|skin|feet|foot|toes?|legs?|knees?|shoulders?|chest|body)\b", re.I)
STILL_MOVES = ("push_parallax", "orbit")      # PR14: the moves of a Short's moving still - strong, first-person (path.MOVES), moving in every half second (never whip_settle: it settles still)

def sights_on(fmt=None):
    """PR14: does a Short of this format get a sight for every sentence (SHORT_SIGHTS_ON and a format whose camera is 'cut')? A 'one_shot' format keeps
    its one continuous camera move."""
    return S("SHORT_SIGHTS_ON", bool) and (fmt is None or str((FMT.SHORTS.get(str(fmt)) or {}).get("camera") or "") == "cut")

def body_words(text):
    """The words of `text` that name the viewer's body, lower case, in order ([] = none)."""
    return [m.group(0).lower() for m in BODY_RX.finditer(str(text or ""))]

def clip_count():
    """PR14: how many hero clips one Short buys under the sights: SHORT_CLIP_S_MAX seconds / the hero's shortest clip (at least one)."""
    from whatifs import clips as CL
    shortest = max(1, int(CL.buy(0.1)[1]))
    from whatifs import governor as G
    return max(1, int(G.short_clip_s_max() // shortest))      # hook (the tools join part B, the desk's ruling: the count is never reduced): SHORT_CLIP_S_MAX, or fewer seconds in every Short while the month's gap is bridged past its reserve

FIRST_MARGIN = 6      # THIRD PR (the desk's ruling, 12 Dec 2026): grey levels above the floor (shorts2.first_floor) that frame 1's PICTURE must reach before
                      # its clip is bought (shorts2.make). CLIP START (22 Dec 2026): 3 -> 6. MEASURED on 4 of our banked paid clips: the clip's first frame
                      # is its picture, 3.6 to 5.4 grey darker (the smallest and the largest of the four); one of them went from 79.8 to 74.3, under the
                      # film judge's 75, after its clip was paid. 5.4 rounded up = 6. (The 3 came from 456 Shorts rendered OFFLINE, 1.4 darker at most:
                      # the stand-in clip loses nothing at its start.) The gates themselves (contract.p_short_first, filmjudge.GATES) hold where they did.

def light(gray):
    """PR14: {luma, contrast, ok} of one picture (a 2-D grey array), measured in the band of the picture that never carries words (motion.BAND): its
    mean grey and its spread against SHORT_FIRST_LUMA_MIN and SHORT_FIRST_CONTRAST_MIN - can a phone in daylight show it?"""
    import numpy as np
    from whatifs import motion as MOT
    g = np.asarray(gray, dtype=np.float32); h = g.shape[0]; band = g[int(h * MOT.BAND[2]):max(int(h * MOT.BAND[2]) + 1, int(h * MOT.BAND[3]))]
    lo, co = S("SHORT_FIRST_LUMA_MIN", float), S("SHORT_FIRST_CONTRAST_MIN", float); y, c = float(band.mean()), float(band.std())
    return {"luma": round(y, 1), "contrast": round(c, 1), "luma_min": lo, "contrast_min": co, "ok": y >= lo - 1e-9 and c >= co - 1e-9}

def light_of(path):
    """light() of a picture file, or of the FIRST frame of a video file."""
    import cv2
    im = cv2.imread(str(path)) if str(path).lower().endswith((".png", ".jpg", ".jpeg")) else None
    if im is None:
        cap = cv2.VideoCapture(str(path)); ok, im = cap.read(); cap.release()
        if not ok: raise RuntimeError(f"no first frame in {path}")
    return light(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))

def sights_report(plan, fmt, units=None):
    """PR14: {sights, seconds, per_30s, hold_s, repeat_pct, alike, off_line, problems} of a Short's picture PLAN, before any money: the different
    pictures per 30 seconds (SHORT_SIGHTS_MIN), the longest any one stays (SHORT_HOLD_MAX_S), the share that replays a picture already shown - the
    loop included (SHORT_REPEAT_MAX_PCT), neighbouring sights of the same subject and framing (two sights of the viewer's body, or one picture twice),
    a body sight under a sentence that names no body part, and frame 1 showing the body when the first sentence does not. {'na': why} when the
    sights do not apply."""
    from whatifs import shortab as AB
    if AB.on(fmt): return {"na": AB.not_part(fmt) + "; its scenes are checked by short_story and short_scenes"}      # JOB 3: one picture a scene, not a sight a sentence
    if not S("SHORT_SIGHTS_ON", bool): return {"na": "a Short gets a sight for every sentence only with SHORT_SIGHTS_ON"}
    if not sights_on(fmt): return {"na": f"format {fmt} is one continuous camera move: its pictures are not cut into sights"}
    shots = [x for x in (plan or {}).get("shots") or [] if isinstance(x, dict)]; p = []
    sec = float((plan or {}).get("seconds") or (shots[-1].get("end") if shots else 0) or 0)
    if not shots or sec <= 0: return {"sights": 0, "seconds": 0, "per_30s": 0, "hold_s": 0, "repeat_pct": 0, "alike": 0, "off_line": 0, "problems": ["there is no picture plan"]}
    def key(x): return (" ".join(str(x.get("picture") or "").lower().split()), str(x.get("frame") or "wide"))
    seen, rep, new = set(), 0.0, 0
    for x in shots:
        d = float(x.get("end") or 0) - float(x.get("start") or 0)
        if x.get("loop") or x.get("src") == "loop" or key(x) in seen: rep += d
        else: new += 1; seen.add(key(x))
    hold = max(float(x.get("end") or 0) - float(x.get("start") or 0) for x in shots)
    alike = sum(1 for a, b in zip(shots, shots[1:]) if (a.get("body") and b.get("body")) or key(a) == key(b))
    off = sum(1 for x in shots if x.get("body") and not body_words(x.get("said")))
    per = round(new * 30.0 / sec, 1); rpct = round(100.0 * rep / sec, 1)
    mn, hx, rx = S("SHORT_SIGHTS_MIN", float), S("SHORT_HOLD_MAX_S", float), S("SHORT_REPEAT_MAX_PCT", float)
    if per < mn - 1e-9: p.append(f"{new} different pictures in {sec:.1f} s = {per:g} per 30 s (at least {mn:g})")
    if hold > hx + 0.05: p.append(f"one picture stays {hold:.1f} s (at most {hx:g} s)")
    if rpct > rx + 1e-9: p.append(f"{rpct:g}% of the Short replays a picture already shown (at most {rx:g}%)")
    if alike: p.append(f"{alike} pair(s) of neighbouring sights show the same subject and framing (the viewer's own body twice, or one picture twice)")
    if off: p.append(f"{off} sight(s) show the viewer's own body under a sentence that names no part of it")
    hook_said = str((units or [{}])[0].get("text") or shots[0].get("said") or "") if units else str(shots[0].get("said") or "")
    if shots[0].get("body") and not body_words(hook_said): p.append("frame 1 shows the viewer's own body while the first sentence is not about it")
    return {"sights": new, "seconds": round(sec, 1), "per_30s": per, "hold_s": round(hold, 1), "repeat_pct": rpct, "alike": alike, "off_line": off, "problems": p}

def on():
    """Is the viewer's seat for a Short switched on (SHORT_SEAT_ON, and the viewer's seat itself)? Off = nothing is repaired and its checks say NA."""
    return AUD.on() and S("SHORT_SEAT_ON", bool)

def sentences(text):
    return [s.strip() for s in LAY._SENT.split(" ".join(AUD.spoken(text).split())) if s.strip()]

def content_words(text):
    """The words of a line that can carry a picture, as stems: every word of four letters and more that is no filler, and every three-letter word that is
    not on the short list of fillers - so "sun", "sky", "sea" and "ice" count (they did not at first: a Short about the Sun was held)."""
    from whatifs.growth import _STOP
    return {w[:5] for w in re.findall(r"[a-z]{3,}", AUD.spoken(text).lower()) if (len(w) >= 4 and w not in _STOP) or (len(w) == 3 and w not in _STOP3)}

def hook(sc):
    """The hook: the first spoken sentence of the Short."""
    lines = FMT.short_lines(sc); ss = sentences(lines[0]) if lines else []
    return ss[0] if ss else ""

def _wps():
    """The words a second a Short is written for: SHORT_WPS (UPDATE 1 U12: 3.0, as winning Shorts speak), or WPM_ESTIMATE's with it at 0."""
    if S("SHORT_WPS", float) <= 0: return max(60.0, S("WPM_ESTIMATE", float)) / 60.0
    from whatifs import coldstart as COLD                     # 13 Dec ruling: cold start's PACE reading - tighter words for the next Shorts
    return min(COLD.PACE_WPS_MAX, S("SHORT_WPS", float) + COLD.PACE_WPS_ADD) if COLD.mode() == "pace" else S("SHORT_WPS", float)

def hook_words(by=None, wps=None):
    """T2 (job 26): THE one hook number - the words a hook may have to end inside SHORT_HOOK_BY_S at the guide's pace, never above the aim or the gate's limit."""
    by = S("SHORT_HOOK_BY_S", float) if by is None else by; wps = _wps() if wps is None else wps
    return min(S("SHORT_HOOK_WORDS_AIM", int), S("SHORT_HOOK_WORDS_MAX", int), max(1, int((by - _lead()) * wps)))

def _lead(): return LEAD_S if S("SHORT_BEAT_ON", bool) else HEAD_S

HOOK_SPARE_S = 0.15          # RFT-1: left free in the sum below - 40 of the 48 other sentences of the eight measured takes end no later than it says with this
def hook_seconds(text):
    """RFT-1 (22 Dec 2026): when a first sentence ends on form D's voice, worked out before that voice is bought: the lead, its syllables at the voice's pace
    (looks.SYLLABLE_S) and HOOK_SPARE_S. For the writer's rounds; the made voice is still measured by open_report, against the same limit."""
    from whatifs import looks as LK, tts_gemini as TG
    return round(_lead() + TG._weight(text) * LK.syllable_s() + HOOK_SPARE_S, 2)

def hook_syllables():
    """The most syllables of a first sentence that hook_seconds lets end inside SHORT_HOOK_BY_S - the number form D's writer is told."""
    from whatifs import looks as LK
    return max(1, int((S("SHORT_HOOK_BY_S", float) + 0.005 - _lead() - HOOK_SPARE_S) / LK.syllable_s()))

def hook_ask(fmt):
    """The line a writer of ONE new first sentence is given (shorthook.rewrite, shorts2._first_line_contest), whose answer script_issues counts too; "" = a form without form D's voice."""
    return f"\nTHE NEW SENTENCE HAS at most {hook_syllables()} syllables." if (FMT.SHORTS.get(str(fmt)) or {}).get("figure") else ""

def _hook_end(units, n_words):
    """When the hook ENDS on the real voice timeline: the end of the unit in which its last word is spoken (None when the timeline has no times)."""
    seen = 0
    try:
        for u in units or []:
            seen += len(str(u.get("text") or "").split())
            if seen >= max(1, n_words): return float(u["end"])
    except (KeyError, TypeError, ValueError, AttributeError): return None
    return None

# ------------------------------------------------------------------ the opening: the first frame and the first three seconds
HOOK_LATE_S = 6.5            # his item 1055, the desk's ruling b (22 Dec 2026), form D: the last second a first sentence may end at once its rewrites are over. The top Shorts at ranks
#                              4, 10 and 12 say condition AND answer in one sentence and end it at 6.3, 4.9 and 5.4 s. SHORT_HOOK_BY_S stays the aim of the order and of the rewrites.

def _counted(fmt): return bool((FMT.SHORTS.get(str(fmt)) or {}).get("figure"))      # form D

def late_goes_on(r, fmt):
    """Ruling b on an open_report `r`, asked when the rewrites are over: is the late END its one problem, and does it end by HOOK_LATE_S? Any other problem holds as before."""
    return _counted(fmt) and r["late"] and len(r["problems"]) == 1 and r["hook_end_s"] <= HOOK_LATE_S + 1e-6

def notes(sc, fmt, units=None, plan=None):
    """What a form-D Short missed and was not held for (rulings b and c) - for its row, in plain words; [] = nothing, or another form."""
    if not _counted(fmt): return []
    r = open_report(sc, units, plan); lines = FMT.short_lines(sc)
    return ([f"the first sentence ends at {r['hook_end_s']:g} s (the aim is {r['hook_by_s']:g} s)"] if r["late"] else []) + \
           (["no word of the first sentence returns in the last line"] if len(lines) >= 2 and not content_words(lines[0]) & content_words(lines[-1]) else [])

def open_report(sc, units=None, plan=None):
    """{hook, hook_words, hook_end_s, late, problems}: the hook has at most SHORT_HOOK_WORDS_MAX words, is no greeting, and ENDS inside SHORT_HOOK_BY_S
    seconds of the real voice (`units`); the plan (when given) starts at 0.0 on an animated made picture - the promise picture - and the promise
    text is on screen inside the first second (SHORT_PROMISE_TEXT_ON)."""
    hk = hook(sc); n = len(hk.split()); mx = S("SHORT_HOOK_WORDS_MAX", int); by = S("SHORT_HOOK_BY_S", float); p = []
    end = _hook_end(units, n) if units else None
    if not hk: p.append("the Short has no first sentence")
    else:
        if n > mx: p.append(f"the hook has {n} words (limit {mx}): '{hk[:80]}'")
        if GREET_RX.search(hk): p.append(f"the Short opens with a greeting or an introduction instead of the hook: '{hk[:60]}'")
    late = end is not None and end > by + 1e-6
    if late: p.append(f"the hook ends at {end:.1f} s of the voice (limit {by:g} s)")
    if plan is not None:
        shots = plan.get("shots") or []
        if not shots: p.append("there is no picture plan")
        else:
            s0 = shots[0]
            if float(s0.get("start") or 0) > 0.05: p.append(f"the first picture starts at {float(s0.get('start') or 0):.1f} s: the Short opens on nothing")
            if s0.get("type") not in ANIMATED: p.append(f"the Short opens on a {s0.get('type')}, not on the moving impossible picture")
            elif s0.get("src") != "picture": p.append("the first clip is not made from the promise picture")
        if S("SHORT_PROMISE_TEXT_ON", bool):
            pr = plan.get("promise") or {}; txt = str(pr.get("text") or "").strip(); pw = S("SHORT_PROMISE_WORDS_MAX", int)
            if not txt: p.append("no promise text for the first frame")
            elif len(txt.split()) > pw: p.append(f"the promise text has {len(txt.split())} words (limit {pw})")
            elif float(pr.get("at") or 0) > 1.0: p.append(f"the promise text appears at {float(pr.get('at') or 0):.1f} s (inside the first second)")
    return {"hook": hk, "hook_words": n, "hook_max": mx, "hook_end_s": None if end is None else round(end, 2), "hook_by_s": by, "late": late, "problems": p}

# ------------------------------------------------------------------ plain: one number at most, no expert word
LABEL_NUMBER = "a scene may also say the number its own label shows"      # ruling d (22 Dec 2026): the order's words, and the rewrite's

def plain_report(sc, fmt=""):
    """{numbers, hard, problems}: the numbers a viewer hears (limit SHORT_NUMBERS_MAX) and the expert words a layman would not know (limit
    SHORT_EXPERT_MAX; the layman measure). Nothing is exempt: a swiping viewer did not choose a title. Form D (ruling d): a number the scene's own label
    shows is not counted - said and shown are one number."""
    text = FMT.short_text(sc); n = AUD.count_numbers(text); nm = S("SHORT_NUMBERS_MAX", int); em = S("SHORT_EXPERT_MAX", int)
    if _counted(fmt):
        for b in sc.get("beats") or []:
            shown = set(AUD.number_values(b.get("label"), label=True)) - {None} if isinstance(b, dict) else ()
            if shown: n -= sum(v in shown for v in AUD.number_values(b.get("line")))
    hard = list(dict.fromkeys(LAY._key(w) for w, _s, _k in LAY.hard_words(text))) if LAY.on() else []
    p = []
    if n > nm: p.append(f"{n} numbers heard (limit {nm})")
    if len(hard) > em: p.append(f"{len(hard)} expert word(s) a layman would not know (limit {em}): {', '.join(hard[:6])}")
    return {"numbers": n, "numbers_max": nm, "hard": hard, "hard_max": em, "problems": p}

def _tell_norm(text):
    """Both sides of the AI-phrase match alike (V4b step 1, R15): the curly apostrophe is a plain one, a hyphen a space, a run of spaces one."""
    return re.sub(r"\s+", " ", str(text or "").replace("\u2019", "'").replace("-", " ")).strip().lower()

def tells_report(sc):
    """{found, max, problems}: the phrases of data.AI_TELLS a viewer hears in the Short (v12 V4b step 1, item 194) - as WHOLE words, so "dive in" never
    matches "dive into"; a one-word entry also takes its plain endings (delves, realms, embarked); an entry of SHORT_TELLS_SKIP is passed over.
    A problem when more than SHORT_TELLS_MAX are found. SHORT_TELLS_ON FALSE or the seat off: nothing is found."""
    from whatifs.data import AI_TELLS
    mx = S("SHORT_TELLS_MAX", int)
    if not (S("SHORT_TELLS_ON", bool) and on()): return {"found": [], "max": mx, "problems": []}
    text = _tell_norm(AUD.spoken(FMT.short_text(sc))); skip = {_tell_norm(x) for x in str(S("SHORT_TELLS_SKIP") or "").split(",") if x.strip()}
    found = []
    for t in AI_TELLS:
        q = _tell_norm(t)
        if not q or q in skip or t in found: continue
        if re.search(r"(?<![a-z])" + re.escape(q) + ("" if " " in q else r"(?:s|d|ed|ing)?") + r"(?![a-z])", text): found.append(t)
    p = ["it sounds like an AI: " + ", ".join(f"'{t}'" for t in found) + f" (limit {mx})"] if len(found) > mx else []
    return {"found": found, "max": mx, "problems": p}

# ------------------------------------------------------------------ shape: the length, the hand-back, no ask, every second animated, the loop, captions
def _seconds(units=None, plan=None):
    try:
        if plan and float(plan.get("seconds") or 0) > 0: return float(plan["seconds"])
        if units: return float(units[-1]["end"])
    except (KeyError, TypeError, ValueError, IndexError): pass
    return None

def shape_report(sc, fmt, units=None, plan=None):
    """{seconds, band, words, asks, handback, problems}: the real length inside the format's band; the last line hands back to the first (a content
    word of the opening line returns in it); no ask; and - on the plan - every second is an animated clip of the hero model with no gap, no stock
    and no plate, the last shot is the first clip returning (the loop), and the captions are on, above the platform's buttons."""
    lines = FMT.short_lines(sc); lo, hi = FMT.short_len(fmt) if fmt in FMT.SHORTS else (S("SHORT_MIN_S", float), S("SHORT_MIN_S", float))
    sec = _seconds(units, plan); words = len(AUD.spoken(FMT.short_text(sc)).split()); p = []
    from whatifs import felt as FELT
    if (sc or {}).get("ordeal") and FELT.ordeal(sc) and not S("FELT_LENGTH_HOLDS", bool): lo, hi = 0.0, 1e9      # FELTK (23 Dec 2026): the length of one ordeal is recorded ("seconds", "band"), its words are counted (felt.misses)
    if sec is not None and sec < lo - 0.05: p.append(f"the Short is {sec:.0f} s long (format {fmt}: {lo:g} to {hi:g} s)")
    if sec is not None and sec > hi + 0.05: p.append(f"the Short is {sec:.0f} s long (format {fmt}: {lo:g} to {hi:g} s)")
    asks = list(dict.fromkeys(m.group(0).lower() for l in lines for m in ASK_RX.finditer(AUD.spoken(l))))
    if asks: p.append(f"an ask in a Short: {', '.join(repr(a) for a in asks[:4])}")
    back = sorted(content_words(lines[0]) & content_words(lines[-1])) if len(lines) >= 2 else []
    if len(lines) >= 2 and not back and not _counted(fmt): p.append("the last line does not hand back to the first picture: no word of the opening line returns in it")
    if plan is not None:
        shots = plan.get("shots") or []; at = 0.0
        for s in shots:
            a, b = float(s.get("start") or 0), float(s.get("end") or 0)
            if s.get("type") == "stock": p.append(f"stock footage at {a:.0f} s: a Short is made of our own animated pictures")
            elif s.get("type") not in ANIMATED and not _moving_still(s, fmt): p.append(f"a {s.get('type')} at {a:.0f} s is not animated")
            if a - at > 0.05: p.append(f"nothing is on screen from {at:.1f} to {a:.1f} s")
            if b - a > clip_max() + 0.05: p.append(f"one clip is asked to cover {b - a:.1f} s (one clip covers at most {clip_max():g} s)")
            at = max(at, b)
        if shots and sec is not None and at < sec - 0.05: p.append(f"the pictures end at {at:.1f} s, the Short at {sec:.1f} s")
        if not (shots and shots[-1].get("loop") and shots[-1].get("src") == "loop"): p.append("the last shot is not the first picture returning: the Short does not loop")
        cap = plan.get("captions") or {}
        if not cap.get("on"): p.append("the captions are off")
        elif float(cap.get("margin") or 0) < CAPTION_MIN - 1e-9: p.append(f"the captions sit at {float(cap.get('margin') or 0):.0%} of the height, under the platform's buttons (at least {CAPTION_MIN:.0%})")
        from whatifs import shortab as AB
        pace = AB.pace_report(plan, fmt)                         # STAGE 1 D6: a form with a pace of its own (D) - its shots at the film judge's code numbers, a shot in four explaining
        if "na" not in pace: p.extend(pace["problems"])
    if hi == 1e9: lo, hi = FMT.short_len(fmt)
    return {"seconds": None if sec is None else round(sec, 1), "band": (lo, hi), "words": words, "asks": asks, "handback": back, "problems": p[:8]}

# ------------------------------------------------------------------ the writers' one fix: everything a rewrite can repair, named
def script_issues(sc, fmt, last=()):
    """For the writers' ONE fix of a Short, before the voice is paid: the hook, the numbers, the expert words, the asks, the hand-back, the length by
    its word count, the AI phrases (V4b), the format and the likeness - each as an instruction a rewrite can follow ([] = clean, or the seat is off)."""
    if not on(): return []
    out = []; o = open_report(sc); pl = plain_report(sc, fmt); sh = shape_report(sc, fmt); lo, hi = sh["band"]; wps = _wps()
    hp = list(o["problems"]); hw = hook_words()
    if o["hook"] and o["hook_words"] > hw: hp.append(f"the hook has {o['hook_words']} words, too many to be said inside {o['hook_by_s']:g} s (at most {hw})")
    if o["hook"] and _counted(fmt) and hook_seconds(o["hook"]) > o["hook_by_s"]:         # RFT-1: form D, whose voice is its own cell's
        from whatifs import tts_gemini as TG
        hp.append(f"the hook has {TG._weight(o['hook'])} syllables, about {hook_seconds(o['hook']):.1f} s on this voice (limit {o['hook_by_s']:g} s: at most {hook_syllables()} syllables)")
    if hp: out.append("THE HOOK: " + "; ".join(hp) + f". The first sentence must have at most {o['hook_max']} words, be said inside {o['hook_by_s']:g} seconds (about {hw} words) and state the "
                      "impossible thing the first picture shows - no greeting, no introduction")
    if pl["problems"]: out.append("PLAIN WORDS: " + "; ".join(pl["problems"]) + f". Keep at most {pl['numbers_max']} number{f' ({LABEL_NUMBER})' if _counted(fmt) else ''}, turn any other into something a viewer can picture, and "
                                  "say what a thing DOES or looks like instead of its expert name")
    sp = list(sh["problems"]); wlo, whi = FMT.word_band(fmt, wps, (0.8, 1.0)) if fmt in FMT.SHORTS else (int(lo * wps * 0.8), int(hi * wps))      # JOB 30 E5: form D - the film judge's words a second
    if sh["words"] < wlo or sh["words"] > whi: sp.append(f"the Short has {sh['words']} words, about {sh['words'] / wps:.0f} s of speech (format {fmt}: {lo:g} to {hi:g} s, about {wlo} to {whi} words)")
    if sp: out.append("THE SHAPE: " + "; ".join(sp) + ". No ask of any kind; let a word of the first sentence return in the last line so that the Short loops; keep the length")
    if sights_on(fmt):                                                                                                   # PR14
        sp2 = sight_issues(sc)
        if sp2: out.append("THE SIGHTS: " + "; ".join(sp2) + ". Give every sentence its own sight - what the viewer's eyes see while it is said - the first one the most "
                           "arresting sight of the topic in clear light; the viewer's own hands or body only in a sight whose sentence is about them")
    if views_on(fmt):                                                                                                    # PR14 step 3
        vi = view_issues(sc)
        if vi: out.append("THE VIEWS: " + "; ".join(vi) + ". Give every sight a view - close, unseen or eyes - the first close and bright on the thing the promise names, "
                          "one unseen among the first three, the viewer's eyes only where that is the stronger picture")
    if payoff_on(fmt):
        pi = payoff_issues(sc)
        if pi: out.append("THE PAYOFF: " + "; ".join(pi) + f". Give a payoff of at most {S('SHORT_PAYOFF_WORDS_MAX', int)} words - the answer in the viewer's terms, with the number "
                          "when there is one, not the promise again - and payoff_at, the number of the sentence that says it (not the first)")
    from whatifs import felt as FELT
    if FELT.on(fmt):                                                                                                      # FELT (23 Dec 2026): what its writer's answer misses, in the place of the list's own rules (the picture words' length, the scenes and the count)
        ms = FELT.misses(sc); tr = tells_report(sc)
        return out + (["THE FILM: " + "; ".join(ms) + ". Change what is named and nothing that works: the same event, the same place, the same ladder"] if ms else []) + (["HUMAN VOICE: " + "; ".join(tr["problems"])] if tr["problems"] else []) \
            + [f"THE FORM: {x}" for x in FMT.short_kept_report(sc, fmt, "", last)["problems"]]
    long_ = picture_issues(sc, fmt)                                                                                      # RFT-1: form D
    if long_: out.append("THE PICTURES: " + "; ".join(long_) + ". What is over is cut off the end of the order and never drawn. Say it in fewer words: what happens, his body and face; where the camera stands only in \"seen\"")
    from whatifs import shortab as AB
    out += AB.story_issues(sc, fmt)                                                                                      # JOB 3: a format of scenes
    tr = tells_report(sc)
    if tr["problems"]: out.append("HUMAN VOICE: " + "; ".join(tr["problems"]) + ". Say it as a person would to a friend, in other words; none of these phrases")      # v12 V4b step 1
    return out + FMT.short_kept_issues(sc, fmt, last)

def picture_issues(sc, fmt):
    """RFT-1 (22 Dec 2026): the scenes whose picture words are longer than their order holds (looks.picture_most, the number the brief told), measured as they are
    sent, the camera's place behind them (shortab.shot_picture) - for the writer's rounds, never a hold: what is left at the end is cut and logged (looks.buyer). [] = none, or a form whose
    pictures are not ordered with the man's sentence. A slate's fixed first picture is left out: the code would put it back."""
    if not (FMT.SHORTS.get(str(fmt)) or {}).get("figure"): return []
    from whatifs import looks as LK, shortab as AB
    out = []; beats = AB.beats_of(sc); dress = str((beats[0] if beats else {}).get("clothes") or "")
    for i, b in enumerate(beats):
        shot = dict(b, picture=AB.shot_picture(sc, b)); n, most = len(LK.plain(shot["picture"])), LK.picture_most(LK.shows_figure(shot), dress)
        if n > most and not b.get("slate"): out.append(f"scene {i + 1} has {n} characters of picture and camera place (at most {most} characters)")
    return out

VIEWS = ("close", "unseen", "eyes")      # PR14 step 3 (owner's item 606): close = an outside camera close on the thing; unseen = inside it or a cutaway; eyes = the viewer's own eyes

def views_on(fmt=None):
    """PR14 step 3: does a Short of `fmt` get a view for every sight (SHORT_VIEWS_ON, with sights on)?"""
    return sights_on(fmt) and S("SHORT_VIEWS_ON", bool)

def payoff_on(fmt=None):
    """PR14 step 3: do the top words of a Short of `fmt` turn into its payoff (SHORT_PAYOFF_ON, with sights on)?"""
    return sights_on(fmt) and S("SHORT_PAYOFF_ON", bool)

def views_of(sc):
    """PR14 step 3: the writer's view of every sight, one per sentence in the order the voice speaks them (None where none of the three is given)."""
    from whatifs.voice import parse_script
    out = []
    for b in (x for x in (sc or {}).get("beats") or [] if isinstance(x, dict)):
        line = str(b.get("line") or "").strip()
        if not line: continue
        got = [str(v).strip().lower() for v in b.get("views")] if isinstance(b.get("views"), list) else []
        out += [got[j] if j < len(got) and got[j] in VIEWS else None for j in range(len(parse_script(f"[{FMT.SHORT_VOICE}] {line}")))]
    return out

def view_issues(sc):
    """PR14 step 3: what a rewrite can repair about the views ([] = none): a sight with none of the three, sight 1 through the viewer's eyes, no unseen
    sight among the first three."""
    v = views_of(sc); out = [f"sight {k + 1} has no view (close, unseen or eyes)" for k, x in enumerate(v) if x is None][:3]
    if v and v[0] == "eyes": out.append("sight 1 is through the viewer's eyes: it must show the thing the promise names, close and bright")
    if v and "unseen" not in v[:3]: out.append("no unseen sight among the first three")
    return out

def payoff_issues(sc):
    """PR14 step 3: what a rewrite can repair about the payoff ([] = it can stand): 1 to SHORT_PAYOFF_WORDS_MAX words, not the promise again, said at an
    existing sentence after the first (payoff_at, 1 = the first)."""
    sc = sc or {}; t = " ".join(str(sc.get("payoff") or "").split()); n = len(t.split()); mx = S("SHORT_PAYOFF_WORDS_MAX", int)
    if not n: return ["no payoff"]
    out = [f"the payoff has {n} words (at most {mx})"] if n > mx else []
    norm = lambda x: re.sub(r"[^a-z0-9 ]", "", str(x or "").lower()).split()
    if norm(t) == norm(sc.get("promise")): out.append("the payoff repeats the promise")
    try: at = int(sc.get("payoff_at"))
    except (TypeError, ValueError): at = 0
    total = len(views_of(sc))
    if not 2 <= at <= total: out.append(f"payoff_at {sc.get('payoff_at')!r} names no sentence after the first (the Short has {total})")
    return out

def payoff_of(sc):
    """PR14 step 3: {text, at} of a payoff that can stand (`at` = its sentence, 1 = the first), else None."""
    return None if payoff_issues(sc) else {"text": " ".join(str(sc.get("payoff")).split()), "at": int(sc.get("payoff_at"))}

def sight_issues(sc):
    """PR14: what a rewrite can repair about the sights ([] = none): a beat without a sight for every sentence of its line, a sight of the viewer's
    body under a sentence that names no part of it."""
    from whatifs.voice import parse_script                                       # the voice's own parser: one sight for each unit the voice job will speak
    out = []; beats = [b for b in ((sc or {}).get("beats") or []) if isinstance(b, dict)]
    for i, b in enumerate(beats):
        line = str(b.get("line") or "").strip(); sents = [u.text for u in parse_script(f"[{FMT.SHORT_VOICE}] {line}")] if line else []; got = [str(x).strip() for x in (b.get("sights") or []) if str(x).strip()] if isinstance(b.get("sights"), list) else []
        if len(got) != len(sents): out.append(f"beat {i + 1} has {len(sents)} sentence(s) and {len(got)} sight(s)")
        for t, g in zip(sents, got):
            if body_words(g) and not body_words(t): out.append(f"beat {i + 1} shows the viewer's {body_words(g)[0]} under '{t[:50]}'")
    return out[:6]

# ------------------------------------------------------------------ the plan: repaired by code before any picture is paid
def shape(plan, sc, fmt):
    """Repairs by code (D13's run, right before the short gate; no model is called and nothing is paid): a shot that is not an animated made picture
    becomes one, the first shot starts at 0.0 on the promise picture, the last shot is the first clip returning (the loop), the captions are on and
    above the platform's buttons, and the promise text is at most SHORT_PROMISE_WORDS_MAX words from the first frame (the title's first words when
    the writer gave none; no text at all when SHORT_PROMISE_TEXT_ON is off). Returns the new plan; 'seat' lists what was repaired."""
    out = dict(plan or {}); shots = [dict(s) for s in out.get("shots") or []]; out["shots"] = shots
    if not on() or not shots: return out
    fixed = []
    for s in shots:
        if s.get("type") not in ANIMATED and not _moving_still(s, fmt):
            fixed.append(f"a {s.get('type')} made an animated picture"); s.update(type="kling", src="picture" if s.get("src") not in SOURCES else s["src"])
    if float(shots[0].get("start") or 0) > 0.05: fixed.append("the first picture moved to the first frame"); shots[0]["start"] = 0.0
    if shots[0].get("src") != "picture": fixed.append("the first clip made from the promise picture"); shots[0]["src"] = "picture"; shots[0].pop("loop", None)
    if len(shots) > 1 and not (shots[-1].get("loop") and shots[-1].get("src") == "loop"):
        fixed.append("the loop closed: the last shot is the first clip returning"); shots[-1].update(src="loop", loop=True)
    cap = dict(out.get("captions") or {})
    if not cap.get("on"): fixed.append("the captions switched on"); cap["on"] = True
    if float(cap.get("margin") or 0) < CAPTION_MIN: fixed.append("the captions lifted above the platform's buttons"); cap["margin"] = CAPTION_MIN
    out["captions"] = cap
    if S("SHORT_PROMISE_TEXT_ON", bool):
        pr = dict(out.get("promise") or {}); pw = max(1, S("SHORT_PROMISE_WORDS_MAX", int)); txt = " ".join(str(pr.get("text") or "").split())
        if not txt: txt = " ".join(str((sc or {}).get("title") or hook(sc)).split()[:pw]); fixed.append("the promise text taken from the title")
        if len(txt.split()) > pw: txt = " ".join(txt.split()[:pw]); fixed.append("the promise text cut to its first words")
        if float(pr.get("at") or 0) > 1.0: fixed.append("the promise text moved to the first frame")
        out["promise"] = {"text": txt.rstrip(" ,;:-"), "at": 0.0}
    else: out["promise"] = {"text": "", "at": 0.0}
    out["seat"] = fixed
    if fixed: log(f"viewer's seat (Short): {len(fixed)} repair(s) by code before any picture is paid: " + ", ".join(fixed))
    return out

def _moving_still(s, fmt=None):
    """PR14: a sight between paid clips - a made picture moved by the camera library, planned under SHORT_SIGHTS_ON (never a still of another kind).
    K6 (MEND list): a format whose camera is SCENES (A and B: shortab plans its scenes as moving stills by design) never needs the lever - with it
    FALSE the seat must not turn those stills into paid clips (the same paid clips and the same cost either way)."""
    scenes = str((FMT.SHORTS.get(str(fmt)) or {}).get("camera") or "") == "scenes"
    return s.get("type") == "still" and bool(s.get("sight")) and s.get("move") in STILL_MOVES and (scenes or S("SHORT_SIGHTS_ON", bool) or bool(s.get("bridge")))      # THIRD PR T9 (M-d): a bridge still (shorts2.bridge_cut)

def m_shape(plan):
    """Measures of D13's run for a Short (they become its takeaway)."""
    shots = (plan or {}).get("shots") or []
    return {"shots": len(shots), "repaired": len((plan or {}).get("seat") or []), "seconds": round(float((plan or {}).get("seconds") or 0), 1),
            "paid_clips": sum(1 for s in shots if s.get("src") != "loop" and s.get("type") != "still"), "pictures": sum(1 for s in shots if s.get("src") == "picture"),
            "stills": sum(1 for s in shots if s.get("type") == "still"),
            "loop": int(bool(shots) and bool(shots[-1].get("loop")))}
