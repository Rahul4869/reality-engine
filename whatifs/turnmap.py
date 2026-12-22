"""The turn map (C1a, 22 Dec 2026): a long video turns on ONE person near its middle and its chapters are named for scenes; one re-ask, one rewrite, then the best plan goes on and it is said - nothing here holds a film. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json, re
from whatifs.core import log, note_degraded, scrub

# Shares of the film. Basis: where the most-replayed peak of the 20 biggest long videos of 7 channels of the niche starts (watch pages read 17 Dec 2026).
AIM = (0.45, 0.60)          # where the person's turn is PLANNED to begin: the top peak of 9 of the 20 starts here
HARD = (0.35, 0.75)         # the range a script is kept in without a rewrite: the top peak of 15 of the 20
SECOND = (0.65, 0.85)       # where the second, smaller turn is planned: one of the three top peaks lies at 65-80% in 12 of the 20
NAME_MOST = 40              # the most characters of a chapter's name (episode.chapters cuts it there)
_ASKS = re.compile(r"\s*(?:what|why|how|who|which|would|could|can|is|are|do|does|did|should|will)\b", re.I)      # a name that opens like a question; "when" and "where" open scenes too

def _beats(bible):
    b = bible.get("beats") if isinstance(bible, dict) else None
    return [x for x in b if isinstance(x, dict)] if isinstance(b, list) else []

def _n(beat, i=0):
    try: return int(beat.get("n"))
    except (TypeError, ValueError): return i + 1

def _is(beat, mark): return str(beat.get("turn") or "").strip().lower() == mark

def _bad_name(name):
    s = str(name or "").strip()          # a long one is no fault: chapter_name cuts it at a word, for nothing
    return not s or "?" in s or s.lower() == "intro" or bool(_ASKS.match(s))

def _tidy(name):
    s = " ".join(str(name or "").replace("?", " ").split())
    return s if len(s) <= NAME_MOST else (s[:NAME_MOST + 1].rpartition(" ")[0] or s[:NAME_MOST]).rstrip(" ,;:-")

def chapter_name(beat, i=0):
    """The name a viewer reads: the scene's own, else the beat's purpose (a plan written before the turn map), else its number; cut at a word."""
    return _tidy(beat.get("chapter")) or _tidy(beat.get("purpose")) or f"Part {_n(beat, i)}"

def big(bible):
    """The number of the beat marked turn=big, or None."""
    return next((_n(b, i) for i, b in enumerate(_beats(bible)) if _is(b, "big")), None)

# ------------------------------------------------------------------ the plan
def plan_issues(bible):
    """What is wrong with the plan's turn and its chapter names, in words for the one re-ask; [] = a good plan."""
    bs = _beats(bible); at = [i for i, b in enumerate(bs) if _is(b, "big")]; out = []
    if len(at) != 1: out.append(f'exactly ONE beat carries "turn":"big" (this plan has {len(at)})')
    elif at[0] in (0, len(bs) - 1): out.append('the beat with "turn":"big" is never the first or the last beat')
    elif not str(bs[at[0]].get("who") or "").strip(): out.append('the beat with "turn":"big" names in "who" the person it happens to')
    bad = [str(_n(b, i)) for i, b in enumerate(bs) if _bad_name(b.get("chapter"))]
    if bad: out.append(f'the "chapter" of beat {", ".join(bad)} is not a scene\'s name (at most {NAME_MOST} characters, never a question, never "Intro")')
    return out

def settle(bible):
    """A plan with exactly one middle turn and no bad chapter name, made by code: of the marked middle beats (of all middle beats when none is marked)
    the one whose even share of the film lies nearest the aim's middle keeps the turn; a bad chapter becomes its own words without the question, else
    the beat's purpose, else its number. A good plan, and one without a middle beat, comes back as it is."""
    bs = _beats(bible); mid = range(1, len(bs) - 1)
    if not mid or not plan_issues(bible): return bible
    keep = min([i for i in mid if _is(bs[i], "big")] or mid, key=lambda i: abs(i / len(bs) - sum(AIM) / 2))
    out = []
    for i, b in enumerate(bs):
        b = dict(b, turn="big" if i == keep else "second" if _is(b, "second") and i > keep else "")
        if _bad_name(b.get("chapter")): b["chapter"] = next((t for t in (_tidy(b.get("chapter")), _tidy(b.get("purpose"))) if not _bad_name(t)), f"Part {_n(b, i)}")
        out.append(b)
    return dict(bible, beats=out)

def plan(bible, again):
    """The bible the film is written from: a plan with a fault is asked for ONCE more (`again(prompt)`), the better of the two goes on, and what is still
    wrong is settled by code. Never raises, never asks twice."""
    bad = plan_issues(bible)
    if not bad: return bible
    log(f"turn map: the plan has {len(bad)} fault(s) in its turn or its chapter names - asked again once", "WARN")
    try:
        new = again("Write the bible again: keep everything of YOUR BIBLE below but mend these: " + "; ".join(bad) + ".\nYOUR BIBLE: " + json.dumps(bible, ensure_ascii=False)[:12000])
        if _beats(new) and len(plan_issues(new)) < len(bad): bible, bad = new, plan_issues(new)
    except Exception as e: log(f"turn map: the second plan failed ({scrub(e)[:120]}) - the first goes on", "WARN")
    if bad: log(f"turn map: {len(bad)} fault(s) left after the one re-ask - settled by code, the film goes on", "WARN")
    return settle(bible)

def _range(share, words): return f"between word {round(share[0] * words)} and word {round(share[1] * words)}"

def writer_brief(bible, words):
    """The writer's own lines about the turn: which beat, whose, and the words between which it must begin; '' for a plan without one."""
    n = big(bible)
    if n is None: return ""
    b = next(x for x in _beats(bible) if _is(x, "big")); who = str(b.get("who") or "").strip(); stake = str(b.get("stake") or "").strip()
    t = (f"THE BIG TURN: BEAT {n} is THE BIG TURN of this video. Something changes there for {who or 'the person the viewer cares for most'}"
         + (f" (at stake: {stake})" if stake else "") + ". Play it as a scene we are inside - what that person does, says or loses - never as a lesson; any "
         f"science it needs is said before it or after it. Its first line must begin {_range(AIM, words)} of your {words}, so size the beats before it to fit.")
    s = next((_n(x, i) for i, x in enumerate(_beats(bible)) if _is(x, "second")), None)
    return t if s is None else t + f" BEAT {s} is the second, smaller turn: it begins {_range(SECOND, words)}."

# ------------------------------------------------------------------ the script
def _count(text, bible):
    """(spoken words before the big turn's beat, all spoken words), or None: no turn in the plan, or its '## BEAT' heading is not in the script."""
    from whatifs import voice as VO
    from whatifs.org import audience as AUD, inside as INS
    n = big(bible)
    if n is None: return None
    clean, beats = INS.line_beats(text); units = VO.parse_script(clean, line_beats=beats)
    at = next((i for i, u in enumerate(units) if u.beat == n), None)
    if at is None: return None
    w = [len(AUD.spoken(u.text).split()) for u in units]
    return (sum(w[:at]), sum(w)) if sum(w) else None

def place(text, bible):
    """Where the person's turn begins, as a share of the spoken words; None = it cannot be told (never a fault)."""
    c = _count(text, bible)
    return c[0] / c[1] if c else None

def off(text, bible):
    """How far outside HARD the turn begins (0 = inside it; 1 = it cannot be told)."""
    t = place(text, bible)
    return 1.0 if t is None else max(HARD[0] - t, t - HARD[1], 0.0)

def script_issues(text, bible):
    """For the writers' ONE fix (enforce.fix_all, tag TURN FIX): one instruction when the turn begins outside HARD; [] otherwise."""
    c = _count(text, bible)
    if not c or not off(text, bible): return []
    late = c[0] / c[1] > HARD[1]
    return [f"THE BIG TURN IS IN THE WRONG PLACE: BEAT {big(bible)} begins at word {c[0]} of {c[1]} ({c[0] / c[1]:.0%}); it must begin {_range(AIM, c[1])}. "
            + ("Tighten the beats before it and give the words to it and the beats after it" if late else "Give the beats before it more to see and tighten the beats after it")
            + "; keep the order of the beats, every '## BEAT n' heading and the total length"]

# ------------------------------------------------------------------ the finished voice
def heard(units, total_s, bible):
    """Where the person's turn begins in the narration as it was SPOKEN, as a share of the film (kept in the episode's draw as `turn_at`); None = it
    cannot be told. Outside HARD it is said in the log and in the episode's notes, and the film goes on. Numbers only: the log is public."""
    n = big(bible); at = next((float(u["start"]) for u in units or [] if n is not None and u.get("beat") == n), None)
    if at is None or not total_s:
        log("turn map: the turn's place cannot be told (no beat of the plan is marked, or its heading is not in the script)", "WARN"); return None
    t = round(at / total_s, 3); said = f"the person's turn begins at {t:.0%} of the film (range {100 * HARD[0]:g}-{HARD[1]:.0%})"
    if HARD[0] <= t <= HARD[1]: log("turn map: " + said)
    else: note_degraded(said)
    return t
