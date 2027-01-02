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
ROOMY, ROOMY_PAUSE_S, ROOMY_STOP_S, ROOMY_STOPS = ("LOVE", "UNCANNY", "MYSTERY"), 0.45, 1.4, 2      # 1 Jan 2027: a love, an uncanny and a mysterious story live in what is not said: their pauses may be so long, and so many stops of a passage may stand so long
STOPS = ("...", "\u2026", "--", "\u2014", " -")

def on(): return S("VOICE_BREATH_ON", bool)
def new_sound(): return S("SOUND_NEW_ON", bool)      # the mix and the great blow of 1 Jan 2027 (its own text in core says when it is heard again); off = the sound before it, sample by sample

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
_LINKS = frozenset("of and or with in on to the a an by for from".split())
def brief(mark):
    """A direction in at most three plain words, without a comma or a hyphen; its parts between commas are taken whole or left out; "" stays ""."""
    kept = []
    for part in str(mark or "").split(","):
        said = re.findall(r"[A-Za-z]+", part)
        if not kept and len(said) > BRIEF_WORDS:      # the first part alone is too long: it ends before its first linking word
            said = said[:next((i for i, w in enumerate(said) if i and w.lower() in _LINKS), BRIEF_WORDS)][:BRIEF_WORDS]
        if len(kept) + len(said) <= BRIEF_WORDS: kept += said
    return "[" + " ".join(kept) + "]" if kept else ""

def few(texts): return sum(len(str(t).split()) for t in texts) <= SHORT_WORDS

# THE WEIGHT (1 Jan 2027, cell NARRATOR_UNEVEN_ON): a listener heard every line pushed and resolved the same way, taglines instead of one person who tells. So a passage's mark says what it DOES: the setup runs quick and
# light, a turn is slower, and the sentence it was all for is said quiet and dry, lower, after a short stop. One mark at the head and one inside, no more: each is heard as a performance begun anew.
LAND_WORDS, LAND_LAST, LAND_AFTER = 6, 9, 12      # a sentence lands: of so few words (the passage's last one: of so many), after so many of setup; one a passage
LAND_REST_S, LAND_DOWN_DB = 0.5, (2.0, 4.0)      # so long a stop may stand before it; so much lower than its take it lies, at least and at most
JOIN_WORDS = 9      # two short sentences that begin alike ("You tried it ... You tried it ...") run on into each other
LANDED, LIGHT, SLOWER, FRIEND = "quiet and dry", "quick and light", "slower", "telling a friend"
HEAVY = {"stunned", "awed", "with dread", "afraid", "troubled"}      # feelings that turn a passage; the others colour a light one

AGAIN = ((LIGHT, "plain and easy"), ("quick light", "plain"), (SLOWER, "plain"), (LANDED, "plain and dry"), ("quiet dry", "plain dry"))      # no mark stands twice running, across two speakers and two pieces too: three takes in a row with one mark sounded performed alike

def uneven(): return S("NARRATOR_UNEVEN_ON", bool)
PLAIN_STABILITY = 1.0      # the plain reading: the voice's own steadiness, no acting asked
def plain(): return S("NARRATOR_PLAIN_ON", bool)      # 2 Jan 2027: no mark at the narrator's head and none inside; heard blind beside the marked reading of the same passage, the plain one was believed

def fresh(mark, before):
    """`mark` in other words when the passage before this one began or ended with the very same (before = its marks)."""
    return next((mark.replace(a, b, 1) for a, b in AGAIN if a in mark), mark) if mark in before else mark

def _does(items):
    """What a passage does: "lands", "turns" or "sets" up. It lands where the paper strikes its first line, or where a sentence of a few words stands alone; words that only say who spoke ("he said.") set up."""
    words = " ".join(str(x["say"]) for x in items).split()
    if items and (items[0].get("blow") or words and len(words) <= LAND_WORDS and words[0][:1].isupper() and _ends(items[-1]) and "?" not in words[-1]): return "lands"
    return "turns" if items and felt(items[0].get("tone")) in HEAVY else "sets"

def lands(items):
    """The line of ONE narrator passage [{"say", "goes_on", "blow"}] on which its setup lands, else None: a short whole sentence after a longer stretch; one the paper strikes first, then the passage's last, then the shortest. One of a row that ends alike ("The bank did not. The rain did not.") is a list, no landing."""
    found, since = [], 0
    if _does(items) == "lands": return 0
    ends = [re.sub(r"\W", "", (str(x["say"]).split() or [""])[-1]).lower() for x in items]
    for i, x in enumerate(items):
        n = len(str(x["say"]).split())
        if i and n <= (LAND_LAST if i == len(items) - 1 else LAND_WORDS) and ends[i] not in ends[max(0, i - 2):i] + ends[i + 1:i + 3] and since >= LAND_AFTER and _ends(items[i - 1]) and _ends(x) and "?" not in str(x["say"]): found.append((not x.get("blow"), i != len(items) - 1, n, i)); since = 0
        else: since += n
    return min(found)[3] if found else None

def weighed(items, turned):
    """(the one mark inside a passage, line by line; the lines whose full stop is sent as a comma): the mark of its landing; after a landing at its head the light one again; else its first turn of feeling."""
    at = lands(items); out = [""] * len(items); joined = set()
    if at: out[at] = f"[{LANDED}]"
    elif at == 0 and len(items) > 1:
        k = next((i for i in range(1, len(items)) if _ends(items[i - 1])), 0)
        if k and sum(len(str(x["say"]).split()) for x in items[k:]) >= LAND_AFTER: out[k] = f"[{LIGHT}]"
    elif k := next((i for i, w in enumerate(turned) if i and w), 0): out[k] = turned[k]
    for i, (x, y) in enumerate(zip(items, items[1:])):
        a, b = str(x["say"]).strip(), str(y["say"]).strip()
        if i - 1 not in joined and a.endswith(".") and not a.endswith("..") and _ends(x) and _ends(y) and at not in (i, i + 1) and not out[i + 1] and a.split()[:2] == b.split()[:2] and max(len(a.split()), len(b.split())) <= JOIN_WORDS: joined.add(i)
    return out, joined

def head(items, power=None, first=False, humour=""):
    """The mark at the head of a passage under the weight: what it does, in the colour of the film's kind (tellkind.COLOURS). The film begins as one person who tells a friend."""
    from whatifs import tellkind as TK
    said = felt(items[0].get("tone")) if items else ""; kind = TK.name(power) if isinstance(power, str) else ""; kind = kind or ("POWER" if swagger(power) else ""); light, turn = TK.COLOURS.get(kind, TK.COLOURS[""]); light = humour or light; does = _does(items)
    if first: return brief("friendly, light") if few(x["say"] for x in items) else f"[{FRIEND}, {LIGHT}, {light}]"
    if few(x["say"] for x in items): return brief(LANDED.replace(" and", "") if does == "lands" else "slower, " + said.replace("with ", "") if does == "turns" else "quick, light")
    return f"[{LANDED}]" if does == "lands" else f"[{SLOWER}, {said or turn}]" if does == "turns" else "[" + ", ".join(dict.fromkeys(w for w in (LIGHT, light, said) if w)) + "]"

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

TURN_LETTERS, TURNS_MOST = 60, 2      # a feeling is given room before the next one, and a passage turns twice at most: each turn is heard as a performance begun anew (31 Dec 2026)
SIDES = ({"awed", "wondering", "amused", "delighted", "triumphant", "sure of every word"}, {"with dread", "afraid", "troubled"}, {"urgent", "defiant"})      # a turn inside one side is the same feeling growing; being stunned is always a turn
TURNING = {"climax": 8, "strike": 7, "moment": 6, "big": 5, "send": 5, "stunned": 3, "triumphant": 3, "with dread": 3, "afraid": 2, "urgent": 2, "defiant": 2}
def turns(items):
    """RULES 72: ["" or "[feeling]"] for the lines of ONE narrator passage [{"say", "tone"}]: he was there and lives it again, so his feeling turns inside the take, at the start of a sentence, only where the story really
    turns (to another side of feeling), TURNS_MOST at most and never on two neighbouring sentences; else one feeling grows. The first line's feeling stands in the mark at the passage's head."""
    now, room, found = felt(items[0].get("tone")) if items else "", 0, []
    for i, x in enumerate(items):
        w = felt(x.get("tone")) if i else ""
        if w and w != now and room >= TURN_LETTERS and _ends(items[i - 1]) and not any(w in side and now in side for side in SIDES):
            found.append((max([TURNING.get(w, 1)] + [v for k, v in TURNING.items() if x.get(k)]), i, w)); now, room = w, 0
        room += len(str(x["say"])) + 1
    kept = {}
    for _v, i, w in sorted(found, key=lambda t: (-t[0], t[1])):
        said = lambda j, k: sum(max(1, len(re.findall(r"[.!?]+", str(y["say"])))) for y in items[min(j, k):max(j, k)])
        if len(kept) < TURNS_MOST and all(said(i, j) >= 2 for j in kept): kept[i] = f"[{w}]"
    return [kept.get(i, "") for i in range(len(items))]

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
            out.append({"who": l["who"], "say": l["say"], "goes_on": l.get("goes_on"), "blow": l.get("blow"), "before": bool(jump or spare or l.get("fresh")), "after": bool(spare or l.get("cut"))}); i += 1
    return out

def tighten(x, sr, words, cuts, kind="", rests=()):
    """One passage's wave with its long pauses made short: (wave, [(word, start, end)], the cuts between its lines). Only silence is taken out, from its middle; breaths are sound and stay. One longer pause
    stays where the telling marks a stop (STOPS after a word), STOP_MOST_S at most. kind = the story's kind: one of ROOMY keeps more. After the words numbered in rests (what stands before a landing) up to LAND_REST_S stay."""
    roomy = kind in ROOMY; over, most, stop_s = (ROOMY_PAUSE_S, ROOMY_PAUSE_S, ROOMY_STOP_S) if roomy else (PAUSE_OVER_S, PAUSE_S, STOP_MOST_S)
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
    marked = []
    for k, (w, s, _e) in enumerate(words[:-1]):
        if str(w).rstrip("\"'\u201d\u2019").endswith(STOPS):
            near = [(b - a, (a, b)) for a, b in runs if b > s and a < words[k + 1][2]]
            if near and max(near)[0] > over and max(near)[1] not in marked: marked.append(max(near)[1])
            if len(marked) >= (ROOMY_STOPS if roomy else 1): break
    rest = set()
    for k in rests:
        if 0 <= k < len(words) - 1 and (near := [(b - a, (a, b)) for a, b in runs if b > words[k][1] and a < words[k + 1][2]]): rest.add(max(near)[1])
    gone = []      # (from, to) seconds taken out
    for a, b in runs:
        keep = min(b - a, stop_s) if (a, b) in marked else min(b - a, max(most, LAND_REST_S)) if (a, b) in rest else (most if b - a > over + 1e-6 else b - a)
        if b - a - keep > 1e-6: gone.append((a + keep / 2, b - keep / 2))
    if not gone: return x, words, cuts
    parts, at = [], 0
    for a, b in gone: parts.append(x[at:int(round(a * sr))]); at = int(round(b * sr))
    moved = lambda t: t - sum(min(max(t - a, 0.0), b - a) for a, b in gone)
    return np.concatenate(parts + [x[at:]]), [(w, moved(s), moved(e)) for w, s, e in words], [moved(c) for c in cuts]

SLOW_S, SLOW_OVER_S, SLOW_KEEP_S = 20.0, 0.45, 0.3      # a stretch of so many seconds is slow or not; there a pause over the second is brought to the third
HELD = ("strike", "climax", "moment", "big", "pay", "answer", "hurt", "still", "send")
def shorter(wave, units, lines, sr, kind=""):
    """The joined voice where it is told slower than the films that win (comicwrite.pace says it is): (wave, units), the long pauses of its slow stretches brought to SLOW_KEEP_S, out of the middle of what is silent in them.
    Never the silence before or after a deed (HELD), a silence the story wrote, a line with a second of its own, or a story whose kind lives in its pauses (ROOMY)."""
    from whatifs import comicfilm as CF, comicwrite as CW
    if kind in ROOMY or not CW.pace(CF.clock_of(units)): return wave, units
    W = [(w["s"], w["e"], u["line"]) for u in units for w in u["words"] if str(w.get("w") or "").strip()]; rest = {u["words"][0]["s"] for u in units if u.get("lands") and u["words"]}      # the short stop before a landing is what makes it land
    if len(W) < 2: return wave, units
    end = W[-1][1]; rate_at = lambda t: sum(t - SLOW_S / 2 <= s < t + SLOW_S / 2 for s, _e, _l in W) / max(1.0, min(end, t + SLOW_S / 2) - max(0.0, t - SLOW_S / 2))
    written = [(u["start"], u["end"]) for u in units if not any(str(w.get("w") or "").strip() for w in u["words"])]; gone = []
    for (_s, a, i), (b, _e, j) in zip(W, W[1:]):
        if b - a <= SLOW_OVER_S or b in rest or rate_at((a + b) / 2) >= CW.PACE_WPS or any(x < b and y > a for x, y in written): continue
        if any(lines[k].get(m) for k in {i, j} for m in HELD) or CF.at_of(lines[j]) is not None or CF.in_of(lines[j]) is not None or lines[j].get("opens"): continue
        step = max(1, int(0.01 * sr)); x = np.asarray(wave[int(a * sr):int(b * sr)], np.float64); n = len(x) // step; r = np.sqrt(np.mean(x[:n * step].reshape(n, step) ** 2, 1)); top = float(np.percentile(np.abs(wave), 99)) + 1e-9; best = run = 0; at = 0
        for q, still in enumerate([*(r < top * 10 ** (-QUIET_DB / 20)), False]):      # the longest silence in it: a breath is sound and stays
            if still: run += 1; continue
            if run > best: best, at = run, q - run
            run = 0
        out = min(best * 0.01 - 0.06, b - a - SLOW_KEEP_S)
        if out > 0.05: m = a + (at + best / 2) * 0.01; gone.append((m - out / 2, m + out / 2))
    if not gone: return wave, units
    parts, at = [], 0
    for a, b in gone: parts.append(wave[at:int(round(a * sr))]); at = int(round(b * sr))
    moved = lambda t: round(t - sum(min(max(t - a, 0.0), b - a) for a, b in gone), 3)
    return np.concatenate(parts + [wave[at:]]), [dict(u, start=moved(u["start"]), end=moved(u["end"]), words=[dict(w, s=moved(w["s"]), e=moved(w["e"])) for w in u["words"]]) for u in units]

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


# ------------------------------------------------------------------ K43d: one man in one breath (31 Dec 2026: "a succession of individually performed sentences"). Code only, on the voice that is paid.
BREATH_DOWN_DB, BREATH_SOFT_S, BREATH_LEAST_S = 10.5, 0.03, 0.08
TOLD_BREATH = re.compile(r"\b(gasp\w*|breath\w*|sigh\w*|pant(s|ed|ing)?|sob\w*|inhal\w*|exhal\w*|wheez\w*)\b", re.I)      # a breath the words tell of stays as loud as it was spoken
JUMP_DB, TONE_AIM_DB, TONE_MOST_DB = 3.0, 1.0, 9.0
BANDS = ((60, 350), (350, 2000), (2000, 9000))      # low, middle, high
TONE_LEAST_S = 2.5      # a take with fewer seconds of words keeps its own tone: in "he says." the two s are heard as brightness and it would be bent dull (measured on a real film's takes, 31 Dec 2026)
ALONE_S, ALONE_MOST, PART_S = 0.8, 3, 60.0      # the narrator waits so long after a great deed; so many deeds a part, a part so long

def _narrator(who): return str(who or "").strip().upper() in ("", "NARRATOR")

def _said(u): return [w for w in u.get("words") or [] if str(w.get("w") or "").strip() and w["e"] > w["s"]]

def breaths_in(x, sr, words):
    """[(from, to)] seconds of the breaths of one speaker's wave: between two of his words, without voice, above the room. words = [(word, start, end)]."""
    x = np.asarray(x, np.float64); n, hop, half = int(.02 * sr), int(.01 * sr), int(.02 * sr)
    if len(words) < 2 or len(x) < 4 * n: return []
    r = np.sqrt(np.mean(np.lib.stride_tricks.sliding_window_view(x, n)[::hop] ** 2, 1)); top = float(np.sqrt(np.mean(np.sort(r)[-max(1, len(r) // 4):] ** 2)))
    low, high = max(2.0 * float(np.percentile(r, 5)), top * 10 ** (-50 / 20)), top * 10 ** (-6 / 20)
    freq = np.fft.rfftfreq(4 * half, 1 / sr); lags = slice(int(sr / 400), int(sr / 60))
    def is_breath(k):
        if not low < r[k] < high: return False
        c = k * hop + n // 2; v = x[max(0, c - half):c + half]; v = v - v.mean(); P = np.abs(np.fft.rfft(v, 4 * half)) ** 2
        ac = np.fft.irfft(P)[:len(v)]; ac = ac / max(ac[0], 1e-20) * len(v) / (len(v) - np.arange(len(v)))
        return float(ac[lags].max(initial=0.0)) < 0.5 and float(P[freq > 4500].sum()) < 0.6 * float(P.sum())      # no voice; and no hissed letter
    told = {j + d for j, (w, _s, _e) in enumerate(words) if TOLD_BREATH.search(str(w)) for d in (-1, 0, 1)}; out = []
    for k, ((_w, _s, e), (_w2, s, _e2)) in enumerate(zip(words, words[1:])):
        a, b = e + .02, s - .02
        if k in told or b - a < BREATH_LEAST_S: continue
        ids = [j for j in range(max(0, int((a - .01) * sr / hop)), min(len(r), int(b * sr / hop) + 1)) if a <= (j * hop + n // 2) / sr <= b and is_breath(j)]
        runs = []
        for j in ids:
            if runs and j - runs[-1][1] <= 2: runs[-1][1] = j
            else: runs.append([j, j])
        for i, j in runs:
            p, q = max(a, i * hop / sr), min(b, (j * hop + n) / sr)
            if q - p >= BREATH_LEAST_S: out.append((p, q))
    return out

def lower(x, sr, spans, db=BREATH_DOWN_DB):
    """x with each span so much softer, its edges soft and inside it: outside the spans every sample is as it was."""
    y = np.array(x, copy=True); g0 = 10 ** (-db / 20)
    for a, b in spans:
        i, j = int(round(a * sr)), min(len(y), int(round(b * sr))); k = min(int(BREATH_SOFT_S * sr), (j - i) // 2)
        if k < 1: continue
        g = np.full(j - i, g0); ramp = 1 + (g0 - 1) * 0.5 * (1 - np.cos(np.pi * np.arange(k) / k)); g[:k] = ramp; g[-k:] = ramp[::-1]
        y[i:j] = y[i:j] * g
    return y

def quiet_breaths(x, sr, units, lines):
    """One take's wave with the narrator's breaths brought down; units = its lines' word times on this wave, lines = the paper's, in the same order. A take's first and last breath stand between two words of the film too."""
    runs = [[("", 0.0, 0.0)]]
    for u, l in zip(units, lines):
        if _narrator(l.get("who")): runs[-1] += [(w["w"] + (" gasp" if TOLD_BREATH.search(str(l.get("tone") or "")) else ""), float(w["s"]), float(w["e"])) for w in _said(u)]
        else: runs.append([])
    if runs[-1]: runs[-1].append(("", len(x) / sr, len(x) / sr))
    return lower(x, sr, [s for words in runs for s in breaths_in(x, sr, words)])

def passages_heard(units):
    """[[units]] of the narrator's takes as they lie on the clock; another speaker or a silent line ends one."""
    out, last = [], None
    for u in units:
        if not _said(u) or not _narrator(u.get("who")): last = None; continue
        key = u.get("take") or "run"
        if out and last == key: out[-1].append(u)
        else: out.append([u]); last = key
    return out

def _db(x): return 10 * np.log10(float(np.mean(np.square(x))) + 1e-20) if len(x) else -200.0

def _words_of(x, sr, words, at=0.0):
    got = [x[int((float(w["s"]) - at) * sr):int((float(w["e"]) - at) * sr)] for w in words]
    return np.concatenate(got) if got else np.zeros(0)

def tone_of(x, sr):
    """[low, middle, high] dB of x, each against the three together."""
    n = 2048; x = np.pad(np.asarray(x, np.float64), (0, max(0, n - len(x))))
    F = np.lib.stride_tricks.sliding_window_view(x, n)[::n // 2] * np.hanning(n); P = (np.abs(np.fft.rfft(F, axis=1)) ** 2).mean(0); f = np.fft.rfftfreq(n, 1 / sr)
    b = np.array([P[(f >= lo) & (f < hi)].sum() for lo, hi in BANDS]) + 1e-20
    return 10 * np.log10(b / b.sum())

def _shaped(x, sr, gains):
    pad = min(len(x) - 1, 4096); y = np.pad(x, pad, mode="reflect"); n = len(y); f = np.maximum(np.fft.rfftfreq(2 * n, 1 / sr), 20.0)
    g = np.interp(np.log(f), np.log([20, 300, 420, 1800, 2300, sr]), [gains[0], gains[0], gains[1], gains[1], gains[2], gains[2]])
    return np.fft.irfft(np.fft.rfft(y, 2 * n) * 10 ** (g / 20))[pad:pad + len(x)]

def one_voice(wave, units, lines, sr):
    """Every take of the narrator at one speech loudness (measured on its words alone) and near the film's own average tone; inside a take a slow hand evens a jump of over JUMP_DB from sentence to sentence, and takes at
    most half of a jump the text marks (a "!" or a loud or quiet tone). Other voices stay as they are."""
    from whatifs import storyvoice as SV
    P = passages_heard(units)
    if not P: return wave
    out = np.array(wave, np.float64); words = [[w for u in g for w in _said(u)] for g in P]
    tones = [tone_of(_words_of(out, sr, w), sr) for w in words]; secs = [sum(w["e"] - w["s"] for w in q) for q in words]
    avg = 10 * np.log10(np.average(10 ** (np.array(tones) / 10), axis=0, weights=secs))
    fine = [(_fine(_words_of(out, sr, w), sr)[1], s) for w, s in zip(words, secs) if s >= TONE_LEAST_S] if new_sound() else []; room = np.average([a for a, _s in fine], axis=0, weights=[s for _a, s in fine]) if fine else np.zeros(ROOM_BANDS)
    other = sorted((float(w["s"]), float(w["e"])) for u in units if not _narrator(u.get("who")) for w in _said(u))
    def span(q):
        a, b = float(q[0]["s"]) - .08, float(q[-1]["e"]) + .12
        a = max([a, 0.0] + [e for s, e in other if e <= q[0]["s"]]); b = min([b, len(out) / sr] + [s for s, _e in other if s >= q[-1]["e"]])
        return int(a * sr), int(b * sr)
    def put(i, j, y):
        k = min(int(.01 * sr), (j - i) // 2); t = np.ones(j - i)
        if k: t[:k] = np.linspace(0, 1, k); t[-k:] = t[:k][::-1]
        out[i:j] = out[i:j] * (1 - t) + y * t
    for g, q in zip(P, words):
        i, j = span(q); y = out[i:j].copy(); at = i / sr
        for _ in range(3 if sum(w["e"] - w["s"] for w in q) >= TONE_LEAST_S else 0):
            d = avg - tone_of(_words_of(y, sr, q, at), sr); gains = np.where(np.abs(d) > TONE_AIM_DB, np.clip(d, -TONE_MOST_DB, TONE_MOST_DB), 0.0)
            if not gains.any(): break
            y = _shaped(y, sr, gains)
        if fine and len(P) > 1 and secs[P.index(g)] >= TONE_LEAST_S: y = _same_room(y, sr, q, at, room)
        said = []
        for u in g:
            tone = " lands" if u.get("lands") else str((lines[u["line"]] or {}).get("tone") or "").lower() if isinstance(u.get("line"), int) and 0 <= u["line"] < len(lines) else ""
            cur = []
            for w in _said(u):
                cur.append(w)
                if str(w["w"]).rstrip("\"')\u201d\u2019").endswith((".", "!", "?", "\u2026")): said.append((cur, tone)); cur = []
            if cur: said.append((cur, tone))
        whole = []
        for ws, tone in said:      # a sentence too short to be measured goes with the one before it
            if whole and tone != " lands" and sum(w["e"] - w["s"] for w in ws) < 0.4: whole[-1] = (whole[-1][0] + ws, whole[-1][1])
            else: whole.append((ws, tone))
        lev = [_db(_words_of(y, sr, ws, at)) for ws, _t in whole]; mid = float(np.median(lev)); move = []
        for (ws, tone), lv in zip(whole, lev):
            d = lv - mid; most = JUMP_DB / 2
            marked = str(ws[-1]["w"]).rstrip("\"')\u201d\u2019").endswith("!") or any(w in tone for w in SV.LOUD_TONES + SV.QUIET_TONES)
            keep = max(min(abs(d), most), abs(d) / 2 if marked else 0.0)
            move.append(min(max(d, -LAND_DOWN_DB[1]), -LAND_DOWN_DB[0]) - d if tone == " lands" else np.sign(d) * min(abs(d), keep) - d)
        if any(abs(m) > .05 for m in move):
            t, v = [], []
            for (ws, _t), m in zip(whole, move): t += [ws[0]["s"] - at, ws[-1]["e"] - at]; v += [m, m]
            y = y * 10 ** (np.interp(np.arange(len(y)) / sr, t, v) / 20)
        put(i, j, y)
    level = [_db(_words_of(out, sr, q)) for q in words]; target = float(np.median(level))
    for g, q, lv in zip(P, words, level):
        i, j = span(q); put(i, j, out[i:j] * 10 ** ((target - lv - LAND_DOWN_DB[0] * all(u.get("lands") for u in g)) / 20))      # a landing that is a take of its own lies lower too
    for q in words:      # a peak the narrator's gain lifted is pressed softly, his alone
        i, j = span(q); z = out[i:j]; over = np.abs(z) > 0.9; z[over] = np.sign(z[over]) * (0.9 + 0.09 * np.tanh((np.abs(z[over]) - 0.9) / 0.09))
    return out.astype(np.asarray(wave).dtype)

EVEN_DB, EVEN_MOST_DB, THIN_DB, LIFT_MOST_DB, WHOLE_DB = 1.0, 4.0, 6.0, 5.0, 1.0      # 1 Jan 2027: another speaker's calm lines lie so near the narrator's; a voice may lie so far under his over 350 Hz; its middle is lifted by so much at most, its whole level stays within so much
def _over_350(x, sr): f = np.fft.rfftfreq(len(x), 1 / sr); p = np.abs(np.fft.rfft(x)) ** 2; return 10 * float(np.log10(p[f >= 350].sum() / max(1, len(x)) ** 2 * 2 + 1e-20))
def deep_voices(wave, units, lines, sr):
    """While DEEP_VOICE_ON: a line which is thin on a phone gets its middle lifted and nothing else. The new mix (SOUND_NEW_ON) has done that already, and more."""
    return other_voices(wave, units, lines, sr, even=False) if not new_sound() and S("DEEP_VOICE_ON", bool) else wave

def other_voices(wave, units, lines, sr, even=True):
    """Every voice beside the narrator's as clear as his, on a phone too: each speaker by one gain, so that his calm lines are heard as loud as the narrator's (measured from 200 to 4,000 Hz); then a line which is thin over
    350 Hz beside the narrator's nearest one gets its middle (1 to 3 kHz) lifted until the gap is THIN_DB. No effect, no second voice, no word moved."""
    from whatifs import storyvoice as SV
    out = np.array(wave, np.float64); said = [(u, _said(u)) for u in units if _said(u)]; mine = [(u, q) for u, q in said if _narrator(u.get("who"))]; rest = [(u, q) for u, q in said if not _narrator(u.get("who"))]
    if not mine or not rest: return wave
    def tone(u): i = u.get("line"); return str((lines[i] or {}).get("tone") or "").lower() if isinstance(i, int) and 0 <= i < len(lines) else ""
    def edges(q): return max(0, int((q[0]["s"] - .02) * sr)), min(len(out), int((q[-1]["e"] + .04) * sr))
    def put(q, make):
        i, j = edges(q); z = out[i:j]; k = min(int(.01 * sr), (j - i) // 2); t = np.ones(j - i)
        if k: t[:k] = np.linspace(0, 1, k); t[-k:] = t[:k][::-1]
        out[i:j] = z * (1 - t) + make(z) * t
    db = lambda q: SV._speaking_db(_words_of(out, sr, q)); loud = lambda u, q: any(w in tone(u) for w in SV.LOUD_TONES) or str(q[-1]["w"]).rstrip("\"'").endswith("!")
    level_of = [(u, q) for u, q in mine if not u.get("lands")] or mine      # a landing lies lower on purpose: nobody else is made softer, or left thin, by it
    his = [d for u, q in level_of if not loud(u, q) and (d := db(q)) is not None] or [d for _u, q in mine if (d := db(q)) is not None]
    if not his: return wave
    level = float(np.median(his))
    for sp in dict.fromkeys(str(u.get("who")) for u, _q in rest) if even else ():
        L = [(u, q) for u, q in rest if str(u.get("who")) == sp]; calm = [d for u, q in L if not loud(u, q) and (d := db(q)) is not None]
        if not calm: continue
        d = level - float(np.median(calm)); g = float(np.clip(np.sign(d) * max(0.0, abs(d) - EVEN_DB), -EVEN_MOST_DB, EVEN_MOST_DB))
        if g:
            for _u, q in L: put(q, lambda z: z * 10 ** (g / 20))
    for u, q in rest:
        near = min(level_of, key=lambda x: min(abs(x[1][0]["s"] - q[-1]["e"]), abs(q[0]["s"] - x[1][-1]["e"])))[1]; want = _over_350(_words_of(out, sr, near), sr) - THIN_DB; x = _words_of(out, sr, q)
        if _over_350(x, sr) >= want - .05: continue
        def lifted(z, g):
            pad = min(len(z) - 1, 2048); y = np.pad(z, pad, mode="reflect"); f = np.maximum(np.fft.rfftfreq(2 * len(y), 1 / sr), 20.0); b = np.interp(np.log(f), np.log([500, 1000, 3000, 5000]), [0, 1, 1, 0]); return np.fft.irfft(np.fft.rfft(y, 2 * len(y)) * 10 ** (g * b / 20))[pad:pad + len(z)]
        g = next((g for g in np.arange(.5, LIFT_MOST_DB + .01, .5) if _over_350(lifted(x, g), sr) >= want), LIFT_MOST_DB); up = _db(lifted(x, g)) - _db(x); put(q, lambda z: lifted(z, g) * 10 ** (min(0.0, WHOLE_DB - up) / 20))
    peak = np.abs(out).max(); return (out * min(1.0, .99 / max(peak, 1e-9))).astype(np.asarray(wave).dtype)


UNDER_DB, RAISE_MOST_DB = 3.0, 12.0      # no speaker lies further under the middle of the others; one is raised by so much at most
def no_voice_under(wave, units, lines, sr):
    """Raise-only: a speaker more than UNDER_DB under the middle of the others is lifted to that line, all his lines by one gain. Quiet-toned and landing lines are not measured."""
    from whatifs import storyvoice as SV
    out = np.array(wave, np.float64); said = [(u, _said(u)) for u in units if _said(u)]; name = lambda u: "" if _narrator(u.get("who")) else str(u.get("who"))
    def tone(u): i = u.get("line"); return str((lines[i] or {}).get("tone") or "").lower() if isinstance(i, int) and 0 <= i < len(lines) else ""
    was = {}
    for sp in dict.fromkeys(name(u) for u, _q in said):
        d = [v for u, q in said if name(u) == sp and not u.get("lands") and not any(w in tone(u) for w in SV.QUIET_TONES) and (v := SV._speaking_db(_words_of(out, sr, q))) is not None]
        if d: was[sp] = float(np.median(d))
    if len(was) < 2: return wave
    level = dict(was)
    for _ in range(20):      # a raised speaker moves the others' middle
        for sp in level: level[sp] = max(level[sp], float(np.median([v for o, v in level.items() if o != sp])) - UNDER_DB)
    gains = {sp: min(RAISE_MOST_DB, level[sp] - was[sp]) for sp in level if level[sp] - was[sp] > .1}
    if not gains: return wave
    for k, (u, q) in enumerate(said):
        g = gains.get(name(u))
        if not g: continue
        i = int(max(0.0, q[0]["s"] - .02, said[k - 1][1][-1]["e"] if k else 0.0) * sr); j = min(len(out), int(min(q[-1]["e"] + .04, said[k + 1][1][0]["s"] if k + 1 < len(said) else 1e9) * sr))
        if j <= i: continue
        n = min(int(.01 * sr), (j - i) // 2); t = np.ones(j - i)
        if n: t[:n] = np.linspace(0, 1, n); t[-n:] = t[:n][::-1]
        z = out[i:j] * (1 + t * (10 ** (g / 20) - 1)); over = np.abs(z) > 0.9; z[over] = np.sign(z[over]) * (0.9 + 0.09 * np.tanh((np.abs(z[over]) - 0.9) / 0.09)); out[i:j] = z
    return out.astype(np.asarray(wave).dtype)


PAUSED_S = 0.06      # a shorter gap between two sentences is no pause: the words run on, and nothing is laid there
def _stillest(wave, sr, a, b):
    """The second of the quietest 20 ms between a and b."""
    k = max(1, int(.02 * sr)); x = np.asarray(wave[int(a * sr):int(b * sr)], np.float64)
    if len(x) <= k: return (a + b) / 2
    e = np.convolve(x ** 2, np.ones(k), "valid"); return a + (int(np.argmin(e)) + k / 2) / sr


GREAT_WORD_DB, GREAT_WORD_MOST_DB = 4.7, 9.0      # 1 Jan 2027, heard and passed in film one: the hero's word that does the deed stands so much over the speech around it; it is lifted by so much at most
def great_words(wave, units, which, sr):
    """The lines `which` (the hero's orders that work) as loud as what they do: GREAT_WORD_DB over the film's speech, pressed softly at the top, their length and every other word untouched."""
    out = np.array(wave, np.float64); said = [(u, _said(u)) for u in units if _said(u)]
    if not said or not which: return wave
    level = float(np.median([_db(_words_of(out, sr, q)) for _u, q in [(u, q) for u, q in said if not u.get("lands")] or said]))
    for u, q in said:
        if u.get("line") not in which: continue
        i, j = max(0, int((q[0]["s"] - .03) * sr)), min(len(out), int((q[-1]["e"] + .05) * sr)); g = min(GREAT_WORD_MOST_DB, level + GREAT_WORD_DB - _db(_words_of(out, sr, q)))
        if g <= .2 or j <= i: continue
        z = out[i:j]; k = min(int(.02 * sr), (j - i) // 2); t = np.ones(j - i); t[:k] = np.linspace(0, 1, k); t[-k:] = t[:k][::-1]; want = level + GREAT_WORD_DB
        for _ in range(4):      # what the soft top takes is given again
            y = np.tanh(z * 10 ** (g / 20) / .95) * .95; lack = want - _db(_words_of(y, sr, q, i / sr))
            if lack < .3 or g >= GREAT_WORD_MOST_DB: break
            g = min(GREAT_WORD_MOST_DB, g + lack)
        out[i:j] = z * (1 - t) + y * t
    return out.astype(np.asarray(wave).dtype)


ROOM_BANDS, ROOM_AIM_DB, ROOM_MOST_DB = 16, 2.0, 5.0
def _fine(x, sr):
    """(middles in Hz, dB) of x in ROOM_BANDS narrow bands from 120 to 7,000 Hz, against their own mean: a take spoken nearer, or in another room, shows here and not in three broad bands."""
    n = 2048; x = np.pad(np.asarray(x, np.float64), (0, max(0, n - len(x)))); F = np.lib.stride_tricks.sliding_window_view(x, n)[::n // 2] * np.hanning(n); P = (np.abs(np.fft.rfft(F, axis=1)) ** 2).mean(0); f = np.fft.rfftfreq(n, 1 / sr)
    e = np.geomspace(120, 7000, ROOM_BANDS + 1); d = 10 * np.log10(np.array([P[(f >= a * .9) & (f < b * 1.1)].mean() for a, b in zip(e, e[1:])]) + 1e-20); return np.sqrt(e[1:] * e[:-1]), d - d.mean()
def _same_room(y, sr, words, at, mean):
    """A take brought to the film's own fine tone (mean): only what differs by over ROOM_AIM_DB, smoothed, ROOM_MOST_DB at most."""
    c, mine = _fine(_words_of(y, sr, words, at), sr); d = np.convolve(np.pad(mean - mine, 1, "edge"), [.25, .5, .25], "valid"); g = np.where(np.abs(d) > ROOM_AIM_DB, np.clip(d, -ROOM_MOST_DB, ROOM_MOST_DB), 0.0)
    if not g.any(): return y
    pad = min(len(y) - 1, 4096); x = np.pad(y, pad, mode="reflect"); n = len(x); f = np.maximum(np.fft.rfftfreq(2 * n, 1 / sr), 20.0)
    return np.fft.irfft(np.fft.rfft(x, 2 * n) * 10 ** (np.interp(np.log(f), np.log(c), g) / 20))[pad:pad + len(y)]


GREAT_STILL_S = 0.5      # 2 Jan 2027: real quiet just before and just after the greatest line, once a film


def greatest_quiet(wave, units, lines, sr, alone=()):
    """GREAT_STILL_S of quiet before and after the film's greatest line (the weightiest mark of paintfilm.HEIGHTS, the last such). Silence is laid only between takes or where the voice itself paused: no word is
    touched. (wave, units, alone, the quiet stretches [[from, to]] where music and room tone dip) with every time moved along."""
    from whatifs import paintfilm as PF
    units = [dict(u, words=[dict(w) for w in u.get("words") or []]) for u in units]; spoken = [u for u in units if _said(u)]; alone = [list(a) for a in alone]
    of = lambda u: lines[u["line"]] if isinstance(u.get("line"), int) and 0 <= u["line"] < len(lines) else {}
    weight = [sum(v for m, v in PF.HEIGHTS.items() if of(u).get(m)) for u in spoken]
    if not any(weight): return wave, units, alone, []      # with the new mix (SOUND_NEW_ON) or without it
    k = max(range(len(spoken)), key=lambda i: (weight[i], i)); wave = np.asarray(wave); sides = [(i, i + 1) for i in (k - 1, k) if 0 <= i < len(spoken) - 1]; done = []
    for i, j in sides:
        a, b = spoken[i], spoken[j]; end, nxt = _said(a)[-1]["e"], _said(b)[0]["s"]
        apart = not a.get("take") or a.get("take") != b.get("take") or a.get("who") != b.get("who")
        if not apart and not (nxt - end >= PAUSED_S and str(_said(a)[-1]["w"]).rstrip("\"')\u201d\u2019").endswith((".", "!", "?", "\u2026"))): continue
        secs = round(GREAT_STILL_S - (nxt - end), 3); done.append((i, j))
        if secs <= 0: continue
        at = round((end + nxt) / 2 if apart else _stillest(wave, sr, end, nxt), 3); n = int(round(secs * sr)); c = int(round(at * sr))
        head, tail = wave[:c].copy(), wave[c:].copy(); m = min(int(.005 * sr), len(head), len(tail))
        if m: ramp = np.linspace(1, 0, m, dtype=wave.dtype); head[-m:] *= ramp; tail[:m] *= ramp[::-1]      # no click
        wave = np.concatenate([head, np.zeros(n, wave.dtype), tail]); move = lambda t: round(t + secs, 3) if t >= at - 1e-6 else t
        for u in units:
            u["start"], u["end"] = move(u["start"]), move(u["end"])
            for w in u["words"]: w["s"], w["e"] = move(w["s"]), move(w["e"])
        for x in alone: x[1], x[2] = move(x[1]), move(x[2])
    return wave, units, alone, [[round(_said(spoken[i])[-1]["e"], 3), round(_said(spoken[j])[0]["s"], 3)] for i, j in done]


def room_for_the_blow(wave, units, lines, sr):
    """After a great deed (a line marked climax, strike, moment, big or send: ALONE_MOST a part) the narrator's next take waits ALONE_S, so that its blow is heard alone. Silence is laid between takes; inside one only after a
    line of a strike or the climax, where the voice itself ended its sentence and paused (1 Jan 2027: a told film is spoken in long takes, and nearly every deed lay inside one): the pause he made grows, at its quietest place,
    and no word is touched. The next pause between two takes gives back what it can, so that the film keeps its length. (wave, units, [[line, from, to]])."""
    from whatifs import paintfilm as PF
    units = [dict(u, words=[dict(w) for w in u.get("words") or []]) for u in units]; spoken = [u for u in units if _said(u)]
    def ends(k): a, b = spoken[k], spoken[k + 1]; return not a.get("take") or a.get("take") != b.get("take") or a.get("who") != b.get("who")
    def paused(k): a, b = _said(spoken[k])[-1], _said(spoken[k + 1])[0]; return b["s"] - a["e"] >= PAUSED_S and str(a["w"]).rstrip("\"')\u201d\u2019").endswith((".", "!", "?", "\u2026"))
    parts = {}
    for k, u in enumerate(spoken[:-1]):
        l = lines[u["line"]] if isinstance(u.get("line"), int) and 0 <= u["line"] < len(lines) else {}
        weight = sum(v for m, v in PF.HEIGHTS.items() if l.get(m))
        if weight and (ends(k) or new_sound() and (l.get("strike") or l.get("climax")) and paused(k)): parts.setdefault(int(u["start"] // PART_S), []).append((-weight, k))
    chosen = sorted(k for got in parts.values() for _w, k in sorted(got)[:ALONE_MOST]); wave = np.asarray(wave); alone = []
    def edit(at, secs):
        """`secs` of silence laid in at second `at` (secs < 0: taken out there)."""
        nonlocal wave
        at, secs = round(at, 3), round(secs, 3); i = int(round(at * sr)); n = int(round(abs(secs) * sr))
        head, tail = wave[:i].copy(), wave[i if secs > 0 else i + n:].copy(); k = min(int(.005 * sr), len(head), len(tail)); ramp = np.linspace(1, 0, k, dtype=wave.dtype)
        if k: head[-k:] *= ramp; tail[:k] *= ramp[::-1]      # no click where the silence is laid or taken
        wave = np.concatenate([head, np.zeros(n if secs > 0 else 0, wave.dtype), tail])
        move = lambda t: round(t + secs, 3) if t >= at - 1e-6 else t
        for u in units:
            u["start"], u["end"] = move(u["start"]), move(u["end"])
            for w in u["words"]: w["s"], w["e"] = move(w["s"]), move(w["e"])
        for x in alone: x[1], x[2] = move(x[1]), move(x[2])
    for k in chosen:
        end, nxt = _said(spoken[k])[-1]["e"], _said(spoken[k + 1])[0]["s"]; need = ALONE_S - (nxt - end)
        if need > .02:
            edit((end + nxt) / 2 if ends(k) else _stillest(wave, sr, end, nxt), need)
            for m in range(k + 1, len(spoken) - 1):      # the next pause between two takes gives it back
                a, b = _said(spoken[m])[-1]["e"], _said(spoken[m + 1])[0]["s"]
                if ends(m) and m not in chosen and b - a > 0.32: edit(a + 0.15, -min(need, b - a - 0.3)); break
        alone.append([spoken[k]["line"], round(end, 3), round(_said(spoken[k + 1])[0]["s"], 3)])
    return wave, units, alone
