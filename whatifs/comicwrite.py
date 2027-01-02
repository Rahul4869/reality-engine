"""The comic film's writer (JOB 71): the spine, the strangers, the words, the readers and the shot table, each step counted and paid for under one money stop. See docs/CURRENT/SYSTEM.md."""
import contextlib
import re

# ------------------------------------------------------------------ part 1: the counts (Rs 0, before any picture)
WPS = 2.8                       # words a second of the voice, for the clock that stands in before there is a voice
NEW_GAP_S = 9.0                 # the most seconds between two "new" lines (aim 4 to 8)
BEAT_GAP_S = 12.0               # the most seconds without a joke, a hurt or a fact
# PLACE_MOST_S is filmlaws.PLACE_MOST_S (set where FL is imported below): ONE number for a stay in one place, counted on 23 films, 27 Dec 2026; no ceiling on the number of places
FACTS_MOST = 2                  # Job 82: none to two true facts in the film, each with a source
STILL_NEW_GAP_S = 15.0          # Job 82: in a still run the most seconds between two new lines
STILL_RUNS, STILL_MOST_S = 2, (60.0, 40.0)      # Job 82: at most two still runs (the great choice, one still scene): the longer up to 60 s, the other up to 40 s
NAMES_MOST, NAMES_S = 4, 180.0  # the most names said in any three minutes
JOKE_KINDS = (1, 2, 3, 4, 5, 6)     # 1 a giant answer to a tiny wish; 2 a flat word after a big build-up; 3 praised or cursed to the face (the secret); 4 an earlier joke returns, changed;
                                # Job 82: 5 two things the hero started run into each other; 6 somebody who never speaks does it alone, only seen
JOKE_KINDS_LEAST = 4            # Job 82: at least so many kinds are used (not all six must be)
JOKE_SHARE = 0.40               # the most share of all jokes one kind may have
SEEN_MOST = 30                  # Job 82: words of a line's "seen" (what the picture shows while it is said) at most
HOLD_MOST, MOMENT_HOLD_MOST, HOLDS_MOST_S = 1.5, 3.0, 45.0     # Job 82: a line's "hold" (silence after it) is 0 to 1.5 s, to 3 s where a big moment stands; all of them in a film at most 45 s
FELT = ("wonder", "warm", "suspense")   # Job 82: a line's "felt": it counts like a joke, a hurt or a fact for BEAT_GAP_S
ASK_AT = (1 / 3, 1 / 2)         # the one ask stands between a third and a half of the time
ANSWER_LAST_S = 120.0           # the title's answer only in the last so many seconds
HERO_BY_S, SECOND_BY_S, ALONE_MOST_S = 10.0, 35.0, 40.0      # Job 82: the hero speaks by 10 s, a second voice by 35 s, never 40 s with the narrator alone
LEASH_S = 30.0                  # K2 D: never so long without what the hero wants or whom he may lose (a line's "stake" or "loss")


def _way(l):
    """Job 82: how the idea strikes in a line: the hero says it, somebody else does it, or we only see it (the narrator's line)."""
    w = str((l or {}).get("who") or "").strip().lower()
    return "the hero says it" if w == "hero" else "somebody else does it" if w else "we only see it"


def seconds():
    """The film's length, its voices: comicfilm.SECONDS, read when asked."""
    from whatifs import comicfilm
    return comicfilm.SECONDS


def order_s():
    """Job 80: the seconds of voice the words are ordered at: comicfilm.ORDER_S, read when asked."""
    from whatifs import comicfilm
    return tuple(int(x) for x in comicfilm.ORDER_S)


def all_words(): return tuple(round(s * WPS) for s in seconds())


def stage():
    """Is the next film written for our own stage (cell COMIC_DRAWER)?"""
    from whatifs.core import S
    return str(S("COMIC_DRAWER")).strip().lower() == "stage"


def _say(l): return " ".join(str((l or {}).get("say") or "").split())
def _int(v):
    try: return int(v or 0)
    except (TypeError, ValueError): return 0
def _place_key(p): return re.sub(r"^(?:the|a|an) ", "", " ".join(re.sub(r"[^a-z0-9]+", " ", str(p or "").lower()).split()))
def _hold(l):
    try: h = float((l or {}).get("hold") or 0)
    except (TypeError, ValueError): return 0.0
    most = MOMENT_HOLD_MOST if (l or {}).get("moment") or (l or {}).get("big") else HOLD_MOST      # "big" = the finished line of a moment, whose own fields stand in the paper
    return min(most, max(0.0, h)) if h == h else 0.0


SILENT = re.compile(r"^SILENCE \[.*?(\d+(?:\.\d+)?)\s*(?:s|seconds?)?\]$")      # "SILENCE [what is seen, seconds]"


def silent_s(l):
    m = SILENT.match(_say(l)); return float(m.group(1)) if m else None


def _spoken(l): return 0 if silent_s(l) is not None else len(_say(l).split())


def estimate(lines):
    """A clock at WPS words a second, for the time before there is a voice: {"words": [{"w","t0","t1"}], "lines": [{"first","last","who"}]}. A line's "hold" (Job 82) is silence after it."""
    words, out, rest = [], [], 0.0
    for l in lines:
        first = len(words); quiet = silent_s(l)
        if quiet is not None:      # a silent line: one word entry without a word, as long as it says
            t = len(words) / WPS + rest; words.append({"w": "", "t0": round(t, 3), "t1": round(t + quiet, 3)}); rest += quiet - 1 / WPS
        for w in (_say(l).split() if quiet is None else ()): k = len(words); words.append({"w": w, "t0": round(k / WPS + rest, 3), "t1": round((k + 1) / WPS + rest, 3)})
        out.append({"first": first, "last": len(words) - 1, "who": str((l or {}).get("who") or "")}); rest += _hold(l)
    return {"words": words, "lines": out}


def times(clock):
    """[(t0, t1)] of each line of a clock; a line without words stands at the moment it would begin."""
    W = clock.get("words") or []; end = W[-1]["t1"] if W else 0.0; out = []
    for c in clock.get("lines") or []:
        f, la = _int(c.get("first")), _int(c.get("last"))
        t0 = float(W[f]["t0"]) if 0 <= f < len(W) else (out[-1][1] if out else 0.0)
        out.append((t0, float(W[la]["t1"]) if f <= la < len(W) else t0))
    return out, end


def _gaps(points, most, say):
    return [(a, f"{say} for {b - a:.0f} s") for a, b in zip(points, points[1:]) if b - a > most]


PACE_WPS, QUIET_OVER_S, QUIETS_MOST, PACE_FROM_S = 1.95, 2.0, 2.5, 60.0      # 27 Dec 2026, the word times of six films of 1 to 36 million views: 2.27 to 3.49 words a second over the whole film, 0.6 to 2.3 quiets over 2 s a minute (a little under them, for the hand-made scenes); a piece under a minute has no pace
def paced(clock): W = clock.get("words") or []; return bool(W) and W[-1]["t1"] >= PACE_FROM_S


def pace(clock):
    """What the film's pace breaks: [(second, why)]."""
    if not paced(clock): return []
    said = [w for w in clock["words"] if str(w.get("w") or "").strip()]; end = clock["words"][-1]["t1"]; F = []
    if not said: return [(0.0, "nobody says a word")]
    if round(len(said) / end, 2) < PACE_WPS: F.append((0.0, f"{len(said) / end:.2f} words a second over the whole film, at least {PACE_WPS:g}: shorter holds and silences, or more words"))
    q = [a["t1"] for a, b in zip(said, said[1:]) if b["t0"] - a["t1"] > QUIET_OVER_S]
    if (n := 60 * len(q) / end) > QUIETS_MOST: F.append((q[0], f"{n:.1f} quiets over {QUIET_OVER_S:g} s a minute, at most {QUIETS_MOST:g}"))
    return F


def counts(lines, clock, rows=(), spine=None):
    """Every count the lines break, each as "at 83 s: ..." (empty = fine). rows = the shot table, whose words on the picture are looked at too."""
    from whatifs import storyshort as SS, wordcheck as WC
    if len(lines) != len(clock.get("lines") or []): return [f"at 0 s: {len(lines)} lines but the clock has {len(clock.get('lines') or [])}"]
    T, end = times(clock); F = []
    at = lambda i: T[i][0]
    still = [i for i, l in enumerate(lines) if l.get("still")]; st = [at(i) for i in still]
    new = [at(i) for i, l in enumerate(lines) if l.get("new")]
    F += [(a, f"no new line for {b - a:.0f} s") for a, b in zip(new, new[1:]) if b - a > (STILL_NEW_GAP_S if any(a <= t <= b for t in st) else NEW_GAP_S)]
    F += _gaps([0.0] + [at(i) for i, l in enumerate(lines) if _int(l.get("joke")) or l.get("hurt") or l.get("fact") or l.get("felt") or l.get("still")] + [end], BEAT_GAP_S, "no joke, hurt or fact")
    sruns = []
    for i in still:
        if sruns and sruns[-1][-1] == i - 1: sruns[-1].append(i)
        else: sruns.append([i])
    slen = sorted(((T[r[-1]][1] + _hold(lines[r[-1]]) - T[r[0]][0], T[r[0]][0]) for r in sruns), reverse=True)
    if len(sruns) > STILL_RUNS: F.append((T[sruns[STILL_RUNS][0]][0], f"{len(sruns)} still runs, not at most {STILL_RUNS}"))
    F += [(t, f"a still run of {d:.0f} s, over {most:.0f}") for (d, t), most in zip(slen, STILL_MOST_S) if d > most]
    held = sum(_hold(l) for l in lines)
    if held > HOLDS_MOST_S: F.append((0.0, f"{held:.0f} s of holds in the film, over {HOLDS_MOST_S:.0f}"))
    runs = []
    for i, l in enumerate(lines):
        p = str(l.get("place") or ""); quiet = (T[i][1] - T[i][0] + _hold(l)) if l.get("still") else 0.0
        if runs and _place_key(runs[-1][0]) == _place_key(p): runs[-1][2] = T[i][1]; runs[-1][3] += quiet      # K2 G: one place whatever its capitals and its article
        else: runs.append([p, T[i][0], T[i][1], quiet])
    if not (isinstance(spine, dict) and spine.get("one_place")):      # a spine whose idea shuts its people into one place is free of this; otherwise counted on 23 films, 27 Dec 2026, the one fault is 95 s at a stretch
        F += [(a, f"one place ({p}) for {b - a - q:.0f} s, over {PLACE_MOST_S:g}: move on by about 50 s") for p, a, b, q in runs if b - a - q > PLACE_MOST_S]
    named_as = {}
    for i, l in enumerate(lines):
        p = str(l.get("place") or "").strip(); named_as.setdefault(_place_key(p), {}).setdefault(p, at(i))
    F += [(sorted(ways.values())[1], f"the place '{k}' is named {len(ways)} ways: {', '.join(repr(w) for w in ways)}") for k, ways in named_as.items() if len(ways) > 1]
    said = [(at(i), str(n).strip().lower()) for i, l in enumerate(lines) for n in (l.get("name") or []) if str(n).strip()]
    for t, _n in said:
        near = {n for u, n in said if t <= u < t + NAMES_S}
        if len(near) > NAMES_MOST: F.append((t, f"{len(near)} names in three minutes: {', '.join(sorted(near))}")); break
    planted, paid = {}, {}
    for i, l in enumerate(lines):
        pay, plant = str(l.get("pay") or "").strip(), str(l.get("plant") or "").strip()
        if pay:
            if pay in planted: paid[pay] = paid.get(pay, 0) + 1
            else: F.append((at(i), f"the pay '{pay}' has no plant before it"))
        if plant and plant not in planted: planted[plant] = at(i)
    F += [(t, f"the plant '{p}' is never paid") for p, t in planted.items() if not paid.get(p)]
    if not any(n >= 2 for n in paid.values()): F.append((0.0, "no plant is paid twice"))
    jokes = [_int(l.get("joke")) for l in lines if _int(l.get("joke"))]
    used = sorted(set(jokes))
    if len(used) < JOKE_KINDS_LEAST: F.append((0.0, f"only {len(used)} joke kinds are used, not at least {JOKE_KINDS_LEAST}: the joke kind {', '.join(str(k) for k in JOKE_KINDS if k not in used)} is never used"))
    F += [(at(i), "a joke of kind 6 that is not seen") for i, l in enumerate(lines) if _int(l.get("joke")) == 6 and not str(l.get("seen") or "").strip()]
    F += [(0.0, f"the joke kind {k} is {100 * jokes.count(k) / len(jokes):.0f}% of the jokes") for k in JOKE_KINDS if jokes and jokes.count(k) / len(jokes) > JOKE_SHARE]
    F += [(at(i), "a joke while somebody can be lost") for i in danger_jokes(lines)]
    facts = [at(i) for i, l in enumerate(lines) if l.get("fact")]
    if len(facts) > FACTS_MOST: F.append((facts[FACTS_MOST], f"{len(facts)} facts in the film, over {FACTS_MOST}"))
    F += [(at(i), "a fact without a source") for i, l in enumerate(lines) if l.get("fact") and not str(l.get("source") or "").strip()]
    asks = [i for i, l in enumerate(lines) if l.get("ask") and i != FL.asking(lines)]      # the question to the viewer after the answer is not the one inside the story
    if len(asks) != 1: F.append((at(asks[1]) if len(asks) > 1 else 0.0, f"{len(asks)} asks, not one"))
    else:
        i = asks[0]
        if not _int(lines[i].get("joke")): F.append((at(i), "the ask is no joke inside the story"))
        if end and not ASK_AT[0] <= at(i) / end <= ASK_AT[1]: F.append((at(i), f"the ask comes at {100 * at(i) / end:.0f}% of the time, not between a third and a half"))
    F += [(at(i), f"the answer comes before the last {ANSWER_LAST_S:.0f} s") for i, l in enumerate(lines) if l.get("answer") and at(i) < end - ANSWER_LAST_S]
    F += [(at(i), f"slop: '{w}'") for i, l in enumerate(lines) for w in SS.slop(_say(l))]
    for kind, where in WC.hard({"title": "", "beats": [{"line": _say(l)} for l in lines]}):
        m = re.search(r"'(.+)'", where); i = next((i for i, l in enumerate(lines) if m and m.group(1).lower() in _say(l).lower()), None)
        F.append((at(i) if i is not None else 0.0, f"unsafe: {kind}, {where}"))
    for r in rows or ():
        m = SS.UNSAFE_PICTURE.search(SS.HARMLESS.sub("", str((r or {}).get("words") or "")))
        if m: i = _int(r.get("line")); F.append((at(i) if 0 <= i < len(T) else 0.0, f"unsafe: a picture says '{m.group(0)}'"))
    ways = [(at(i), _way(l)) for i, l in enumerate(lines) if l.get("strike")]
    F += [(t, f"the idea strikes the same way twice running ({w})") for (_u, v), (t, w) in zip(ways, ways[1:]) if v == w]
    who = [str(l.get("who") or "").strip().lower() for l in lines]
    hero = next((at(i) for i, w in enumerate(who) if w == "hero"), None)
    if hero is None or hero > HERO_BY_S: F.append((hero if hero is not None else 0.0, f"the hero says nothing aloud by {HERO_BY_S:.0f} s"))
    other = next((at(i) for i, w in enumerate(who) if w and w != "hero"), None)
    if other is None or other > SECOND_BY_S: F.append((other if other is not None else 0.0, f"no second voice by {SECOND_BY_S:.0f} s"))
    F += _gaps([0.0] + [at(i) for i, w in enumerate(who) if w] + [end], ALONE_MOST_S, "the narrator alone")
    tied = [i for i, l in enumerate(lines) if l.get("stake") or isinstance(l.get("loss"), dict)]      # K2 D: a loss mark names what can be lost; no mark said what he wants or that the one he may lose is seen or meant: "stake" does
    for a, b in zip([-1] + tied, tied + [len(lines)]):
        t0, t1 = at(a) if a >= 0 else 0.0, at(b) if b < len(lines) else end
        if t1 - t0 > LEASH_S: F.append((t0, f"a side story of {t1 - t0:.0f} s, lines {a + 1} to {max(a + 1, b - 1)}: nothing of what the hero wants or whom he may lose"))
    F += pace(clock)
    n = sum(_spoken(l) for l in lines)
    words, voice = all_words(), seconds()
    if not words[0] <= n <= words[1]: F.append((0.0, f"{n} words in all, not {words[0]} to {words[1]}"))
    if not voice[0] <= end <= voice[1]: F.append((end, f"the voice lasts {end:.0f} s, not {voice[0]:.0f} to {voice[1]:.0f}"))
    try:
        from whatifs import lessons as LS
        F += LS.count_warnings(lines, clock)
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"comic writing: lesson warnings were not read ({scrub(e)[:100]})", "WARN")
    return [f"at {t:.0f} s: {say}" for t, say in sorted(F, key=lambda x: x[0])]


# ------------------------------------------------------------------ part 2: the price and the money stop
KEEP_INR, STOP_INR = 185.0, 450.0      # what the voice, the pictures and the looks still need after the words; the most one film may cost
BASE_USD_INR, SCALE_MOST = 117.9, 1.25

def inr(rs):
    """Scale one film's rupee limit by USD_INR / 117.9, never below today's figure and never above 1.25x."""
    from whatifs.core import S
    fx = S("USD_INR", float) or BASE_USD_INR
    return round(float(rs) * min(SCALE_MOST, max(1.0, fx / BASE_USD_INR)), 2)

# RULES 84, TOLD FIRST: a painted film's story is told whole by one writer who has room to think, before any plot; the plot is read off it. So these steps are never asked of it, and their rupees are the telling's.
TOLD_OUT = ("promise", "promise_pick", "guess", "strangers", "mend", "weak", "readers", "bored", "thumb_check", "shots", "reshoot")
THINKS = {"telling": "high", "openings": "low", "openings_pick": "low"}      # the effort of this step, whatever its role's cell says; its thinking room is that effort's own (models.think_cap)
ANSWER_MOST = {"telling": 6000, "openings": 700, "openings_pick": 200}      # the tokens of the answer alone: the longest telling is about 2,600; its rupees pay the thought, not a longer answer
ROOMS = {"openings": 1600, "openings_pick": 1000}      # K41b: extras asked once: their own small thinking room, no second try with more, left out (never a hold) where the money has no room
OPENINGS_MOST_INR = 8.0      # the most the calls of one film's openings can cost: the writer's and the first hearing at their worst, and the second hearing inside what is left (telling.openings)

def _tokens(step, role, system, prompt):
    """The max_tokens of a step's answer: what its usual rupees buy, never over ANSWER_MOST."""
    mt = sized(role, repair_inr() if step == "laws" else inr({**STEP_INR, **MORE_INR}[step]) / CALLS.get(step, 1), system, prompt)
    return min(mt, ANSWER_MOST.get(step, mt))

def usual(step):
    """The usual rupees of a step: the mean of the last three real films that made it (all calls of the step in one film added), else the guess."""
    from whatifs import linecut as LC, realprice
    if step == "words" and painted_told() and LC.on(): return realprice.usual("look", MORE_INR["look"])      # a told film's lines are cut by code: what is left of this step is one call
    return realprice.usual(step, STEP_INR.get(step, 0))
STEP_INR = {"spine": 28, "guess": 7, "strangers": 7, "retell_a": 0.5, "retell_b": 0.5, "retell_c": 0.5, "retell_judge": 1.7, "retell_judge2": 1.7, "retell_mend": 4, "retell_mend2": 4, "mend": 18, "words": 60, "weak": 14, "readers": 12, "bored": 14, "thumb_check": 4, "shots": 31, "reshoot": 7, "moments": 40, "promise": 12, "promise_pick": 4, "master_acting": 6, "master_light": 6, "master_sound": 8}      # the usual rupees of each step (steps 2 to 10, and the moments step after the voices: comicfilm._own_moments, not part of the writing); the guess (27 Dec 2026) is the strangers' road: two guesses from two thirds of the spine and one judge; the promise (27 Dec 2026) is before the spine: the writer's wide moments and a stranger model's pick among them; NO_DEAD_SECOND (27 Dec 2026): the readers' longer answers Rs 2 more, and one cheap old-or-new check (thumb_check) Rs 4, only after a mend the new fields named
ROLE = {"spine": ("story_writer",), "guess": ("gem_pro", "story_reader"), "strangers": ("gem_pro", "story_reader"), "retell_a": ("story_retell",), "retell_b": ("story_retell",), "retell_c": ("story_retell",), "retell_judge": ("story_reader",), "retell_judge2": ("story_reader",), "retell_mend": ("story_writer",), "retell_mend2": ("story_writer",), "mend": ("story_writer",), "words": ("story_writer",), "weak": ("story_writer",),
        "readers": ("gem_pro", "story_reader"), "bored": ("story_writer",), "thumb_check": ("story_reader",), "shots": ("story_reader",), "reshoot": ("story_reader",), "laws": ("story_writer",), "choose": ("gem_pro", "story_reader"), "moments": ("story_writer",),
        "telling": ("story_writer",), "telling_kind": ("story_reader",), "telling_reader": ("gem_pro",), "telling_mend": ("story_writer",), "look": ("story_writer",), "openings": ("story_writer",), "openings_pick": ("gem_pro",), "promise": ("story_writer",), "promise_pick": ("gem_pro",), "master_acting": ("story_reader",), "master_light": ("story_reader",), "master_sound": ("story_reader",),
        "paint_sheets": ("story_reader",)}      # JOB 112: the listener of a told story and the picker of its opening are of another maker than their teller (Gemini beside Claude), as the readers and the strangers are
MORE_INR = {"choose": 12, "paint_sheets": 18, "telling": 42, "telling_kind": 0.5, "telling_reader": 4, "telling_mend": 6, "openings": 6, "openings_pick": 3, "look": 60}       # paint_sheets: paintplan.SHEETS_INR, here so it can be ordered at half price; the telling (T1): one call, one cheap reader, one place told anew
# a step beside the one plain road (L203, item 1471): two readers choose, blind, between the versions of a spine or of the words
CREDIT_REPAIRS = 2              # so many repairs more while the free credit pays: ten laws are many for two tries
CREDIT_TRIES = (3, 2)           # so many spines and so many wordings while the free credit pays the paper; else OWN_TRIES
CALLS = {"guess": 3, "strangers": 2, "words": 3, "readers": 2, "shots": 3, "choose": 2, "retell_a": 1, "retell_b": 1, "retell_c": 1, "retell_judge": 1, "retell_judge2": 1, "retell_mend": 1, "retell_mend2": 1}      # calls a step makes; each is sized at its share of the step's rupees
MASTER_STEPS = ("master_acting", "master_light", "master_sound")      # the three craft masters of a painted film
LEFT_OUT = ("thumb_check",)       # while NO_DEAD_SECOND_ON: the only step left out, not held, when the money has no room for it (the bored mend is kept like the other steps); while the cell is off, _left_out() is ("bored",) as before


def no_dead_on():
    """Cell NO_DEAD_SECOND_ON: the readers' thumb and blast lines, the dead stretches they make by code, the old-or-new check after the mend, and a story Short judge's thumb lines."""
    from whatifs.core import S
    return S("NO_DEAD_SECOND_ON", bool)


def _left_out():
    """The steps the money may leave out, not hold: the thumb check while the new reading stands, else step 8 (bored) as before."""
    return LEFT_OUT if no_dead_on() else ("bored",)
NO_MOMENT = 'the send-on moment is missing: "send_on" with its "line", "who" does what, and "why" somebody would send it on'
NO_PLOT = "no plot names its send-on moment after one more ask: the next one is taken"
SEND_WORDS = 'THE SEND-ON MOMENT (the spine\'s "send_on") is played out in its act: its line is said as written there.'


def _may_fall(step):
    """A call with no room that is left out, not held: a step of _left_out(), and the one mend of the refused shot rows (code stands in for them, and no price of a film leaves it out)."""
    return step == "reshoot" or step in ROOMS or step in _left_out()
REPAIRS = 2                     # the tries to mend a paper that breaks the film's laws (filmlaws); then it is not ready
LAWS_TOKENS = (14000, 4900)     # one repair: the lines it reads and the lines it writes again
MIN_TOKENS = 1000                       # no step is asked for a shorter answer than this, whatever its rupees say


class Held(RuntimeError):
    """The writing stops here: the money has no room for the next call, a reply could not be read twice, or the story does not hold."""


# JOB K17 C: the film's road writes with STANDS set (comicfilm._write): an opinion or a form fault is mended or asked once more, then the maker's word stands. A paper is thrown away for what is broken or unsafe.
STANDS = False

def _unread(e): return bool(re.search(r"could not be read twice|cut off at the token limit|left no line", str(e)))

def _opinion(step, keep, ep):
    """A judge's or a reader's step that cannot be read changes nothing: the words stand (STANDS)."""
    try: return step()
    except Held as e:
        if not (STANDS and _unread(e)): raise
        from whatifs.core import log, scrub
        log(f"comic writing: a reader could not be read ({scrub(e)[:90]}): the maker's word stands", "WARN", ep); return keep

def hard_of(faults):
    """The faults of a finished paper that are broken or unsafe and not form: a word that may not be said, no lines, a clock that does not fit, a voice further outside its length than a film may be."""
    from whatifs import comicfilm as CF
    lo, hi = seconds(); out = []
    for f in faults:
        m = re.search(r"the voice lasts (\d+) s", f)
        if "unsafe:" in f or "the paper has no lines" in f or "lines but the clock has" in f or (m and not lo * (1 - CF.LENGTH_OFF) <= int(m[1]) <= hi * (1 + CF.LENGTH_OFF)): out.append(f)
    return out

class Declined(Held):
    """The writer declines this content, for good: every model of the role, at both tries (models.Declined). The same words asked again are refused again."""


class Away(RuntimeError):
    """An outside writing service did not answer (5xx, 401, 404, quota/credit closed): the film waits and keeps what it wrote so far."""


class _NoRoom(Held):
    """The money stop of an order or of its way back."""


class NotTold(Held):
    """A painted film's story could not be told: no paper is written line by line in its place, its idea waits."""


class NotReady(Held):
    """A paper still faulty after its repairs: it goes back to the shelf as not ready, its faults written, and the next idea is taken."""
    def __init__(self, faults, paper, lines):
        super().__init__(f"not ready: the words break {len(faults)} counts and laws after the repairs: " + "; ".join(faults[:6])); self.faults, self.paper, self.lines = faults, paper, lines


def answers(role):
    """(provider "c" or "g", the family or Google model) that would really answer a role: the first of the chain models.route gives it."""
    from whatifs import models as M
    chain = M.route(role)[0]
    if chain in M.CHAINS: return M.CHAINS[chain][0]
    return ("g", chain) if chain.startswith("gem") else ("c", chain)


def _usd_m(role):
    from whatifs import models as M
    prov, r = answers(role)
    if prov == "c": p = M.prices(r); return float(p["in"]), float(p["out"])
    pin, pout, _pro = M._gem_prices(r, M.model(r)); return float(pin), float(pout)


def price(route, tokens=None):
    """Rupees of a call of a role: tokens = (input, output); None = a million of each. The price is that of the model that would really answer (models.route),
    read from models.prices or models._gem_prices, times the cell USD_INR. No model is named here."""
    from whatifs.core import S
    i, o = (1e6, 1e6) if tokens is None else tokens; pin, pout = _usd_m(route)
    return (float(i) * pin + float(o) * pout) / 1e6 * S("USD_INR", float)


def repair_inr():
    """Rupees of one repair of a paper, at today's token prices."""
    return round(price(ROLE["laws"][0], LAWS_TOKENS), 2)


OWN_TRIES = (2, 1)              # item 1471: so many where the month's money pays and has room for the second spine; else one and one

def batch_disc():
    """Message Batches price as a share of the direct price (cell PRICE_BATCH_DISCOUNT, half by default)."""
    from whatifs.core import S
    d = S("PRICE_BATCH_DISCOUNT", float)
    return d if 0 < d < 1 else 0.5


def half_share(step):
    """The share of a step's calls Claude answers: the part that goes through Message Batches at half price when a paper is written ahead (Purse._later); the rest is asked directly at full price."""
    roles = ROLE.get(step) or ()
    if not roles: return 0.0
    if step == "guess": calls = [roles[0], roles[1], roles[0]]      # two guessers and their judge
    elif len(roles) > 1: calls = list(roles)[:CALLS.get(step, len(roles))] or list(roles)
    else: calls = [roles[0]] * CALLS.get(step, 1)
    return sum(1 for r in calls if answers(r)[0] == "c") / len(calls) if calls else 0.0


def _ahead_factor(step):
    """Written-ahead price as a share of the direct price for one step: its Claude part at the batch discount, the rest full; the whole step full where half price is off."""
    if not half_on(): return 1.0
    share = half_share(step)
    return (1.0 - share) + share * batch_disc()


def more_inr(tries=CREDIT_TRIES, ahead=False):
    """Rupees the further tries of a paper cost at usual prices: the spines and the wordings beside the first, the choice between them and the further repairs. ahead = written ahead: the Claude parts (the further spine and wording, the laws repairs, one of the two choosers) at the batch discount, the rest full."""
    if painted_told(): return 0.0      # RULES 84: one telling, one plot read off it
    spine = (tries[0] - 1) * inr(usual("spine")); words = (tries[1] - 1) * inr(usual("words"))
    choose = sum(n > 1 for n in tries) * inr(MORE_INR["choose"]); rep = CREDIT_REPAIRS * repair_inr() if tries[1] > 1 else 0.0
    if not (ahead and half_on()): return spine + words + choose + rep
    d = batch_disc()
    return round(spine * d + words * d + choose * (1 + d) / 2 + rep * d, 2)


def sounds_order():
    return "SOUND NAMES (the sound of a moment or of a shot is one of these and no other): " + ", ".join(_SND.placed())


def _sounds(line):
    """[(the dict, its field)] of every sound a line's moment names."""
    m = line.get("moment") if isinstance(line.get("moment"), dict) else {}
    return [(m, "hit_sound")] + [(x, "sound") for x in (m.get("build") if isinstance(m.get("build"), list) else []) if isinstance(x, dict)]


def sound_faults(lines):
    ours = set(_SND.placed())
    return [f"line {i}: '{d[k]}' is not one of our sound names: take one of SOUND NAMES." for i, l in enumerate(lines) for d, k in _sounds(l) if d.get(k) and d[k] not in ours]


def drop_sounds(lines):
    """A name outside ours that the repair left is taken out: (lines, the names)."""
    ours = set(_SND.placed()); out, gone = [], []
    for line in lines:
        line = json.loads(json.dumps(line))
        for d, k in _sounds(line):
            if d.get(k) and d[k] not in ours: gone.append(str(d[k])); d[k] = ""
        out.append(line)
    return out, gone


def _in(system, prompt):
    from whatifs import models as M
    return M.est_tokens(system) + M.est_tokens(prompt)


def think(role):
    """The thinking room a call of the role may fill on top of its answer (models: think_cap for Claude, THINK_ROOM for Gemini); it is paid like the answer."""
    from whatifs import models as M
    prov, _r = answers(role)
    return M.think_cap(role, M.effort_for(role, M.route(role)[1])) if prov == "c" else M.THINK_ROOM


def sized(role, rs, system, prompt):
    """The max_tokens at which a call's usual cost (its input and a full answer) is rs rupees; never under MIN_TOKENS."""
    per = price(role, (0, 1))
    return max(MIN_TOKENS, int((rs - price(role, (_in(system, prompt), 0))) / per)) if per > 0 else MIN_TOKENS


def most(role, system, prompt, max_tokens):
    """The most a call can cost: its input, its max_tokens full and its thinking room full."""
    return price(role, (_in(system, prompt), int(max_tokens) + think(role)))


def _spent(ep):
    from whatifs import setfilm as SF
    from whatifs.core import flush_costs
    flush_costs(); return SF._spent(ep)


# ------------------------------------------------------------------ half price when nobody waits (cell STORY_HALF_PRICE_ON): Claude's steps go through models.ask_batch(later=True)
LATER = None      # set only inside half_price(): the paper being written and how it may be asked


@contextlib.contextmanager
def half_price(paper, urgent=False, may_spend=True, wait_min=None):
    """The writer's Claude calls made inside may be ordered at half price. paper = the paper's own id (the orders are found again by it); urgent = somebody waits: nothing is ordered, an order that
    is out is read, or cancelled and read before the full price is paid; may_spend FALSE = nothing is bought or cancelled, what is answered is read; wait_min = the wait of one order (None = a visit's)."""
    global LATER
    was = LATER; LATER = {"paper": str(paper), "urgent": bool(urgent), "may": bool(may_spend), "wait": wait_min, "group": None, "held": 0.0, "files": []}
    try: yield
    finally: LATER = was


def half_on():
    from whatifs.core import S
    return S("STORY_HALF_PRICE_ON", bool) and S("BATCH_ON", bool)


def _load(f):
    with open(f, encoding="utf-8") as h: return json.load(h)


def _dump(f, v):
    with open(f + ".part", "w", encoding="utf-8") as h: json.dump(v, h)
    os.replace(f + ".part", f)


def in_one_order(n, one):
    """The parts of a step that do not need each other (the shot parts): [one(p) for p in range(n)], all asked in one visit and their orders sent to the seller as ONE."""
    from whatifs import models as M
    L = LATER
    if L is None: return [one(p) for p in range(n)]
    out, waits, group, files = [], None, [], []
    L.update(group=group, held=0.0, files=files)
    try:
        for p in range(n):
            try: out.append(one(p))
            except M.BatchLater as x: waits = x
    finally: L.update(group=None, held=0.0, files=[])
    if group:
        bid = M.later_send(group)
        for f in files: _dump(f, dict(_load(f), batch_id=bid))
    if waits: raise waits
    return out


class Purse:
    """The money stop of one film's writing: before each call, what the film has cost + the most this call can cost + keep must stay at most stop.
    No room: a step that _may_fall is left out (None); any other step raises Held and the ask is not called. Inside half_price() a Claude call of a step the Book keeps may be ordered (_later):
    a new order is gated at its batch (half) price and counted at half; the way back to a direct call is checked again at the full price before it is asked, and reading an order that is out asks for no room."""
    film = None      # {"tell_kind": ...} once the story has its kind
    def __init__(self, ep, spent=None, keep=None, stop=None):
        self.ep, self.spent, self.keep, self.stop = ep, spent or _spent, inr(KEEP_INR) if keep is None else float(keep), inr(STOP_INR) if stop is None else float(stop); self.usual = self.top = 0.0; self.left = []
        self.at, self.n, self.direct = None, 0, False      # at = (the Book, the step's key) while a step is made; n = the try; direct = this step went back to the full price

    def call(self, ask, step, system, prompt, role=None):
        from whatifs import models as M
        was = list(M.STEP_EFFORT), M.STEP_ROOM[0]; M.STEP_EFFORT[:] = [THINKS.get(step, ""), role or ROLE[step][0]]; M.STEP_ROOM[0] = ROOMS.get(step, 0)
        try: return self._call(ask, step, system, prompt, role)
        finally: M.STEP_EFFORT[:], M.STEP_ROOM[0] = was

    def _call(self, ask, step, system, prompt, role=None):
        if step not in DIR.BLIND: system = DIR.head(system)      # V1: the one direction, before the price is reckoned
        system = TK.for_step(system, step, self.film, prompt)      # ... and the one viewer with his age (tellkind)
        from whatifs import models as M
        theirs = M.STANDIN_LINES[0] and M._ONE_WRITER.get(str(self.ep)) == "g"      # K90: a story the stand-in began is ordered from nobody else
        if LATER is not None and self.at and answers(role or ROLE[step][0])[0] == "c" and not theirs:      # Gemini's calls stay direct
            role = role or ROLE[step][0]; book, key = self.at; f = book.file(key, f".{role}.{self.n}.order.json"); kept = _load(f) if os.path.exists(f) else None
            from whatifs import models as M
            if kept or (half_on() and not LATER["urgent"] and not self.direct and not self._credit()) or M.later_known(self._slot(role)): return self._later(ask, step, system, prompt, role, f, kept)      # an order that is out is always read first
        role = role or ROLE[step][0]; mt = _tokens(step, role, system, prompt); need = most(role, system, prompt, mt); had = float(self.spent(self.ep) or 0)
        if usual := getattr(self, "usual_gate", None): need = min(need, float(usual(step)))      # a film told twice: what may never give way is not refused for its worst price (comicfilm.second_telling)
        if had + need + self.keep > self.stop:
            why = f"Rs {had:.0f} spent + Rs {need:.0f} at most for {step} + Rs {self.keep:.0f} kept is over Rs {self.stop:.0f}"
            if _may_fall(step): self.left.append(f"{step} left out: {why}"); return None
            raise Held(f"money: {why}")
        self.usual += price(role, (_in(system, prompt), mt)); self.top += need
        return self._asked(ask, role, prompt, system, mt, step, had + need)

    def _asked(self, ask, role, prompt, system, mt, step, gone):
        """The direct call. gone = what the film has cost with this answer at its most: an answer that was cut is asked again with more room only when the stop holds both."""
        from whatifs import models as M
        was = M.ROOM_GATE; M.ROOM_GATE = lambda out: step not in ROOMS and gone + price(role, (_in(system, prompt), int(out))) + self.keep <= self.stop
        try: return ask(role, prompt, system=system, max_tokens=mt, episode=self.ep, step=step)
        finally: M.ROOM_GATE = was

    def _credit(self):
        """Does the free credit pay? Then nothing new is ordered."""
        from whatifs.org import finance as FIN
        return str(self.ep).startswith(FIN.WIDE_PREFIX)

    def _slot(self, role):
        """The name an order of this call is found again by: the paper, the step, the reader and the try."""
        book, key = self.at; return f"{LATER['paper']}|{book.tag}{key}|{role}|{self.n}"

    def _later(self, ask, step, system, prompt, role, f, kept):
        """One Claude call through models.ask_batch(later=True). f = its order's file beside the step: the words are kept there BEFORE the order leaves, and an order that is out is read by them,
        never by a new prompt; the way back at full price sends them too. BatchLater passes up: the step is made at a later visit."""
        from whatifs import models as M
        L = LATER; book, key = self.at
        if kept: system, prompt, mt = kept["system"], kept["prompt"], kept["max_tokens"]
        else: mt = _tokens(step, role, system, prompt)
        need, usual, paid = most(role, system, prompt, mt), price(role, (_in(system, prompt), mt)), []
        together = len(L["group"] or ())
        disc = batch_disc() if (not self._credit() and (kept or (half_on() and not L["urgent"] and not self.direct))) else 1.0
        half_need, half_usual = need * disc, usual * disc      # a step that goes the batch road is counted at half; a direct step stays full

        def room(amount=None):
            amount = need if amount is None else amount
            had = float(self.spent(self.ep) or 0) + L["held"]
            if had + amount + self.keep > self.stop: raise _NoRoom(f"money: Rs {had:.0f} spent + Rs {amount:.0f} at most for {step} + Rs {self.keep:.0f} kept is over Rs {self.stop:.0f}")

        def gate():      # before a new order: room at its batch (half) price; the way back is checked again at full price in full()
            room(half_need); _dump(f, {"batch_id": "", "role": role, "system": system, "prompt": prompt, "max_tokens": mt, "usual": round(half_usual, 4), "most": round(half_need, 4)})
            self.spent(self.ep)      # ... and the words are kept before the order leaves

        def full():      # asked directly (an order that came back unanswered, or no order may go): checked again at the FULL price before the call
            room(); self.usual += usual; self.top += need; self.direct = True; paid.append(1)
            return self._asked(ask, role, prompt, system, mt, step, float(self.spent(self.ep) or 0) + need)

        def holds(out):      # more room for an order (a role whose answers were cut): inside the stop, at the order's price
            return step not in ROOMS and float(self.spent(self.ep) or 0) + L["held"] + price(role, (_in(system, prompt), int(out))) * disc + self.keep <= self.stop

        was, M.ROOM_GATE = M.ROOM_GATE, holds
        try:
            with M.cost_as(step):      # the order is booked under its step, as a direct call is: realprice reads it there
                out = M.ask_batch(role, system, prompt, want_json=True, max_tokens=mt, episode=L["paper"].split("|")[0] if self._credit() else self.ep, temperature=1.0 if role == "story_writer" else 0.2, later=True, may_order=not self._credit(),      # an order is the month's, also when the credit reads it
                                  fake_key=f"comic_{step}", slot=self._slot(role), bid=(kept or {}).get("batch_id", ""), gate=gate, full=full, urgent=L["urgent"] or not half_on(),
                                  max_wait_min=L["wait"], group=L["group"], may_cancel=L["may"])
        except M.BatchLater as x:
            if x.gone: raise Held(f"{step}: its order's answer is not kept by the seller any more; it is not bought again") from None
            if len(L["group"] or ()) > together: L["held"] += half_need; L["files"].append(f)      # not sent yet: its room at the batch price is held for it
            elif x.batch_id and os.path.exists(f): _dump(f, dict(_load(f), batch_id=x.batch_id))
            raise
        except _NoRoom as x:
            if _may_fall(step): self.left.append(f"{step} left out: {x}"); return None
            raise
        finally: M.ROOM_GATE = was
        if not paid: self.usual += half_usual; self.top += half_need      # an order that was read: what was paid for it, at the batch price
        return out


# ------------------------------------------------------------------ part 3: the writing steps 2 to 8
import json, os
import glob
from whatifs import direction as DIR, tellkind as TK

LAW = "LONG_LAW.md"             # the long films' law (whatifs/data/story): every writer's prompt reads it whole
POWER_LAW = "POWER_LAW.md"      # 27 Dec 2026: the law of a film whose wish is a power (same folder), for its spine, words and shots writers
TEST_VIEWER = ("You are twenty-four. You have seen the greatest fights ever drawn, twice, and dream of being the strongest there is. "
               "You clicked this film because of its title, and a hundred others wait one tap away. "
               "Two kinds of film lose you at once: small everyday tricks with a superpower, and pretty nonsense in which nobody is beaten.")      # 27 Dec 2026: who the strangers and the readers are for a power film; also the words the promise pick is given
DOOR = {"gem_pro": "board_gemini"}      # models.ask knows no chain "gem_pro": its call goes by the Board's own Google chain, whose only model is Gemini Pro (the same model price() reads)
SPINE_KEYS = ("want", "secret", "rule", "bill", "reasons", "scenes", "planted", "first", "last", "people", "carrier")      # Job 80: the carrier, the one object that carries the idea
SCENES, PEOPLE = (9, 20), (3, 4)      # Job 82: 9 to 20 scenes (was 9 to 12)
SCENE_S = (15, 50)              # Job 82: a scene's own seconds ("s")
NEW_KEYS = ("first_again", "choice", "ways_out", "carries", "gives_up", "uses")      # Job 82: asked for and checked; a paper of the old form without them is read with a soft fault for each
USES_LEAST, USES_MOST = 6, 12          # first guess of 27 Dec 2026: uses of the power in a spine
USES_FIRST_SCENE = 2                   # first guess of 27 Dec 2026: the first use is in this scene at the latest (the first deed is done by second 5)
USES_PLACES_LEAST = 4                  # first guess of 27 Dec 2026: different places the uses happen in
USES_CROWD_SHARE = 0.5                 # first guess of 27 Dec 2026: at least this share of the uses are seen by a crowd or the city
USES_ONE_MOST = 2                      # first guess of 27 Dec 2026: uses seen by one person alone at most
USES_GAP_MOST = 2                      # first guess of 27 Dec 2026: scenes in a row without a use before he gives up at most
USES_SEEN = ("one", "few", "crowd", "city")      # first guess of 27 Dec 2026: who sees a use, from the fewest to the most
LOSSES = ("work", "business", "inheritance", "stage", "keepsake", "home", "money", "years", "name")      # 26 Dec: what he gives up for good, one of these kinds; never the last film's
DESC_HOOK = (60, 150)               # 27 Dec 2026: the two sentences under a film, letters each; never the ending, never the title again
GONE = re.compile(r"\b(?:no|not|nothing|never|without|gone|lost|sold|gave|given|left|less|had)\b", re.I)      # a "has" that says the thing is not there
PITCH_MOST = 3000               # the letters of a desk's pitch (the idea row's field "pitch")
WAYS_OUT, WAYS_BY_S, CARRIES_LEAST = (2, 3), 50.0, 3
from whatifs import storysound as _SND, filmlaws as FL
PLACE_MOST_S = FL.PLACE_MOST_S      # counted on 23 films, 27 Dec 2026: the one fault for a stay in one place (95 s), shared with filmlaws and wholelook
VOICE_KEYS = tuple(k for k in _SND.CAST if k != "NARRATOR")      # Job 82: a person's voice is a key of storysound.CAST, read from the code
JOINS = ("BUT", "SO")
AGREE = 0.34                    # two tellings of a rule (or of the loss) are the same when a third of the telling words of the shorter one are in the other
WINDOW_S = 20.0                 # the windows the weak pass and the readers look at
MEND_MOST, LEAVE_BEFORE, TURN_NEAR = 8, 4 / 5, 2      # K2 B: at most so many windows go to the mend (cell BORED_MOST while NO_DEAD_SECOND_ON, this number while it is off); a leaving line counts before the last fifth; a why, one reader's, within so many windows of a turn
BLAST_WORDS = ("danger", "laugh", "shock", "win", "want", "touch", "riddle", "awe")      # NO_DEAD_SECOND (27 Dec 2026): the one word a blast line is named with
FIRST_DEAD_S, FIRST_DEAD_LIMIT_S = 30.0, 5.0      # NO_DEAD_SECOND: in the first so many seconds of the film, so many seconds without a blast is already a dead stretch (elsewhere the cell BLAST_GAP_S)


def _blast_gap_s():
    from whatifs.core import S
    return float(S("BLAST_GAP_S", float) or 8.0)


def _bored_most():
    from whatifs.core import S
    return max(0, int(S("BORED_MOST", int))) if no_dead_on() else MEND_MOST
WEAK = (3, 6)                   # so many of the worst windows are written again
LINE = {"say": "", "who": "", "place": "", "new": False, "joke": 0, "hurt": False, "fact": False, "source": "", "danger": False, "plant": "", "pay": "",
        "ask": False, "answer": False, "face": "calm", "tone": "", "name": [], "strike": False,      # Job 80: strike = the idea strikes here (the rule hits its maker, the count changes, the wish turns)
        "seen": "", "shown": "", "hold": 0.0, "felt": "", "still": False}      # Job 82 D14: still = the great choice or the one still scene: no joke asked, place and new counts eased      # Job 82: what the picture shows, the words on the carrier or a sign, the silence after the line, wonder|warm|suspense
ONLY_JSON = "Answer ONLY with the JSON asked, nothing before or after it."
AGAIN = "\n\nYOUR LAST REPLY COULD NOT BE USED ({why}). Answer once more, ONLY with the JSON asked, every field filled."


def law():
    from whatifs import filmlaws as FL, storyshort as SS
    t = SS._file(LAW)
    if FL.click_kept_on(): return t
    body = "\n".join(l for l in t.splitlines() if not l.startswith("L16. "))
    return body + ("\n" if t.endswith("\n") else "")


def power_on():
    from whatifs.core import S
    return S("POWER_LAW_ON", bool)


def _bool_value(v):
    """True/False for a field answered true/false (bool, or its word), else None: a longer text is no answer to it."""
    if v is True or v is False: return v
    if isinstance(v, str) and v.strip().lower() in ("true", "yes", "1"): return True
    if isinstance(v, str) and v.strip().lower() in ("false", "no", "0", ""): return False
    return None


def is_power(d):
    """Is this idea/spine a power film? Its field "power" (said once, by the idea step; an older row without it: by the spine writer): True/False, None = not said."""
    if not isinstance(d, dict) or "power" not in d: return None
    return _bool_value(d.get("power"))


def power_law():
    from whatifs import storyshort as SS
    return SS._file(POWER_LAW)


def _long_law_for_power(text):
    """LONG_LAW with the points POWER_LAW replaces left out by code: point 2, point 3's first half, point 9's joke rule, points 12 and 17, and "He fails before he can"."""
    out = []
    for line in text.splitlines():
        if line.startswith("- He fails before he can") or line.startswith("2. 0 to 15 s:") or line.startswith("12. At least four joke kinds") or line.startswith("17. The first 30 seconds:"): continue
        if line.startswith("3. To 3:30:"):
            rest = line.split("; ", 1)[1] if "; " in line else ""
            if rest: out.append("3. Each step is " + rest)
            continue
        if line.startswith("9. At most 9 s between two new things"): out.append("9. At most 9 s between two new things (aim 4 to 8 s)."); continue
        out.append(line)
    return "\n".join(out)


def law_for(power=False):
    """The law text for one writer's order: LONG_LAW whole for a plain film (byte for byte as before); for a power film, LONG_LAW with the replaced points out, then POWER_LAW, where POWER_LAW holds."""
    if not (power and power_on()): return law()
    return _long_law_for_power(law()).strip() + "\n\nWhere POWER_LAW and LONG_LAW differ, POWER_LAW holds.\n" + power_law().strip()


def _power_film(d):
    """True only where the cell is on and this idea/spine says power: the one place that decides it for every step below."""
    return bool(power_on() and is_power(d) is True and TK.takes_power_law(d))


def promise_on():
    from whatifs.core import S
    return S("PROMISE_ON", bool)


PROMISE_SIZES = ("person", "town", "world", "beyond")
PROMISE_ASK = """STEP: THE PROMISE, THEN WIDE. Before any plot, for the title and wish below, say what the viewer of THIS topic hopes to feel and see at its very highest. Answer ONLY with this JSON:
{"promise": "one line: what the viewer of this topic hopes to feel and see at its very highest",
 "too_small": ["one thing every ordinary film of this topic shows", "a second such thing", "a third such thing"],
 "nonsense": ["one wild thing that makes no sense or in which nothing is at stake", "a second such thing", "a third such thing"],
 "moments": [{"foe": "who or what comes at him and should win (a person, a force, a loss, a truth, a clock)", "act": "the one thing he does", "breaks": "what breaks or turns", "seen_by": "who sees it", "kind": "one word for its feeling", "size": "person|town|world|beyond"}, exactly 24 such moments, each a single moment in the direction of the promise]}"""
PROMISE_KIND = PROMISE_ASK.replace('"foe": "who or what comes at him and should win (a person, a force, a loss, a truth, a clock)"', '"against": "what stands in his way"').replace('"breaks": "what breaks or turns"', '"breaks": "what turns"')      # K26: a film that is no power film and no wish
PICK_VIEWER = ("You love this kind of film and have seen the biggest hits on this topic. You clicked this one because of its title, and a hundred others wait one tap away. Two kinds of film lose you at once: the small ordinary version of this topic, "
               "and wild nonsense in which nothing is at stake.")      # who judges the moments of a topic that is not a power film
PROMISE_PICK = """For each moment below, numbered, say whether you would want to do or live exactly that moment yourself, and how strong its pulse is for you. Answer ONLY with this JSON: {"picks": [{"n": the moment's number, "want": "yes|no|nonsense", "pulse": a number 0 to 10}, one for every moment]}"""


def promise_filter(moments, too_small):
    """By code, out: a moment without foe, act, breaks or seen_by, and a moment sharing two or more content words with any "too_small" line."""
    from whatifs import storyshort as SS
    small = [SS.own(x) for x in too_small or []]
    out = []
    for m in moments if isinstance(moments, list) else []:
        if not isinstance(m, dict): continue
        get = lambda k: " ".join(str(m.get(k) or (m.get("against") if k == "foe" else "") or "").split())
        if not all(get(k) for k in ("foe", "act", "breaks", "seen_by")): continue
        word = lambda v: (re.findall(r"[a-z0-9']+", v.lower()) or [""])[0]
        kind, size = word(get("kind")), word(get("size"))
        words = SS.own(" ".join([get(k) for k in ("foe", "act", "breaks", "seen_by", "kind", "size")]))
        if any(len(words & s) >= 2 for s in small): continue
        out.append({"foe": get("foe"), "act": get("act"), "breaks": get("breaks"), "seen_by": get("seen_by"), "kind": kind, "size": size})
    return out


def read_promise(d):
    """One promise reply, filtered by code: {"promise", "too_small", "nonsense", "moments" (those left)}."""
    if not isinstance(d, dict): raise ValueError("the promise is not an object")
    texts = lambda v: [" ".join(str(x).split()) for x in (v if isinstance(v, list) else []) if str(x or "").strip()]
    if not isinstance(d.get("moments"), list): raise ValueError("the promise has no moments")
    too = texts(d.get("too_small"))
    return {"promise": _text(d.get("promise"), "promise"), "too_small": too, "nonsense": texts(d.get("nonsense")), "moments": promise_filter(d["moments"], too)}


def promise_missing(moments):
    """What must stand among the moments left and does not: at least 6 different kinds and 3 different sizes."""
    kinds = {m.get("kind") for m in moments or [] if m.get("kind")}; sizes = {m.get("size") for m in moments or [] if m.get("size") in PROMISE_SIZES}
    out = []
    if len(kinds) < 6: out.append(f"at least 6 different kinds must stand (only {len(kinds)} stand)")
    if len(sizes) < 3: out.append(f"at least 3 different sizes must stand (only {len(sizes)} stand)")
    return out


def read_promise_pick(d):
    """The stranger model's answers for the numbered moments: [{"n", "want" (yes|no|nonsense), "pulse" 0 to 10}]."""
    raw = d.get("picks") if isinstance(d, dict) else d
    if not isinstance(raw, list): raise ValueError("the promise picks are not a list")
    out = []
    for x in raw if isinstance(raw, list) else []:
        if not isinstance(x, dict): continue
        try: n = int(x.get("n"))
        except (TypeError, ValueError): continue
        w = x.get("want"); want = "yes" if w is True else str(w or "").strip().lower()
        try: pulse = int(round(min(10.0, max(0.0, float(x.get("pulse") or 0)))))
        except (TypeError, ValueError): pulse = 0
        out.append({"n": n, "want": want if want in ("yes", "no", "nonsense") else "", "pulse": pulse})
    return out


def promise_pick(numbered, answers):
    """By code, what is left of the moments: "want" yes with pulse 7 or more, best first, at most 14, no two neighbours of one kind."""
    by = {}
    for a in answers or []: by.setdefault(a.get("n"), a)
    cand = [(i, a["pulse"], m) for i, (n, m) in enumerate(numbered or []) for a in [by.get(n)] if a and a.get("want") == "yes" and a.get("pulse", 0) >= 7]
    cand.sort(key=lambda t: (-t[1], t[0])); out, prev = [], None
    for _i, _p, m in cand:
        kind = m.get("kind") or ""
        if kind and kind == prev: continue
        out.append(m); prev = kind
        if len(out) >= 14: break
    return out


def _promise_make(title, wish, ring, power=False, card="", film=None):
    """Both promise calls through ring(step, system, prompt, read, role): the writer's wide moments (one more call, told what is missing, where kinds or sizes are too few), then another model's picks among them, mixed by a fixed seed and given only the moments and the test viewer's words. While WORLDS_ON, the world's card stands in the first call's prompt after the idea."""
    import random
    prompt = f"THE IDEA\ntitle: {' '.join(str(title or '').split())}\nwish: {' '.join(str(wish or '').split())}" + (f"\n\n{card}" if card else "")
    order = PROMISE_KIND if painted_told() and TK.own_plot(film) else PROMISE_ASK
    first = ring("promise", order, prompt, read_promise, ROLE["promise"][0])
    if missing := promise_missing(first["moments"]):
        try: second = ring("promise", order, prompt + "\n\nWHAT IS MISSING: " + "; ".join(missing) + "\nAnswer again with the same JSON, with what is missing now standing among the moments.", read_promise, ROLE["promise"][0])
        except (Held, Away): second = None      # after that one more call, go on with what there is
        if second:
            first = dict(first, too_small=list(dict.fromkeys(first["too_small"] + second["too_small"])),
                         nonsense=list(dict.fromkeys((first.get("nonsense") or []) + (second.get("nonsense") or []))),
                         moments=promise_filter(first["moments"] + [m for m in second["moments"] if m not in first["moments"]], list(dict.fromkeys(first["too_small"] + second["too_small"]))))
    presented = list(first["moments"]); random.Random(20261227).shuffle(presented)
    numbered = list(enumerate(presented, 1))
    viewer = TK.one(None, power, be=True) or (TEST_VIEWER if power and power_on() else PICK_VIEWER)
    if viewer != TEST_VIEWER: viewer += "\nThe title: " + " ".join(str(title or "").split())
    picks = ring("promise_pick", viewer + "\n" + PROMISE_PICK, "\n".join(f"{n}. {json.dumps(m, ensure_ascii=False)}" for n, m in numbered), read_promise_pick, ROLE["promise_pick"][0])
    return dict(first, moments=promise_pick(numbered, picks))


def promise_text(p):
    """The promise block for a writer's order, "" where there is none."""
    if not isinstance(p, dict) or not str(p.get("promise") or "").strip(): return ""
    out = [f"THE PROMISE: {' '.join(str(p['promise']).split())}"]
    if p.get("too_small"): out.append("TOO SMALL: " + "; ".join(" ".join(str(x).split()) for x in p["too_small"] if str(x or "").strip()))
    if p.get("moments"):
        out.append("MOMENTS OTHERS WOULD WANT TO LIVE (take the best, chain them by cause, change them freely):")
        for m in p["moments"]:
            if not isinstance(m, dict): continue
            bits = " | ".join(" ".join(str(m.get(k) or "").split()) for k in ("foe", "act", "breaks", "seen_by"))
            tail = ", ".join(str(m.get(k) or "") for k in ("kind", "size") if str(m.get(k) or "").strip())
            out.append(f"- {bits}" + (f" ({tail})" if tail else ""))
    return "\n".join(out)


def _keep_promise_row(idea, p):
    """The promise on the idea's own row (field "promise"), where the idea stands on tab Stories: a second run then pays nothing. No such row = nothing to write."""
    try:
        from whatifs import setplan as SPL, storyshort as SS
        for r in SS.rows("comicidea"):
            d = json.loads(str(r.get("json") or "{}"))
            if isinstance(d, dict) and d.get("title") == idea.get("title") and d.get("wish") == idea.get("wish") and d.get("promise") != p:
                SPL._row("comicidea", r["id"], None, json=json.dumps(dict(d, promise=p))); return
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"comic writing: the promise was not kept on the idea's row ({scrub(e)[:100]})", "WARN")


PROMISE_ANYBODY = "man men woman women boy girl people person everyone everybody somebody nobody crowd world town city whole thing day night time life first last make makes take takes see sees gets one"      # words that name nobody and no deed

def _stands(idea):
    """The pitch and the told story that stand for an idea, "" = neither."""
    return " ".join(x for x in (idea.get("pitch"), idea.get("told_now") or idea.get("told")) if isinstance(x, str) and x.strip())


def promise_fits(p, idea):
    """A kept promise as this idea may use it. The step saw title and wish only, so where a pitch or a told story stands it may hold another story's people and scenes: only its moments that share a person or a deed with that story stand. None = it is not used."""
    story = _stands(idea)
    if not isinstance(p, dict) or not str(p.get("promise") or "").strip(): return None
    if not story: return p
    from whatifs import storyshort as SS
    theirs = SS.own(story) - SS.own(f"{idea.get('title') or ''} {idea.get('wish') or ''}") - SS.own(PROMISE_ANYBODY)
    kept = [m for m in p.get("moments") or [] if isinstance(m, dict) and theirs & SS.own(" ".join(str(m.get(k) or "") for k in ("foe", "against", "act", "seen_by")))]
    return dict(p, moments=kept) if kept else None


def promise_step(idea, purse, ask, book):
    """THE PROMISE, THEN WIDE, for one long film: through the film's own purse and Book (kept, so a second run pays nothing), and on the idea (field "promise"). Where a pitch or a told story stands it is not asked: that is the promise, and a step that sees only title and wish invents another story.
    No money or no answer = None, one line in the log, never a stop: the film is written as before."""
    from whatifs.core import log, scrub
    if not promise_on() or not isinstance(idea, dict): return None
    preset = idea.get("promise")
    if isinstance(preset, dict) and str(preset.get("promise") or "").strip():
        texts = lambda v: [" ".join(str(x).split()) for x in (v if isinstance(v, list) else []) if str(x or "").strip()]
        got = promise_fits({"promise": " ".join(str(preset["promise"]).split()), "too_small": texts(preset.get("too_small")), "nonsense": texts(preset.get("nonsense")),
                            "moments": [dict(m) for m in (preset.get("moments") or []) if isinstance(m, dict)]}, idea)
        if got is None: log("comic writing: the promise kept from before shares no person or deed with the pitch: it is not used", "INFO", getattr(purse, "ep", None))
        return got
    if _stands(idea) or not (str(idea.get("title") or "").strip() or str(idea.get("wish") or "").strip()): return None
    def make():
        card = ""
        try:
            from whatifs import worlds as _W
            if _W.on(): card = _W.card_text_of(idea)
        except Exception: card = ""
        return _promise_make(idea.get("title") or "", idea.get("wish") or "", lambda step, system, prompt, read, role: ask_read(purse, ask, step, system, prompt, read, role=role), power=is_power(idea) is True, card=card, film=_film_of(purse, idea))
    try: got = book.get("promise", purse, make)
    except (Held, Away) as e:
        log(f"comic writing: the promise step was skipped ({scrub(e)[:120]}): the film is written as before", "WARN", getattr(purse, "ep", None)); return None
    if got: idea["promise"] = got; _keep_promise_row(idea, got)
    return got


def promise_for(title, wish, episode=None, ask=None, power=False):
    """The promise step outside the long film's purse (a story Short): the same two calls, behind the month's extras door where no ask of the caller's own is given. None = written as before."""
    from whatifs.core import log, scrub
    if not promise_on() or not (str(title or "").strip() or str(wish or "").strip()): return None
    if ask is None:
        try:
            from whatifs import governor as G
            ok, why = G.extras_allowed(inr(usual("promise") + usual("promise_pick")), kind="extra")
            if not ok: log(f"the promise step was skipped ({scrub(why)[:100]}): written as before", "WARN", episode); return None
        except Exception as e: log(f"the promise step was skipped ({scrub(e)[:100]}): written as before", "WARN", episode); return None
        ask = _door
    def ring(step, system, prompt, read, role):
        return read(_json(ask(role, prompt, system=TK.for_step(DIR.head(system), step, None, prompt), max_tokens=6000, episode=episode, step=step)))
    card = ""
    try:
        from whatifs import worlds as _W
        if _W.on(): card = _W.card_text_of({"title": title, "wish": wish})
    except Exception: card = ""
    try: return _promise_make(title, wish, ring, power=power, card=card)
    except Exception as e: log(f"the promise step was skipped ({scrub(e)[:120]}): written as before", "WARN", episode); return None


def _points():
    """([the points (lines) of the law], [what our films taught, the newest first]), each as (its mark, its words)."""
    import hashlib
    from whatifs import longlearn as LL
    m = lambda x: hashlib.sha1(x.encode()).hexdigest()[:8]
    return [(m(x.strip()), x.strip()) for x in law().splitlines() if x.strip()], [(m(k), x) for k, x in LL.lessons()]


def law_marks():
    """A short mark of each point of the law and of each lesson of our films: what a paper was written to."""
    return [m for part in _points() for m, _x in part]


def new_points(marks):
    """The points of today's law, and at most LESSONS_A_MEND of our films' lessons (the newest), that these marks do not hold. None = the paper does not say what it was written to: nothing is new."""
    if marks is None: return []
    import hashlib
    held = lambda x: x in SOFTENED and hashlib.sha1(SOFTENED[x].encode()).hexdigest()[:8] in marks      # a point that only lost a demand mends no paper that was written to its old words
    law_, taught = _points(); return [x for m, x in law_ if m not in marks and not held(x)] + [x for m, x in taught if m not in marks][:LESSONS_A_MEND]


LESSONS_A_MEND = 3
SOFTENED = {"16. No machine phrase, no unsafe word in the voice or on a picture.": "16. No line over 14 words, no machine phrase, no unsafe word in the voice or on a picture."}      # T1: today's words -> the words before


def cached_law(system, step):
    """The words step asks three times in a row with the same long opening (direction, viewer, room, law): that opening is marked for Claude's repeated-text price. The text is the same to the byte; only where it is cut
    for the cache is said. Direct asks only (an order that waits may come after the cache has lapsed), and no other step (one ask would pay the write and read nothing back)."""
    if step != "words": return system
    from whatifs import models as M, prompts as PR
    if M.PREPROD["on"]: return system
    text = str(system)
    for body in (power_law().strip(), as_painted(law().strip())):
        if body and (i := text.find(body)) >= 0:
            cut = i + len(body); return PR.Packed("", text[:cut], text[cut:])
    return system


def _door(role, prompt, system="", max_tokens=6000, episode=None, step="", most_inr=None):
    """The writer's ask when none is given: models.ask (it routes, falls back and writes the cost on the ledger)."""
    from whatifs import comicidea as CI, models as M
    system = cached_law(system, step)
    with M.normal_looks():      # JOB 68: the writer's reads by Gemini Pro stay at the normal price
        if step:
            from whatifs.models import cost_as
            with cost_as(step):      # K40b: a step of CI.BOUNDS carries its highest price and its effort
                bound = dict(CI.BOUNDS.get(step, {}))
                if most_inr is not None and bound.get("most_inr"): bound["most_inr"] = min(bound["most_inr"], most_inr)      # a share of the step's sum, never more than it
                return M.ask(DOOR.get(role, role), system, prompt, want_json=True, max_tokens=max_tokens, temperature=1.0 if role == "story_writer" else 0.2, episode=episode, fake_key=f"comic_{step}", **bound)
        return M.ask(DOOR.get(role, role), system, prompt, want_json=True, max_tokens=max_tokens, temperature=1.0 if role == "story_writer" else 0.2, episode=episode, fake_key=f"comic_{step}")


def _quiet(*parts):
    """The job's log is public and the film is not out: from here on no printed line carries these words (core.quiet)."""
    from whatifs.core import quiet
    quiet(*parts)


def _json(r):
    from whatifs import models as M
    return M.parse_json(r) if isinstance(r, str) else r


class Book:
    """The work folder of one film's writing: each step's result is kept as it comes, so a second run pays nothing twice."""
    _on_save = None
    def __init__(self, ep, work=None):
        from whatifs import core
        self.dir = work or os.path.join(core.WORK, "comic", str(ep)); os.makedirs(self.dir, exist_ok=True); self.usual = self.top = 0.0; self.tag = ""      # tag: the steps after a mend by the law's new points stand beside the old ones

    def has(self, key): return os.path.exists(os.path.join(self.dir, f"{self.tag}{key}.json"))

    def file(self, key, end): return os.path.join(self.dir, f"{self.tag}{key}{end}")

    def pinned(self, name, value):
        """What a step's words or its reading hang on and another day may change: kept beside the paper at its first ordering visit, and the kept one stands."""
        f = self.file(name, ".pin.json")
        if os.path.exists(f): return _load(f)
        if LATER is not None and half_on(): _dump(f, value)
        return value

    def get(self, key, purse, make):
        p = os.path.join(self.dir, f"{self.tag}{key}.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f: d = json.load(f)
        else:
            u, t = purse.usual, purse.top; purse.at = (self, key)
            try: v = make()
            finally: purse.at = None
            d = {"result": v, "usual": round(purse.usual - u, 2), "most": round(purse.top - t, 2)}
            with open(p + ".part", "w", encoding="utf-8") as f: json.dump(d, f)
            os.replace(p + ".part", p)
            for f in glob.glob(glob.escape(self.file(key, ".")) + "*.order.json"): os.remove(f)      # the result is kept: its orders' files go
            if Book._on_save: Book._on_save()
        self.usual += d["usual"]; self.top += d["most"]; _quiet(d["result"]); return d["result"]


def _reader_said(e):
    """Job 100 (c): True only when the reader itself refused the reply in its own words (a ValueError), not a JSON error, not a failed ask, not a program error."""
    import json as _j
    from whatifs import firsttry as FT
    w = str(e or "").strip()
    return type(e) is not _Failed and isinstance(e, ValueError) and not isinstance(e, _j.JSONDecodeError) and bool(w) and w != "no answer" \
        and not w.startswith("model did not return valid JSON") and not FT.program_error(w)


class _Failed(Exception):
    """The ask itself raised (every model failed, a reply was cut): one more try, as for a reply that cannot be read."""


WRAPPERS = ("data", "response", "result", "output", "reply", "json", "content")


def _unwrapped(read, d):
    """read(d); a reply that fails only because it is wrapped (one key, or a list of one) is read from inside before it is bought again."""
    inner = d[0] if isinstance(d, list) and len(d) == 1 else next(iter(d.values())) if isinstance(d, dict) and len(d) == 1 else None
    if getattr(read, "counts", False):      # a second call would count as a second paid answer: one call, a plain wrapper opened first
        return read(inner if isinstance(d, dict) and isinstance(inner, (dict, list)) and next(iter(d)) in WRAPPERS else d)
    try: return read(d)
    except (ValueError, KeyError, TypeError, AttributeError, IndexError) as e:
        if isinstance(inner, (dict, list)):
            try: return read(inner)
            except (ValueError, KeyError, TypeError, AttributeError, IndexError): pass
        raise e


_NO = "declined this request"      # models.Declined's words, as they reach a reader through "all models failed"


OTHER_MAKER = {"telling_reader": "story_reader"}      # 1 Jan 2027: a judge's step whose own model gives no answer that can be read: the same question goes once to a model of the other maker

def ask_read(purse, ask, step, system, prompt, read, role=None):
    """_ask_read; and where a judge of ours gave no answer that can be read, the other maker's model is asked the same once, in the same money. Nothing from it either: "unjudged" stands on the film's record (worse), never a silent yes."""
    try: return _ask_read(purse, ask, step, system, prompt, read, role)
    except Held as e:
        from whatifs import models as M
        if role or step not in OTHER_MAKER or str(e).startswith("money:") or M.chain_for(DOOR.get(OTHER_MAKER[step], OTHER_MAKER[step]))[0][0] == M.chain_for(DOOR.get(ROLE[step][0], ROLE[step][0]))[0][0]: raise      # of the same maker as the step's own: none
        from whatifs.core import GoogleSignInDead, log
        from whatifs import models as M
        ep = purse.ep if hasattr(purse, "ep") else purse.p.ep
        try:
            d = _json(purse.call(ask, step, system, prompt, OTHER_MAKER[step])); _quiet(d); got = _unwrapped(read, d)
            log(f"comic writing: {step}: the other maker's model answered in its place", "INFO", ep); return got
        except (GoogleSignInDead, M.BatchLater): raise
        except Exception: M._stood(ep, "unjudged", step)
        raise

def _ask_read(purse, ask, step, system, prompt, read, role=None):
    """One step's call and its reading. A call that fails or a reply that cannot be read (none is one) is asked once more, then Held, with one log line. None = a step that _may_fall left out for the money."""
    from whatifs import drift as DR, models as M
    def guarded(*a, **k):
        try: return ask(*a, **k)
        except (Held, Away): raise
        except M.Declined as e: raise _Failed(str(e)) from e
        except M.Truncated as e: raise Held(f"{step}: the reply was cut off at the token limit ({str(e)[:160]})") from e
        except RuntimeError as e:
            if "reply was cut" in str(e).lower(): raise Held(f"{step}: the reply was cut off at the token limit ({str(e)[:160]})") from e
            from whatifs import steward as STW
            if DR.away(e) or isinstance(e, M.LaneClosed) or STW.account_fault(e) in ("money", "key") or re.search(r"\b404\b|not[_ ]found|monthly budget cap|no opus today|balance or quota|refused earlier|\b(429|500|502|503|504|529)\b|overloaded|rate limit|timed out", str(e), re.I): raise Away(str(e)) from e
            raise _Failed(str(e)) from e
    if step not in DIR.BLIND: system = DIR.head(system)      # V1: the one direction, for every purse that takes this step (Purse.call adds it only where it is not there yet)
    system = TK.for_step(system, step, getattr(purse, "film", None), prompt)
    why = more = ""; at = getattr(purse, "at", None); said = None
    if at and len(ROLE.get(step, ())) > 1:      # two readers: what one said is kept while the other's order is out, so it is paid once
        said = at[0].file(at[1], f".{role or ROLE[step][0]}.reply.json")
        if os.path.exists(said):
            d = _load(said)
            if "held" in d: raise (Declined if _NO in d["held"] else Held)(d["held"])
            return d["result"]
    keep = lambda d: said and LATER is not None and half_on() and _dump(said, d)
    if at: purse.direct = False
    from whatifs import firsttry as FT
    maker = FT.MAKER_OF_STEP.get(step); prompt = _prompt(prompt, FT.taught(maker))      # Q1: what came back to this maker before
    own = False
    for n in range(2):
        try:
            if at: purse.n = n
            r = purse.call(guarded, step, system, prompt + (AGAIN.format(why=why) + more if n else ""), role)
            if r is None and _may_fall(step): return None
            if r is None: raise ValueError("no answer")
            _quiet(r); d = _json(r); _quiet(d); out = _unwrapped(read, d); keep({"result": out})      # the job's log is public and the film is not out: neither is a reply that is refused
            if n and own: FT.refused(maker, why, FT.film_of(purse))      # job 100 (c): only a reader's own no teaches the next maker
            return out
        except (_Failed, ValueError, KeyError, TypeError, AttributeError, IndexError) as e: why = str(e)[:1200] or type(e).__name__; more = str(getattr(e, "again", "")); own = _reader_said(e)      # RULES 53: what is to be mended goes along where its reader names it. 27 Dec 2026: the second try hears every fault (200 letters held one of nine)
    if own: FT.refused(maker, why, FT.film_of(purse), "fallback")
    from whatifs.core import log; no = _NO in why; why = why[:200] + (f"; the writer {_NO}" if no and _NO not in why[:200] else "")
    log(f"comic writing: {step} held after one more try: {why[:160]}", "WARN", purse.ep if hasattr(purse, "ep") else purse.p.ep)
    keep({"held": f"{step}: the reply could not be read twice ({why})"})
    raise (Declined if no else Held)(f"{step}: the reply could not be read twice ({why})")


def _text(v, what):
    if not isinstance(v, str) or not v.strip(): raise ValueError(f"{what} is empty")
    return " ".join(v.split())


def _num(v, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)): raise ValueError(f"{what} is not a number")
    return v


def uses_faults(d):
    """27 Dec: what the uses of the power break, each one plain sentence saying what would mend it ([] = fine). A spine without "uses" lacks them (soft_faults names that lack)."""
    if not isinstance(d, dict) or "uses" not in d: return ["the spine lacks uses: add 6 to 12 uses, each granting a wish the viewer has had"]
    uses = d["uses"]
    if not isinstance(uses, list): return ["the uses are not a list: give the spine a list of 6 to 12 uses, each granting a wish the viewer has had"]
    F = []; scenes = d.get("scenes") if isinstance(d.get("scenes"), list) else []; n = len(scenes)
    by = lambda u: u if isinstance(u, dict) else {}
    seen_of = lambda u: str(by(u).get("seen_by") or "").strip().lower()
    scene_of = lambda u: _int(by(u).get("scene"))
    in_spine = lambda u: 1 <= scene_of(u) <= n
    if not USES_LEAST <= len(uses) <= USES_MOST: F.append(f"{len(uses)} uses, not {USES_LEAST} to {USES_MOST}: make it {USES_LEAST} to {USES_MOST} uses, each granting a wish the viewer has had")
    there = [scene_of(u) for u in uses if in_spine(u)]
    if there and min(there) > USES_FIRST_SCENE: F.append(f"the first use is in scene {min(there)}, not by scene {USES_FIRST_SCENE}: move a use into scene {USES_FIRST_SCENE} or earlier, so the first wish is granted by second 5")
    places = {_place_key(by(u).get("place")) for u in uses if _place_key(by(u).get("place"))}
    if len(places) < USES_PLACES_LEAST: F.append(f"{len(places)} different places in the uses, not at least {USES_PLACES_LEAST}: spread the uses over at least {USES_PLACES_LEAST} places")
    crowd = sum(1 for u in uses if seen_of(u) in ("crowd", "city"))
    if crowd < USES_CROWD_SHARE * len(uses): F.append(f"{crowd} of {len(uses)} uses are seen by a crowd or the city, fewer than half: let a crowd or the city see more of the uses, each bigger than the last and before more people")
    ones = sum(1 for u in uses if seen_of(u) == "one")
    if ones > USES_ONE_MOST: F.append(f"{ones} uses are seen by one person alone, not at most {USES_ONE_MOST}: let more people see the bigger uses, a few at least and better a crowd")
    rank = {name: k for k, name in enumerate(USES_SEEN)}
    first = [rank[seen_of(u)] for u in uses if in_spine(u) and scene_of(u) * 3 <= n and seen_of(u) in rank]
    last = [rank[seen_of(u)] for u in uses if in_spine(u) and scene_of(u) * 3 > 2 * n and seen_of(u) in rank]
    if first and (not last or max(last) < max(first)): F.append(f"no use in the last third is seen by as many as the most seen in the first third ({USES_SEEN[max(first)]}): put a use seen by at least {USES_SEEN[max(first)]} in the last third, bigger than the ones before it")
    alike_pair = next(((i, j) for i, a in enumerate(uses) for j, b in enumerate(uses) if i < j and alike(by(a).get("wish"), by(b).get("wish"))), None)
    if alike_pair is not None:
        i, j = alike_pair; F.append(f"the wishes of uses {i + 1} and {j + 1} are alike: make every wish a different one the viewer really has")
    gives = d.get("gives_up") if isinstance(d.get("gives_up"), dict) else {}
    end = _int(gives.get("scene")) - 1 if 1 <= _int(gives.get("scene")) <= n else n
    covered = {s for s in there if s <= end}; run = None
    for s in range(1, end + 2):
        if s <= end and s not in covered: run = s if run is None else run
        elif run is not None:
            if s - run > USES_GAP_MOST: F.append(f"scenes {run} to {s - 1} have no use, more than {USES_GAP_MOST} in a row{' before he gives up' if end < n else ''}: put a use in one of those scenes, caused by the use before it"); break
            run = None
    for i, u in enumerate(uses, 1):
        miss = [k for k in ("wish", "does", "result") if not str(by(u).get(k) or "").strip()]
        if not in_spine(u): miss.append("a scene of the spine")
        if miss: F.append(f"use {i} lacks {', '.join(miss)}: give it a wish the viewer has had, what he does with the power, a result seen at once and a scene of the spine")
    return F


def soft_faults(d):
    """Job 82: what a paper of the old form lacks, each named ("the spine lacks first_again"): it is still read (nothing made before breaks); a new paper may lack none (read_spine strict)."""
    F = [f"the spine lacks {k}" for k in NEW_KEYS if k not in d]
    for i, s in enumerate(d.get("scenes") or []):
        if isinstance(s, dict) and "s" not in s: F.append(f"scene {i + 1} lacks its seconds (s)")
        if isinstance(s, dict) and i >= 2 and "clash" not in s: F.append(f"scene {i + 1} lacks its clash")
    for p in d.get("people") or []:
        F += [f"{p.get('name')} lacks {k}" for k in ("want", "habit", "voice", "moves") if isinstance(p, dict) and k not in p]
    F += uses_faults(d) if "uses" in d else []      # a missing uses is named once, above, as the other lacks are
    return F


def read_loss(d, last=""):
    """26 Dec: the ONE field of the loss: what he gives up for good, its kind (LOSSES, never the last film's), the scene of the second half where he does it, whom he gets instead; and no later scene gives it back to him."""
    g = d["gives_up"] if isinstance(d["gives_up"], dict) else {}; n = len(d["scenes"]); _text(g.get("what"), "what he gives up"); _text(g.get("gets"), "what he gets instead")
    k = str(g.get("kind") or "").strip().lower()
    if k not in LOSSES: raise ValueError(f"the loss is of the kind '{g.get('kind')}', not one of {', '.join(LOSSES)}")
    if last and k == last: raise ValueError(f"the loss is of the kind '{k}', as the last film's: choose another")
    if not n / 2 < _int(g.get("scene")) <= n: raise ValueError(f"he gives it up in scene {g.get('scene')}, not in the second half")
    hero = str((d["people"][0] or {}).get("name") or "").strip().lower()
    for i in range(_int(g["scene"]), n):
        has = " ".join(str(v) for w, v in d["scenes"][i]["has"].items() if str(w).strip().lower() in (hero, "hero"))
        if any(alike(part, g["what"]) and not GONE.search(part) for part in re.split(r"[,;.]| and ", has)): raise ValueError(f"scene {i + 1} gives him back what he gave up ('{has[:80]}'): the loss sticks")
    d["gives_up"] = dict(g, kind=k, scene=_int(g["scene"]))


def last_losses():
    """The kinds of loss of our last two long films, the newest first (their short records on tab Stories)."""
    from whatifs import comicidea as CI
    return [d["loss"] for _r, d in CI.newest(CI.REC) if d.get("loss")][:2]


def sub_ask_of(said):
    """31 Dec 2026 (C1-1): the one small ask written over a film's last picture (and on the last second of one Short in three), in the story writer's words: 3 to 7 words and at most 44 letters, with the word
    Subscribe and something of this story; never the stock plea (please, like, share) and nothing unsafe. "" = no such line: nothing is drawn."""
    from whatifs import wordcheck as WC
    s = " ".join(said.split()).strip(" \"'") if isinstance(said, str) else ""
    if not (3 <= len(s.split()) <= 7 and len(s) <= 44 and s.isascii()) or not re.search(r"\bsubscribe\b", s, re.I) or re.search(r"\b(please|pls|likes?|share|smash|hit|bell|comment|follow)\b", s, re.I): return ""
    return "" if WC.hard({"title": "", "beats": [{"line": s}]}) else s


def send_of(said):
    """2 Jan 2027, A REASON TO SEND IT: the paper's one line "Send this to the one who ..." that a Reel's last row and caption carry: one person, fitting the story; never a plea, never a mass ask, nothing unsafe.
    "" = no such line: nothing is said about sending."""
    from whatifs import wordcheck as WC
    p = said.get("send_line") if isinstance(said, dict) else said
    s = " ".join(p.split()).strip(" \"'").rstrip(".! ") if isinstance(p, str) else ""
    if not (6 <= len(s.split()) <= 13 and len(s) <= 70 and s.isascii()) or not re.match(r"send this to (the|your|someone|whoever|a|an) ", s, re.I) or re.search(r"[;=#\n@]", s): return ""
    if re.search(r"\b(please|pls|likes?|share|follow|subscribe|comment|tag|everyone|everybody|all|link)\b", s, re.I): return ""
    return "" if WC.hard({"title": "", "beats": [{"line": s}]}) else s


def comes_back_now():
    """Job 116: the cell COMES_BACK (who of an earlier film of ours comes back, one sentence for the painter) while it is filled and this is an even film of ours (the 2nd, 4th, ...: an odd number of films made before it); "" = today's hidden thing."""
    from whatifs import comicidea as CI
    from whatifs.core import S
    who = " ".join(str(S("COMES_BACK") or "").split())
    if not who: return ""
    made = len({str(r.get("id") or "") for r, _d in CI.newest(CI.REC)})
    return who if made % 2 == 1 else ""


def sub_lines(paper):
    """Job 116: (sub_joke, sub_ask) of a paper, each through sub_ask_of and its bans; a joke that only says the last ask again is no joke. "" = that one is not written: never a second call, never a held film."""
    p = paper if isinstance(paper, dict) else {}; ask = sub_ask_of(p.get("sub_ask")); joke = sub_ask_of(p.get("sub_joke"))
    return ("" if joke.lower() == ask.lower() else joke), ask


def _keep_sub(out, spine):
    """A mend that forgets the two small lines keeps the spine's (the mend's order does not ask for them)."""
    for k in ("sub_joke", "sub_ask"):
        if isinstance(out, dict) and not sub_ask_of(out.get(k)) and sub_ask_of(spine.get(k)): out[k] = spine[k]
    if isinstance(out, dict) and not send_of(out) and send_of(spine): out["send_line"] = spine["send_line"]
    return out


def desc_hook_of(d, title=""):
    """The writer's two sentences as the law holds them, None when the paper carries none: 60 to 150 letters each, one sentence each, the situation and what can be lost; never the title again, never the words of the last scene."""
    raw = d.get("desc_hook")
    if raw is None: return None
    plain = lambda t: " ".join(re.sub(r"[^a-z0-9 ]", " ", str(t or "").lower()).split())
    if not isinstance(raw, list) or len(raw) != 2: raise ValueError("desc_hook is not two sentences: give desc_hook as a list of 2 sentences, 60 to 150 letters each")
    out = []
    for x in raw:
        s = " ".join(str(x).split()) if isinstance(x, str) else ""
        first = re.match(r".+?[.?!](?=\s)", s)
        if first and len(first.group(0)) >= DESC_HOOK[0]: s = first.group(0)      # two sentences in one place: the first is kept
        if not DESC_HOOK[0] <= len(s) <= DESC_HOOK[1]: raise ValueError(f"desc_hook: a sentence has {len(s)} letters, not {DESC_HOOK[0]} to {DESC_HOOK[1]}: make each sentence 60 to 150 letters, the situation and what can be lost")
        if s[-1] not in ".?!" or any(c in s[:-1] for c in ".?!"): raise ValueError("desc_hook: a sentence is not one sentence: give one sentence of 60 to 150 letters in each place")
        if title and plain(title) and plain(title) in plain(s): raise ValueError("desc_hook: a sentence says the title again: write the situation and what can be lost, never the title")
        out.append(s)
    from whatifs import storyshort as SS
    scenes = d.get("scenes") or []
    end = SS.own(" ".join([str(d.get("last") or "")] + [str((scenes[-1] or {}).get("what") or "")])) - SS.own(" ".join([str(title or ""), str(d.get("rule") or ""), str(d.get("carrier") or "")] + [str((p or {}).get("name") or "") for p in d.get("people") or [] if isinstance(p, dict)]))      # the premise's own words tell no ending
    if any(len(SS.own(s) & end) >= 3 for s in out): raise ValueError("desc_hook: a sentence tells the ending (it repeats the last scene): write the situation and what can be lost, never how it ends")
    return out


HERO_AGES, HERO_SEXES = ("child", "teen", "adult", "old"), ("her", "him")      # an older film's hero may be young; a new one is asked for as "adult" or "old" (HERO_SHAPE, 1 Jan 2027)


def _hero_kind_read(kind):
    """The hero's kept kind: age, sex, day and home, all filled and in their plain menus."""
    if not isinstance(kind, dict): raise ValueError("hero_kind is not an object with age, sex, day and home")
    out = {}
    for k in ("age", "sex", "day", "home"):
        v = kind.get(k)
        if not isinstance(v, str) or not v.strip(): raise ValueError(f"hero_kind {k} is empty: give age, sex, day and home")
        out[k] = " ".join(v.split())
    out["age"], out["sex"] = out["age"].lower(), out["sex"].lower()
    if out["age"] not in HERO_AGES: raise ValueError(f"hero_kind age '{out['age']}' is not child, teen, adult or old")
    if out["sex"] not in HERO_SEXES: raise ValueError(f"hero_kind sex '{out['sex']}' is not her or him")
    return out


def _hero_kind_faults(kind, heroes=()):
    """What a hero_kind breaks against the last four films, each line a plain mend instruction ([] = fine)."""
    if kind is None: return ["hero_kind is missing: give the hero's age, sex, day and home"] if heroes else []
    try: k = _hero_kind_read(kind)
    except ValueError as e: return [str(e)]
    F = []; hs = [h for h in heroes or () if isinstance(h, dict)]
    if hs:
        for h in hs[-4:]:
            diff = sum(1 for key in ("age", "sex", "day", "home") if str(k.get(key) or "").strip().lower() != str(h.get(key) or "").strip().lower())
            if diff < 2:
                F.append("hero_kind is too like one of the last four heroes: another person differs in at least two of age, sex, day and home from each of them")
                break
    return F


HERO_SHAPE = '\nIn the spine JSON also "hero_kind": {"age": "adult|old", "sex": "her|him", "day": "what they do for a living or all day", "home": "the kind of place they live in"} - who the hero is.'


def _hero_ask(heroes=()):
    order = "another person, always a grown-up: at least two of the four differ from each of these, first of all his day and his home; who he is must belong to THIS story"
    return HERO_SHAPE + "\nTHE LAST FOUR HEROES, oldest first:\n" + json.dumps(list(heroes or ()), ensure_ascii=False) + "\n" + order


def _hero_history(ep=""):
    """The last four kept hero kinds of earlier finished papers, oldest first, excluding this ep."""
    try:
        from whatifs import comicfilm as CF
        rows = list(CF.papers())
    except Exception: return []
    try: rows = sorted(rows, key=lambda x: str((x[0] or {}).get("ts") or ""))
    except Exception: pass
    out = []
    for r, d in rows:
        if not isinstance(d, dict): continue
        rid = str((r or {}).get("id") or d.get("id") or "")
        if ep and rid and rid == str(ep): continue
        hk = d.get("hero_kind")
        if hk is None and isinstance(d.get("paper"), dict): hk = d["paper"].get("hero_kind")
        if hk is None and isinstance(d.get("plan"), dict): hk = d["plan"].get("hero_kind")
        if hk is None: continue
        try: hk = _hero_kind_read(hk)
        except ValueError: continue
        out.append(hk)
    return out[-4:]


def _said_aloud(people):
    """1 Jan 2027: two things only the voice reads (comicfilm._story): "huge" (a being far larger than a human speaks deeper) and "ear" (a name as it is said aloud; the captions keep the name). Both are extras: what is not needed or not readable is left out, never refused."""
    letters = lambda x: re.sub(r"[^a-z]", "", str(x or "").casefold())
    for p in people if isinstance(people, list) else []:
        if not isinstance(p, dict): continue
        if p.get("huge") is not True: p.pop("huge", None)
        if "ear" in p and (not isinstance(p["ear"], str) or not re.fullmatch(r"[A-Za-z][A-Za-z' -]{1,39}", p["ear"].strip()) or letters(p["ear"]) == letters(p.get("name"))): p.pop("ear")


def read_spine(d, strict=False, last="", title="", power=None, counted=True):
    """The spine as code holds it: every field there, 9 to 20 scenes of 15 to 50 s joined by BUT or SO, each changing who has what, from the third on two things of the hero's in each other's way,
    every planted thing paid, 3 to 4 people with a want, a habit, a voice of storysound.CAST and the scene it moves us in, the first picture again, the choice, 2 to 3 ways out shut by 50 s,
    3 carries, 6 to 12 uses of the power (uses_faults). A field of Job 82 that is there must be right; one that is missing is a soft fault (soft_faults), refused only when strict (a paper the spine step or the mend just wrote)."""
    _said_aloud(d.get("people"))
    miss = [k for k in SPINE_KEYS if k not in d]
    if miss: raise ValueError(f"the spine lacks {', '.join(miss)}")
    if strict and (F := soft_faults(d)):
        if not counted and (notes := [x for x in F if x in uses_faults(d)]):      # RULES 36, 41: a count on a story never buys the plot anew: it stands in "count_notes" and goes to the one mend the chosen plot may get anyway; else it is a note, never a hold
            from whatifs.core import log
            log(f"comic writing: {len(notes)} count(s) on the story are off, a note: {'; '.join(notes)[:300]}", "WARN")
            F = [x for x in F if x not in notes]; d["count_notes"] = notes
        if F: raise ValueError("; ".join(F[:6]))
    for part in _spine_parts(d, last, title, power): part()
    return d


STORY_LEAST = (6, 2)      # RULES 44: fewer scenes or people than this are no story of eight minutes


def read_plot(d, last="", title="", power=None):
    """RULES 44: a painted film's plot as its writer wrote it. Refused is only what cannot be told: no rule, no scenes that say what happens, nobody in it. Every other fault of form is a note in the log, put right by code or left out; what is off in
    the story itself stands in "count_notes" for the one mend the chosen plot may get. (The film the pipeline made alone, 29 Dec 2026: its best plot was thrown away because one scene of eighteen had no field "clash".)"""
    if not isinstance(d, dict): raise ValueError("the plot is not one JSON object")
    _text(d.get("rule"), "the rule")
    sc = [s for s in d.get("scenes") or [] if isinstance(s, dict)] if isinstance(d.get("scenes"), list) else []
    if len(sc) < STORY_LEAST[0]: raise ValueError(f"{len(sc)} scenes: give the whole story, {SCENES[0]} to {SCENES[1]} scenes")
    for i, s in enumerate(sc): _text(s.get("what"), f"scene {i + 1} (what happens)")
    pp = [p for p in d.get("people") or [] if isinstance(p, dict) and str(p.get("name") or "").strip()] if isinstance(d.get("people"), list) else []
    if len(pp) < STORY_LEAST[1]: raise ValueError(f"{len(pp)} people with a name: name the hero first, then who is loved and who is against him")
    d["scenes"], d["people"] = sc, pp; _said_aloud(pp)
    for k in ("want", "secret", "bill", "first", "last"): d[k] = str(d.get(k) or "")
    if "gives_up" in d and not isinstance(d["gives_up"], dict): d["gives_up"] = {"what": " ".join(str(d["gives_up"] or "").split())}      # RULES 51: the loss as a plain sentence is the loss
    if not isinstance(d.get("planted"), list): d["planted"] = []
    if not isinstance(d.get("reasons"), dict): d["reasons"] = {}
    form, story = [f for f in soft_faults(d) if f not in uses_faults(d)], (uses_faults(d) if "uses" in d else [])
    for part in _spine_parts(d, last, title, power):
        try: part()
        except (ValueError, KeyError, TypeError, AttributeError, IndexError) as e: (story if "gives him back" in str(e) or "gives it up in scene" in str(e) else form).append(str(e) or type(e).__name__)
    for p in pp:
        if "voice" in p and str(p["voice"]).strip().upper() not in VOICE_KEYS: p.pop("voice")      # the casting gives him one
    try: d["carrier"] = carrier_of(d.get("carrier"))
    except ValueError: d["carrier"] = "note"
    if d.get("one_place") is not True: d.pop("one_place", None)
    if form or story:
        from whatifs.core import log
        log(f"comic writing: the plot stands; {len(form)} of form and {len(story)} of the story are off, notes: {'; '.join(story + form)[:300]}", "INFO")
    if story: d["count_notes"] = story
    return d


def _spine_parts(d, last="", title="", power=None):
    """Every law on a field of the spine, one small check each: it raises what is wrong, or puts the field in its form. read_spine lets the first one raise; read_plot hears them all."""
    from whatifs.core import S as _SETTING
    sc, pp = d["scenes"], d["people"]; n = len(sc) if isinstance(sc, list) else 0
    def hero_kind():
        if "hero_kind" in d:
            try: d["hero_kind"] = _hero_kind_read(d["hero_kind"])
            except ValueError: d.pop("hero_kind")
    def text(k): return lambda: _text(d[k], k)
    def carrier(): d["carrier"] = carrier_of(d["carrier"])
    def reasons():
        _text((d["reasons"] or {}).get("funny"), "the funny reason"); _text(d["reasons"].get("true"), "the true reason")
    def number():
        if not isinstance(sc, list) or not SCENES[0] <= len(sc) <= SCENES[1]: raise ValueError(f"{len(sc) if isinstance(sc, list) else 0} scenes, not {SCENES[0]} to {SCENES[1]}")
    def scene(i, s):
        def look():
            _text(s.get("what"), f"scene {i + 1}")
            if i and str(s.get("join") or "").strip().upper() not in JOINS: raise ValueError(f"scene {i + 1} is not joined by BUT or SO")
            if not isinstance(s.get("has"), dict) or not s["has"]: raise ValueError(f"scene {i + 1} says nobody has anything")
            if i and s["has"] == sc[i - 1]["has"]: raise ValueError(f"scene {i + 1} changes nobody's having")
            if "s" in s and not SCENE_S[0] <= _num(s["s"], f"scene {i + 1}'s seconds") <= SCENE_S[1]: raise ValueError(f"scene {i + 1} lasts {s['s']} s, not {SCENE_S[0]} to {SCENE_S[1]}")
            if i >= 2 and "clash" in s: _text(s["clash"], f"scene {i + 1}'s clash (two things the hero started in each other's way)")
        return look
    def planted():
        for p in d["planted"] or []:
            a, b = _int(p.get("plant")), _int(p.get("pay"))
            if not str(p.get("id") or "").strip() or not 1 <= a < b <= len(sc): raise ValueError(f"the planted '{p.get('id')}' is not paid in a later scene")
        if not d["planted"]: raise ValueError("nothing is planted")
    def count_people():
        if not isinstance(pp, list) or not PEOPLE[0] <= len(pp) <= PEOPLE[1]: raise ValueError(f"{len(pp) if isinstance(pp, list) else 0} people, not {PEOPLE[0]} to {PEOPLE[1]}")
    def person(p):
        def look():
            _text(p.get("name"), "a name"); _in_cast(p["name"])
            for k in ("want", "habit"):
                if k in p: _text(p[k], f"{p.get('name')}'s {k}")
            if "voice" in p and str(p["voice"]).strip().upper() not in VOICE_KEYS: raise ValueError(f"{p.get('name')}'s voice '{p['voice']}' is not one of {', '.join(VOICE_KEYS)}")
            if "voice" in p: p["voice"] = str(p["voice"]).strip().upper()
            if "moves" in p and not 1 <= _int(p["moves"]) <= n: raise ValueError(f"{p.get('name')} moves us in no scene of the spine")
        return look
    def again():
        if "first_again" in d: _text(d["first_again"], "first_again (what the first picture shows when it returns)")
    def choice():
        if "choice" in d:
            c = d["choice"] if isinstance(d["choice"], dict) else {}
            for k in ("could", "instead", "own"): _text(c.get(k), f"the choice's {k}")
    def ways_out():
        if "ways_out" in d:
            w = d["ways_out"]
            if not isinstance(w, list) or not WAYS_OUT[0] <= len(w) <= WAYS_OUT[1]: raise ValueError(f"{len(w) if isinstance(w, list) else 0} ways out, not {WAYS_OUT[0]} to {WAYS_OUT[1]}")
            for x in w:
                x = x if isinstance(x, dict) else {}; _text(x.get("way"), "a way out"); _text(x.get("shut"), "the picture that shuts a way out")
                if not 0 <= _num(x.get("at"), "the second a way out is shut") <= WAYS_BY_S: raise ValueError(f"a way out is shut at {x.get('at')} s, not by {WAYS_BY_S:.0f} s")
    def carries():
        if "carries" in d:
            c = d["carries"]
            if not isinstance(c, list) or len(c) < CARRIES_LEAST: raise ValueError(f"{len(c) if isinstance(c, list) else 0} carries, not at least {CARRIES_LEAST}")
            for x in c:
                x = x if isinstance(x, dict) else {}; _text(x.get("bit"), "what bit the hero")
                if not 1 <= _int(x.get("bit_scene")) <= n / 2: raise ValueError(f"a carry bit the hero in scene {x.get('bit_scene')}, not in the first half")
                if not 0.75 * n < _int(x.get("scene")) <= n: raise ValueError(f"a carry carries him in scene {x.get('scene')}, not in the last quarter")
    def loss():
        if "gives_up" in d: read_loss(d, last)
    def one_place():
        if d.get("one_place") is True: _text(d.get("one_place_why"), "one_place_why (the reason in words why the idea shuts its people into one place)")
        elif "one_place" in d and d["one_place"] not in (False, None): raise ValueError("one_place is not true: leave it and one_place_why out, or set \"one_place\": true with its reason")
    def is_a_power():
        if power is not None: d["power"] = bool(power)      # 27 Dec 2026: said once by the idea step, it stands on the spine as it said it
        elif "power" in d:
            got = _bool_value(d.get("power"))
            if got is None: raise ValueError('power is not true or false: answer "power": true for a power over people, things, time, nature or luck, else false')
            d["power"] = got
    def under_the_film():
        if not _SETTING("NEXT_FILM_ON", bool): return      # 27 Dec 2026: the two sentences under the film stand on every new paper; off = as before
        try: got = desc_hook_of(d, title)
        except ValueError as e:      # RULES 41 (the film made alone, 29 Dec 2026: four plots were refused for these two sentences): the words under a film never refuse its plot: they are left out, the old opening stands
            from whatifs.core import log
            log(f"comic writing: the two sentences under the film are left out, a note: {str(e)[:160]}", "WARN"); got = None; d.pop("desc_hook", None)
        if got is not None: d["desc_hook"] = got      # a paper without them stays without: code writes no sentence of its own
    return ([hero_kind] + [text(k) for k in ("want", "secret", "rule", "bill", "first", "last")] + [carrier, reasons, number] + [scene(i, s) for i, s in enumerate(sc if isinstance(sc, list) else [])]
            + [planted, count_people] + [person(p) for p in (pp if isinstance(pp, list) else [])] + [again, choice, ways_out, carries, loss, one_place, is_a_power, under_the_film])


def _read_new_plot(d, last="", title="", power=None):
    """What the spine step or its mend just wrote: a painted film's is read by read_plot, a film of our own stage by read_spine."""
    if painted_told(): return read_plot(d, last=last, title=title, power=power)
    return read_spine(d, strict=True, last=last, title=title, power=power, counted=False)


def carrier_of(v):
    """The object that carries the idea as one plain word a picture can show (a note, a number, a list, the thing wished for): the first word of letters of the text."""
    m = re.search(r"[A-Za-z][A-Za-z-]+", str(v or ""))
    if not m: raise ValueError("the carrier is empty: name the one object that carries the idea")
    return m.group(0).lower()


def tell(spine):
    """What a stranger sees: the scenes as plain text, each with what its picture shows where the spine says it (Job 82), nothing else."""
    return "\n".join(f"{i + 1}. {(s.get('join') or '').upper() + ' ' if i else ''}{s['what']}" + (f" (seen: {' '.join(str(s['seen']).split())})" if str(s.get("seen") or "").strip() else "") for i, s in enumerate(spine["scenes"]))


def _nums(v, most=None):
    """A reader's number list (pulse 0 to 10, scene/window numbers): the numbers in it, in order, at most `most` each where given; [] for no list (an older answer)."""
    if not isinstance(v, (list, tuple)): return []
    out = []
    for x in v:
        try: n = float(x)
        except (TypeError, ValueError): continue
        if n != n: continue
        out.append(int(round(min(most, max(0.0, n)))) if most is not None else int(round(n)))
    return out


def read_stranger(d):
    for k in ("retell", "rule", "loss"): _text(d.get(k), k)
    return {"retell": " ".join(d["retell"].split()), "rule": " ".join(d["rule"].split()), "loss": " ".join(d["loss"].split()), "leave": _int(d.get("leave")), "next": " ".join(str(d.get("next") or "").split()), "back": str(d.get("back")).strip().lower() in ("true", "yes", "1"),
            "pulse": _nums(d.get("pulse"), 10), "him": _nums(d.get("him")), "want": _nums(d.get("want")), "nonsense": _nums(d.get("nonsense")), "aura": _nums(d.get("aura")),
            **({"side": " ".join(str(d["side"]).split())[:120]} if d.get("side") else {})}      # 27 Dec 2026: the test viewer's fields; an older answer reads as before (empty lists); him is read only for those older answers, never asked any more


def alike(a, b):
    from whatifs import storyshort as SS
    A, B = SS.own(a), SS.own(b)
    return bool(A and B) and len(A & B) / min(len(A), len(B)) >= AGREE


_LOSING = {"lose", "lo", "lost", "losing", "give", "giving", "gave", "hero", "man", "woman", "good", "foreve", "money", "pound", "dollar", "euro", "rupee"}      # words of every loss: they do not tell which one
_COUNTED = {w: str(n) for n, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}


def losses_alike(a, b):
    """Is it the same loss? Its telling words and its numbers (26 Dec 2026: a loss is often a number, and storyshort.own drops them); "nine" and "9" are one."""
    from whatifs import storyshort as SS
    def own(t):
        t = str(t or "").lower(); n = {x.replace(",", "").rstrip(".") for x in re.findall(r"\d[\d,.]*", t)} | {_COUNTED[w] for w in re.findall(r"[a-z]+", t) if w in _COUNTED}
        return n | {w for w in SS.own(t) if w not in _LOSING and w not in _COUNTED}
    A, B = own(a), own(b)
    return bool(A and B) and len(A & B) / min(len(A), len(B)) >= AGREE


def agree(spine, two):
    """Do both strangers tell the same rule and the same loss, the spine's own? [] = yes, else what is not told alike. The loss is held against the one short line of what he loses (gives_up), not against
    the bill, which tells the mechanism in several sentences: two strangers who told it right failed against that (26 Dec 2026). A paper of the old form has only its bill."""
    out = []; short = (spine.get("gives_up") or {}).get("what") or spine["bill"]
    for k, mine, same in (("rule", spine["rule"], alike), ("loss", short, losses_alike)):
        if not (same(two[0][k], two[1][k]) and all(same(s[k], mine) for s in two)): out.append(f"the {k}: one stranger says '{two[0][k]}', the other '{two[1][k]}'")
    if all(s.get("back") for s in two): out.append("both strangers say he has back at the end what he gave up: the loss must stick")
    return out


def _pulse_at(two, s):
    """The pulses for scene s (1-based) from the strangers who gave one for it."""
    return [r["pulse"][s - 1] for r in two if len(r.get("pulse") or []) >= s]


def power_notes(spine, two):
    """27 Dec 2026: what the test viewer named in a power film's spine, for its one mend: every scene with a pulse under 7 from either stranger (at most 4, the lowest first, each with its scene and pulse), every scene either stranger names in "nonsense" (at most 3, with its scene), fewer than half the scenes in "want" of both, and every scene both name in "aura"."""
    n = len(spine.get("scenes") or []); out = []
    low = sorted((min(_pulse_at(two, s)), s) for s in range(1, n + 1) if _pulse_at(two, s) and min(_pulse_at(two, s)) < 7)
    out += [f"scene {s}: pulse {v} from a stranger, under 7: raise scene {s} so there is no scene under pulse 7" for v, s in low[:4]]
    nonsense = sorted(set.union(*[set(r.get("nonsense") or []) for r in two]) & set(range(1, n + 1))) if two else []
    out += [f"scene {s}: a stranger names it in nonsense (it makes no sense by the film's own rule, or nobody is beaten there): mend scene {s} so that it does" for s in nonsense[:3]]
    want = set.intersection(*[set(r.get("want") or []) for r in two]) & set(range(1, n + 1)) if two else set()
    if len(want) * 2 < n: out.append(f"only {len(want)} scene(s) are in \"want\" for both strangers, fewer than half of {n} scenes: make more scenes ones the viewer would want to do exactly himself")
    aura = sorted(set.intersection(*[set(r.get("aura") or []) for r in two]) & set(range(1, n + 1))) if two else []
    out += [f"scene {s}: both strangers name it in aura (he begs, strains, jokes or explains without need): take that out of scene {s}" for s in aura]
    return out


def power_gate(two, n):
    """27 Dec 2026: after the one mend a power plot stands only when no scene is under 6 with both strangers and the middle of all their pulses is 8 or more: (stands, why not)."""
    under = [s for s in range(1, n + 1) if len(_pulse_at(two, s)) >= 2 and all(v < 6 for v in _pulse_at(two, s)[:2])]
    allp = sorted(v for s in range(1, n + 1) for v in _pulse_at(two, s))
    if not allp: return False, "no stranger gave a pulse for the scenes"
    if under: return False, f"scene {under[0]} is under pulse 6 with both strangers"
    mid = allp[len(allp) // 2] if len(allp) % 2 else (allp[len(allp) // 2 - 1] + allp[len(allp) // 2]) / 2
    if mid < 8: return False, f"the middle pulse is {mid:g}, under 8"
    return True, ""


def named(spine, two):
    """What the strangers named: where they would leave, what they must know next, and what they did not tell alike. [] = nothing to mend."""
    out = agree(spine, two) + [f"a stranger would leave at scene {s['leave']}" for s in two if s["leave"]]
    if sum(bool(s.get("back")) for s in two) == 1: out.append("a stranger says he has back at the end what he gave up: the loss must stick, and be seen to")      # one is a note for the mend; both after it hold the paper (agree)
    out = out + [f"a stranger must know next: {s['next']}" for s in two if out and s["next"]]
    return out + power_notes(spine, two) if _power_film(spine) else out


def stumbled(spine, two):
    """What the readers of a mended plot still stumbled over, in their own words and at its place in the story ([] = nothing): what they had to know next, where they would have left, what made no sense to both."""
    sc = spine.get("scenes") or []; at = lambda k: "'" + " ".join(str(sc[k - 1].get("what") or "").split()[:14]) + " ...'" if 1 <= k <= len(sc) else ""
    out = [f"A reader had to know: {s['next']}" for s in two if s.get("next") and not re.match(r"nothing\s*($|[.;,!])|nothing (is |was |remains |stays )?(left|more|else|open)\b|none\b|no (open )?question", s["next"].strip().lower())]      # a reader with nothing left to ask asks nothing
    out += [f"A reader would have left at {at(s['leave'])}" for s in two if s.get("leave") and at(s["leave"])]
    odd = [set(s.get("nonsense") or []) for s in two]
    out += [f"To both readers this made no sense yet: {at(k)}" for k in sorted(set.intersection(*odd)) if at(k)][:4] if len(odd) > 1 else []
    return out


def read_line(d):
    if not isinstance(d, dict): raise ValueError("a line is not an object")
    l = dict(LINE, **{k: d[k] for k in LINE if k in d}); l["say"] = _text(l["say"], "a line"); l["place"] = _text(l["place"], "a line's place")
    l["joke"] = _int(l["joke"])
    if l["joke"] not in (0, *JOKE_KINDS): raise ValueError(f"joke kind {l['joke']}")
    for k in ("new", "hurt", "fact", "danger", "ask", "answer", "strike", "still"): l[k] = bool(l[k]) and str(l[k]).lower() not in ("false", "0", "no")
    for k in ("who", "source", "plant", "pay", "face", "tone", "seen", "shown", "felt"): l[k] = " ".join(str(l[k] or "").split())
    if len(l["seen"].split()) > SEEN_MOST: raise ValueError(f"a line's seen has {len(l['seen'].split())} words, over {SEEN_MOST}")
    l["hold"] = _hold(dict(l, moment=d.get("moment"))); l["felt"] = l["felt"].lower() if l["felt"].lower() in FELT else ""
    if l["who"].lower() in ("hero", "narrator"): l["who"] = "hero" if l["who"].lower() == "hero" else ""
    _in_cast(l["who"])
    l["name"] = [str(n) for n in (l["name"] if isinstance(l["name"], list) else [l["name"]]) if str(n).strip()]
    l.update({k: d[k] for k in FL.MARKS if d.get(k)})      # the marks of the film's ten laws (filmlaws), only where given
    if "dare" in d and not l.get("dare"): l["dare"] = d["dare"]      # an empty or malformed dare is still read by law 11, never silently dropped
    if d.get("stake") and str(d["stake"]).lower() not in ("false", "0", "no"): l["stake"] = True      # K2 D: only where given
    if isinstance(d.get("make"), dict): l["make"] = {k: d["make"][k] for k in ("what", "place", "people") if k in d["make"]}      # SAID IS SEEN: only where given, so an old line keeps its shape
    elif str(d.get("make") or "").strip(): l["make"] = " ".join(str(d["make"]).split())
    from whatifs import calls as CALL
    if got := CALL.read(d.get("call")): l["call"] = got      # 2 Jan 2027: who calls there, in words; missing or broken, it stops nothing
    if str(d.get("goes_on") or "").lower() in ("true", "yes", "1"): l["goes_on"] = True      # T1: the line ends inside its sentence: spoken without a seam
    if isinstance(d.get("piece"), int) and not isinstance(d.get("piece"), bool) and 1 <= d["piece"] <= PIECES_MOST: l["piece"] = d["piece"]      # Job 94 (c): only where given
    return l


def read_act(d):
    lines = [read_line(x) for x in d["lines"]]
    if not lines: raise ValueError("an act without lines")
    ch = [{"name": _text(c.get("name"), "a chapter's name"), "line": _int(c.get("line"))} for c in d.get("chapters") or []]
    return {"lines": lines, "chapters": [c for c in ch if 0 <= c["line"] < len(lines)]}


def windows(lines):
    """[[line indices]] of each window of WINDOW_S seconds, by the clock that stands in before the voice."""
    T, end = times(estimate(lines)); out = [[] for _ in range(int(end // WINDOW_S) + 1)]
    for i, (t0, _t1) in enumerate(T): out[min(len(out) - 1, int(t0 // WINDOW_S))].append(i)
    return [w for w in out if w]


def worst(lines):
    """The window indices to write again: those the counts find faults in, those without a joke, then without anything new; WEAK[0] to WEAK[1] of them."""
    W = windows(lines); F = counts(lines, estimate(lines)); hit = [0] * len(W)
    for f in F:
        t = float(f.split(" ")[1]); hit[min(len(W) - 1, int(t // WINDOW_S))] += 2
    for k, w in enumerate(W):
        calm = sum(1 for i in w if lines[i].get("hurt") or lines[i].get("felt")) >= 2 or any(lines[i].get("still") for i in w)      # Job 82: never weak for want of a joke
        hit[k] += (not calm and not any(lines[i]["joke"] for i in w)) + (not any(lines[i]["new"] for i in w))
    order = sorted(range(len(W)), key=lambda k: (-hit[k], k)); n = max(WEAK[0], min(WEAK[1], sum(1 for h in hit if h)))
    return sorted(order[:n])


def read_windows(asked):
    def read(d):
        got = {}
        for w in d["windows"]:
            k = _int(w.get("i"))
            if k not in asked: raise ValueError(f"window {k} was not asked")
            got[k] = [read_line(x) for x in w["lines"]]
            if not got[k]: raise ValueError(f"window {k} came back empty")
        return got
    return read


def put(lines, W, new, gone=(), mended=None):
    """The lines with windows replaced (new: {window index: lines}), facts that go left out and mended facts put in."""
    first = {W[k][0]: k for k in new}; skip = {i for k in new for i in W[k]}; out = []
    for i, l in enumerate(lines):
        if i in first: out += new[first[i]]
        elif i in skip or i in gone: continue
        else: out.append(dict(l, **(mended or {}).get(i, {})))
    return out


def read_reader(d):
    """A reader's answer (Job 82: wants, lost with its why, the rule as understood and the lines that break it; an answer without them is read as before)."""
    w = {_int(x.get("i")): dict({k: bool(x.get(k)) for k in ("laughed", "felt", "wants", "bored", "lost")}, why=" ".join(str(x.get("why") or "").split())) for x in d["windows"]}
    f = {_int(x.get("line")): str(x.get("why") or "") for x in d.get("facts") or [] if x.get("wrong")}
    b = {_int(x.get("line")): " ".join(str(x.get("why") or "").split()) for x in d.get("breaks") or [] if isinstance(x, dict) and str(x.get("line", "")).strip() != ""}
    lv = d.get("leave")      # K2 A: the whole film: where he would stop, the same beat again, why could that happen, what it is better without; an answer without them is read as before
    if lv is not None and not isinstance(lv, dict): raise ValueError("leave is not an object")
    for k in ("again", "why", "cut", "thumb", "blast"):
        if not isinstance(d.get(k) or [], list): raise ValueError(f"{k} is not a list")
    thumb = {_int(x["line"]): " ".join(str(x.get("why") or "").split()[:6]) for x in d.get("thumb") or [] if isinstance(x, dict) and str(x.get("line", "")).strip() != ""}      # NO_DEAD_SECOND (27 Dec 2026): where the thumb moves, line by line; the why is at most six words
    blast = {}
    for x in d.get("blast") or []:
        if not isinstance(x, dict) or str(x.get("line", "")).strip() == "": continue
        what = (" ".join(str(x.get("what") or "").split()) or "").lower().split()[0] if str(x.get("what") or "").split() else ""
        if what in BLAST_WORDS: blast[_int(x["line"])] = what      # every line that hits him, with its one word; a word outside the list hits nothing by code
    again = [[_int(x["first"]), _int(x["last"])] for x in d.get("again") or []]
    if any(a > z for a, z in again): raise ValueError("a stretch of the same beat ends before it begins")
    st = d.get("story") if isinstance(d.get("story"), dict) else {}
    story = {k: (st[k] is True or str(st[k]).strip().lower() == "yes") for k in STORY_KEYS if k in st}      # 27 Dec: the story questions; an answer without them is read as before
    return {"windows": w, "wrong": f, "rule": " ".join(str(d.get("rule") or "").split()), "breaks": b, "leave": None if (lv or {}).get("line") in (None, "") else {"line": _int(lv["line"]), "why": " ".join(str(lv.get("why") or "").split())},
            "again": again, "asked": {_int(x["line"]): " ".join(str(x.get("why") or "").split()) for x in d.get("why") or []}, "cut": [_int(x) for x in d.get("cut") or []], "story": story,
            "pulse": _nums(d.get("pulse"), 10), "him": _nums(d.get("him")), "want": _nums(d.get("want")), "nonsense": _nums(d.get("nonsense")), "aura": _nums(d.get("aura")),
            "thumb": thumb, "blast": blast, "thumb_given": "thumb" in d, "blast_given": "blast" in d}      # 27 Dec 2026: the test viewer's fields, per window for the readers; an older answer reads as before; him is read only for those older answers, never asked any more; thumb and blast (NO_DEAD_SECOND) likewise read as empty where an older answer has neither


def _dull(x):
    """Job 82: a reader's window that wants mending: lost (it counts as bored), or bored without wanting to know what comes next (a window with "wants" alone is good)."""
    return bool(x.get("lost")) or (bool(x.get("bored")) and not x.get("wants"))


def _no_blast_gaps(lines, blasts):
    """By code from the clock before the voice (times(estimate(lines))): every stretch of lines with no blast in it, as {"first", "last", "s", "t0"} on the lines between two blasts (or the film's ends), the longest such stretch's seconds, and the stretches over their limit (BLAST_GAP_S seconds, FIRST_DEAD_LIMIT_S in the first FIRST_DEAD_S seconds): the dead stretches."""
    T, end = times(estimate(lines)); n = len(lines); keep = sorted({i for i in blasts or () if 0 <= _int(i) < n}); gaps = []
    prev, prev_t = -1, 0.0
    for b in keep + [n]:
        t1 = T[b][0] if b < n else end
        if prev + 1 <= b - 1: gaps.append({"first": prev + 1, "last": b - 1, "s": round(t1 - prev_t, 1), "t0": round(prev_t, 1)})
        if b < n: prev_t = T[b][1]
        prev = b
    dead = [g for g in gaps if g["s"] > (FIRST_DEAD_LIMIT_S if g["t0"] < FIRST_DEAD_S else _blast_gap_s())]
    return dead, (max((g["s"] for g in gaps), default=0.0)), gaps


def _thumb_weak(lines, got):
    """(lines both readers' thumbs move on, lines one reader's thumb moves on, their whys) for thumb lines before the last tenth of the film, by the clock before the voice."""
    T, end = times(estimate(lines)); n = len(lines); cutoff = 0.9 * end
    per = [{_int(i): str(w or "") for i, w in (g.get("thumb") or {}).items() if 0 <= _int(i) < n and T[_int(i)][0] < cutoff} for g in got]
    both = set.intersection(*[set(p) for p in per]) if per else set(); union = set.union(*[set(p) for p in per]) if per else set()
    why = {i: list(dict.fromkeys(p[i] for p in per if i in p and p[i])) for i in union}
    return sorted(both), sorted(union - both), why


def _same_note_weak(got):
    """[(line, what)] of the third (and each next) of three blasts in a row of the same what, on lines every reader named with that same what."""
    per = [g.get("blast") or {} for g in got]; common = set.intersection(*[set(p) for p in per]) if per else set()
    seq = [(i, per[0][i]) for i in sorted(common) if all(p.get(i) == per[0].get(i) for p in per)]
    return [(seq[j][0], seq[j][1]) for j in range(2, len(seq)) if seq[j][1] == seq[j - 1][1] == seq[j - 2][1]]


def _read_thumb_check(asked):
    def read(d):
        pairs = d.get("pairs") if isinstance(d, dict) else None
        if not isinstance(pairs, list): raise ValueError("pairs is not a list")
        out = {}
        for x in pairs:
            if isinstance(x, dict) and _int(x.get("i")) in asked:
                h = str(x.get("holds") or "").strip().lower(); out[_int(x["i"])] = h.upper() if h in ("a", "b") else "same" if h == "same" else "same"
        return out
    return read


def _prompt(*parts): return "\n\n".join(p for p in parts if p)


ROOM = """You write the words of a story film of %s to %s minutes, %s
THE LAW of these films follows. Every point of it is a rule for you, above all the section THE ARC AND THE ENDS."""
SPINE = """STEP: THE SPINE. Find in the idea the ONE great moment nobody forgets; every scene drives to it. Answer ONLY with this JSON:
{"want": "what the hero wants", "secret": "what he hides, from whom", "rule": "the ONE rule of the power, one sentence",
 "bill": "what the power's own logic takes from the hero", "reasons": {"funny": "the first reason", "true": "the later, deeper one"},
 "scenes": [{"what": "one or two sentences", "join": "BUT or SO (first: empty)", "has": {"name": "what he has after the scene"}, "s": seconds, 15 to 50,
  "seen": "what its picture shows", "clash": "from scene 3 on: two things he started that collide"}],
 "planted": [{"id": "one word", "plant": scene number, "pay": later scene number}],
 "first": "the first picture", "last": "it again, one thing changed",
 "first_again": "what it shows, back in the middle, we could not know before",
 "gives_up": {"what": "what he loses for good, at most 12 words, with its number", "kind": "%(losses)s", "scene": its scene, "gets": "the person he gets instead"},
 "choice": {"could": "what would give him everything", "instead": "what he does", "own": "why the loss is his own"},
 "ways_out": [{"way": "how a viewer gets round the rule", "shut": "the picture that shuts it", "at": its second, at most 50}],
 "people": [{"name": "the hero first", "want": "what he wants", "habit": "one funny habit", "voice": "%(voices)s", "sex": "he or she", "age": a number, "i": true if the I, "moves": scene where it comes back and moves us,
  only where needed, else left out: "huge": true for a being far larger than a human, "ear": "the name as it is said aloud, where an English voice would say it wrong (Oh-ROO-zye)"}],
 "carries": [{"bit": "what bit the hero in the first half", "bit_scene": its scene, "scene": one in the last quarter where it carries him}],
 "uses": [{"wish": "at most 12 words", "does": "what he does", "result": "SEEN at once", "scene": its scene, "place": "one word", "seen_by": "one|few|crowd|city"}],
 "send_on": {"line": "THE SEND-ON MOMENT: its one line, as said, at most 16 words", "who": "who does what then", "why": "why one sends it on", "answers": "what a friend types that this line answers, at most 12 words"},
 "mirror": "whom we all know, by a habit one sees, at most 14 words, no name",
 "carrier": "ONE plain word: a thing one can draw that carries the idea",
 "dare": {"claim": "at most 14 words, bold, true in the film, a viewer would argue", "ask": "at most 14 words, asks the viewer about himself; it names nobody of the film, nor does the claim", "a": "one answer, at most 25 letters", "b": "the other", "for": "why a, as seen in the first half, never how it ends", "against": "why b, the same way"},
 "desc_hook": ["one", "two"]}
9 to 20 scenes; each changes who has what; 3 to 4 people, everyone who speaks among them; 2 or 3 ways out; at least 3 carries.
The first deed of the power, or the first impossible event without a power, is done by second 5; no line before it may explain, except who he is. Right (two lines): "the god's eyes are open", "the god's first deed is done". Wrong (two lines): "the rule is ...", "what happened before ...".
6 to 12 uses: each grants an everyday wish the viewer has had, seen within five seconds, bigger than the last, before more people, the first by second 5; never a thing a phone call could settle.
A use, made up: a pencil draws a boat, it floats.
FRIEND TO FRIEND, never an advert. For one day he hears what people think: mirror "You know who says 'I'm fine' with both fists shut."; answers "All good, don't worry" (line "Third time today."); dare, splits friends, both sides cost: ask "Would you switch it off again?", a "leave it on", b "switch it off", for "One of them meant every kind word.", against "Only one did." / A way out, made up: "I'll wear headphones"; at 40 s he hears his own name.
Only if the idea shuts all into one place: "one_place": true, "one_place_why": "the reason".""" % {"voices": "|".join(VOICE_KEYS), "losses": "|".join(LOSSES)}
PLOT_WORDS = (("6 to 12 uses: each grants an everyday wish the viewer has had, seen within five seconds, bigger than the last, before more people, the first by second 5; never a thing a phone call could settle.",
               "6 to 12 uses: each grants a wish the viewer really has, at a size nobody has ever seen, against something that should win; its result is seen at once, each is bigger than the last and before more people, the first is done by second 5; never a household chore, never a thing a phone call could settle."),
              ("A use, made up: a pencil draws a boat, it floats.", "A use, made up: the flood stands at the last street; he says one word, and a mountain rises under the whole town."),
              ('"seen": "what its picture shows"', '"seen": "what its picture shows, at its greatest"'))      # RULES 42
STRANGER = """You are a stranger. You know nothing of this story but the scenes below. Answer ONLY with this JSON:
{"retell": "the story told back in five sentences", "rule": "the one rule of the power, as you understood it", "loss": "what the hero loses, as you understood it",
 "leave": the number of the scene where you would stop listening (0 = nowhere), "next": "what you must know next to stay", "back": true if at the end the hero has back what he gave up}"""
STRANGER_POWER = TEST_VIEWER + "\n" + STRANGER + """
Four more fields in that same JSON: "pulse": one number 0 to 10 for every scene, in scene order, "want": [the scene numbers in which you would want to do exactly that yourself], "nonsense": [the scene numbers that make no sense by the film's own rule or in which nobody is beaten], "aura": [the scene numbers in which he begs, strains, jokes or explains without need]."""      # 27 Dec 2026: for a power film the strangers answer as the test viewer, in the same calls
SIDE_ASK = """
One more field in that same JSON, about THE DEAL below the scenes: "side": "A or B, whichever you would really take, then a colon and why, at most 8 words"."""      # 1 Jan 2027: asked only where the plot's dare has its two answers, in the same two calls
MEND = """STEP: THE MEND. Two strangers read only the scenes of the spine below. Mend ONLY what they named; change nothing else. Answer ONLY with the whole mended spine, the same JSON."""
PLOT_MEND = """STEP: THE MEND. Two strangers read only the scenes of the plot below. Mend what they named, there where it stands, as great as the best scenes around it; everything else stays as it is.
Answer ONLY with this JSON: {"scenes": [ONLY the scenes you change, each one whole and with its number "n"], and beside it, whole, every other field of the plot that changes with them}. Never write out a scene or a field that stays."""      # RULES 45: the whole plot written out again was longer than the reply may be (6,500 tokens of 6,100): it would have been cut off and the film held
GUESS = """You are a stranger. You know nothing of this story but the scenes below, and they end before the film does. Guess HOW IT ENDS, in one line, as a viewer who has seen only these scenes would. Answer ONLY with this JSON:
{"guess": "how it ends, one line", "sure": your sureness, 0 to 100}"""
GUESS_JUDGE = """Below are two guesses at how a story film ends, made from only its first scenes, and then the film's REAL last scenes. Say RIGHT OR WRONG for each guess, in the order given: right only if that guess is how the film really ends. Answer ONLY with this JSON:
{"right": [true or false, true or false]}"""
LINE_FORM = """THE FORM OF A LINE: {"say": "the words, plain and clear", "who": "hero for the hero's own spoken lines, empty for the narrator, else the name", "place": "one word", "new": true if something new happens,
  "seen": "what the picture shows while it is said, one sentence, at most 30 words, made of what we can show", "shown": "words on the carrier or a sign then",
  "make": "one sentence: what one sees, in which place, who does what (only where we cannot show it; at most five in a film)", "hold": seconds of silence after it, 0 to 1.5 (to 3 with a "moment"),
  "felt": "wonder|warm|suspense", "joke": 0 or the joke kind 1-6, "hurt": true if somebody is hurt or loses something, "fact": true for a fact of the real world, "source": "where it is written",
  "danger": true if somebody can be lost, "plant": "an id planted here", "pay": "an id paid here", "ask": true for the ONE question inside the story, "answer": true where the title's answer is given,
  "face": "calm|happy|laugh|surprised|sad|angry|scared|sly", "tone": "one word for the voice, or sings", "name": ["names said"],
  "strike": true where the idea STRIKES (the rule hits its maker, the count changes, the wish turns), "stake": true where what the hero wants or whom he may lose is seen, named or meant (never 30 s without)}
Give "seen" on every line; leave out any other field that is empty, false or 0. Give the marks of THE FILM'S TEN LAWS on their lines, as the law words them: "in_picture", "to_hero", "opening", "answer", "story_end", "sad", "climax", "moment", "find", "dare" ({"claim": one sentence, "ask": one question}), "power", "loss", "decides", "paid_from", "click", "more", "touch", "calm"."""      # K2 F: the one text of a line's form and its limits (read_line, counts), in every order that asks for lines
FIVE_LAWS = ("The narrator never repeats the question of the title. In a freeze one thing or being goes on moving. The loudest event of a scene hits alone, 0.5 to 0.8 s, before the next word. "
             "Nobody stands suddenly in a new place: half a second shows how he got there. A zoom into a thing is no deed.")      # RULES 10 (29 Dec 2026): for the writer and every shot planner
WORDS_ASK = """STEP: THE WORDS, act {act} of 3 (scenes {scenes} of the spine). About {n} words: the whole voice runs {s0} to {s1} seconds. Write the lines, each marked. Answer ONLY with this JSON:
{{"lines": [lines in THE FORM OF A LINE], "chapters": [{{"name": "a joke that never tells the end", "line": index of its first line in THIS act}}]}}
Half the jokes are only seen; a joke holds 0.5 s, a hurt 1 s.
When the idea strikes, never the same way twice running: the hero says it, somebody else does it, or we only see it; its result comes within one line.
In act 1 the first ten seconds are three steps of 2 to 4 s each: the impossible thing seen; the proof that it is so; a second question before the first one dies.
The first deed of the power, or the first impossible event without a power, is done by second 5; no line before it may explain (what the rule is, what happened before), except who he is: a line may say who he is before the first deed. PLAIN: while the first deed happens, one plain line says who is in danger and what he is to the hero; this is no explanation. By second 15 one sentence a ten year old can repeat says the RULE. By second 45 one sentence says what is coming and why the power may not be enough. A line says one plain thing; no 'it', 'that', 'there' whose meaning stands in another line; no riddle where a fact is needed. One touch of the viewer's own day: one line only, within the first 45 seconds and after the first deed. A calm moment inside a fight stands only with the danger already in the picture behind it. A word, a power or a sound that does something flies, hits or bends something in the picture; never only said.
""" + FIVE_LAWS + """
A film MAY have one count that is SEEN running to its end, standing in the world, falling back at least once.
The power is at work in the first sentence, "What if" starts by second 2.5, and the second person (where the story has one) does something by second 2.
The hero speaks aloud by 10 s, a second voice by 35 s; never 40 s with the narrator alone.
Move on by about 50 s; 12 to 20 places in a film of ten minutes (counted on 23 films, 27 Dec 2026).
Mark "still": true on the lines of the great choice and of one still scene (two runs at most, up to 60 s and 40 s): no joke is asked there.
Joke kinds: 1 a giant answer to a tiny wish; 2 a flat word after a big build-up; 3 people praise or curse the hero to the face without knowing it was the hero; 4 an earlier joke returns, changed;
5 two things the hero started run into each other; 6 somebody who never speaks does it alone, only seen. Use at least four kinds, none over 40 per cent of the jokes. The same joke comes at most twice; a third time only with a new turn.
8 to 12 chapters in the whole film. The film ends at most 2.5 s after the line that answers its last question: nothing follows but the question to the viewer (point 33), and never a word about another film.
""" + LINE_FORM.replace("{", "{{").replace("}", "}}")
END_ASK = 'After the line with "answer": true write the last line of the film, the question to the viewer, shaped {"say": "The lighthouse or the ferry?", "ask": true}: two sides this film has shown; and after the last "out" give two payoffs or more "paid_from": the id of a "plant" of the first half.'      # point 33: told to the last act alone
WEAK_ASK = """STEP: THE WEAK WINDOWS. Below are the windows of 20 seconds that are weakest by the counts (faults, no joke, nothing new). Write each again: same length, same place, same plants and pays, stronger.
First ask which thing already running could get in the way here: a clash is better than a better sentence.
Answer ONLY with this JSON: {"windows": [{"i": window number, "lines": [lines in THE FORM OF A LINE]}]}
""" + LINE_FORM
STORY_QS = ("Would a stranger tell a friend about this idea?", "Does the wish thrill at once, so nobody can say \"so what?\"?",
            "Is it never mundane?", "Is it relatable, about a thing everybody knows?",
            "Does the viewer carry the dream on after the film, thinking what he would do?",
            "Is something high at stake that can be lost for good?", "Does the end give more than the title promised?",
            "Is it mostly empowering, and never mostly hurting?", "Is one thing hidden in the pictures that the last line sends the viewer back for?")
STORY_KEYS = ("friend", "thrill", "mundane", "relatable", "dream", "stakes", "more", "empowering", "hidden")      # 27 Dec: the story rules of LONG_LAW as questions, one question a rule, for both readers
def _story_ask(who):
    return f"THE STORY QUESTIONS ({who}): answer yes or no to each: " + "; ".join(f"{k} = {q}" for k, q in zip(STORY_KEYS, STORY_QS))
READER_OFF = """You read a story film's words, window by window (20 seconds each). For each window say honestly whether you laughed, felt something, want to know what comes next, were bored, or were lost (did not follow: say why). Doubt every fact.
Then: does any step break the ONE rule as you understood it, and where?
Then the whole film: the line where you would most likely stop, and why; stretches where the same beat comes again, a joke of one kind that comes a third time without a new turn among them (a stranger leaves there); lines where you asked how that could happen; windows the film is better without.
""" + _story_ask("for the whole film") + """
Answer ONLY with this JSON: {"windows": [{"i": window number, "laughed": true/false, "felt": true/false, "wants": true/false, "bored": true/false, "lost": true/false, "why": "why you were lost, else empty"}],
 "facts": [{"line": line number, "wrong": true/false, "why": ""}], "rule": "the ONE rule as you understood it", "breaks": [{"line": line number, "why": "how it breaks the rule"}],
 "leave": {"line": line number or null, "why": ""}, "again": [{"first": line number, "last": line number}], "why": [{"line": line number, "why": "what you asked"}], "cut": [window numbers],
 "story": {""" + ", ".join(f'"{k}": "yes"' for k in STORY_KEYS) + """}}"""
THUMB_ASK = """
Two more fields in that same JSON, line by line: "thumb": [{"line": line number, "why": "at most six words"}] = every line at which your interest falls and your thumb would move, honest, even if only for a second; "blast": [{"line": line number, "what": one word of: danger, laugh, shock, win, want, touch, riddle, awe}] = every line that hits you."""      # NO_DEAD_SECOND (27 Dec 2026): the two new fields, in the same JSON, in both orders; an answer without them reads as before
READER = READER_OFF + THUMB_ASK
_POWER_FIELDS = """
Four more fields in that same JSON: "pulse": one number 0 to 10 for every window, in window order, "want": [the window numbers in which you would want to do exactly that yourself], "nonsense": [the window numbers that make no sense by the film's own rule or in which nobody is beaten], "aura": [the window numbers in which he begs, strains, jokes or explains without need]."""      # 27 Dec 2026: for a power film the readers answer as the test viewer, in the same calls
READER_POWER_OFF = TEST_VIEWER + "\n" + READER_OFF + _POWER_FIELDS
READER_POWER = TEST_VIEWER + "\n" + READER + _POWER_FIELDS
BORED_OFF = """STEP: THE BORED WINDOWS. The readers were bored, lost, puzzled or would leave in the windows below, and called the facts below wrong; what they named is below. Write those windows again, and mend each wrong fact or say it goes.
First ask which thing already running could get in the way here: a clash is better than a better sentence.
Answer ONLY with this JSON: {"windows": [{"i": window number, "lines": [lines in THE FORM OF A LINE]}], "facts": [{"line": line number, "say": "the mended line, or empty: it goes", "source": ""}]}
""" + LINE_FORM
BORED_SENTENCES = "A stretch is never filled: cut what is not needed, or let the thing already hunting him arrive now. What hits must grow out of this story and cost or give somebody something; a louder word, a new danger from nowhere or a joke stuck on is worse than silence. Silence that is waited for with fear is a hit, too."      # NO_DEAD_SECOND (27 Dec 2026): the mend's order for a dead stretch
BORED = BORED_OFF.replace("Answer ONLY with this JSON:", BORED_SENTENCES + "\nAnswer ONLY with this JSON:", 1)
THUMB_CHECK = """STEP: THE THUMB CHECK. Below, in each window, A and B are two versions of the same window, in no order, with the window before and after them as they stand. Say which version holds you better: the letter of that version, or "same" when neither holds you better. Answer ONLY with this JSON: {"pairs": [{"i": window number, "holds": "A"|"B"|"same"}]}"""      # NO_DEAD_SECOND (27 Dec 2026): one cheap ask of the second reader after the mend; no hint which letter is new


LOOK = {False: "a quick drawn comic: a narrator and a few voices, pictures drawn once and moved by code.",
        True: "played on a small stage by jointed people who DO things: the camera stands still, and what happens is a deed that is seen, never a drawn picture. A narrator and a few voices."}


PAINTED_LOOK = "painted: every picture is painted for this film and shows the deed at its greatest, in any place and at any size; the figures act and the camera moves. One narrator tells it, and a few figures speak a few lines."
PLOT_ROOM = "You make the story of a film of %s to %s minutes, " + PAINTED_LOOK


def painted_told():
    """RULES 42: is the next film painted and told (cells PAINTED_ON and TELLING_ON)? Then nothing of our small stage binds its writers: no fixed cast, no list of props, no camera that stands still."""
    from whatifs import telling as TL
    from whatifs.core import S
    return bool(S("PAINTED_ON", bool)) and TL.on()


def plot_law(own=False):
    """own (K26) = for a film that is no power film and no wish: without its talk of size, which its kind's lines say better."""
    from whatifs import storyshort as SS
    t = SS._file("crafts/PLOT.md")
    return re.sub(r"(?m)^1\. SIZE\..*$", "1. Each deed goes further and costs more than the last.", re.sub(r" Every picture is painted.*", "", t, count=1)) if own else t


def plot_step(text):
    """The spine's order for a painted film: the same JSON, its three small sentences made as big as the pictures can be."""
    for old, new in PLOT_WORDS:
        text = text.replace(old, new)
    return text


KIND_CUT = (' "uses": [', "6 to 12 uses:", "A use, made up:")      # the lines of SPINE that hold only for a power
KIND_WORDS = (("the ONE rule of the power", "the ONE rule"), ("what the power's own logic takes from the hero", "what it takes from the hero"))


def kind_step(text):
    """The spine's order for a film that is no power film and no wish (K26): without the uses and the power's words."""
    out = [("The first impossible event is done by second 5; no line before it explains anything, except who he is." if l.startswith("The first deed of the power") else l) for l in text.splitlines() if not l.startswith(KIND_CUT)]
    text = "\n".join(out)
    for old, new in KIND_WORDS:
        text = text.replace(old, new)
    return text


SUB_ASK = ('Two small lines at the end of the spine JSON, each 3 to 7 words with the word Subscribe, never please, like or share: "sub_joke", said to the viewer by the hero in the sense of this story\'s own impossible rule, for the moment right after the first big laugh or payoff between 12 and 40 per cent of the film, to be written large over it; '
           'and "sub_ask", about this story\'s own thing or person, to be written small over the last picture, which answers the sub_joke with what the film has taught. Made up, for a rule "whatever he draws comes true": "Subscribe. I already drew you doing it." and at the end "Subscribe. Draw it yourself."')      # 31 Dec 2026 (C1-1): beside the spine, as desc_hook is; Job 116: the joke and its answer in the same call


SEND_ASK = ('One more line in the spine JSON: "send_line", 6 to 13 words that begin "Send this to the one who" or "Send this to your ...": the ONE person this story would start an argument with, named by what they would do in this story, never by name. '
            'Plain and concrete, never please, like, share or tag, never a crowd. Made up, for a rule "whatever he draws comes true": "Send this to the one who would draw money first". When no honest such line fits, leave it out.')


def desc_ask(film=None):
    return re.sub(r"; the uses begin by .*?three scenes in a row without one", "", DESC_ASK) if TK.own_plot(film) else DESC_ASK


def _film_of(purse, d):
    """Where this film's kind stands: the purse's (the teller named it), else the idea's or the spine's own."""
    f = getattr(purse, "film", None)
    return f if TK.of(f) else d


def _plot_system(step_text, power=None, card="", film=None):
    """The order for the plot and its one mend (RULES 42; the film the pipeline made alone, 29 Dec 2026, spent eight scenes on small jokes with small things: its writer had read of a small stage, a list of props and everyday wishes, and never the law its readers judge by).
    power None = not said yet: the law of a power film is read all the same, for the case that it is one."""
    if not painted_told(): return _system(step_text, power=power is True, card=card)
    from whatifs import telling as TL
    a, b = seconds(); own = TK.own_plot(film); mine = TK.plot_lines(film, not step_text.startswith("STEP: THE MEND")); pw = power_law().strip() if power_on() and power is not False and not own and TK.takes_power_law(film) else ""
    if pw and power is None: pw = "IF THE WISH IS A POWER over people, things, time, nature or luck, this holds too, and two readers judge the plot by it:\n" + pw
    return _prompt(PLOT_ROOM % (f"{a / 60:g}", f"{b / 60:g}"), TL.law(), plot_law(bool(own)).strip(), pw, mine, card, kind_step(step_text) if own else plot_step(step_text), ONLY_JSON)


def room():
    a, b = seconds(); on = stage()
    if painted_told(): return ROOM % (f"{a / 60:g}", f"{b / 60:g}", PAINTED_LOOK)
    text = ROOM % (f"{a / 60:g}", f"{b / 60:g}", LOOK[on])
    return text + "\n" + cast_order() if on else text


def cast_order():
    from whatifs import stagerows as SR
    return ("THE CAST: these are the only people of the film who have a name and a voice. The first of the spine's people is \"hero\"; anybody else passing by has no name and never speaks.\n"
            + "\n".join(f"{n}: {t}" for n, t in SR.CAST_TEXT.items()))


def _in_cast(name):
    """A film of our own stage has no person outside its cast."""
    from whatifs import stagerows as SR
    if name and stage() and not painted_told() and not SR.in_cast(name): raise ValueError(f"'{name}' is not of the cast: {', '.join(SR.CAST_TEXT)}")


# what only our small stage can or cannot show, and what a painted film's order says instead: the stage is not there
STAGE_LIMITS = ((', made of what we can show. At most five moments of a film may need something we do not own: such a line carries "make": "one sentence: what one sees, in which place, who does what".', ', at its greatest, in any place and at any size.'),
                (', made of what we can show", ', ', at its greatest, in any place and at any size", '),
                ('\n  "make": "one sentence: what one sees, in which place, who does what (only where we cannot show it; at most five in a film)", ', '\n  '),
                (", and only places that can be drawn.", ", and may play in any place and at any size."))


def as_painted(text):
    """An order of a painted film loses every limit of the small stage; a stage film's order is unchanged."""
    if not painted_told(): return text
    for old, new in STAGE_LIMITS: text = text.replace(old, new)
    return text


def _system(step_text, power=False, card=""):
    from whatifs import filmlaws as FL, saidseen as SSD
    if not FL.click_kept_on(): step_text = str(step_text).replace(', "click", "more"', "")
    return as_painted(_prompt(room(), law_for(power), card, SSD.showable_text() if SSD.on() and stage() and not painted_told() else "", step_text, ONLY_JSON))      # SAID IS SEEN: a stage film's writer is told what the stage can show, by code from the stage itself; 27 Dec 2026: a power film's writer gets POWER_LAW (law_for), a plain film's order is unchanged; the world's card stands after the law while WORLDS_ON


def _heard_seen(l):
    """A line as a reader meets it (Job 82): what is said, what is seen meanwhile, the words standing on the carrier or a sign."""
    return l["say"] + (f" [seen: {l['seen']}]" if l.get("seen") else "") + (f" [on it: {l['shown']}]" if l.get("shown") else "")


def promise_short(d, ep):
    """A story Short's promise as its writer may read it, "" = none. d = the order or the topic (title or premise, wish, pitch or told): asked once and kept on d, and never where a pitch or a told story stands."""
    if not isinstance(d, dict): return ""
    if not isinstance(d.get("promise"), dict) and not _stands(d):
        title, wish = str(d.get("title") or d.get("premise") or ""), str(d.get("wish") or d.get("premise") or d.get("say") or "")
        if title or wish:
            got = promise_for(title or wish, wish or title, ep, power=is_power(d) is True)
            if got: d["promise"] = got
    return promise_text(promise_fits(d.get("promise"), d))


def _shown_windows(lines, W, ks):
    return "WINDOWS:\n" + json.dumps([{"i": k, "lines": [lines[i] for i in W[k]]} for k in ks])


DESC_ASK = "desc_hook: two sentences to open the text under the film, 60 to 150 letters each: the situation and what can be lost; never how it ends, never the title."      # 27 Dec 2026: beside the spine, not in SPINE (its letters are capped)
SPINE_GOOD = " A spine stands when he gives up after the middle scene and no later scene holds the lost thing; the uses begin by scene 2, in 4 places or more, half of them seen by a crowd or a city, at most two seen by one, the widest audience again in the last third, no two wishes alike, never three scenes in a row without one; a stranger who reads only the scenes can tell the rule and the loss."
DESC_ASK += SPINE_GOOD      # Q1: with DESC_ASK it reaches the spine's writer and its mender
PIECES_ASK = ('\nIn the spine JSON also "pieces": the THREE little stories of the film, chosen NOW, before its scenes are ordered, each [{"scenes": [its first scene, its last scene], "who": "who it is about", "can": "what he can do",'
              ' "deed": "what he does", "turn": "what turns", "ends": "how it ends", "end_kind": "laugh|shock|reversal", "last_line": "its last line, at most 16 words, as it will be said"}]: each of 25 to 45 seconds of the film,'
              ' in the film\'s own scenes and order, none holding the film\'s end; no scene is added for them. And "hole": ONE way round the film\'s own rule that nobody in the film says, in one sentence.')      # Job 94 (c), (e)
PIECE_WORDS = ('THE LITTLE STORIES: the spine names them in "pieces". On the FIRST line and on the LAST line of each put "piece": its number (1, 2 or 3); its last line says its "last_line". '
               'They are lines of the film as it runs: nothing is added for them.')      # Job 94 (c)
PIECES_MOST, PIECE_LAST_WORDS = 3, 16
POWER_SPINE_ASK = '\nAlso "power": true if the wish is a power over people, things, time, nature or luck, else false.'      # 27 Dec 2026: asked only where the idea did not say it (an older row): the spine writer decides it then

def child_speaks(idea, spine):
    """What the storyteller is told when a child is in the story: our child's voice is made from a grown one and holds in short lines, and children talk so. "" = no child in sight."""
    from whatifs import comicfilm as CF
    small = any(CF.said_age(q) == "child" or q.get("child") is True for q in (spine or {}).get("people") or () if isinstance(q, dict)) or CF._CHILD.search(json.dumps({k: (idea or {}).get(k) for k in ("title", "told", "promise", "hero", "who")}))
    return "A CHILD WHO SPEAKS: at most eight words at a time, plain and a little sideways, as children talk; never a speech, never a wise saying." if small else ""


def spine_step(idea, purse, ask, book, lost=(), k=1, others=()):
    from whatifs import telling as TL
    given = str(idea.get("told_now") or "") or TL.ready(idea)      # RULES 83, 84: the story is told already: this step writes down ITS plot and invents none
    pitch = "" if given else " ".join(str(idea.get("pitch") or "").split())
    if len(pitch) > PITCH_MOST:
        if not STANDS: raise Held(f"the idea's pitch has {len(pitch)} letters, over {PITCH_MOST}")
        from whatifs.core import log
        log(f"comic writing: the idea's pitch has {len(pitch)} letters: cut to {PITCH_MOST}", "WARN", getattr(purse, "ep", None)); pitch = pitch[:PITCH_MOST].rsplit(" ", 1)[0]      # JOB K17 C: a length is mended in code
    own = " ".join(str(idea.get("own") or "").split()) if TK.one() else ""
    more = (f"\nwhat he says to himself (the dare and the send-on moment touch THIS): {own}" if own else "") + (f"\npitch (THE PITCH: its power, its catch, its price and what sticks stay as they are; all else is yours): {pitch}" if pitch else "") + (f"\nwhat our last films lost, the newest first: {', '.join(lost)}. Never the kind of the first one." if lost else "")
    bt = _hit_teaches(idea)
    if bt:
        more = (more + "\n\n" + bt) if more else "\n\n" + bt
    if not given and (weak := TK.deepen(idea)): more += "\n\n" + weak
    if given: more += "\n\nTHE STORY IS ALREADY TOLD AND ITS WORDS ARE FINAL. Write down ITS plot in the form asked: its people, its rule, its deeds in their order, its greatest moment, its end. Invent nothing, change nothing, leave nothing great out.\nTHE STORY\n" + given
    if others: more += "\n\nTHESE ARE WRITTEN ALREADY. Take the idea another way: other clashes, other ways out, another greatest moment.\n" + "\n\n".join(tell(o) for o in others)
    from whatifs.core import S
    send = send_on_asked(purse, book)
    said = is_power(idea) if power_on() else None      # 27 Dec 2026: said once by the idea step; None (an older row) = the spine writer decides it, asked for in this order
    if said is None and power_on() and str(idea.get("form") or "") == "power":
        try:
            from whatifs import worlds as _W
            if _W.on(): said = True
        except Exception: pass
    film = _film_of(purse, idea)
    step = SPINE + (POWER_SPINE_ASK if said is None and power_on() and not (painted_told() and TK.own_plot(film)) else "")
    from whatifs import samestory as SAME
    if SAME.on(): step += SAME.ASK      # K80: how the film runs, one short field of this same answer
    promised = promise_text(promise_step(idea, purse, ask, book)) if promise_on() and not given else ""      # 27 Dec 2026: THE PROMISE, THEN WIDE, before any plot and in both plots' orders; off or skipped = this order unchanged
    card = ""
    try:
        from whatifs import worlds as _W
        if _W.on(): card = _W.card_text_of(idea)
    except Exception: card = ""
    same = bool(given or idea.get("goes_on"))      # a Part 2 keeps its hero: he is written down, no other one is asked for
    heroes = [] if same else _hero_history(getattr(purse, "ep", ""))
    hero_prompt = HERO_SHAPE if same else _hero_ask(heroes)      # a told story's hero is written down too: the next films must differ from him
    base_prompt = _prompt(f"THE IDEA\ntitle: {idea['title']}\nwish: {idea['wish']}{more}", promised, learned(idea.get("trial_lessons")), desc_ask(film) if painted_told() else DESC_ASK, SUB_ASK, SEND_ASK if S("SEND_LINE_ON", bool) else "", hero_prompt, PIECES_ASK.strip())      # Job 94 (c), (e): beside the spine, as DESC_ASK, so its fixed order stays
    system = _plot_system(step, power=said, card=card, film=film)
    def read(d):
        has_hk = isinstance(d, dict) and "hero_kind" in d
        try: return _read_new_plot(d, last=(list(lost) + [""])[0], title=idea.get("title") or "", power=said)
        except ValueError as e:
            if has_hk and "hero_kind" in str(e):
                hk = d.get("hero_kind")
                d2 = {k: v for k, v in d.items() if k != "hero_kind"}
                out = _read_new_plot(d2, last=(list(lost) + [""])[0], title=idea.get("title") or "", power=said)
                out["hero_kind"] = hk
                return out
            raise
    def make():
        out = ask_read(purse, ask, "spine", system, base_prompt, read)
        faults = [] if given else _hero_kind_faults(out.get("hero_kind"), heroes)
        if send and not DIR.moment(out): faults = list(faults) + [NO_MOMENT]      # V1: a plot without its send-on moment is asked once more
        if faults:
            from whatifs.core import log
            try:
                at = getattr(purse, "at", None)
                if at: purse.at = (at[0], at[1] + "_hero")      # its own order: never the first answer read again
                try: again = ask_read(purse, ask, "spine", system, base_prompt + "\nMEND THIS ONE THING: " + "; ".join(faults), read)
                finally:
                    if at: purse.at = at
                if again is not None:
                    out = again
                    left = _hero_kind_faults(out.get("hero_kind"), heroes)
                    if left: log(f"comic writing: hero_kind still breaks after one mend: {left[0][:160]}", "WARN", getattr(purse, "ep", None))
            except Exception as e:
                if not isinstance(e, (Held, Away)): raise
                log(f"comic writing: hero_kind mend could not be asked ({str(e)[:120]}); the spine goes on", "WARN", getattr(purse, "ep", None))
        return out
    out = book.get("spine" if k == 1 else f"spine_{k}", purse, make)
    if send and not DIR.moment(out): raise Held(NO_PLOT)      # ... then the next plot is taken (best, second_plot)
    return out


def guess_cut(spine):
    """The counted place where the guessing stops: the scenes up to about two thirds of the film, so the cut never falls inside the climax at the end."""
    n = len(spine["scenes"]); return max(1, min(n - 1, round(2 * n / 3)))


def read_guess(d):
    return {"guess": _text(d.get("guess"), "guess"), "sure": max(0, min(100, _int(d.get("sure"))))}


def read_right(d):
    r = d.get("right") if isinstance(d, dict) else None
    if not isinstance(r, list) or len(r) != 2: raise ValueError("right is not two answers")
    return [x is True or str(x).strip().lower() in ("true", "yes", "1") for x in r]


def _no_guess(): return {"guesses": [], "right": [], "n": 0}


def guess_on():
    from whatifs.core import S
    return S("ENDING_GUESS_ON", bool)


def guess_step(spine, purse, ask, book):
    """27 Dec 2026: THE GUESS. Each stranger (the strangers' own roles, the same purse road and Book, so a resumed film pays nothing twice) sees only the first scenes up to guess_cut and guesses the ending; one of them, given the guesses and the real last scenes, says which were right: {"guesses": [...], "right": [bool, bool], "n": how many}. A reply that cannot be read, or no money for the step, is nobody guessed (one log line): this step never holds or stops a film (an order out at half price still passes up, to be read at the next visit)."""
    from whatifs.core import log
    scenes = tell(spine).splitlines(); k = guess_cut(spine)
    def skipped(e):
        log(f"comic writing: ending guess skipped, nobody guessed ({str(e)[:120]})", "WARN", getattr(purse, "ep", None)); return []
    def guesses():
        try: return [ask_read(purse, ask, "guess", GUESS, "THE SCENES\n" + "\n".join(scenes[:k]), read_guess, role=r) for r in ROLE["guess"]]
        except (Held, Away) as e: return skipped(e)
    got = book.get("guess", purse, guesses)
    if not got: return _no_guess()
    def right():
        try: return ask_read(purse, ask, "guess", GUESS_JUDGE, _prompt("THE GUESSES\n" + "\n".join(g["guess"] for g in got), "THE REAL LAST SCENES\n" + "\n".join(scenes[k:])), read_right, role=ROLE["guess"][0])
        except (Held, Away) as e: skipped(e); return [False, False]
    judged = book.get("guess_right", purse, right)
    return {"guesses": got, "right": judged, "n": sum(1 for x in judged if x)}


def guess_notes(guessed):
    """The note a guessed ending leaves for the mend that is there already (no further paid step): [] = nothing guessed. Both right is the strong note, one right the same note softer."""
    right = [bool(x) for x in (guessed or {}).get("right") or []]; said = [str((g or {}).get("guess") or "").strip() for g in (guessed or {}).get("guesses") or []]
    hits = [g for g, ok in zip(said, right) if ok and g]
    if not hits: return []
    quoted = ", ".join(f'"{g}"' for g in dict.fromkeys(hits))
    lead = "both strangers guessed the ending:" if len(hits) == 2 else "one stranger guessed the ending:"
    return [f"{lead} {quoted} - let this be TRIED in full at about two thirds and FAIL, for a reason planted in the first minute; then comes the end he did not see, by the same one rule, bigger and more dangerous, the hero's own idea, in deeds."]


def send_on_asked(purse, book):
    """V1: is a plot without its send-on moment refused? A paper whose plot was written before the moment was asked for goes on as it is."""
    return book.get("send_law", purse, lambda: not book.has("spine"))


def strangers_step(spine, purse, ask, book, key):
    from whatifs import tellkind as TK
    system = TK.at_head(STRANGER_POWER if _power_film(spine) else STRANGER, spine, _power_film(spine), be=True, was=TEST_VIEWER if _power_film(spine) else "You are a stranger. ")      # 27 Dec 2026: a power film's strangers are the test viewer, in the same two calls
    deal = _deal(spine); scenes = "THE SCENES\n" + tell(spine)
    if deal.get("a"): system += SIDE_ASK; scenes += f"\n\nTHE DEAL\n{deal['claim']} {deal['ask']}\nA: {deal['a']}\nB: {deal['b']}"
    return book.get(key, purse, lambda: [ask_read(purse, ask, "strangers", system, scenes, read_stranger, role=r) for r in ROLE["strangers"]])


def second_look(spine, purse, ask, book, ep):
    """K84: the strangers' second look on a told road whose teller is not given the plot's open questions: asked only as the telling's mend is bought, and what it noted is that mend's. [] = nothing, or a fault (it holds no film)."""
    from whatifs import badrule as BR, models as M
    from whatifs.core import log, scrub
    try:
        two = strangers_step(spine, purse, ask, book, "strangers2"); still = agree(spine, two)
        book.get("judged_strangers", purse, lambda: BR.judged("strangers:same", bool(still), f"{ep}: {still[:1]}") or True)
        return stumbled(spine, two) + [f"Two readers did not take the same thing from it: {x}" for x in still]
    except (Away, M.BatchLater): raise      # an order that is out is paid: the mend waits for its answer
    except Exception as e:
        log(f"comic writing: the strangers' second look gave nothing ({scrub(e)[:80]}): the mend goes on without it", "WARN", ep)
        return []


def _deal(spine): return FL.deal_of(spine.get("dare"), FL.people_names(spine))


def _keep_travel(out, spine):
    """A mend that forgets the words that travel does not lose them: each goes along while what it belongs to stands."""
    if spine.get("mirror") and not out.get("mirror"): out["mirror"] = spine["mirror"]
    for key, same, more in (("send_on", ("line",), ("answers",)), ("dare", ("claim", "ask"), ("a", "b", "for", "against"))):
        old, new = spine.get(key), out.get(key)
        if isinstance(old, dict) and isinstance(new, dict) and all(old.get(k) == new.get(k) for k in same): out[key] = dict({k: old[k] for k in more if old.get(k)}, **new)
    return out


def _laid_on(spine, d):
    """The plot with its mend laid on: the scenes that carry a number take the place of the old ones, any other field is taken as it comes; a reply that gives the whole plot is the plot."""
    import copy
    if not isinstance(d, dict): raise ValueError("the mend is not one JSON object")
    spine = {k: v for k, v in spine.items() if k != "run"}      # K96: how it runs is said by the mend: the old words may name the place, turn and end it changed; none said = they are read off the mended plot (samestory.shape)
    new = d.get("scenes") if isinstance(d.get("scenes"), list) else []
    if new and all(isinstance(s, dict) and "n" not in s for s in new):      # a whole plot, or scenes nobody can place (RULES 51: seven scenes without a number once would have wiped out the other seven)
        if len(new) >= max(STORY_LEAST[0], 0.75 * len(spine.get("scenes") or [])): return dict(copy.deepcopy(spine), **d)
        raise ValueError('the scenes carry no number: give each scene you change with its number "n"')
    out = dict(copy.deepcopy(spine), **{k: v for k, v in d.items() if k != "scenes"}); laid = 0
    for s in new:
        k = _int(s.get("n")) if isinstance(s, dict) else 0
        if 1 <= k <= len(out["scenes"]): out["scenes"][k - 1] = dict(out["scenes"][k - 1], **{x: v for x, v in s.items() if x != "n"}); laid += 1
    if not laid and not (set(d) - {"scenes", "run"}): raise ValueError('the mend changes nothing: give the scenes you change, each whole and with its number "n"')
    return out


def mend_step(spine, notes, purse, ask, book, last="", key="mend", title=""):
    from whatifs import samestory as SAME
    def read(d):
        if painted_told(): d = _laid_on(spine, d)
        out = _read_new_plot(d, last=last, title=title or spine.get("title") or "", power=is_power(spine)); out.pop("count_notes", None)
        if not out.get("desc_hook") and spine.get("desc_hook"): out["desc_hook"] = spine["desc_hook"]      # a sentence of the description holds no film: the spine's own two stand
        return out
    film = _film_of(purse, spine)
    step = (PLOT_MEND if painted_told() else MEND) + (SAME.MEND_ASK if SAME.on() else "")
    out = book.get(key, purse, lambda: ask_read(purse, ask, "mend", _plot_system(step, power=_power_film(spine), film=film), _prompt("THE SPINE\n" + json.dumps(spine), "WHAT THE STRANGERS NAMED\n" + "\n".join(notes), desc_ask(film) if painted_told() else DESC_ASK), read))
    if isinstance(out, dict) and "hero_kind" not in out and spine.get("hero_kind"): out["hero_kind"] = spine["hero_kind"]
    if isinstance(out, dict) and not DIR.moment(out) and DIR.moment(spine): out["send_on"] = spine["send_on"]      # V1: a mend that forgets the moment does not lose it
    out = _keep_sub(out, spine)
    return _keep_travel(out, spine) if isinstance(out, dict) else out


def second_plot(idea, purse, ask, book, lost=()):
    """27 Dec 2026: the second spine best() already made beside the first (kept in the Book, so it costs nothing again), mended once if its strangers name anything: it stands only when its strangers agree and it passes the power gate. None = there is no second plot, or it does not stand either."""
    if not book.has("spine_2"): return None
    try: spine = spine_step(idea, purse, ask, book, lost, 2, ())
    except Held: return None      # V1: without its send-on moment it is no plot
    two = strangers_step(spine, purse, ask, book, "strangers_second")
    spine = dict(spine); counted = list(spine.pop("count_notes", None) or []); notes = named(spine, two)
    if notes:
        notes += counted + FL.side_note(_deal(spine), two)
        spine = mend_step(spine, notes, purse, ask, book, (list(lost) + [""])[0], key="mend_second", title=idea.get("title") or ""); two = strangers_step(spine, purse, ask, book, "strangers_second2")
    if agree(spine, two) or not power_gate(two, len(spine["scenes"]))[0]: return None
    return spine, two


CHOOSE = """You have one free evening. Below are versions of ONE story film, in no order. Put them in the order in which you would watch them to the end and tell a friend about them.
Judge only this: does the beginning hold you; do you want to know what comes next, at every step; do you feel with him, and laugh; does the danger grow until the end is the greatest moment; does what he loses stay lost.
""" + _story_ask("for each version, by its letter") + """
A longer or a tidier version is not a better one. Answer ONLY with this JSON: {"order": ["the letter of the best version", "then the next", ...every letter once], "why": {"A": "one sentence: what held you or lost you", "B": "..."}, "story": {"A": {""" + ", ".join(f'"{k}": "yes"' for k in STORY_KEYS) + """}, "B": {...}}}"""


def read_choice(names):
    def read(d):
        order = [str(x).strip().upper()[-1:] for x in d["order"]]
        if sorted(order) != sorted(names): raise ValueError(f"the order must name each of {', '.join(sorted(names))} once")
        st = d.get("story") if isinstance(d.get("story"), dict) else {}
        story = {str(names[a]): {k: (v[k] is True or str(v[k]).strip().lower() == "yes") for k in STORY_KEYS if k in v} for a, v in st.items() if a in names and isinstance(v, dict)}      # 27 Dec: the story questions per version; an answer without them is read as before
        return {"order": [names[a] for a in order], "why": {str(names[a]): str((d.get("why") or {}).get(a) or "") for a in names}, "story": story}
    return read


def best(what, n, make, show, purse, ask, book, faults=lambda v: 0):
    """The best of n versions (L203). make(k, the ones before it) writes version k, or gives the kept one. Two readers put them in order, blind: letters for names, the second reader sees them the other way
    round. The best places together win; a draw goes to the one with fewer faults, then to the earlier one. Every version stays in the book beside the choice and its reasons. A try that fails, or a reader
    who cannot be read, costs the film nothing; a choice once made stands, whoever pays the rest."""
    import random
    from whatifs.core import log
    key = f"choose_{what}"
    if book.has(key): return make(book.get(key, purse, None)["won"], [])
    made, why = {}, None
    for k in range(1, n + 1):
        try: made[k] = make(k, list(made.values()))
        except Held as x: why = why or x
    if not made: raise why
    if n == 1: return made[1]
    def choose():
        order = sorted(made); random.Random(f"{purse.ep}|{what}").shuffle(order); reads = []
        order = [k for k in book.pinned(key, order) if k in made]; voted = {k: made[k] for k in order}      # a later visit shows the readers the same letters
        for r, seen in zip(ROLE["choose"], (order, order[::-1])) if len(voted) > 1 else ():
            names = dict(zip("ABCDEFGH", seen))
            try: reads.append(dict(ask_read(purse, ask, "choose", CHOOSE, "\n\n".join(f"VERSION {a}\n{show(made[k])}" for a, k in names.items()), read_choice(names), role=r), shown=seen))
            except Held as x: log(f"comic writing: a reader did not choose between the versions of the {what}: {str(x)[:120]}", "WARN", purse.ep)
        won = min(voted, key=lambda k: (sum(x["order"].index(k) for x in reads), faults(made[k]), k))
        log(f"comic writing: of {len(voted)} versions of the {what} number {won} goes on ({len(reads)} readers)", "INFO", purse.ep)
        return {"won": won, "reads": reads}
    return made[book.get(key, purse, choose)["won"]]


def broken_n(v, spine=None):
    """How many counts and laws a wording (lines, chapters) breaks."""
    paper = dict(FL.named(v[0]), **({"one_place": True} if isinstance(spine, dict) and spine.get("one_place") else {}))
    return len(counts(v[0], estimate(v[0]), spine=spine)) + len(FL.faults(paper, "long"))


def words_step(spine, purse, ask, book, k=1):
    sc = spine["scenes"]; cut = [0, len(sc) // 3, 2 * len(sc) // 3, len(sc)]; lines, chapters, prev = [], [], []
    for a in range(3):
        before = _prompt("THE WHOLE ACT BEFORE\n" + json.dumps([{k: l[k] for k in ("say", "who", "seen", *FL.MARKS) if k in l} for l in prev]), "PLANTED, NOT YET PAID: " + (", ".join(open_plants(lines)) or "none")) if lines else ""
        step = WORDS_ASK.format(act=a + 1, scenes=f"{cut[a] + 1} to {cut[a + 1]}", n=round(sum(order_s()) / 2 * WPS / 3), s0=order_s()[0], s1=order_s()[1])
        if not a and _click(book): step = _prompt(step, _click(book).OPENING_ASK)
        if a == 2: step = _prompt(step, END_ASK)
        if DIR.moment(spine): step = _prompt(step, SEND_WORDS)
        if read_pieces(spine): step = _prompt(step, PIECE_WORDS)      # Job 94 (c): the lines of the spine's little stories are marked as they are written
        bt = _HIT_TEACH_BLOCK
        first = "THE SPINE\n" + json.dumps(spine) + ("\n\n" + bt if bt else "")
        step_text = step + "\n" + sounds_order()
        try:
            from whatifs import masters as _MA
            if _MA.on(): step_text = _prompt(_MA.book("VOICE"), step_text)
        except Exception:
            pass
        got = book.get(f"act{a + 1}" + ("" if k == 1 else f"_{k}"), purse, lambda: ask_read(purse, ask, "words", _system(step_text, power=_power_film(spine)),
                                                           _prompt(first, before), read_act))
        chapters += [dict(c, line=c["line"] + len(lines)) for c in got["chapters"]]; lines += got["lines"]; prev = got["lines"]
    return lines, chapters


def open_plants(lines):
    """Job 82: the ids planted in the lines so far and not yet paid, in the order they were planted."""
    paid = {str(l.get("pay") or "").strip() for l in lines}
    return list(dict.fromkeys(p for p in (str(l.get("plant") or "").strip() for l in lines) if p and p not in paid))


def _click(book):
    """clickrules for a film of our own stage while its rules are on, else None."""
    from whatifs import clickrules as CK, stagewrite as ST
    return CK if CK.on() and ST.wanted(book) else None


def weak_step(lines, purse, ask, book, spine=None):
    W = windows(lines); ks = worst(lines); CK = _click(book); broken = []
    if CK:      # what the opening breaks is written again with the weak windows: no call of its own
        try:
            bill = f"{(spine or {}).get('bill') or ''} {((spine or {}).get('gives_up') or {}).get('what') or ''}"
            broken = CK.first_faults(lines, estimate(lines), bill=bill)
        except Exception as e:
            from whatifs.core import log, scrub
            log(f"comic film: its opening was not checked: {scrub(e)[:120]}", "WARN")
        if broken and 0 not in ks: ks = sorted([0] + ks[:max(0, len(ks) - 1)])
    new = book.get("weak", purse, lambda: {str(k): v for k, v in ask_read(purse, ask, "weak", _system(WEAK_ASK, power=_power_film(spine)), _prompt(_shown_windows(lines, W, ks), "THE OPENING BREAKS, mend it in window 0\n" + "\n".join(broken) if broken else ""), read_windows(ks)).items()})
    return put(lines, W, {int(k): v for k, v in new.items()})


def readers_step(lines, purse, ask, book, notes=None, found=None, spine=None):
    W = windows(lines); shown = "\n".join(f"[window {k}] " + " / ".join(f"({i}) {_heard_seen(lines[i])}" for i in w) for k, w in enumerate(W))
    facts = "\n".join(f"line {i}: {l['say']} (source: {l['source']})" for i, l in enumerate(lines) if l["fact"])
    on = no_dead_on()
    from whatifs import tellkind as TK
    system = TK.at_head((READER_POWER if on else READER_POWER_OFF) if _power_film(spine) else (READER if on else READER_OFF), spine, _power_film(spine), be=True, was=TEST_VIEWER)      # 27 Dec 2026: a power film's readers are the test viewer, in the same two calls; while NO_DEAD_SECOND_ON is off, both orders word for word as before
    got = book.get("readers", purse, lambda: [ask_read(purse, ask, "readers", system, _prompt("THE WORDS\n" + shown, "THE FACTS\n" + facts if facts else ""), read_reader, role=r) for r in ROLE["readers"]])
    for g in got: g["windows"] = {int(k): v for k, v in g["windows"].items()}; g["wrong"] = {int(k): v for k, v in g["wrong"].items()}; g["breaks"] = {int(k): v for k, v in (g.get("breaks") or {}).items()}; g["thumb"] = {int(k): v for k, v in (g.get("thumb") or {}).items()}; g["blast"] = {int(k): v for k, v in (g.get("blast") or {}).items()}; g.setdefault("story", {}); g.setdefault("pulse", []); g.setdefault("him", []); g.setdefault("want", []); g.setdefault("nonsense", []); g.setdefault("aura", []); g.setdefault("thumb_given", False); g.setdefault("blast_given", False)
    lines = [dict(l) for l in lines]
    for k, w in enumerate(W):
        if not any(g["windows"].get(k, {}).get("laughed") for g in got):
            for i in w: lines[i]["joke"] = 0      # a JOKE mark that no reader saw does not count
    bored = [k for k in range(len(W)) if all(_dull(g["windows"].get(k, {})) for g in got)]
    breaks = sorted(set.intersection(*[set(g["breaks"]) for g in got]) & set(range(len(lines)))) if got else []      # what both readers name
    of = {i: k for k, w in enumerate(W) for i in w}; bored = sorted(set(bored) | {of[i] for i in breaks})
    pwr_notes = []
    if _power_film(spine):
        at = lambda k: [g["pulse"][k] for g in got if len(g.get("pulse") or []) > k]
        low = sorted((min(at(k)), k) for k in range(len(W)) if at(k) and min(at(k)) < 7)
        add = [k for _v, k in low if k not in bored][:4]
        aura_both = sorted(set.intersection(*[set(g.get("aura") or []) for g in got]) & set(range(len(W)))) if got else []
        add += [k for k in aura_both if k not in bored and k not in add]
        nonsense_any = sorted(set.union(*[set(g.get("nonsense") or []) for g in got]) & set(range(len(W)))) if got else []
        add += [k for k in nonsense_any[:3] if k not in bored and k not in add]
        want_both = set.intersection(*[set(g.get("want") or []) for g in got]) & set(range(len(W))) if got else set()
        pwr_notes = [f"window {k}: pulse {v} from a reader, under 7: raise window {k} so there is no window under pulse 7" for v, k in low[:4]]
        pwr_notes += [f"window {k}: a reader names it in nonsense (it makes no sense by the film's own rule, or nobody is beaten there): mend window {k} so that it does" for k in nonsense_any[:3]]
        pwr_notes += [f"window {k}: both readers name it in aura (he begs, strains, jokes or explains without need): take that out of window {k}" for k in aura_both]
        if len(want_both) * 2 < len(W):
            pwr_notes.append(f"only {len(want_both)} window(s) are in \"want\" for both readers, fewer than half of {len(W)} windows: make more windows ones the viewer would want to do exactly himself")
            add += [k for _v, k in low + sorted((min(at(k)) if at(k) else 10, k) for k in range(len(W))) if k not in bored and k not in add][:max(0, 4 - len(add))]
        bored = sorted(set(bored) | set(add))
    if notes is not None:
        notes += pwr_notes
        notes += [f"window {k}, a reader was lost: {g['windows'][k]['why'] or 'no reason given'}" for k in bored for g in got if g["windows"].get(k, {}).get("lost")]
        notes += [f"line {i} breaks the ONE rule: " + " / ".join(g["breaks"][i] for g in got if g["breaks"][i]) for i in breaks]
        told = [g["story"] for g in got if g.get("story")]
        notes += [f"the whole film: the readers answered no to '{STORY_QS[j]}'" for j, k in enumerate(STORY_KEYS) if told and all(s.get(k) is False for s in told)]      # 27 Dec: a story question answered no by every reader who answered it goes to the mend
    wrong = sorted({i for g in got for i in g["wrong"] if 0 <= i < len(lines) and lines[i]["fact"]})
    return lines, whole(lines, W, got, bored, notes, found), wrong


def whole(lines, W, got, bored, notes=None, found=None):
    """K2 B, C, I: what the readers said of the whole film, over the bored windows. To the mend: the windows at and before a leaving line that either reader names before the last fifth,
    a stretch of the same beat over WINDOW_S that either names, a why both name or one names within TURN_NEAR windows of a turn (a strike, the climax, a big moment); at most MEND_MOST windows
    with the bored ones, those both named first. Cut instead (code decides, cuttable): a window both would cut, the rest of such a stretch. found gets what was named and cut.
    NO_DEAD_SECOND (27 Dec 2026), while its cell stands: the windows holding a dead stretch (longest first), a thumb line both readers name, a thumb line one names and the third of three same blasts go to the mend after the dull windows and before the named ones, at most BORED_MOST windows in all, with the exact lines and seconds in the notes."""
    T, end = times(estimate(lines)); n = len(lines); of = {i: k for k, w in enumerate(W) for i in w}; named, cuts = {}, []
    def name(k, r, say):
        if 0 <= k < len(W): named.setdefault(k, {}).setdefault(r, say)
    turns = [of[i] for i, l in enumerate(lines) if l.get("strike") or l.get("climax") or l.get("moment")]
    asked = [{i: q for i, q in (g.get("asked") or {}).items() if 0 <= _int(i) < n} for g in got]; both = set.intersection(*[{_int(i) for i in a} for a in asked]) if asked else set()
    for r, g in enumerate(got):
        lv = g.get("leave") or {}; i = _int(lv.get("line")) if lv else -1
        if 0 <= i < n and T[i][0] < LEAVE_BEFORE * end:
            for k in (of[i] - 1, of[i]): name(k, r, f"line {i}: a reader would stop here: {lv.get('why') or 'no reason given'}")
        for a, z in g.get("again") or []:
            if 0 <= a <= z < n and T[z][1] - T[a][0] > WINDOW_S:
                for k in range(of[a], of[z] + 1): name(k, r, f"lines {a} to {z}: a reader says the same beat comes again")
                cuts += [k for k in range(of[a] + 1, of[z] + 1) if a <= W[k][0] and W[k][-1] <= z]
        for i, q in asked[r].items():
            i = _int(i)
            if i in both or any(abs(of[i] - t) <= TURN_NEAR for t in turns): name(of[i], r, f"line {i}: {'both readers' if i in both else 'a reader'} asked how that could happen: {q or 'no question given'}")
    both_cut = sorted(set.intersection(*[set(g.get("cut") or []) for g in got]) & set(range(len(W)))) if got else []
    kept = []
    for k in dict.fromkeys(both_cut + sorted(set(cuts))):
        if cuttable(lines, W, kept + [k]): kept.append(k)
    on = no_dead_on(); thumb_given = bool(on and any(g.get("thumb_given") for g in got)); blast_given = bool(on and any(g.get("blast_given") for g in got))
    dead, longest, blast_union, tb, to, th_why, same = [], 0.0, [], [], [], {}, []
    if blast_given:
        blast_union = sorted({i for g in got for i in (g.get("blast") or {}) if 0 <= _int(i) < n}); dead, longest, _gaps = _no_blast_gaps(lines, blast_union)
    if thumb_given: tb, to, th_why = _thumb_weak(lines, got)
    if blast_given: same = _same_note_weak(got)
    if on:
        dead_windows = []
        for d in sorted(dead, key=lambda d: (-d["s"], d["first"])):
            for i in range(d["first"], d["last"] + 1):
                if of[i] not in dead_windows: dead_windows.append(of[i])
        groups = [list(bored), dead_windows, [of[i] for i in tb], [of[i] for i in to], [of[i] for i, _what in same],
                  sorted(named, key=lambda k: (-len(named[k]), k))]
        ordered = [k for k in dict.fromkeys(k for group in groups for k in group) if 0 <= k < len(W) and k not in kept]
        out = sorted(ordered[:_bored_most()])
    else:
        more = [k for k in sorted(named, key=lambda k: (-len(named[k]), k)) if k not in bored and k not in kept][:max(0, MEND_MOST - len(bored))]
        out = sorted(set(bored) - set(kept) | set(more))
    if notes is not None:
        if on:
            chosen = set(out)
            for d in sorted(dead, key=lambda d: (-d["s"], d["first"])):
                if any(of[i] in chosen for i in range(d["first"], d["last"] + 1)):
                    why = "; ".join(dict.fromkeys(w for g in got for i in range(d["first"], d["last"] + 1) for w in [(g.get("thumb") or {}).get(i)] if w))
                    notes.append(f"lines {d['first']} to {d['last']}, {d['s']:.1f} s without anything that hits: {why or 'no reader named a blast there'}")
            notes += [f"line {i}: a thumb moved: {' / '.join(th_why.get(i) or []) or 'no reason given'}" for i in sorted(tb + to) if of[i] in chosen]
            notes += [f"line {i}: the same note ({what}) three times: three {what} blasts in a row, change the kind" for i, what in same if of[i] in chosen]
        notes += [f"window {k}, {say}" for k in out for say in dict.fromkeys((named.get(k) or {}).values())]
    if found is not None and (any(g.get(k) for g in got for k in ("leave", "again", "asked", "cut", "story")) or thumb_given or blast_given):
        found.update(readers=[{"leave": g.get("leave"), "again": g.get("again") or [], "why": {str(i): q for i, q in (g.get("asked") or {}).items()}, "cut": g.get("cut") or [], "story": g.get("story") or {},
                               **({"thumb": {str(i): w for i, w in (g.get("thumb") or {}).items()}, "blast": {str(i): w for i, w in (g.get("blast") or {}).items()}} if on else {})} for g in got],
                     cut=[{"window": k, "say": [lines[i]["say"] for i in W[k]]} for k in kept], mended=[])
        if thumb_given or blast_given:
            found["thumb"] = {"dead_before_s": longest if blast_given else None, "dead_after_s": None, "thumbs_before": len(tb) + len(to), "thumbs_after": None,
                              "blasts_per_min_before": round(len(blast_union) / (end / 60), 2) if blast_given and end else None, "blasts_per_min_after": None,
                              "dead": dead, "thumb_lines": sorted(tb + to), "blast_lines": blast_union, "thumb_given": thumb_given, "blast_given": blast_given,
                              "restored": 0, "lesson": ""}      # NO_DEAD_SECOND: the film's record before the mend; bored_step fills the after numbers, the restored count and the lesson
    return out


def danger_jokes(lines):
    """The lines whose joke the law refuses inside a danger: the hero's and the narrator's always, and of anybody else every one after the first of that danger."""
    out, others = [], 0
    for i, l in enumerate(lines):
        if not l.get("danger"): others = 0; continue
        if not _int(l.get("joke")): continue
        if str(l.get("who") or "").strip().lower() in ("", "hero", "narrator"): out.append(i); continue
        others += 1
        if others > 1: out.append(i)
    return out


def _paid(lines):
    """{plant: how often it is paid after it}."""
    planted, paid = set(), {}
    for l in lines:
        pay, plant = str(l.get("pay") or "").strip(), str(l.get("plant") or "").strip()
        if pay in planted: paid[pay] = paid.get(pay, 0) + 1
        if plant: planted.add(plant)
    return paid


def cuttable(lines, W, ks):
    """K2 C: may these windows go? Only while the voice stays over its shortest (comicfilm.SECONDS), no plant loses its pay and no pay its plant, no line of them carries a mark of the laws,
    and the lines break no more counts and laws than before."""
    gone = {i for k in ks for i in W[k]}; out = [l for i, l in enumerate(lines) if i not in gone]
    if not out or any(lines[i].get(m) for i in gone for m in FL.MARKS + ("answer",)): return False
    return times(estimate(out))[1] > seconds()[0] and _paid(out) == _paid(lines) and broken_n((out,)) <= broken_n((lines,))


def bored_step(lines, bored, wrong, purse, ask, book, notes=(), found=None, spine=None):
    """Step 8: the windows that BOTH readers found bored (and those of K2 B), and the facts a reader calls wrong, once. Left out for the money only while NO_DEAD_SECOND_ON is off: a wrong fact goes, the bored windows stay.
    The windows found["cut"] go, by code, whatever the money. While NO_DEAD_SECOND_ON stands, the mend is kept like the other steps, and one reader then checks old against new in the mended windows (thumb_check, which may be left out): where the old holds better in both orders the old lines come back with their facts."""
    cut = [c["window"] for c in (found or {}).get("cut") or []]
    if not bored and not wrong and not cut: return lines
    W = windows(lines); out = {i for k in cut for i in W[k]}
    if not bored and not wrong: return put(lines, W, {}, out)
    def read(d):
        new = read_windows(bored)(d); fx = {}
        for x in d.get("facts") or []:
            i = _int(x.get("line"))
            if i in wrong: fx[i] = {"say": " ".join(str(x.get("say") or "").split()), "source": " ".join(str(x.get("source") or "").split())}
        return {"windows": {str(k): v for k, v in new.items()}, "facts": {str(k): v for k, v in fx.items()}}
    asked = _prompt(_shown_windows(lines, W, bored), "WRONG FACTS\n" + "\n".join(f"line {i}: {lines[i]['say']} (source: {lines[i]['source']})" for i in wrong) if wrong else "",
                    "WHAT THE READERS NAMED\n" + "\n".join(notes) if notes else "")
    on = no_dead_on()
    got = book.get("bored", purse, lambda: ask_read(purse, ask, "bored", _system(BORED if on else BORED_OFF, power=_power_film(spine)), asked, read)) or {"windows": {}, "facts": {}}
    fx = {int(k): v for k, v in got["facts"].items()}
    gone = {i for i in wrong if not (fx.get(i) or {}).get("say") or not (fx.get(i) or {}).get("source")}
    if found: found["mended"] = sorted(int(k) for k in got["windows"])
    if not on: return put(lines, W, {int(k): v for k, v in got["windows"].items()}, gone | out, {i: v for i, v in fx.items() if i not in gone})
    new_windows = {int(k): v for k, v in got["windows"].items()}; cut_set = set(cut)
    old_segment = lambda k: [(i, dict(lines[i], **fx.get(i, {}))) for i in W[k] if i not in gone]
    segments = []
    for k in range(len(W)):
        if k in cut_set: segments.append((k, [], "cut"))
        elif k in new_windows: segments.append((k, [(W[k][j] if j < len(W[k]) and str(sl.get("say") or "") == str(lines[W[k][j]].get("say") or "") else None, sl) for j, sl in enumerate(new_windows[k])], "new"))
        else: segments.append((k, old_segment(k), "old"))
    rec = found.get("thumb") if isinstance(found, dict) else None; restored = set()
    if rec and new_windows:
        import random
        ks = sorted(new_windows); flags = ([True, False] * ((len(ks) + 1) // 2))[:len(ks)]; random.Random(20261227).shuffle(flags)      # A or B is the old lines, mixed by a fixed seed: no hint which is new
        old_letter = {k: "A" if f else "B" for k, f in zip(ks, flags)}
        show = lambda ls: "\n".join("- " + _heard_seen(l) for l in ls) or "(nothing)"
        def block(k, old):
            a, b = ([lines[i] for i in W[k]], new_windows[k]) if old == "A" else (new_windows[k], [lines[i] for i in W[k]])
            return (f"WINDOW {k}\nBEFORE\n{show([lines[i] for i in W[k - 1]] if k else [])}\nA\n{show(a)}\nB\n{show(b)}\nAFTER\n{show([lines[i] for i in W[k + 1]] if k + 1 < len(W) else [])}")
        def held_old(key, old):
            """The windows of `old` ({window: the letter of its old lines}) whose old lines the reader says hold better; None = not asked or not answered."""
            try: said = book.get(key, purse, lambda: ask_read(purse, ask, "thumb_check", THUMB_CHECK, "\n".join(block(k, l) for k, l in old.items()), _read_thumb_check(set(old)), role=ROLE["readers"][1]))
            except (Held, Away) as e:
                from whatifs.core import log, scrub
                log(f"comic writing: the thumb check was not asked ({scrub(e)[:120]}): the new lines stand", "WARN", getattr(purse, "ep", None)); return None
            if not isinstance(said, dict): return None
            said = {int(k): v for k, v in said.items()}; return {k for k in old if said.get(k) == old[k]}      # kept in the book its numbers are words
        first = held_old("thumb_check", old_letter)
        if first is not None:
            # 2 Jan 2027: a reader may love a letter's place and not its text. Only what he took back the first time is asked once more with the letters changed; the old lines come back when he takes them both times, else the mend stands.
            restored = (held_old("thumb_check2", {k: "B" if old_letter[k] == "A" else "A" for k in ks if k in first}) or set()) if first else set()
            if restored: segments = [(k, old_segment(k), "old") if k in restored else (k, seg, kind) for k, seg, kind in segments]
            from whatifs.core import log
            log(f"comic writing: thumb check: {len(restored)} of {len(ks)} mended window(s) held worse than the old: the old lines are back where the old held", "INFO", getattr(purse, "ep", None))
    final = [line for _k, seg, _kind in segments for _orig, line in seg]
    if rec:
        blast_set, thumb_set, mapped_b, mapped_t, at = set(rec.get("blast_lines") or []), set(rec.get("thumb_lines") or []), [], [], 0
        for _k, seg, _kind in segments:
            for orig, _line in seg:
                if orig is not None and orig in blast_set: mapped_b.append(at)
                if orig is not None and orig in thumb_set: mapped_t.append(at)
                at += 1
        if rec.get("blast_given"):
            _dead_after, longest_after, gaps_after = _no_blast_gaps(final, mapped_b); _t, end = times(estimate(final))
            rec["dead_after_s"] = longest_after; rec["blasts_per_min_after"] = round(len(set(mapped_b)) / (end / 60), 2) if end else None; rec["lesson"] = ""
            if longest_after > _blast_gap_s() and gaps_after:
                gap = max(gaps_after, key=lambda g: g["s"]); first = final[gap["first"]]; place = " ".join(str(first.get("place") or "").split())
                rec["lesson"] = f"the middle of the last film stood still for {longest_after:g} seconds at {place}" if place else f"the middle of the last film stood still for {longest_after:g} seconds ({' '.join(str(first.get('say') or '').split()[:6])})"
        if rec.get("thumb_given"): rec["thumbs_after"] = len(set(mapped_t))
        rec["restored"] = len(restored)
    return final


LAWS_ASK = """STEP: THE FILM'S LAWS. The lines below break the laws named under them. Mend every one and change nothing else: keep every plant, pay and mark, and every count of the law.
A line keeps THE FORM OF A LINE below; its number i is the one the faults name. Answer ONLY with this JSON: {"lines": [{"i": line number, "to": [the line or lines that stand there now; empty: it goes]}]}
""" + LINE_FORM


POINTS_ASK = """STEP: NEW POINTS OF THE LAW. The lines below were written before the points under them stood in the law. Mend every line that breaks one of these points and change nothing else: keep every plant, pay and mark, and every count of the law.
A line keeps THE FORM OF A LINE below. Answer ONLY with this JSON: {"lines": [{"i": line number, "to": [the line or lines that stand there now; empty: it goes]}]}. Breaks none of them a point: {"lines": []}
""" + LINE_FORM


def read_mends(n, none=False):
    def read(d):
        got = {}
        for x in d["lines"]:
            i = x.get("i")
            if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < n: raise ValueError(f"line {i} is no line of the film")
            got[str(i)] = [read_line(y) for y in x["to"]]
        if not got and not none: raise ValueError("no line was mended")
        return got
    return read


SAIDSEEN_ASK = """STEP: SAID IS NOT SEEN. The lines below name a thing we cannot show, with no make. For each give one line for each, the same number; leave the thing out of it or say it with something we can show. Never drop or split a line. Keep every plant, pay and mark, and every count of the law; change nothing else.
A line keeps THE FORM OF A LINE below; its number i is the one the faults name. Answer ONLY with this JSON: {"lines": [{"i": line number, "to": [the ONE line that stands there now]}]}
""" + LINE_FORM


def saidseen_step(lines, chapters, faults, purse, ask, book, moments=()):
    """SAID IS SEEN, back to the words once: the unowned named things with no make, each as one plain sentence. -> (lines, chapters). ONE LINE FOR ONE LINE: the paper's moments and find
    count in line numbers, so of the new line only its words and what is seen are taken; none or several lines, or a moment's word lost = the old line stays."""
    shown = _prompt("THE LINES\n" + json.dumps([dict(l, i=i) for i, l in enumerate(lines)]), "SAID IS NOT SEEN\n" + "\n".join(faults))
    got = book.get("saidseen_words", purse, lambda: ask_read(purse, ask, "laws", _system(SAIDSEEN_ASK + "\n" + sounds_order()), shown, read_mends(len(lines))))
    out = list(lines)
    for i, old in enumerate(lines):
        to = got.get(str(i))
        if to is None or len(to) != 1 or not str(to[0].get("say") or "").strip(): continue
        said = {FL._word(w) for w in str(to[0]["say"]).split()}
        own = old.get("moment") if isinstance(old.get("moment"), dict) else {}
        need = [own.get("word")] + [m.get("word") for m in moments if m.get("line") == i]
        if any(w and FL._word(w) not in said for w in need): continue
        out[i] = dict({k: v for k, v in old.items() if k not in ("shown", "make")}, **{k: to[0][k] for k in ("say", "seen", "shown", "make") if to[0].get(k)})
    return out, chapters


def laws_step(lines, chapters, faults, purse, ask, book, key="laws", order=LAWS_ASK, optional=False):
    """A repair try of the film's ten laws: the writer gets the faults' sentences and gives the lines it changes. -> (lines, chapters), the chapters still on their lines."""
    shown = _prompt("THE LINES\n" + json.dumps([dict(l, i=i) for i, l in enumerate(lines)]), ("WHAT THEY BREAK\n" if order is LAWS_ASK else "THE NEW POINTS\n") + "\n".join(faults))
    got = book.get(key, purse, lambda: ask_read(purse, ask, "laws", _system(order + "\n" + sounds_order()), shown, read_mends(len(lines), order is not LAWS_ASK or optional)))
    out, at = [], []
    for i, l in enumerate(lines): at.append(len(out)); out += got.get(str(i), [l])
    if not out: raise Held("the mend of the film's laws left no line")
    return out, [dict(c, line=min(at[c["line"]], len(out) - 1)) for c in chapters]


def one_place(lines):
    """K2 G: a place is one place whatever its capitals and its article: each is named as most of its lines name it (the first of those, on a tie)."""
    from collections import Counter
    said = Counter((_place_key(l.get("place")), l.get("place")) for l in lines); best = {}
    for (k, p), m in said.items():
        if m > said[(k, best.get(k))]: best[k] = p
    return [dict(l, place=best[_place_key(l.get("place"))]) for l in lines]


def count_lines(lines, spine=None):
    """K2 E: the counts' faults, each with the line it stands at ("line 17 (at 83 s): ..."), for the writer's repair."""
    T, _end = times(estimate(lines)); out = []
    for f in counts(lines, estimate(lines), spine=spine):
        at, say = f.split(": ", 1); i = max([k for k, (t0, _t1) in enumerate(T) if t0 <= float(at.split()[1]) + 0.5] or [0]); out.append(f"line {i} ({at}): {say}")
    return out


def _hit_teaches(idea):
    """The hit-teaches block of the idea, if the film that proved its wish was studied (28 Dec 2026)."""
    return str((idea or {}).get("hit_teaches") or "")


_HIT_TEACH_BLOCK = ""      # the block of the film being written (the words step has no idea of it)


def write(idea, ep, ask=None, spent=None, keep=None, stop=None, work=None, next_title="", tries=(1, 1), points=()):
    """Steps 2 to 8: (paper, lines, chapters, book, purse). Held when the money has no room, a reply cannot be read twice, the strangers still disagree after one mend,
    or the lines still break a count after step 8 (before the shot table is paid for). tries = so many spines and wordings (best). points = the mends of a finished paper, one list of
    new points each: it meets each list once, on top of the mends before it; only when a line changed are the steps after it asked again."""
    global _HIT_TEACH_BLOCK
    from whatifs.core import log
    from whatifs.outlier_lab import study_hit
    block = study_hit(idea)      # 28 Dec 2026: before the first writing step, when the idea carries a hit whose film is kept
    _HIT_TEACH_BLOCK = block or ""      # emptied for a film with no lesson: never the last film's
    if block:
        idea["hit_teaches"] = block
    ask = ask or _door; purse = Purse(ep, spent, keep, stop); book = Book(ep, work)
    end_law = book.get("end_law", purse, lambda: not book.has("act3"))      # point 33: a Book that already held its last act was written before it and is not judged by it
    def judged(ls):
        p = FL.named(ls)
        if "dare" not in p and "dare" in spine: p["dare"] = spine.get("dare")
        if spine.get("people"): p["people"] = spine.get("people")
        p["old_end"] = not end_law
        p["title"] = idea.get("title")      # RULES 10: its question is said once
        if spine.get("one_place"): p["one_place"] = True
        return p
    from whatifs import telling as TL
    anew = False      # K80: was the story told once more
    lost = book.pinned("lost", last_losses()); given = TL.first(idea, lost, purse, ask, book)      # RULES 83, 84: one plot, read off the finished telling: no second plot, no guess, no reader, no mend of it
    if given: idea = dict(idea, told_now=given)
    kind = TL.kind_of(idea, book, purse, ask, given) if given else ""      # who the film is for and how it is told: named with the telling, before any scene
    if kind: purse.film = {"tell_kind": kind}
    if kind and idea.get("told"): idea = dict(idea, tell_kind=kind)      # K30 K: a story that came told: every step hears the kind, as where its row named it
    try: spine = best("spine", 1 if given else tries[0], lambda k, made: spine_step(idea, purse, ask, book, lost, k, made), tell, purse, ask, book)
    except Held as e:
        if not (STANDS and str(e) == NO_PLOT and book.has("spine")): raise
        log("comic writing: no plot names its send-on moment: a missing field, the first plot stands", "WARN", ep); spine = book.get("spine", purse, None)      # JOB K17 C
    from whatifs import samestory as SAME
    if given:      # K80: a plot that runs like an earlier film: the story is told once more, before any voice or picture
        given, spine = SAME.told_anew(idea, spine, given, purse, ask, book, lost)
        if given != idea["told_now"]: idea = dict(idea, told_now=given); anew = True
    other = "" if given else SAME.line(idea, spine, purse, book)      # ... written without a telling: it goes with the one mend
    guessed = guess_step(spine, purse, ask, book) if guess_on() and not given else _no_guess()      # 27 Dec 2026: THE GUESS, after the spine is chosen and before the mend; never holds the film
    two = [] if given else _opinion(lambda: strangers_step(spine, purse, ask, book, "strangers"), [], ep)
    spine = dict(spine, **({"tell_kind": kind} if kind else {})); counted = list(spine.pop("count_notes", None) or [])      # RULES 41, 44: what code counted never buys a mend alone, it rides with what the readers named
    notes = [] if given else (named(spine, two) if two else []) + guess_notes(guessed)
    from whatifs import firsttry as FT
    if _power_film(spine) and not given and two:
        stands, why = power_gate(two, len(spine["scenes"]))
        if not stands and not any("pulse" in x or '"want"' in x or "nonsense" in x or "aura" in x for x in notes): notes.append(why)      # the gate's reason goes to the one mend even where no mend order named it
    # K84: told first and not painted, the teller is not given the plot's open questions: a second look asked here would be paid and read by nobody
    unread = not given and TL.on() and (book.has("telling") or not book.has("act1")) and not painted_told(); later = None
    if notes:
        FT.refused("spine", "two readers: " + str(notes[0]), ep); notes += counted + FL.side_note(_deal(spine), two) + ([other] if other else [])      # 1 Jan 2027: both on one side of the deal: the mend that runs anyway hears it too; it asks for no mend of its own and refuses nothing
        try:
            spine = mend_step(spine, notes, purse, ask, book, (lost + [""])[0], title=idea.get("title") or "")
            if unread and not _power_film(spine): two, later = [], (lambda: second_look(spine, purse, ask, book, ep))      # K84: asked by the telling's mend, if one is bought; a power plot's pulses are read by its gate below
            else: two = strangers_step(spine, purse, ask, book, "strangers2")
        except Held as e:
            if not (painted_told() or STANDS and _unread(e)) or str(e).startswith("money:"): raise
            from whatifs.core import log, scrub
            log(f"comic writing: the plot's mend could not be read ({scrub(e)[:90]}): the plot goes on as it was, its open questions go to the teller", "WARN", ep)      # RULES 50
        still = agree(spine, two) if two else []
        from whatifs import badrule as BR      # JOB K17 D: the answer is counted once a paper; a question that mostly says no refuses nothing
        if two: book.get("judged_strangers", purse, lambda: BR.judged("strangers:same", bool(still), f"{ep}: {still[:1]}") or True)
        if painted_told() or still and (STANDS or BR.advice("strangers:same")):      # RULES 46: no number and no two wordings throw a mended plot away: what the readers still stumbled over goes to the teller, who solves it in the telling
            if left := stumbled(spine, two) + [f"Two readers did not take the same thing from it: {x}" for x in still]:      # RULES 50: a rule or a loss they told differently is an open question too
                from whatifs.core import log
                log(f"comic writing: after its one mend the plot goes to the teller with {len(left)} open question(s)", "INFO", ep); spine = dict(spine, open=left)
            still = []
        if still: FT.refused("spine", "two readers still did not tell the same story: " + still[0], ep, "fallback")
        if still: raise Held("the strangers still do not tell the same story after one mend: " + "; ".join(still))
        if _power_film(spine) and two:
            stands, why = (True, "") if painted_told() else power_gate(two, len(spine["scenes"]))
            if not stands:
                FT.refused("spine", f"the power plot did not stand: {why}", ep, "fallback"); got2 = _opinion(lambda: second_plot(idea, purse, ask, book, lost), None, ep)
                if got2 is None and not STANDS: raise Held(f"the power plot does not stand after one mend ({why}): the idea goes back with its reason")
                if got2 is None: log(f"comic writing: the power plot goes on as mended: a judge's taste throws no idea away", "WARN", ep)      # JOB K17 C
                else: spine, two = got2
    if other and not notes:      # the readers named nothing: the one mend is for this alone; where it cannot be had the plot goes on as it was
        try: spine = mend_step(spine, [other], purse, ask, book, (lost + [""])[0], title=idea.get("title") or ""); spine.pop("count_notes", None)
        except Held as e: log(f"comic writing: the plot was not told anew ({str(e)[:100]}): it goes on", "WARN", ep)
    from whatifs import telling as TL
    told = given or TL.tell(idea, spine, purse, ask, book, more=child_speaks(idea, spine), **({"second": later} if later else {})) if given or TL.on() and (book.has("telling") or not book.has("act1")) else ""      # words written before the telling stay as they are
    from whatifs.core import S as _S
    if not told and _S("PAINTED_ON", bool) and not book.has("act1"):      # NO OLD METHOD WHILE PAINTED: words already written stand (comicfilm drops them from a paper no film has begun)
        raise NotTold("telling: the reply could not be read twice (no story was told): while films are painted no paper is written line by line")
    if told:      # T1: the words are final; the paper divides them and nothing after rewrites them
        from whatifs import storymix as MX
        spine = dict(spine, telling=told, **MX.on_paper(book, told, ep)); lines, chapters = TL.paper(told, spine, purse, ask, book); lines = one_place(lines); said, found, yard = [], {}, None
        if not anew and (heard := TL.listened(book)) is not None: spine["listener"] = heard      # 1 Jan 2027: his score of the telling that was kept, 0 to 10, whole: which waiting story is filmed next; missing where nobody listened, never a 0
        if not anew and (said := TL.unjudged(book)): spine["unjudged"] = said      # no answer is never read as good: it is written on the film
    else:
        lines, chapters = best("words", tries[1], lambda k, made: words_step(spine, purse, ask, book, k), lambda v: "\n".join((f"{l['who']}: " if l.get("who") else "") + _heard_seen(l) for l in v[0]), purse, ask, book, lambda v: broken_n(v, spine))
        lines = _opinion(lambda: weak_step(lines, purse, ask, book, spine), lines, ep)
        said, found = [], {}; lines, bored, wrong = _opinion(lambda: readers_step(lines, purse, ask, book, said, found, spine), (lines, [], []), ep)
        lines = one_place(_opinion(lambda: bored_step(lines, bored, wrong, purse, ask, book, said, found, spine), lines, ep))
        from whatifs import yardstick as YS
        lines, yard = _opinion(lambda: YS.run(lines, ep, purse, ask, book), (lines, None), ep)
    held = lambda ls, ch: ends(ls, ch, idea["title"]) + counts(ls, estimate(ls), spine=spine) + FL.faults(judged(ls), "long")
    mends = range(REPAIRS + (CREDIT_REPAIRS if tries[1] > 1 or book.has(f"laws{REPAIRS + 1}") else 0))
    for new in [] if told else [None, *points]:
        if new:
            import hashlib
            was = lines; tag = "p" + hashlib.sha1("\n".join(new).encode()).hexdigest()[:8] + "_"
            lines, chapters = laws_step(lines, chapters, list(new), purse, ask, book, tag + "points", POINTS_ASK)
            if lines == was: continue
            book.tag += tag
        for n in mends:
            told = [] if n else count_lines(lines, spine)      # K2 E: the counts' faults go once, with the first repair; only a reply with fewer faults is taken
            soft = FL.click_faults(judged(lines)) + FL.title_again(judged(lines))      # the second kind (RULES 10) is asked once too, then a note
            broken = [x for x in FL.faults(judged(lines), "long") if not (n and x in soft)] + sound_faults(lines) + tail_faults(lines) + told + ([] if n else FL.title_again(judged(lines)))
            if not broken: break
            if not n and not new: FT.refused("paper", broken[0], ep)
            optional = all(": dare:" in x or x in soft for x in broken)
            was = lines, chapters
            key = "laws" + (str(n + 1) if n else ""); note_only = all(x in soft for x in broken)
            if note_only and book.has(key + "_noted"): break      # asked by an earlier job and the reply could not be read: it stays a note, never bought again
            try: lines, chapters = laws_step(lines, chapters, broken, purse, ask, book, key, optional=optional)
            except Held as e:
                if not note_only and not (STANDS and _unread(e)): raise      # JOB K17 C: a repair that cannot be read leaves the lines as they were
                if not str(e).startswith("money:") and note_only: book.get(key + "_noted", purse, lambda: True)
                break
            if told and len(held(*was)) <= len(held(lines, chapters)): lines, chapters = was
    from whatifs import retell as RT
    if RT.on() and not told:
        if book.has("shots1") or book.has("stage1") or book.has("stage2") or book.has("stage3") or book.has("rooms"):
            kept = RT.saved_result(book)
            if kept is not None: spine = dict(spine, retell=kept)
        else:
            try:
                got = RT.make(lines, spine, purse, ask, book, title=idea.get("title") or "", chapters=chapters)
            except (Held, Away) as e:
                from whatifs.core import log, scrub
                reason = scrub(e)[:160]
                log(f"comic writing: retell swallowed: {reason}", "WARN", ep)
                got = {"lines": lines, "retell": {"lost": [], "unclear": [], "note": f"the retelling could not be read: {reason}"}}
            if got is not None:
                if got.get("lines") is not None: lines = got["lines"]
                if "retell" in got:
                    spine = dict(spine, retell=got["retell"])
                    RT.save_result(book, got["retell"])
    dare = FL.named(lines).get("dare")
    if dare is None and "dare" in spine: dare = spine.get("dare")
    if _deal(spine).get("a") and not FL.dare_faults(dict(FL.named(lines), dare=spine["dare"], people=spine.get("people") or []), "long"): dare = spine["dare"]      # the one with its two sides, before a line's bare one
    from whatifs.core import S as _S
    if told and _S("DARE_KEPT_ON", bool):      # K40b: a told film's dare never vanishes: nothing repairs its paper, so code mends a name or asks the plain question of the kind
        from whatifs import tellkind as TKD
        kept = FL.dare_kept([dare, spine.get("dare")], dict(FL.named(lines), people=spine.get("people") or []), TKD.of(spine) or kind)
        if kept != spine.get("dare"):
            from whatifs.core import log
            log("comic writing: the dare as written could not stand: code mended it or put the plain question of the kind", "INFO", ep)
        for l in lines: l.pop("dare", None)
        spine["dare"] = kept
        from whatifs import decided as DEC
        DEC.mark("DARE_KEPT_ON", ep)
    elif dare is not None:
        if FL.dare_faults(dict(FL.named(lines), dare=dare, people=spine.get("people") or []), "long"):
            for l in lines: l.pop("dare", None)
            spine.pop("dare", None)
        elif isinstance(dare, dict):
            spine["dare"] = FL.deal_of(dare, FL.people_names(spine))
    lines = one_place(lines); E = ends(lines, chapters, idea["title"])
    from whatifs import lessons as LS
    from whatifs.core import log
    soft = FL.click_faults(judged(lines))
    F = E + [x for x in counts(lines, estimate(lines), spine=spine) if not LS.is_warning(x)] + [x for x in FL.faults(judged(lines), "long") if x not in soft]
    if soft: log(f"comic writing: the click is not kept, a note: {soft[0][:120]}", "WARN")
    if again := FL.title_again(judged(lines)): log(f"comic writing: a note: {again[0][:120]}", "WARN")
    if told and F:      # no count and no law holds or mends a told story: only what is unsafe
        log(f"comic writing: {len(F)} counts and laws are not kept by the told story, notes only: {'; '.join(F[:3])[:200]}", "INFO", ep); F = [x for x in F if "unsafe:" in x]
    if F:
        FT.refused("paper", F[0], ep, "fallback")
        if not STANDS or hard_of(F): raise NotReady(F, spine, lines)
        log(f"comic writing: after its repairs {len(F)} counts and laws of form are not kept, the maker's word stands: {'; '.join(F[:3])[:200]}", "WARN", ep)      # JOB K17 C
    lines, gone = drop_sounds(lines); paper = FL.named(lines)
    from whatifs import saidseen as SSD
    mk = SSD.makes(lines) if SSD.on() else []      # SAID IS SEEN: the moments we cannot show yet, heaviest first; another part of the program will draw them
    spine = dict(spine, moments=paper["moments"], find=FL.came_back((paper["find"] or [{}])[0], lines, comes_back_now()), guessed=guessed, **({"dropped": gone} if gone else {}), **({"reading": found} if found else {}), **({"makes": mk} if mk else {}), **({"yardstick": yard} if yard else {}))      # K2 I: what the readers named, mended and cut; guessed (27 Dec 2026): the ending guesses and the answer, beside how many stayed
    lines = [dict({k: v for k, v in l.items() if k not in ("moment", "find", "dare")}, **({"big": True} if l.get("moment") else {})) for l in lines]
    lines = DIR.mark_send(lines, DIR.moment(spine))      # V1: the script carries the send-on moment to the shots, the Short and the thumbnail
    spine = on_paper(spine, lines)      # Job 94 (c), (e): its three little stories and its hole stand on the paper before its scenes are ordered (shots_step)
    return spine, lines, chapters, book, purse


def read_pieces(spine):
    """Job 94 (c): the spine's little stories as they stand, [] = none or none lawful: at most three, each in scenes of the film and saying who, can, deed, turn, ends, its kind of end and its last line."""
    n = len(spine.get("scenes") or []); out = []
    for x in (spine.get("pieces") if isinstance(spine.get("pieces"), list) else [])[:PIECES_MOST]:
        if not isinstance(x, dict): continue
        sc = x.get("scenes"); t = {k: " ".join(str(x.get(k) or "").split()) for k in ("who", "can", "deed", "turn", "ends", "last_line")}
        if not (isinstance(sc, list) and len(sc) == 2 and all(isinstance(v, int) and not isinstance(v, bool) for v in sc) and 1 <= sc[0] <= sc[1] <= n): continue
        if not all(t.values()) or len(t["last_line"].split()) > PIECE_LAST_WORDS or str(x.get("end_kind") or "").strip().lower() not in ("laugh", "shock", "reversal"): continue
        out.append(dict(t, scenes=list(sc), end_kind=str(x["end_kind"]).strip().lower()))
    return out


def on_paper(spine, lines):
    """Job 94 (c), (e): the paper with "pieces" (each of the spine's little stories on the lines the words step marked: its first and last line, its turn and last line) and "hole", where the spine gave them.
    A little story whose lines were not marked is left out (the film's own marks step marks it later, as before). No scene is added."""
    got = []
    for k, pc in enumerate(read_pieces(spine), 1):
        at = [i for i, l in enumerate(lines) if l.get("piece") == k]
        if at: got.append(dict(pc, first=min(at), last=max(at)))
    hole = " ".join(str(spine.get("hole") or "").split())[:240]; plan = read_pieces(spine)
    out = {k: v for k, v in spine.items() if k not in ("pieces", "hole")}      # the spine's own form of them never stands as marks of lines (scenecut._paper_marks reads "pieces")
    return dict(out, **({"piece_plan": plan} if plan else {}), **({"pieces": got} if got else {}), **({"hole": hole} if hole else {}))




def paper_notes(paper):
    out = []
    gone = paper.get("dropped") or []
    if gone: out.append("moment sounds that are not ours, left out: " + ", ".join(dict.fromkeys(gone)))
    r = paper.get("retell") if isinstance(paper.get("retell"), dict) else {}
    if r.get("note"): out.append(str(r["note"]))
    return out



def learned(trial_ids=None, titles=False):
    """What our own films have taught (whatifs/longlearn and whatifs/lessons): "" while there is no such module or it cannot be read."""
    book = []
    try:
        from whatifs import lessons as LS
        book = LS.writer_lines(trial_ids=trial_ids, max_lines=LS.MAX_WRITER_LINES)
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"comic writing: lesson book could not be read ({scrub(e)[:100]})", "WARN")
    try:
        from whatifs import marketeye as ME
        book = book + ME.writer_lines(trial_ids)
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"comic writing: the market look could not be read ({scrub(e)[:100]})", "WARN")
    try:
        from whatifs import longlearn
        got = longlearn.lines(8)
    except ImportError: got = []
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"comic writing: the lessons could not be read ({scrub(e)[:100]})", "WARN"); got = []
    try:
        from whatifs import yardstick as YS
        yard = YS.book_lines()
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"comic writing: the yardstick book lines could not be read ({scrub(e)[:100]})", "WARN"); yard = []
    extra = []
    try:
        from whatifs import firsttry as FT
        if (ft := FT.lessons()): extra.append(ft)
    except Exception: pass
    try:
        from whatifs.core import store
        retell = [str(r.get("lesson") or "") for r in store().rows("Lessons") if str(r.get("evidence") or "").startswith("retell:")][-1:] + [str(r.get("lesson") or "") for r in store().rows("Lessons") if str(r.get("evidence") or "").startswith("refused:")][-1:]      # what the voice's seller would not say (flagged.learn), and the newest one only: it must not crowd the other lessons out
    except Exception as e:
        from whatifs.core import log, scrub
        log(f"comic writing: the retell lessons could not be read ({scrub(e)[:100]})", "WARN"); retell = []
    got = list(got) if isinstance(got, (list, tuple)) else ([str(got)] if got else [])
    trial = [x for x in book if "(trying" in str(x)]      # this film is judged by it: a full book never cuts it
    got.sort(key=lambda x: (str(x).startswith("DAY-TWO") != titles, not str(x).startswith("THE TURN")))      # JOB K21: title tests first for who writes titles (last for the story); the turn is an order and is never cut
    top, held = list(retell) + extra + trial, [x for x in book if x not in trial]
    n = max(0, 12 - len(top) - min(4, len(held)))      # four places stay for what is proven: our newest figures never push it out, nor the other way round
    items = (top + got[:n] + held + list(yard) + got[n:])[:12]      # ... and what holds stands before the yardstick's two lines
    text = "\n".join(str(x) for x in items)
    text = "WHAT OUR FILMS HAVE TAUGHT\n" + text if text.strip() else ""
    if not titles:      # 31 Dec 2026 (C1-4): beside our own lessons and after them, never in their places
        from whatifs import craft as CR
        if seen := CR.hints(): text = "\n\n".join(x for x in (text, "HINTS FROM HITS OF OTHERS (try one where this story is the stronger for it; never a rule, never a copy):\n" + "\n".join("- " + h for h in seen)) if x)
    return text


def moments_at(paper, clock):
    """The paper's big moments in film seconds on a clock: each {line, hit, build: [{from, to, sound, cut}], out_from, out_to, hit_sound, face_from, face_to}."""
    W, C = clock.get("words") or [], clock.get("lines") or []; T, _end = times(clock); out = []; every = [m for m in paper.get("moments") or [] if isinstance(m, dict)]; deep = FL.deep_moment(every, paper.get("lines") or [])
    for k, m in enumerate(every):
        i = m["line"]
        if not 0 <= i < len(C): continue
        t = FL.anchor(m, W[C[i]["first"]:C[i]["last"] + 1], *T[i])
        t = T[i][1] + float(m["at"]) if t is None else t      # a word the voice's clock spells otherwise: the line's end
        at = lambda v: round(t + float(v), 3)
        a, b = FL.out_window(m, k == deep, "long")      # counted on 23 films, 27 Dec 2026: a longer hush is shortened on this clock too, never refused
        out.append(dict({k2: m[k2] for k2 in ("hit_sound", "face_from", "face_to")}, line=i, hit=round(t, 3), out_from=at(a), out_to=at(b),
                        build=[dict(b2, **{"from": at(b2["from"]), "to": at(b2["to"])}) for b2 in m["build"]]))
    return out


# ------------------------------------------------------------------ part 4: the shot table, steps 9 and 10
WORDS = {"kind": ("pair","face","hand","crowd","walk","map","count","split","word","sign","thought","picture"),
         "crop": ("whole","left","middle","right"),
         "light": ("day","night","dusk"),
         "move": ("walk","run","turn","point","grab","lift","throw","fall","jump","hug","shiver","laugh","hide","freeze","sneak","panic","celebrate"),
         "camera": ("snap","whip","follow","pull","jolt","drift"),
         "motion": ("still","comes","goes","flies","drops","leans","nods","hops","shakes","becomes","blows","bursts","drains","covers")}
POSES = ("stand", "walk1", "walk2", "run", "sit", "point", "reach", "grab", "lift", "throw", "fall", "jump", "hug", "crouch", "sneak", "panic", "celebrate",
         "walk3", "walk4", "sneak2", "run2", "windup", "hit", "hold", "dive")      # Job 80, Job 81: comicfig.POSES
FACES = ("calm", "happy", "laugh", "surprised", "sad", "angry", "scared", "sly", "blink")
MOUTHS = ("shut", "half", "open")
ROW_KEYS = ("line", "kind", "place", "crop", "light", "who", "move", "camera", "thing", "words", "sound")      # "word" may be absent: 0
LONGEST_S, MEAN_S, MEAN_MOST = 4.5, 2.9, 3.4      # no shot over 4.5 s; about 21 a minute (mean 2.9 s), never a mean over 3.4 s
PARTS = 3
WANT_WORDS = re.compile(r"\b(?:want|wants|must|needs|hopes|fears|afraid|tries|trying|dreads|longs|desperate|before|unless|so that)\b", re.I)
WANTS = (3, 14)                 # a row's "wants": so many words, holding one of WANT_WORDS - what somebody in the picture wants or fears right now (Job 72)
FREE_OF_WANTS = ("count", "map", "word", "sign")      # and a row with nobody in it
DRAW_MOST = 60                  # words of a picture row's "draw" (the order words for the picture maker) at most (Job 72)


def _share01(v): return isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 1 for x in v)


def _row_faults(r, lines, people):
    from whatifs import storyshort as SS
    if not isinstance(r, dict): return ["is no row"]
    miss = [k for k in ROW_KEYS if k not in r]
    if miss: return [f"lacks {', '.join(miss)}"]
    F = [f"{k} '{r[k]}' is not one of the words" for k in ("kind", "crop", "light", "move", "camera") if r[k] not in WORDS[k]]
    i = r["line"]
    if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(lines): F.append(f"line {i} is not a line of the words")
    else:
        w = r.get("word") or 0
        if not isinstance(w, int) or not 0 <= w < max(1, len(_say(lines[i]).split())): F.append(f"word {w} is not a word of line {i}")
    if r["place"] not in {l["place"] for l in lines}: F.append(f"place '{r['place']}' is no place of the words")
    if not isinstance(r["who"], list): F.append("who is not a list")
    for p in r["who"] if isinstance(r["who"], list) else []:
        p = p if isinstance(p, dict) else {}
        if str(p.get("person") or "").lower() not in people: F.append(f"person '{p.get('person')}' is unknown")
        if p.get("pose") not in POSES: F.append(f"pose '{p.get('pose')}' is unknown")
        if p.get("face") not in FACES: F.append(f"face '{p.get('face')}' is unknown")
        if not _share01(p.get("at")): F.append(f"at {p.get('at')} is not two shares of the frame")
        if not isinstance(p.get("scale"), (int, float)) or isinstance(p.get("scale"), bool) or p["scale"] <= 0: F.append(f"scale {p.get('scale')} is not a size")
    t = r["thing"]
    if t is not None:
        if not isinstance(t, dict) or not str(t.get("what") or "").strip(): F.append("the thing says nothing")
        else:
            if t.get("motion") not in WORDS["motion"]: F.append(f"motion '{t.get('motion')}' is not one of the words")
            if not _share01(t.get("at")): F.append(f"at {t.get('at')} is not two shares of the frame")
    if not isinstance(r["words"], str) or not isinstance(r["sound"], str): F.append("words and sound must be text")
    else:
        m = SS.UNSAFE_PICTURE.search(SS.HARMLESS.sub("", r["words"]))
        if m: F.append(f"unsafe: the picture says '{m.group(0)}'")
    if isinstance(r["who"], list) and r["who"] and r["kind"] not in FREE_OF_WANTS:
        w = r.get("wants")
        if not isinstance(w, str) or not WANTS[0] <= len(w.split()) <= WANTS[1] or not WANT_WORDS.search(w):
            F.append(f"wants {w!r} does not say in {WANTS[0]} to {WANTS[1]} words what somebody wants or fears now (want, must, needs, hopes, fears, tries, dreads, before, unless, so that ...)")
    from whatifs import comicshots as CS
    F += CS._new_faults(r, r["who"] if isinstance(r["who"], list) else [])      # Job 80: beats, a person's "to", props, a thing's path: comicshots holds their interface
    d = r.get("draw", "")
    if not isinstance(d, str): F.append("draw must be text")
    elif r["kind"] == "picture":
        if not d.strip() or len(d.split()) > DRAW_MOST: F.append(f"a picture's draw has {len(d.split())} words, not 1 to {DRAW_MOST}")
        m = SS.UNSAFE_PICTURE.search(SS.HARMLESS.sub("", d))
        if m: F.append(f"unsafe: the picture's draw says '{m.group(0)}'")
    return F


def cast(lines, spine=None):
    """The people a row may show: hero and dog, everybody who speaks a line, and the spine's people."""
    return {"hero", "dog"} | {l["who"].lower() for l in lines if l.get("who")} | {str(p.get("name") or "").lower() for p in (spine or {}).get("people") or []}


def rows_faults(rows, lines, people=None):
    """Every refused row as "row 3: why" (empty = all fine): a word outside WORDS, a missing field, an unknown person, pose or face, a line or word that does not fit the lines."""
    people = people or cast(lines)
    return [f"row {i}: {f}" for i, r in enumerate(rows) for f in _row_faults(r, lines, people)]


def stand_in(line, word, lines, like=None):
    """A plain shot made by code at a line's word: its place, whoever says it (else the hero) standing, nothing moving but a slow drift."""
    l = lines[line]; who = l.get("who") or "hero"
    return {"line": line, "word": word, "kind": "pair", "place": l["place"], "crop": "whole", "light": (like or {}).get("light") if (like or {}).get("light") in WORDS["light"] else "day",
            "who": [{"person": who, "pose": "stand", "face": l.get("face") if l.get("face") in FACES else "calm", "at": [0.5, 0.9], "scale": 1.0}],
            "move": "freeze", "camera": "drift", "thing": None, "words": "", "sound": "", "wants": f"{' '.join(str(who).split()[:4])} wants to see what comes next", "draw": ""}


def _start(r, clock):
    c = clock["lines"][r["line"]]; k = min(c["first"] + (r.get("word") or 0), max(c["first"], c["last"]))
    return clock["words"][k]["t0"] if 0 <= k < len(clock["words"]) else 0.0


def lengths(rows, lines, clock=None):
    clock = clock or estimate(lines); s = [_start(r, clock) for r in rows]; end = clock["words"][-1]["t1"] if clock["words"] else 0.0
    return [b - a for a, b in zip(s, s[1:] + [end])]


def fill(rows, lines):
    """The table in time order, one row a moment (the last one written stays), opening at the first word, and split by code where a shot runs over LONGEST_S or the mean over MEAN_MOST."""
    clock = estimate(lines); by = {}
    for r in rows: by[(r["line"], r.get("word") or 0)] = dict(r, word=r.get("word") or 0)
    rows = sorted(by.values(), key=lambda r: (_start(r, clock), r["line"], r["word"]))
    if not rows or (rows[0]["line"], rows[0]["word"]) != (0, 0): rows.insert(0, stand_in(0, 0, lines))
    flat = [(i, k) for i, c in enumerate(clock["lines"]) for k in range(c["last"] - c["first"] + 1)]
    for _ in range(4 * len(flat)):
        d = lengths(rows, lines); j = max(range(len(d)), key=lambda x: d[x])
        if d[j] <= LONGEST_S and sum(d) / len(d) <= MEAN_MOST: break
        t = _start(rows[j], clock) + d[j] / 2
        cut = min((p for p in flat if _start({"line": p[0], "word": p[1]}, clock) > _start(rows[j], clock)), key=lambda p: abs(_start({"line": p[0], "word": p[1]}, clock) - t), default=None)
        if cut is None or (cut[0], cut[1]) in {(r["line"], r["word"]) for r in rows}: break
        crop = WORDS["crop"][(WORDS["crop"].index(rows[j]["crop"]) + 1) % len(WORDS["crop"])]
        if rows[j]["kind"] == "picture": rows.insert(j + 1, dict(stand_in(cut[0], cut[1], lines, rows[j]), crop=crop))      # a picture is never split into two pictures
        else: rows.insert(j + 1, dict(rows[j], line=cut[0], word=cut[1], crop=crop, camera="snap", words="", sound="", place=lines[cut[0]]["place"]))
    return rows


SHOTS = """STEP: THE SHOT TABLE. The film looks like a quick drawn comic: a library of figures drawn once, moved by code. Write the rows of the lines below, about 21 a minute,
a shot of 2.9 seconds on average and never over 4.5 seconds. A row starts on a word of a line. Answer ONLY with this JSON:
{"rows": [{"line": line number, "word": index of the word inside the line on which the shot starts, "kind": "%(kind)s", "place": "the line's place",
  "crop": "%(crop)s", "light": "%(light)s", "who": [{"person": "%(people)s", "pose": "%(poses)s", "face": "%(faces)s", "at": [x, y shares of the frame where the feet stand], "scale": 1.0}],
  "move": "%(move)s", "camera": "%(camera)s", "thing": {"what": "a file or one plain word", "at": [x, y], "motion": "%(motion)s"} or null, "words": "text on the picture or empty", "sound": "a recording's name or empty",
  "draw": "kind picture only: the order words for the picture maker, what the whole drawn picture shows, at most 60 words; else empty",
  "wants": "3 to 14 words: what somebody in the picture wants or fears RIGHT NOW (want, must, needs, hopes, fears, afraid, tries, dreads, longs, desperate, before, unless, so that); empty only for count, map, word, sign or a row with nobody in it",
  "beats": [{"at": 0.0 to 1.0 of the shot, "who": 0 or 1, "pose": "a pose or null", "face": "a face or null", "look": "left|right|you|null"}],
  "props": [{"what": "one plain word", "at": [x, y], "scale": 0.4, "keep": true for the object that carries the idea}],
  and in "thing" a "path" when it has a life of its own: [{"at": 0.0 to 1.0, "xy": [x, y], "state": "its drawing", "motion": "hop|leap|run|hang|stop", "flip": true to face left}], 2 to 10 keys}]}
OPTIONAL, each where it helps:
"holds" in a person: {"what": "one plain word", "text": "up to 3 short lines or empty", "scale": 1.0, "until": 0.0 to 1.0 or null}, with a pose that has hands (hold, grab, throw, point, hit): the object that carries the idea held, stuck on, eaten, broken, not only spoken of.
"by": "leap" in a person beside its "to": he jumps or dives across, a freeze on a beat stops him in the air.
"states" in a prop: up to 3 [{"at": 0.0 to 1.0, "state": "its next drawing"}]: the thing changes (whole, bitten, broken).
"loop" in "thing": {"states": ["drawing", "drawing"], "every": 0.2, "from": 0.0, "to": 1.0}: chewing, breathing, a tail.
"focus": [x, y] of the place in a face shot: what he looks at stays in view beside his head.
"place_state": "a state of the place" (a door shut, open): it changes only from one shot to the next.
MOTION: every shot with a person that lasts over 2 seconds has 1 to 4 "beats" (from that moment the person holds that pose and face); every walk, run and sneak gives the person a "to": [x, y] where the feet arrive.
Never two shots beside each other with the same place, crop and pose. At most 3 freezes a film, each standing still at most 1.5 seconds (its beat late in the shot).
The object that carries the idea (a note with the rule on it, a number, a list, the thing wished for) is a prop with "keep": true where it is first seen and in every shot where the idea strikes.
A picture shows an intention, not a situation: not "he walks to the fridge" but "he must reach the fridge before his sister wakes".
The mix: about half of the shots plain telling; a quarter large faces and reactions (face, hand, thought); about 15 per cent rich moments; and 3 to 6 whole pictures in a long film.
A "picture" row is one whole drawn picture shown large, no figure laid on it: a rich moment that deserves its own drawing. Never two picture rows side by side.
Use ONLY these words; any other word refuses the row."""
SEEN_NOTE = """A line may bring "seen" (what the picture shows while it is said): draw that, it is often the joke; and "shown" (the words on the carrier or a sign then): put them in "words" or a held text."""      # Job 82: beside the lines, not in SHOTS (its length is held)
RESHOOT = """STEP: THE REFUSED ROWS. The rows below were refused, each with why. Write each again, in the same form, keeping its i. Answer ONLY with this JSON: {"rows": [{"i": row number, ...the row}]}"""


def _shots_system(people, power=False):
    w = {k: "|".join(v) for k, v in WORDS.items()}; w.update(people="|".join(sorted(people)), poses="|".join(POSES), faces="|".join(FACES))
    law = ("Where POWER_LAW and LONG_LAW differ, POWER_LAW holds.\n" + power_law().strip()) if power and power_on() else ""
    return _prompt(SHOTS % w, FIVE_LAWS, law, ONLY_JSON)      # 27 Dec 2026: a power film's shot writer gets POWER_LAW beside the shot words; a plain film's order is unchanged


def _read_rows(d):
    rows = d["rows"]
    if not isinstance(rows, list) or not rows: raise ValueError("no rows")
    return rows


def shots_step(lines, spine, purse, ask, book):
    """Steps 9 and 10: the rows in PARTS parts, the refused rows mended once, a row still refused stood in for by code; then the table is filled so that no shot is too long."""
    people = cast(lines, spine); n = len(lines); cut = [round(k * n / PARTS) for k in range(PARTS + 1)]
    def part(p):
        shown = json.dumps([{"i": i, "say": lines[i]["say"], "who": lines[i]["who"], "place": lines[i]["place"], "words": len(lines[i]["say"].split()),
                             **{k: lines[i][k] for k in ("seen", "shown") if lines[i].get(k)}} for i in range(cut[p], cut[p + 1])])
        return book.get(f"shots{p + 1}", purse, lambda: ask_read(purse, ask, "shots", _shots_system(people, _power_film(spine)), _prompt(SEEN_NOTE, "THE LINES\n" + shown), _read_rows))
    rows = [r for got in in_one_order(PARTS, part) for r in got]
    bad = {i: _row_faults(r, lines, people) for i, r in enumerate(rows)}; bad = {i: f for i, f in bad.items() if f}
    if bad:
        whole = ""
        try:
            from whatifs import wholelook as WL
            if WL.on(): whole = WL.mend_text({"rows": rows, "lines": lines, "paper": spine}, estimate(lines))      # 27 Dec 2026: the whole look's faults (at most 12) join this same mend; no call is added
        except Exception as e:
            from whatifs.core import log, scrub
            log(f"comic writing: the whole look was not counted for the mend ({scrub(e)[:100]})", "WARN", purse.ep)
        shown = json.dumps([{"i": i, "row": rows[i], "faults": f} for i, f in bad.items()])
        got = book.get("reshoot", purse, lambda: ask_read(purse, ask, "reshoot", _shots_system(people, _power_film(spine)), _prompt(RESHOOT, "REFUSED ROWS\n" + shown, whole), _read_rows)) or []      # None = left out for the money
        for r in got:
            i = _int(r.get("i")) if isinstance(r, dict) else -1
            if i in bad: rows[i] = {k: v for k, v in r.items() if k != "i"}
    out = []
    for r in rows:
        if _row_faults(r, lines, people):
            i = r.get("line") if isinstance(r, dict) and isinstance(r.get("line"), int) and 0 <= r["line"] < n else 0; w = r.get("word") if isinstance(r.get("word"), int) else 0
            r = stand_in(i, w if 0 <= w < len(lines[i]["say"].split()) else 0, lines, r)
        out.append(r)
    return liven(keep_idea(once(put_shown(fill(out, lines), lines)), lines, spine), lines)


def put_shown(rows, lines):
    """Job 82: a line's "shown" (the words on the carrier or a sign) stands on the picture: where no row of that line shows them, in its words or a held text, its first row with empty words takes them."""
    out = [dict(r) for r in rows]; first = {}
    for k, r in enumerate(out): first.setdefault(r.get("line"), []).append(k)
    for i, ks in first.items():
        t = (lines[i].get("shown") or "") if isinstance(i, int) and 0 <= i < len(lines) else ""
        has = lambda r: t.lower() in (str(r.get("words") or "") + " " + " ".join(str((p.get("holds") or {}).get("text") or "") for p in r.get("who") or [] if isinstance(p, dict) and isinstance(p.get("holds"), dict))).lower()
        if not t or any(has(out[k]) for k in ks): continue
        k = next((k for k in ks if not str(out[k].get("words") or "").strip()), None)
        if k is not None: out[k]["words"] = t
    return out


def once(rows):
    """K86: a word or number already shown inside the picture (a held thing, a phone, a prop) is not written a second time as letters beside it. A sign's words ARE its picture."""
    bare = lambda t: " " + " ".join(re.findall(r"[a-z0-9]+", re.sub(r"(?<=\d),(?=\d)", "", str(t or "").lower()))) + " "
    out = []
    for r in rows:
        inside = [(p.get("holds") or {}).get("text") for p in r.get("who") or [] if isinstance(p, dict) and isinstance(p.get("holds"), dict)] + [q.get("text") for q in r.get("props") or [] if isinstance(q, dict)]
        w = bare(r.get("words"))
        if r.get("kind") != "sign" and w.strip() and any(w in bare(t) for t in inside if t): r = dict(r, words="")
        out.append(r)
    return out


GOES = ("walk", "run", "sneak")
FELT_FACES = {"wonder": "surprised", "warm": "happy", "suspense": "scared"}      # a line's "felt" (FELT) carried as a face the drawer has


def felt_face(line):
    """The feeling the line itself says, as a face, else None: its "face" first, then its "felt", then hurt (sad) or danger (scared); a joke is told with a straight face. Counted on 23 films, 27 Dec 2026: never a feeling the paper does not carry."""
    l = line or {}; f = str(l.get("face") or "").strip().lower()
    if f in FACES and f != "blink": return f
    felt = str(l.get("felt") or "").strip().lower()
    if felt in FELT_FACES: return FELT_FACES[felt]
    if l.get("hurt"): return "sad"
    if l.get("danger"): return "scared"
    return None


def face_to(who, line):
    """Who of the picture wears the line's feeling: the one who says it when he stands in it, else the hero when he does, else nobody (None)."""
    names = [str(p.get("person") or "").strip().lower() for p in who or []]
    for want in (str((line or {}).get("who") or "").strip().lower(), "hero"):
        if want and want in names: return names.index(want)
    return None


def life_look(row, line, k=0):
    """Where the eyes go when the line carries no feeling (counted on 23 films, 27 Dec 2026: only life): to the one who speaks, else to the thing that moves, left/right/you for the drawn road; None = nowhere named."""
    row = row or {}; who = [p for p in row.get("who") or [] if isinstance(p, dict)]
    if not (0 <= k < len(who)): return None
    at = (who[k].get("at") or [0.5, 0.5]); x = float(at[0]) if isinstance(at, (list, tuple)) and at else 0.5
    toward = lambda tx: "left" if tx < x - 1e-9 else "right" if tx > x + 1e-9 else "you"
    speaker = str((line or {}).get("who") or "").strip().lower()
    for j, p in enumerate(who):
        if j != k and speaker and str(p.get("person") or "").strip().lower() == speaker:
            q = p.get("at") or [0.5, 0.5]; return toward(float(q[0])) if isinstance(q, (list, tuple)) and q and isinstance(q[0], (int, float)) else "you"
    th = row.get("thing") if isinstance(row.get("thing"), dict) else {}
    q = th.get("at") if isinstance(th, dict) else None
    if isinstance(q, (list, tuple)) and q and isinstance(q[0], (int, float)): return toward(float(q[0]))
    to = who[k].get("to")
    if isinstance(to, (list, tuple)) and to and isinstance(to[0], (int, float)): return toward(float(to[0]))
    return None


def liven(rows, lines):
    """Job 80, more motion: code makes sure of what the order asks. Every shot with a person over 2.0 s that the writer gave no beat, path or "to" gets a beat (its face turns);
    every walk, run and sneak gets a "to" (across a third of the frame, the way it faces, inside the frame; not in a walk kind, whose place goes by); a freeze stands still at most comicshots.FREEZE_MOST_S, from a beat near its end,
    and a film keeps comicshots.FREEZES_MOST of them (the later ones turn); two shots beside each other with the same place, crop and pose: the second takes the next crop."""
    from whatifs import comicshots as CS
    d = lengths(rows, lines); out = []; fz = 0
    for i, r in enumerate(rows):
        r = dict(r); who = [dict(p) for p in r.get("who") or [] if isinstance(p, dict)]; r["who"] = who if isinstance(r.get("who"), list) else r.get("who")
        if r.get("move") == "freeze":
            fz += 1
            if fz > CS.FREEZES_MOST: r["move"] = "turn"
        if who and r.get("move") in GOES and who[0].get("to") is None and r.get("kind") != "walk":      # a walk kind walks on the spot while its place goes by
            x, y = (who[0].get("at") or [0.4, 0.9])[:2]; dx = -0.33 if who[0].get("flip") or x > 0.62 else 0.33; who[0]["to"] = [round(min(0.92, max(0.08, x + dx)), 3), y]
        if r.get("move") == "freeze" and who:
            at = round(max(0.0, 1 - (CS.FREEZE_MOST_S - 0.2) / max(1e-6, d[i])), 3); bs = [b for b in r.get("beats") or [] if isinstance(b, dict)]
            if not bs or float(bs[0].get("at") or 0) < at: r["beats"] = [{"at": at, "who": 0, "face": (bs[0].get("face") if bs else None) or "surprised"}] + [b for b in bs if float(b.get("at") or 0) > at][:CS.BEATS_MOST - 1]
        if who and d[i] > CS.LONG_SHOT_S and not CS._moving(r):
            l = lines[r["line"]] if 0 <= _int(r.get("line")) < len(lines) else {}; k = face_to(who, l); f = None if k is None else felt_face(l)      # counted on 23 films, 27 Dec 2026: the line's own feeling, else only a blink and the eyes to the speaker or the moving thing
            if f and f != who[k].get("face"): r["beats"] = [{"at": 0.5, "who": k, "face": f}]
            else:
                j = k or 0; b = {"at": 0.5, "who": j, "face": "blink"}; lk = life_look(r, l, j)
                if lk: b["look"] = lk
                r["beats"] = [b]
        if out and CS._pose0(r) and (out[-1].get("place"), out[-1].get("crop"), CS._pose0(out[-1])) == (r.get("place"), r.get("crop"), CS._pose0(r)):
            r["crop"] = WORDS["crop"][(WORDS["crop"].index(r["crop"]) + 1) % len(WORDS["crop"])] if r.get("crop") in WORDS["crop"] else "whole"
        out.append(r)
    return out


def _names(text, name): return bool(name) and re.search(rf"\b{re.escape(name)}s?\b", str(text or "").lower()) is not None


def keep_idea(rows, lines, spine):
    """Job 80: the object that carries the idea (the spine's carrier) stays in view. It is a prop with "keep": true in the row that shows it first and again in every row of a line
    where the idea strikes; every other row whose line or "wants" names it shows it too (a prop, "keep" false). A picture row says it in its draw. Code, not the writer, puts it there."""
    name = carrier_of((spine or {}).get("carrier")) if (spine or {}).get("carrier") else ""
    if not name: return rows
    from whatifs import comicshots as CS
    shows = lambda r: name in {CS._name(q.get("what")) for q in r.get("props") or [] if isinstance(q, dict)} | ({CS._name((r.get("thing") or {}).get("what"))} if isinstance(r.get("thing"), dict) else set())
    said = lambda r: _names(lines[r["line"]]["say"] if 0 <= _int(r.get("line")) < len(lines) else "", name) or _names(r.get("wants"), name)
    first = next((i for i, r in enumerate(rows) if shows(r)), None)
    if first is None: first = next((i for i, r in enumerate(rows) if said(r) and r.get("kind") != "picture"), next((i for i, r in enumerate(rows) if r.get("kind") != "picture"), None))
    strikes = {i for i, r in enumerate(rows) if 0 <= _int(r.get("line")) < len(lines) and lines[r["line"]].get("strike")}
    out = []
    for i, r in enumerate(rows):
        r = dict(r); keep = i == first or i in strikes
        if not (keep or said(r)): out.append(r); continue
        if r.get("kind") == "picture":
            if not _names(r.get("draw"), name): r["draw"] = f"{str(r.get('draw') or '').rstrip('. ')}, the {name} in plain view".strip(", ")
            out.append(r); continue
        props = [dict(q) for q in r.get("props") or [] if isinstance(q, dict)]; mine = next((q for q in props if CS._name(q.get("what")) == name), None)
        if mine: mine["keep"] = bool(mine.get("keep")) or keep
        else:
            th = r.get("thing") if isinstance(r.get("thing"), dict) else {}; at = [0.82, 0.62] if not th or abs(float((th.get("at") or [0, 0])[0]) - 0.82) > 0.15 else [0.18, 0.62]
            props = props[:1] + [{"what": name, "at": at, "scale": 0.45, "keep": keep}]
        r["props"] = props; out.append(r)
    return out


def run(idea, ep, ask=None, spent=None, keep=None, stop=None, work=None, next_title="", tries=(1, 1), points=()):
    """The comic film's writing: {"paper", "lines", "chapters", "rows", "rupees": {"usual", "most"}, "left"}. next_title (else idea["next"]) is the next film's name, put in by code."""
    spine, lines, chapters, book, purse = write(idea, ep, ask, spent, keep, stop, work, next_title or idea.get("next") or "", tries, points)
    if spine.get("moments"):
        from whatifs.core import log
        log("comic writing: the big moments land at " + ", ".join(f"{m['hit']:.0f}" for m in moments_at(spine, estimate(lines))) + " s, by the clock before the voices", "INFO", ep)
    from whatifs import stagewrite as ST
    if ST.wanted(book) or painted_told(): return dict(ST.run(spine, lines, chapters, book, purse, ask or _door), guessed=spine.get("guessed") or _no_guess())      # a film of our own stage: its rooms and its own rows; the guesses stand on its script too
    rows = shots_step(lines, spine, purse, ask or _door, book)
    left = rows_faults(rows, lines, cast(lines, spine)) + counts(lines, estimate(lines), rows=rows, spine=spine)
    if spine.get("telling") or STANDS:      # the words are final (JOB K17 C: or their form stands): what they break is a note, what the shots or an unsafe word break holds
        noted = set(counts(lines, estimate(lines), spine=spine)); left = [x for x in left if x not in noted or "unsafe:" in x]
    if left: raise Held("the shot table still breaks: " + "; ".join(left[:6]))
    return {"paper": spine, "lines": lines, "chapters": chapters, "rows": rows, "guessed": spine.get("guessed") or _no_guess(), "rupees": {"usual": round(book.usual, 2), "most": round(book.top, 2)}, "left": purse.left, "soft": soft_faults(spine) + paper_notes(spine)}


def finish(own, ep, ask=None, spent=None, keep=None, stop=None, work=None):
    """A paper the desk closed by hand: its words and the parts it brings stand as they are; its chapters, its rooms and its shot table are asked as for any film where it has none."""
    from whatifs import stagewrite as ST
    ask = ask or _door; purse = Purse(ep, spent, keep, stop); book = Book(ep, work); lines = own["lines"]; order = own.get("cover_order")
    if order: book.get("cover_order", purse, lambda: order)
    ch = own.get("chapters") or ST.chapters_step(lines, own.get("title") or "", purse, ask, book)
    if own.get("rows"): return dict(own, chapters=ch)
    got = ST.run(own["paper"], lines, ch, book, purse, ask, painted=own.get("painted") is True or own["paper"].get("painted") is True); return {**got, **own, "chapters": ch, "rooms": got["rooms"], "drawer": got["drawer"]}


# ------------------------------------------------------------------ part 5: the ends (the law's section THE ARC AND THE ENDS)
CHAPTERS = (8, 12)
NEXT = "NEXT_FILM"              # the old tail into a next film: no line may carry it
FIRST_S = 30.0
GREETING = re.compile(r"\b(?:hello|hi|hey|welcome|greetings|good (?:morning|evening|afternoon))\b", re.I)


def tail_faults(lines):
    """The film ends at most filmlaws.END_AFTER_S after the line that answers its last question, and speaks of no next film. Where the question to the viewer follows the answer (filmlaws.asking),
    only that line may stand after it, it starts at most filmlaws.ASK_BY_S after the answer, and the seconds to the end count from it."""
    T, end = times(estimate(lines)); F = [f"line {i}: it speaks into a next film: cut that." for i, l in enumerate(lines) if NEXT in l["say"]]
    said = [i for i, l in enumerate(lines) if l.get("answer")]
    if said:
        a, q = said[-1], FL.asking(lines); i = a if q is None else q
        if q is not None:
            F += [f"line {k}: after the answer only the question to the viewer may stand: cut this line." for k in range(a + 1, len(lines)) if k != q]
            if T[q][0] - T[a][1] > FL.ASK_BY_S + 0.01: F.append(f"line {q}: the question to the viewer starts {T[q][0] - T[a][1]:.1f} s after the answer: start it at most {FL.ASK_BY_S:g} s after it.")
        after = end + _hold(lines[-1]) - T[i][1]
        if after > FL.END_AFTER_S + 0.01: F.append(f"line {i}: the film goes on {after:.1f} s after {'its last question is answered' if q is None else 'its question to the viewer'}: end it at most {FL.END_AFTER_S:g} s after this line.")
    return F


def chapter_faults(lines, chapters, title=""):
    """What the chapters break of it: their number, and a name that tells the end."""
    from whatifs import storyshort as SS
    T, _end = times(estimate(lines)); F = []
    if not CHAPTERS[0] <= len(chapters) <= CHAPTERS[1]: F.append(f"at 0 s: {len(chapters)} chapters, not {CHAPTERS[0]} to {CHAPTERS[1]}")
    known = SS.own(title) | SS.own(" ".join(l.get("who") or "" for l in lines)) | SS.own(" ".join(n for l in lines for n in l.get("name") or []))
    spoil = SS.own(" ".join(l["say"] for l in lines if l.get("answer"))) - known
    for c in chapters:
        hit = SS.own(c["name"]) & spoil; i = c.get("line") or 0
        if hit: F.append(f"at {T[i][0] if 0 <= i < len(T) else 0:.0f} s: the chapter '{c['name']}' tells the end ({', '.join(sorted(hit))})")
    return F


def ends(lines, chapters, title=""):
    """What the ends of the law break, as "at 83 s: ...": 8 to 12 chapters, none telling the end (a telling word of the title's answer that the title and the names do not
    already say), no tail after the last answer (tail_faults), no greeting in the first 30 s."""
    from whatifs import storyshort as SS
    T, end = times(estimate(lines)); F = chapter_faults(lines, chapters, title)
    for f in tail_faults(lines): i = int(f.split(":")[0].split()[1]); F.append(f"at {T[i][0]:.0f} s: a line speaks into a next film" if "into a next film" in f else f"at {T[i][0]:.0f} s: {f.split(': ', 1)[1]}")
    F += [f"at {T[i][0]:.0f} s: a greeting" for i, l in enumerate(lines) if T[i][0] < FIRST_S and GREETING.search(l["say"])]
    return F
