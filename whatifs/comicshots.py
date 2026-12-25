"""THE COMIC SHOTS: rows of shots on the voice's clock become a film without sound, drawn like a quick comic from a library of art drawn once and moved by code (Job 70). See docs/CURRENT/SYSTEM.md."""
# A shot row (the same words in jobs 69, 70 and 71): {"line", "word", "kind", "place", "crop", "light", "who": [{"person", "pose", "face", "at", "scale"}], "move", "camera", "thing": {"what", "at", "motion"} or null,
# "words", "sound"}. "at" = shares of the frame; for a person it is where the feet stand. The clock: {"words": [{"w", "t0", "t1"}], "lines": [{"first", "last", "who"}]}. check() names every fault with its row and
# its second; film() draws the film. The figures come from whatifs.comicfig (Job 69), imported inside the functions: the library folder (lib) holds the art, this module draws none of it.
from __future__ import annotations
import functools, math

WORDS = {"kind": ("pair", "face", "hand", "crowd", "walk", "map", "count", "split", "word", "sign", "thought"),
         "crop": ("whole", "left", "middle", "right"),
         "light": ("day", "night", "dusk"),
         "move": ("walk", "run", "turn", "point", "grab", "lift", "throw", "fall", "jump", "hug", "shiver", "laugh", "hide", "freeze"),
         "camera": ("snap", "whip", "follow", "pull", "jolt", "drift"),
         "motion": ("still", "comes", "goes", "flies", "drops", "leans", "nods", "hops", "shakes", "becomes", "blows", "bursts", "drains", "covers")}
FIELDS = ("line", "kind", "place", "crop", "light", "who", "move", "camera", "thing", "words", "sound")      # every row has them; "word" may be absent (0)
PERSON = ("person", "pose", "face", "at", "scale")
THING = ("what", "at", "motion")
SHOT_MOST = 4.5                 # seconds a shot may last at most
CHANGES_LEAST = 17              # cuts in any minute at least (we aim at 21); a film shorter than a minute needs its share of 17
KIND_MOST = 0.35                # the most of the shots one kind may have
WORDS_MOST = 0.08               # the most of the time words may stand on the picture


# ------------------------------------------------------------------ the clock
def _start(r, clock):
    """The second a row starts: the t0 of its word."""
    ln = clock["lines"][int(r["line"])]; return float(clock["words"][int(ln["first"]) + int(r.get("word") or 0)]["t0"])

def end(clock): return float(clock["words"][-1]["t1"]) if clock.get("words") else 0.0

def _sounds():
    try:
        from whatifs import storysound as SD
        return set(SD.library())
    except Exception: return None


# ------------------------------------------------------------------ the check
def _int(v): return isinstance(v, int) and not isinstance(v, bool)

def _xy(v): return isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(q, (int, float)) and not isinstance(q, bool) for q in v)

def check(rows, clock):
    """Every fault of a set of rows on its clock, in plain words, each named with its row and its second: "row 4 at 12.40 s: ...". Empty = fine."""
    out, starts, lines, nw = [], [], clock.get("lines") or [], len(clock.get("words") or [])
    say = lambda i, t, what: out.append(f"row {i} at {t:.2f} s: {what}")
    known = _sounds()
    for i, r in enumerate(rows):
        t = None
        if not isinstance(r, dict): say(i, 0.0, "missing: the row is no row"); starts.append(None); continue
        if _int(r.get("line")) and 0 <= r["line"] < len(lines):
            ln = lines[r["line"]]; w = r.get("word", 0)
            if not _int(w) or w < 0 or int(ln["first"]) + w > int(ln["last"]) or int(ln["first"]) + w >= nw: say(i, float(clock["words"][min(nw - 1, int(ln["first"]))]["t0"]) if nw else 0.0, f"word {w!r} is outside the clock's line {r['line']}")
            else: t = _start(r, clock)
        elif "line" in r: say(i, 0.0, f"line {r.get('line')!r} is outside the clock")
        starts.append(t); at = t if t is not None else 0.0
        for k in FIELDS:
            if k not in r: say(i, at, f"missing field {k}")
        for k in ("kind", "crop", "light", "move", "camera"):
            if k in r and r[k] not in WORDS[k]: say(i, at, f"{k} {r[k]!r} is not a word of WORDS")
        who = r.get("who", [])
        if not isinstance(who, list): say(i, at, "missing: who is no list"); who = []
        for p in who:
            if not isinstance(p, dict): say(i, at, "missing: a person is no person"); continue
            for k in PERSON:
                if k not in p: say(i, at, f"missing field who.{k}")
            if "at" in p and (not _xy(p["at"]) or not all(0.0 <= q <= 1.0 for q in p["at"])): say(i, at, f"{p.get('person')} stands at {p['at']!r}, outside the frame")
        th = r.get("thing")
        if th is not None:
            if not isinstance(th, dict): say(i, at, "missing: thing is neither null nor a thing")
            else:
                for k in THING:
                    if k not in th: say(i, at, f"missing field thing.{k}")
                if "motion" in th and th["motion"] not in WORDS["motion"]: say(i, at, f"motion {th['motion']!r} is not a word of WORDS")
                if "at" in th and not _xy(th["at"]): say(i, at, f"the thing stands at {th['at']!r}, outside the frame")
        s = r.get("sound") or ""
        if s and known is not None and s not in known: say(i, at, f"sound {s!r}: the library has no recording of that name")
        if "words" in r and not isinstance(r["words"], str): say(i, at, "missing: words are no text")
    total = end(clock); timed = [(i, t) for i, t in enumerate(starts) if t is not None]
    for (i, a), (j, b) in zip(timed, timed[1:]):
        if b <= a: say(j, b, f"rows out of order: it starts at or before row {i} ({a:.2f} s)")
    if len(timed) != len(rows) or any(b <= a for (_, a), (_, b) in zip(timed, timed[1:])): return out      # the times below need every row in its place
    ts = [t for _, t in timed] + [total]; dur = [b - (a if k else 0.0) for k, (a, b) in enumerate(zip(ts, ts[1:]))]      # the first shot runs from the film's first frame
    for i, d in enumerate(dur):
        if d > SHOT_MOST + 1e-9: say(i, ts[i], f"the shot lasts {d:.2f} s, over {SHOT_MOST} s")
    cuts = ts[1:-1]
    if total >= 60.0:
        for a in [0.0] + cuts:
            if a + 60.0 > total + 1e-9: break
            n = sum(1 for c in cuts if a < c <= a + 60.0)
            if n < CHANGES_LEAST: k = next((i for i, t in enumerate(ts[:-1]) if t >= a), 0); say(k, a, f"{n} changes in the minute from here, under {CHANGES_LEAST}"); break
    elif rows and len(cuts) < int(CHANGES_LEAST * total / 60.0): say(0, ts[0], f"{len(cuts)} changes in {total:.0f} s, under {CHANGES_LEAST} a minute")
    for i in range(1, len(rows)):
        if rows[i].get("kind") == rows[i - 1].get("kind") and rows[i].get("crop") == rows[i - 1].get("crop"): say(i, ts[i], f"the same kind and crop as the row before ({rows[i].get('kind')}, {rows[i].get('crop')})")
    count = {}
    for r in rows: count[r.get("kind")] = count.get(r.get("kind"), 0) + 1
    for k, n in count.items():
        if rows and n / len(rows) > KIND_MOST: i = [j for j, r in enumerate(rows) if r.get("kind") == k][int(KIND_MOST * len(rows))]; say(i, ts[i], f"kind {k} has {n} of {len(rows)} shots, over {KIND_MOST:.0%}".replace("%", " per cent"))
    last = {}
    for i, r in enumerate(rows):
        p, seen = r.get("place"), (r.get("light"), r.get("crop"))
        if i and rows[i - 1].get("place") != p and last.get(p) == seen: say(i, ts[i], f"place {p} comes back with the same light and crop as last time ({seen[0]}, {seen[1]})")
        last[p] = seen
    shown = 0.0
    for i, r in enumerate(rows):
        if str(r.get("words") or "").strip():
            shown += dur[i]
            if total and shown / total > WORDS_MOST: say(i, ts[i], f"words stand on the picture {shown:.1f} s of {total:.1f} s, over {WORDS_MOST:.0%}".replace("%", " per cent")); break
    return out
