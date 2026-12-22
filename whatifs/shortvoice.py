"""The voice of a Short: every line directed by code from what its script already carries, one take, a voice per format, the Pro voice model only on his tap. See docs/CURRENT/SYSTEM.md."""
# K12 (item 624). Google's speech page (read 11 Dec 2026): a style per turn (speech_metadata.style on each text item), capitals for a stressed word,
# commas and ellipses for hesitation, <breath> and <short pause> tags. The direction rides in the same request: no new paid call. Long videos are not
# touched: only shorts2.voice and the voice trial call this module.
from __future__ import annotations
import math, re
from whatifs.core import S, log

LOUD = {-2: "almost a whisper", -1: "softly", 0: "", 1: "with more force", 2: "loud, projecting"}
ABSOLUTE = ("everything", "everyone", "every", "nothing", "nobody", "never", "whole", "gone", "forever", "only", "none", "last", "all")
BRISK = {"": "brisk, about three words a second", "unhurried": "brisk but clear", "slow": "steady, never slow", "a little quicker": "quick", "quicker": "quick and driving"}      # UPDATE 1 U12 (SHORT_WPS above 0)
PAUSE_AFTER_HOOK = 0.15                 # a breath of air after the hook (never before it: the hook must end inside its seconds)
PAUSE_BEFORE_LAST = 0.35                # the beat of silence before the last line hangs

def fmt_of(sc, fmt=""):
    """The Short's format: the one handed over, else the one in the making (formats.short_current), else what the script shows (a bar = B, a verdict = A)."""
    from whatifs import formats as FMT
    f = str(fmt or FMT.short_current() or (sc or {}).get("format") or "").strip()
    if f: return f
    if (sc or {}).get("bar"): return "B"
    if (sc or {}).get("verdict"): return "A"
    return ""

def guide(fmt):
    """(voice, base style) of the format's cell 'Voice|style' (SHORT_VOICE_A, SHORT_VOICE_B, else SHORT_VOICE_OTHER); ('', '') = an empty cell: the
    guide's own voice as before."""
    f = str(fmt or "")
    v = str((S("SHORT_VOICE_A") if f in ("A", "C", "D", "E") else S("SHORT_VOICE_B") if f == "B" else S("SHORT_VOICE_OTHER")) or "").strip()      # each cell read by its name; PART B C: the whole story speaks in A's voice
    gv, _, gs = v.partition("|"); return gv.strip(), gs.strip()

def clock_s(label):
    """Format A's label ('0.3 seconds', '5 minutes', '6 days') in seconds; None when it is not a time. REVIEW1 S6: the ONE reading of a scene's time -
    shortab's (it read 'milliseconds' as a minute and 'decades' as a day)."""
    from whatifs.shortab import clock_s as one
    return one(label)

def _levels(n, labels):
    """How far the story has climbed at each line, 0..1: A's clock on a log scale when its labels are times, else the line's place in the Short."""
    pos = [i / max(1, n - 1) for i in range(n)]
    cs = [clock_s(l) for l in (labels or [])][:n]
    got = [(i, c) for i, c in enumerate(cs) if c and c > 0]
    if len(got) < 2: return pos
    lo, hi = math.log(min(c for _, c in got)), math.log(max(c for _, c in got))
    if hi - lo < 1e-6: return pos
    out = list(pos)
    for i, c in got: out[i] = (math.log(c) - lo) / (hi - lo)
    return out

def _word_in(word, line):
    return bool(word) and re.search(r"\b" + re.escape(word) + r"\b", line, re.IGNORECASE) is not None

def _absolute(line):
    return next((w for w in ABSOLUTE if _word_in(w, line)), "")

def plan(lines, fmt="", roles=None, labels=None, subject="", verdict=""):
    """One direction a line, by code from what the script carries: [{feel, pace, loud, pause_before, pause_after, stress, events}].
    Every format: the hook hits, the last line hangs. A: calm -> alarm -> awe as the clock climbs. B: the bar's level drives the tension (the bar fills
    with the Short's time), the wrong way warns, the right way settles. Punctuation: '?' asks, '!' lifts, '...' trails off."""
    n = len(lines); roles = list(roles or []) + [""] * n; lv = _levels(n, labels); out = []
    subj = [w for w in re.findall(r"[A-Za-z']+", str(subject or "")) if len(w) >= 4]
    for i, line in enumerate(lines):
        line = str(line or "").strip(); role = str(roles[i] or "").lower(); l = lv[i]
        d = {"feel": "", "pace": "", "loud": 0, "pause_before": 0.0, "pause_after": 0.0, "stress": "", "events": []}
        if i == 0:
            d.update(feel="sudden and gripping, the first words land hard", pace="quick", loud=1, pause_after=PAUSE_AFTER_HOOK if n > 1 else 0.0,
                     stress=next((w for w in reversed(subj) if _word_in(w, line)), "") or _absolute(line))
        elif i == n - 1:
            hang = {"A": "grave and quiet, left hanging", "B": "low and quiet, a hint of what tomorrow brings, left hanging",
                    "C": "warm and certain, close to you, the story landing whole", "D": "certain and close, the last count landing", "E": "certain and close, the last count landing"}.get(fmt, "quiet, left hanging")      # PART B C: the last line lands, it never hangs
            d.update(feel=hang, pace="slow", loud=-2 if (fmt == "A" and line.endswith(("...", "\u2026"))) else -1, pause_before=PAUSE_BEFORE_LAST,
                     events=["breath"], stress=next((w for w in str(verdict or "").split() if len(w) >= 3 and _word_in(w, line)), ""))
        elif fmt in ("B", "C") and role == "wrong":                         # PART B C: the whole story's turn speaks as B's
            d.update(feel="a warning edge, this is the mistake", loud=1, stress=_absolute(line))
        elif fmt in ("B", "C") and role == "right":
            d.update(feel="relieved, sure and clear")
        elif fmt == "B":
            d.update(**(dict(feel="calm and steady, a friendly guide", pace="unhurried") if l < 0.34 else
                        dict(feel="tighter and firmer, attention sharpening", pace="a little quicker") if l < 0.67 else
                        dict(feel="tense, low and urgent", pace="quicker", loud=1, stress=_absolute(line))))
        elif fmt in ("A", "C", "D", "E"):                                        # STAGE 1 D1: D speaks A's arc until its own voice cell (D8); PART B C: A's arc, calm -> alarm -> awe, over the whole story's clock
            d.update(**(dict(feel="calm and curious, close", pace="unhurried", loud=-1) if l < 0.34 else
                        dict(feel="alarm rising, more urgent", pace="quicker", loud=1, stress=_absolute(line)) if l < 0.67 else
                        dict(feel="awed, almost reverent", pace="slow", stress=_absolute(line))))
        else:
            d.update(**(dict(feel="building, more vivid") if l < 0.5 else dict(feel="intense, the stakes rising", pace="quicker", loud=1, stress=_absolute(line))))
        if line.endswith("?"): d["feel"] += ", rising at the end, a real question"
        elif line.endswith("!"): d["loud"] = min(2, d["loud"] + 1)
        elif line.endswith(("...", "\u2026")): d["feel"] += ", trailing off"
        out.append(d)
    if S("SHORT_WPS", float) > 0:                                       # UPDATE 1 U12: the guide speaks brisk - about three words a second, as winning Shorts do (never a sped-up file)
        for d in out: d["pace"] = BRISK.get(d["pace"], d["pace"])
    return out

def text_of(d):
    """The turn's style words: feeling, pace, loudness (Google's page: style is the turn-level delivery, short; accents are never set here)."""
    return ", ".join(p for p in (d["feel"], d["pace"], LOUD.get(int(d["loud"]), "")) if p)

def apply(units, dirs, counts):
    """Put each line's direction on its voice units (counts = units a line makes, by the voice job's own parser). A count that does not match the
    units leaves every line undirected (logged) - a direction is never put on the wrong line."""
    if sum(counts) != len(units) or len(counts) != len(dirs):
        log(f"the Short's voice is not directed: {len(units)} voice units for {sum(counts)} expected - every line keeps one style", "WARN"); return units
    k = 0
    for d, c in zip(dirs, counts):
        line_units = units[k:k + c]; k += c
        if not line_units: continue
        say = text_of(d); hit = d["stress"]
        for j, u in enumerate(line_units):
            u.direction, u.loud = say, int(d["loud"])
            if hit and _word_in(hit, u.text) and not any(x.stress for x in line_units): u.stress = hit
        if d["pause_before"] and k - c > 0: line_units[0].gap_before = float(line_units[0].gap_before or 0) + d["pause_before"]
        if d["events"]: line_units[0].events = list(dict.fromkeys(list(line_units[0].events or []) + d["events"]))
        if d["pause_after"]: line_units[-1].pause_after = float(d["pause_after"])
    return units

def _counts(lines):
    from whatifs import formats as FMT
    from whatifs.voice import parse_script
    return [len(parse_script(f"[{FMT.SHORT_VOICE}] {l}")) for l in lines]

def hook(sc, fmt=""):
    """narrate's unit_hook for a Short's script: its lines directed from its beats (role, label), its subject and its verdict."""
    from whatifs import formats as FMT
    f = fmt_of(sc, fmt); beats = [b for b in (sc or {}).get("beats") or [] if isinstance(b, dict) and str(b.get("line") or "").strip()]
    lines = [str(b["line"]).strip() for b in beats]
    if lines != [l for l in FMT.short_lines(sc) if l]: lines = [l for l in FMT.short_lines(sc) if l]; beats = [{} for _ in lines]
    dirs = plan(lines, f, roles=[b.get("role") for b in beats], labels=[b.get("label") for b in beats], subject=(sc or {}).get("subject", ""),
                verdict=(sc or {}).get("verdict", ""))
    counts = _counts(lines)
    return lambda units: apply(units, dirs, counts)

def lines_hook(lines, fmt=""):
    """The same for plain lines (the voice trial: a Short on record keeps its lines and its format, not its beats)."""
    lines = [str(l).strip() for l in lines if str(l).strip()]
    dirs, counts = plan(lines, fmt), _counts(lines)
    return lambda units: apply(units, dirs, counts)
