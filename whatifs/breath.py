"""THE BREATH (T1, 29 Dec 2026): a passage is one take and is laid as one piece, only its silence is touched, and the shots take their length from it. See docs/CURRENT/SYSTEM.md."""
# The owner heard the finished film: "sentences stitched", no story teller. A passage = the lines of one speaker that follow each other. The narrator's passage is one request of at most LETTERS letters
# (never cut inside); it goes out with ONE mark at its head and the turns of his feeling inside (RULES 72), and keeps the pauses and breaths of the recording: a pause over PAUSE_OVER_S becomes PAUSE_S, one longer pause stays where the telling marks a stop.
from __future__ import annotations
import re
import numpy as np
from whatifs.core import S

MARK = "confident, bright, energetic"      # the base mark of every narrator passage; never low, warm, close, soft, breathy, whispers, weary, sighs at its head
SWAGGER = "youthful, cool swagger, quietly cocky, relishing every reveal"      # ... and of a film that shows off a power (swagger)
STABILITY = 0.4
FEELINGS = (("awe", "awed"), ("dread", "with dread"), ("wonder", "wondering"), ("amus", "amused"), ("urgen", "urgent"), ("afraid", "afraid"), ("scared", "afraid"), ("stun", "stunned"), ("delight", "delighted"), ("triumph", "triumphant"),
            ("troubl", "troubled"), ("defian", "defiant"), ("sure", "sure of every word"))      # a passage may ask for a feeling, only added to the base
LETTERS = 500
PAUSE_OVER_S, PAUSE_S, STOP_MOST_S, QUIET_DB = 0.25, 0.2, 0.9, 40.0
BETWEEN_S = 0.24      # between two takes, whose edges are trimmed to 0.03 s: 0.3 s are heard
STOPS = ("...", "\u2026", "--", "\u2014", " -")

def on(): return S("VOICE_BREATH_ON", bool)

def swagger(power):
    """Does this film show off a power? Only a yes counts: the idea's own "power": true (RULES 28). A story Short's "power" is its one impossible thing in words and does not say who has it: the lively base mark."""
    from whatifs import comicwrite as CW
    return CW._bool_value(power) is True

def nature(p, paper=None):
    """Decided ONCE per painted film and kept with it (p["swagger"]): the idea's own "power", else the paper's (the spine says it for an idea that did not), else its form. No model is asked."""
    from whatifs import comicwrite as CW
    from whatifs import tellkind as TK
    if "swagger" not in p and TK.of(paper): p["swagger"] = True if TK.of(paper) == "POWER" else TK.of(paper)      # the story's own kind says how its narrator sounds
    if "swagger" not in p:
        said = next((v for v in (CW._bool_value(p.get("power_film")), CW.is_power(paper)) if v is not None), None)
        p["swagger"] = str((p.get("plan") or {}).get("form") or "") == "power" if said is None else said
    return p["swagger"]

SHORT_WORDS, BRIEF_WORDS = 4, 3      # a take of so few words had its long direction read aloud (4 of 11 takes, 30 Dec 2026): there it is so many plain words
def brief(mark):
    """A direction in at most three plain words, without a comma or a hyphen; "" stays ""."""
    said = re.findall(r"[A-Za-z]+", str(mark or "")); return "[" + " ".join(said[:BRIEF_WORDS]) + "]" if said else ""

def few(texts): return sum(len(str(t).split()) for t in texts) <= SHORT_WORDS

def mark(tones, power=None, short=False):
    """The mark a narrator passage goes out with: the film's own, with one feeling when a tone of the passage asks for one. short = a take of a few words: the feeling and what is left of three words."""
    said = next((w for w in map(felt, tones) if w), "")
    from whatifs import tellkind as TK
    kind = TK.name(power) if isinstance(power, str) else ""      # a film of a kind sounds like its kind; POWER is the swagger
    if short: return brief((said.replace("with ", "").split()[0] + " " if said else "") + (TK.mark(kind) or (SWAGGER if kind == "POWER" or swagger(power) else MARK)))
    return "[" + (TK.mark(kind) or (SWAGGER if kind == "POWER" or swagger(power) else MARK)) + (f", {said}" if said else "") + "]"

def felt(tone):
    """The feeling a line's tone asks the narrator for; "" = none of the ones he has."""
    said = re.findall(r"[a-z]+", str(tone or "").lower()); return next((word for stem, word in FEELINGS if any(x.startswith(stem) for x in said)), "")

TURN_LETTERS = 60      # a feeling is given room before the next one: a turn at every sentence is no telling
def turns(items):
    """RULES 72: ["" or "[feeling]"] for the lines of ONE narrator passage [{"say", "tone"}]: he was there and lives it again, so his feeling turns inside the take, at the start of a sentence. The first line's feeling stands in the mark at the
    passage's head. One mark for thirty seconds was heard as a pleasant voice reading: nobody afraid at the fall, nobody stunned when the impossible held (30 Dec 2026)."""
    out, now, room = [], felt(items[0].get("tone")) if items else "", 0
    for i, x in enumerate(items):
        w = felt(x.get("tone")) if i else ""
        if w and w != now and room >= TURN_LETTERS and _ends(items[i - 1]): out.append(f"[{w}]"); now, room = w, 0
        else: out.append("")
        room += len(str(x["say"])) + 1
    return out

def _ends(x): return str(x["say"]).rstrip(" \"')\u201d\u2019").endswith((".", "!", "?", "\u2026")) and not x.get("goes_on")

def passages(items):
    """[[indexes]] of the passages: items = [{"who", "say", "before", "after", "silent", "goes_on"}]. A passage ends where another speaks, at a silence, before an item marked `before`, after one marked
    `after`, and before it would pass LETTERS: at its last full sentence when it has one."""
    out, cur = [], []
    size = lambda ids: sum(len(items[j]["say"]) + 1 for j in ids) - 1
    for i, x in enumerate(items):
        if x.get("silent"):
            if cur: out.append(cur); cur = []
            continue
        if cur and (x["who"] != items[cur[-1]]["who"] or items[cur[-1]].get("after") or x.get("before")): out.append(cur); cur = []
        if cur and size(cur + [i]) > LETTERS:
            k = next((k for k in range(len(cur), 0, -1) if _ends(items[cur[k - 1]])), len(cur)); out.append(cur[:k]); cur = cur[k:]
            if cur and size(cur + [i]) > LETTERS: out.append(cur); cur = []
        cur.append(i)
    if cur: out.append(cur)
    return out

def of_lines(lines):
    """The items of a painted film's paper (comicfilm): a hold, a SILENCE after it and a time of its own end a passage."""
    from whatifs import comicfilm as CF
    out = []
    for i, l in enumerate(lines):
        who = str(l.get("who") or "").strip(); quiet = CF.silence(l) is not None
        out.append({"who": who if who and who.upper() != "NARRATOR" else "NARRATOR", "say": str(l.get("say") or ""), "silent": quiet, "goes_on": l.get("goes_on"),
                    "before": CF.at_of(l) is not None or CF.in_of(l) is not None or bool(l.get("opens")),
                    "after": not quiet and (bool(l.get("cut")) or CF._hold(l) > 0)})
    return out

def shots(st):
    """(the story's shots in order [(beat, seconds, a silence stands before it)], the shot of each line in the lines' order)."""
    flat, of = [], []
    for k, b in enumerate(st["beats"], 1):
        first, m, n, at = len(flat), len(b["shots"]), len(b["lines"]), 0
        flat += [(k, float(x["seconds"]), j == b["sound"]["silence"] - 1) for j, x in enumerate(b["shots"])]
        for i, l in enumerate(b["lines"]):
            at = max(at, i * m // n, min(m, int(l.get("shot") or 1)) - 1); of.append(first + at)
    return flat, of

def of_story(st):
    """The items of a story as it is spoken: beyond what of_lines says, a passage ends at a silence, at a shot nobody speaks in, and around a line that may be left out."""
    flat, of = shots(st); spoken = set(of); out = []; i = 0
    for b in st["beats"]:
        for l in b["lines"]:
            jump = i and any(flat[g][2] for g in range(of[i - 1] + 1, of[i] + 1)) or i and any(g not in spoken for g in range(of[i - 1] + 1, of[i]))
            spare = bool(l.get("spare"))
            out.append({"who": l["who"], "say": l["say"], "goes_on": l.get("goes_on"), "before": bool(jump or spare or l.get("fresh")), "after": bool(spare or l.get("cut"))}); i += 1
    return out

def tighten(x, sr, words, cuts):
    """One passage's wave with its long pauses made short: (wave, [(word, start, end)], the cuts between its lines). Only silence is taken out, from its middle; breaths are sound and stay. One longer pause
    stays where the telling marks a stop (STOPS after a word), STOP_MOST_S at most."""
    step = max(1, int(0.01 * sr)); n = len(x) // step
    if n < 3: return x, words, cuts
    r = np.sqrt(np.mean(np.asarray(x[:n * step], np.float64).reshape(n, step) ** 2, 1)); top = float(np.mean(np.sort(r)[::-1][:max(1, n // 4)]))
    quiet = r < top * 10 ** (-QUIET_DB / 20); runs = []; i = 0
    while i < n:
        if not quiet[i]: i += 1; continue
        j = i
        while j < n and quiet[j]: j += 1
        if i and j < n: runs.append((i * step / sr, j * step / sr))
        i = j
    marked = None
    for k, (w, s, _e) in enumerate(words[:-1]):
        if str(w).rstrip("\"'\u201d\u2019").endswith(STOPS):
            near = [(b - a, (a, b)) for a, b in runs if b > s and a < words[k + 1][2]]
            if near and max(near)[0] > PAUSE_OVER_S: marked = max(near)[1]; break
    gone = []      # (from, to) seconds taken out
    for a, b in runs:
        keep = min(b - a, STOP_MOST_S) if (a, b) == marked else (PAUSE_S if b - a > PAUSE_OVER_S + 1e-6 else b - a)
        if b - a - keep > 1e-6: gone.append((a + keep / 2, b - keep / 2))
    if not gone: return x, words, cuts
    parts, at = [], 0
    for a, b in gone: parts.append(x[at:int(round(a * sr))]); at = int(round(b * sr))
    moved = lambda t: t - sum(min(max(t - a, 0.0), b - a) for a, b in gone)
    return np.concatenate(parts + [x[at:]]), [(w, moved(s), moved(e)) for w, s, e in words], [moved(c) for c in cuts]

def lay(st, rows, left_out=(), share=1.0):
    """THE CLOCK under the breath: ({line: its start}, [{beat, start, end} a shot], total), as storyvoice.lay. rows = [(passage, seconds)] in the lines' order. The lines of a passage follow each other without a
    gap, a shot with words lasts as long as they are spoken (the cut falls in their own pause), a shot without words keeps its planned time (share of it)."""
    from whatifs import storyvoice as SV, storysound as SS
    flat, of = shots(st); mine = [[i for i, g in enumerate(of) if g == at and i not in left_out] for at in range(len(flat))]
    order = [i for ids in mine for i in ids]; after = {a: b for a, b in zip(order, order[1:])}
    starts, clock, t, said, last = {}, [], 0.0, None, None
    for g, (beat, planned, _hush) in enumerate(flat):
        for i in mine[g]:
            if last is not None and rows[i][0] == rows[last][0]: starts[i] = starts[last] + rows[last][1]
            else: starts[i] = max(t + (SV.FIRST_S if said is None else SV.LEAD_S), 0.0 if said is None else said + BETWEEN_S)
            said, last = starts[i] + rows[i][1], i
        if not mine[g]: end = t + planned * share
        else: end = said if last in after and rows[after[last]][0] == rows[last][0] and of[after[last]] > g else said + SV.TAIL_S
        if g + 1 < len(flat) and flat[g + 1][2] and said is not None: end = max(end, said + SS.SILENCE_S + 0.03)
        clock.append({"beat": beat, "start": SS.frame(t), "end": SS.frame(end)}); t = clock[-1]["end"]
    return starts, clock, t
