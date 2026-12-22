"""A refused Short teaches the next one: the reasons of a form's last nos, in plain words, go to the step that can mend them, and he is told the true reason of a fault that keeps coming back. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, re
from whatifs.core import S, log, store, iso, parse_iso, scrub

# LESSONS 1 (22 Dec 2026, NO_HANDS row 16). A no is read where it is kept: the film judge's verdict and the stills answer (publicdoor), the finished file's
# gate (Feature_Ledger, stage short_file), the Short's own status. What is passed on is OUR line for the fault - never a judge's question, mark or words:
# a writer told those would learn to please the judge, not to mend the film.
MOST, WINDOW, SAME = 5, 10, 3            # the most reasons told at once; a reason unseen in so many Shorts drops out; the same one so many times = he is told
STEPS = ("write", "picture", "clip", "voice")
MOST_CHARS = {"write": 1000, "picture": 135, "clip": 170, "voice": 30}
STAGE, FEATURE, RECORD = "lessons", "file_gate", "RECORD"      # tab Feature_Ledger: a stage and a status of its own (no PASS, no FAIL) - what the file's gate found, where only his card carried it

FAULTS = {      # say = as he reads it; a step's words = what that step is told; only = the picture or clip it is said to; code = mended by code already, told to no maker
    "too_long": {"say": "it ran too long", "write": "It ran too long: fewer words, and no thought said twice."},
    "too_short": {"say": "it was too short", "write": "It was too short: one more real turn, with a picture of its own."},
    "slow_pictures": {"say": "one picture stayed on the screen too long", "write": "One picture stayed on the screen too long: shorter sentences, a new scene for every new thing."},
    "quick_pictures": {"say": "its pictures changed too fast to follow", "write": "Its pictures changed too fast to follow: fewer scenes, each with a full sentence."},
    "late_first_cut": {"say": "its first picture stayed too long", "write": "The first picture stayed too long: a very short first sentence, and the second scene is already the next event."},
    "long_last": {"say": "its last picture stayed too long", "write": "The last picture stayed too long: end on one short sentence."},
    "dark_first": {"say": "its first picture was too dark on a phone", "write": "The first picture was too dark on a phone: set it in bright open daylight.",
                   "picture": "Bright open daylight falls on the subject.", "only": "first"},
    "voice_slow": {"say": "its voice was too slow", "write": "The voice was too slow: short everyday words, no trailing dots, no lists.", "voice": "a little quicker"},
    "voice_fast": {"say": "its voice was too fast to follow", "write": "The voice was too fast to follow: fewer words in each sentence.", "voice": "a little slower"},
    "fade": {"say": "its end went dark", "clip": "It stays bright and in full view up to its last moment."},
    "figure": {"say": "the man did not look the same all the way through", "only": "figure",
               "write": "The man did not look the same all the way through: the same clothes in every picture, and no word about his face, age or hair.",
               "picture": "Exactly the man of the reference sheet, nothing about him changed.", "clip": "The man keeps his face, hair and clothes to the last moment."},
    "style": {"say": "its pictures did not look made by one hand", "write": "The pictures did not look made by one hand: no picture names a style, a lens or an art form of its own.",
              "picture": "Made by the same hand as every other picture of the film."},
    "pictures_off": {"say": "its pictures showed something else than the voice told",
                     "write": "The pictures showed something else than the voice told: each picture is the very thing its sentence names, while it happens."},
    "hard_captions": {"say": "its captions were hard to read", "write": "Its captions were hard to read: short common words, no symbols, no long numbers, and no lettering inside a picture.",
                      "picture": "Every surface is blank, without letters."},
    "misdrawn": {"say": "a hand, a face or some lettering in it was drawn wrong", "write": "A hand, a face or some lettering was drawn wrong: hands and faces small or turned away, no signs, no screens.",
                 "picture": "Hands and face simple and at rest, every surface blank.", "clip": "Every shape stays whole; hands and faces keep their form."},
    "no_ending": {"say": "it stopped without finishing its story", "write": "It stopped without finishing its story: the last sentence is the outcome itself, said in full."},
    "weaker": {"say": "it was weaker than strong Shorts of its kind",
               "write": "It was weaker than strong Shorts of its kind: the danger stands in the first sentence, every scene makes it worse, and one turn nobody sees coming."},
    "stood_still": {"say": "parts of it stood still", "write": "Parts of it stood still: every picture names something that is moving.", "clip": "Something large keeps moving the whole time."},
    "still_open": {"say": "its first seconds stood still", "write": "The first seconds stood still: the first scenes are actions already under way.", "clip": "The movement is already under way at the start."},
    "copied": {"say": "its pictures were near copies of an earlier Short's", "write": "Its pictures were near copies of an earlier Short's: another place, another distance and another hour of the day."},
    "weak_look": {"say": "its pictures looked plain", "write": "Its pictures looked plain: one bold subject in a real place, seen from low, high or very near.", "picture": "Bold sunlight, deep shadows, one large subject."},
    "jump": {"say": "a picture jumped in the middle of its scene", "clip": "One unbroken take from start to end."},
    "alike": {"say": "two scenes in a row looked like one", "write": "Two scenes in a row looked like one: change the place or the distance from each picture to the next."},
    "not_understood": {"say": "a viewer who saw only the film did not understand it",
                       "write": "A viewer who saw only the film did not understand it: say in the first two sentences what happens and to whom, in everyday words, and show exactly that."},
    "picture_wrong": {"say": "one of its pictures could not be drawn without a fault", "write": "One picture could not be drawn without a fault: plain subjects that are easy to draw, no crowds, no hands close up."},
    "untrue": {"say": "a line in it was not true", "write": "A line in it was not true: say no more than science supports, and no exact number that was not given to you."},
    "sound_late": {"say": "its sound did not start at once", "code": True}, "music_off": {"say": "its music was too loud or too soft under the voice", "code": True},
    "small_words": {"say": "its words were too small for a phone", "code": True}}

PACE = {"length_s<": "too_short", "length_s>": "too_long", "median_shot_s<": "quick_pictures", "median_shot_s>": "slow_pictures", "longest_shot_s>": "slow_pictures",
        "third_rate_per_10s<": "slow_pictures", "first_change_s>": "late_first_cut", "last_shot_s>": "long_last", "frame0_light<": "dark_first", "words_per_s<": "voice_slow", "words_per_s>": "voice_fast"}
ROWS = {"explaining is a no": "pictures_off", "captions_ok is a no": "hard_captions", "look_ok is a no": "misdrawn", "ends_clean is a no": "no_ending", "the figure changes": "figure"}      # filmjudge.film_verdict's words for a settled no
CHECKS = {"short_moving": "stood_still", "short_open_move": "still_open", "short_first": "dark_first", "short_variety": "copied", "short_look": "weak_look", "short_scenes": "alike",
          "short_stranger": "not_understood", "short_sound": "sound_late", "short_bed": "music_off", "short_type": "small_words"}

def on(): return S("SHORT_LESSONS_ON", bool)

def of_judge(ev, noes=()):
    """The faults one refusal of the film judge names (its evidence; `noes` = the stills answer's): a number nobody could read is no fault of the film."""
    from whatifs import filmjudge as FJ
    out, m, why = [], ev.get("measures") or {}, str(ev.get("why") or "")
    for k in ev.get("gates") or []:
        if k == "fade": out += ["fade"] if m.get(k) is True else []; continue
        lo, hi = FJ.GATES.get(k) or (None, None); v = m.get(k)
        for x in v if isinstance(v, (list, tuple)) else [v]:
            if x is not None: out.append(PACE.get(k + ("<" if lo is not None and x < lo else ">" if hi is not None and x > hi else "")))
    if ev.get("stills") == "fail": out += [k for k in (noes or ["figure"]) if k in ("figure", "style")]
    if why.startswith("the rows:"): out += [f for w, f in ROWS.items() if w in why]
    if why.startswith("the choice:"): out.append("weaker")
    return [k for k in dict.fromkeys(out) if k]

def of_check(check, said):
    """The fault one failed check of the finished file names ('' = none known); `said` = what it found."""
    return "jump" if check == "short_scenes" and "jump" in str(said) else CHECKS.get(check, "")

def of_pace(said):
    """The faults in the pace gate's words (shorts2._film_pace: FILM_PACE_SAYS with the film's own numbers), read as the film judge's."""
    from whatifs import shorts2 as SH
    m = {}
    for k, w in SH.FILM_PACE_SAYS.items():
        head, num, tail = w.partition("{}"); g = re.search(re.escape(head) + (r"([\d.]+(?:, [\d.]+)*)" + re.escape(tail) if num else ""), str(said))
        if g: m[k] = [float(x) for x in g.group(1).split(", ")] if num else True
    return of_judge({"gates": list(m), "measures": m})

def keep(ep, failed):
    """What the finished file's gate found, on record ([(check, words)]): the pace gate's words stood only on his card. Never raises."""
    try: store().append("Feature_Ledger", [{"ts": iso(), "episode_id": str(ep), "stage": STAGE, "feature": FEATURE, "status": RECORD,
                                            "evidence": json.dumps({str(k): str(v)[:400] for k, v in failed}, ensure_ascii=True)[:2000], "promise": ""}])
    except Exception as e: log(f"Short {ep}: why its file was held was not kept for the next Short ({scrub(e)[:100]})", "WARN", ep)

def faults(r, rows):
    """Why this Short was a no, as keys: FAULTS, "gate:<check>" (its script was held: the writers are told by its open memo already) or "broke:<words>" (its
    making broke off). [] = it was no no, he stopped it himself, or nobody could look. `rows` = its own rows on Feature_Ledger, oldest first."""
    from whatifs import shorts2 as SH, publicdoor as PD
    s = str(r.get("status") or "")
    if SH._refused(r): return []
    g = re.match(r"(?:FILE_)?HELD \(([^()]*)", s)
    if g:
        names = [n.strip() for n in g.group(1).split(",") if re.fullmatch(r"\w+", n.strip())]
        if "film_verdict" in names:
            no = next((x for x in reversed(rows) if x.get("stage") == PD.STAGE and x.get("feature") == PD.VERDICT and x.get("status") == "fail"), {})
            return of_judge(PD._ev(no), next((PD._ev(x).get("noes") for x in reversed(rows) if x.get("feature") == PD.STILLS), ()) or ())
        if not SH._made(r): return ["untrue" if n == SH.FACTS else "gate:" + n for n in names]
        said = {x.get("feature"): x.get("evidence") for x in rows if x.get("stage") == "short_file"}
        for x in rows:
            if x.get("stage") == STAGE: said.update(PD._ev(x))
        return [k for k in dict.fromkeys(k for n in names for k in (of_pace(said.get(n)) if n == "film_pace" else [of_check(n, said.get(n))])) if k]
    if not SH._failed(r): return []
    if "pictures not one set" in s: return [k for k in ("figure", "style") if SH.STILLS_SAYS[k] in s]
    if "still faulty" in s: return ["picture_wrong"]
    if "frame 1 stays too dark" in s: return ["dark_first"]
    if "paused" in s: return []
    return ["broke:" + (re.sub(r"\d+", "#", s.split("(", 1)[-1].rstrip(")").strip())[:70] if s.startswith("FAILED") else "its time ran out")]

def last(fmt, since=None):
    """[(row, its faults)] of this form's last Shorts, newest first, as far back as WINDOW of them that show a film or a script (a broken one shows neither)."""
    from whatifs import shorts2 as SH
    mine = [r for r in SH._rows() if r.get("format") == fmt and (SH._made(r) or SH._held(r) or SH._failed(r)) and (not since or (parse_iso(r.get("ts")) or since) > since)]
    mine = sorted(mine, key=lambda r: str(r.get("ts") or ""))[-4 * WINDOW:]; led = {str(r.get("id")): [] for r in mine}; out, n = [], 0
    for x in store().rows("Feature_Ledger"):
        if str(x.get("episode_id")) in led: led[str(x["episode_id"])].append(x)
    for r in reversed(mine):
        f = faults(r, led[str(r.get("id"))]); out.append((r, f)); n += not SH._failed(r) or any(k in FAULTS for k in f)
        if n >= WINDOW: break
    return out

def reasons(fmt):
    """The reasons of this form's last nos (FAULTS keys), newest first, at most MOST; [] with the switch off. Never raises."""
    if not on() or not fmt: return []
    try: return list(dict.fromkeys(k for _r, f in last(fmt) for k in f if k in FAULTS))[:MOST]
    except Exception as e: log(f"the last refusals were not read for the next Short ({scrub(e)[:100]})", "WARN"); return []

def told(step, fmt, keys=None, figure=True, first=True, room=None):
    """What ONE step is told of the last nos: its own lines, newest first, inside its characters (and the `room` its maker's words leave; the newest one
    always goes in). figure / first = does this picture show the man, is it the first one. keys = reasons(fmt), read once by the caller."""
    ks = [k for k in (reasons(fmt) if keys is None else keys) if FAULTS[k].get(step) and not (FAULTS[k].get("only") == "figure" and not figure) and not (step == "picture" and FAULTS[k].get("only") == "first" and not first)]
    most = MOST_CHARS[step] if room is None else min(MOST_CHARS[step], room); out = []
    for k in ks:
        if not out or len(" ".join(out + [FAULTS[k][step]])) <= most: out.append(FAULTS[k][step])
    if not out or step == "voice": return "".join(out[:1])
    return "WHY OUR LAST SHORTS WERE STOPPED (mend each of these in this one; never speak of them): " + " | ".join(out) + "\n" if step == "write" else " ".join(out)

# ------------------------------------------------------------------ he is told the true reason
def _say(k):
    from whatifs import specials as SP
    if k in FAULTS: return FAULTS[k]["say"]
    kind, _, w = k.partition(":")
    return f"its script did not pass {SP.SHORT_CHECK_WORDS.get(w, w.replace('_', ' '))}" if kind == "gate" else f"its making broke off with the same words, '{w}'"

def _again(win, keys=None, count=None):
    """The faults seen SAME times or more in these Shorts (only those in `keys`; `count(row, fault)` = does this one count), the most frequent two."""
    n = {}
    for r, f in win:
        for k in f:
            if (keys is None or k in keys) and (count is None or count(r, k)): n[k] = n.get(k, 0) + 1
    hit = sorted((k for k in n if n[k] >= SAME), key=lambda k: -n[k])[:2]
    if not hit: return ""
    return (f"The same fault stopped {n[hit[0]]} of our last {len(win)} Shorts: {_say(hit[0])}." + (f" And {n[hit[1]]} times: {_say(hit[1])}." if len(hit) > 1 else "")
            + (" The writer and the picture makers are told it each time." if hit[0] in FAULTS and not FAULTS[hit[0]].get("code") else " No other script can mend that.")
            + " If this message comes again, the pipeline cannot mend it alone: send these words to Claude, it needs a repair.")

def _fresh(): return parse_iso(S("RESUMED_AT"))      # K2's rule: what failed before his last Resume is over

def again(rows):
    """(c): the words that take the place of "Nothing for you to do" on the card of a stop (`rows` = the Shorts of its run): '' = no fault came three times."""
    if not on() or not rows: return ""
    try:
        fmt = rows[-1].get("format"); win = last(fmt, _fresh()); ids = {r.get("id") for r in rows}
        w = _again(win, {k for r, f in win if r.get("id") in ids for k in f})
        return w + " The next Short takes another topic and another opening." if w else ""
    except Exception as e: log(f"the reason of the last refusals was not read for his card ({scrub(e)[:100]})", "WARN"); return ""

def tell():
    """(c), asked by every tick (shorts2.due): a fault that came SAME times since it was last told to him - in a row or with good Shorts between - is ONE
    card with the true reason; a stop's card that named it counts. Never raises."""
    if not on(): return
    try:
        from whatifs import notify as NT, shorts2 as SH
        rows = SH._rows()[-4 * WINDOW:]
        if sum(1 for r in rows if SH._held(r) or SH._kept(r) or SH._failed(r)) < SAME: return      # nothing can have come three times: the tick reads no more tabs
        said = [(parse_iso(a.get("created")), str(a.get("text") or "")) for a in store().rows("Owner_Actions")]
        def new(r, k): t = max((a for a, w in said if a and _say(k) in w), default=None); return not t or (parse_iso(r.get("ts")) or t) > t
        for fmt in dict.fromkeys(str(r.get("format") or "") for r in rows[-WINDOW:]):
            win = last(fmt, _fresh()) if fmt else []; w = _again(win, count=new) if win else ""
            if w: NT.send("slot_skipped", w, tier="now", dedupe_key=f"samefault|{win[0][0].get('id')}")
    except Exception as e: log(f"a fault that keeps coming back was not told ({scrub(e)[:120]})", "WARN")
