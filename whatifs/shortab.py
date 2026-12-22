"""JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md."""
# JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md.
# JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md.
# JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md.
# JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md.
# JOB 3: the Short formats whose camera is "scenes" (DECISION.md): their story, plan, words and sound, and the checks of the made file. See docs/CURRENT/SYSTEM.md.
# JOB 3 (Fable desk e60af892, 10 Dec 2026; NOTES/STEP1_WHAT_WINS/DECISION.md): the Short formats whose camera is "scenes" - FORMAT A "If this
# happened to you" with a clock (anchor: WINNERS.md row 1) and FORMAT B "Your first day", a numbered series told to you (row 13). Built on the Short's own road (shorts2, shortseat, contract), nothing of S1/S2/S3 changed:
# one made picture a SCENE on the real voice (the first and as many more as SHORT_CLIP_S_MAX buys are paid clips, the rest moving stills), every
# scene showing the thing the title asks about under a label that climbs (the time passed), big words (the top line, the label, word-pair
# captions), a music bed made by code with an accent on every scene change - and four checks that read the MADE file (the type's height, the
# first three seconds moving, the scene count, the bed under the voice) beside one on the script (every scene follows from the title's question).
from __future__ import annotations
import math, os, re, statistics, subprocess
import numpy as np
from whatifs import formats as FMT
from whatifs.core import S, channel_name

TYPE_TOP = (0.02, 0.30)          # the share of the height the top line and the labels stand in (above the band that never carries words)
TYPE_CAP = (0.45, 0.80)          # the share of the height the captions stand in (above the platform's buttons)
CAP_FS = 0.080                   # the captions' font size, as a share of the frame height (S1/S2/S3: 0.042 - the owner's verdict of 10 Dec: far too small)
TOP_FS = 0.068                   # the top line's font size (it wraps to a second line, never runs off the frame)
LABEL_FS = 0.058                 # the scene label's font size (the time passed)
STAMP_FS = 0.075                 # the verdict's stamp
STAMP_READ_S = 1.0               # THE ONE PR D8 (review 20D 10): the verdict's stamp shows at least this long - a last scene too short for it, it starts earlier
MARK_PCT = 1.6                   # THE ONE PR S1 (the owner's pointer, 13 Dec): the channel's name mark - its capitals this share (%) of the frame height: small, a mark, not words to read
MARK_W = 0.6                     # S1: ... never wider than this share of the frame
MARK_AT = (3.0, 4.0)             # S1: it shows from second 3 (the opening words gone) for 4 seconds ...
MARK_END_S = 3.0                 # ... and over the last 3 seconds before the loop; never in the first 2 seconds (frame 1 untouched)
MARK_FADE_MS = 250               # S1: it fades in and out - gone on the last frame, so the loop shows no jump
PAIR_CHARS = 12                  # J3: the letters a caption group should keep under when it is chosen (_sentence_groups); each group is fitted to its one line by _fit, never wrapped into the picture's band
LINE_CHARS = 10                  # J3: the letters a caption line holds at CAP_FS without the film's own font (the stand-in font is wider than Anton)
ANTON = os.path.join("fonts", "Anton-Regular.ttf")      # the font of the burned-in words, as make() hands libass its folder (shorts2.make)
BAR_FS = 0.070                  # J3: the label over B's bar ("PANIC 40%"), as tall as the top line - it was 0.034 (2.5% of the frame measured, the least is 4)
BAR_Y = 0.135                    # J3: the top of that label (under the clock of the day, which ends near 0.13)
BAR_BOX_Y = 0.212                # J3: the top of the bar itself, under its label
BADGE_FS = CAP_FS                # TOOLS PART B W11: the badge (WRONG WAY / RIGHT WAY: B's turn and C's), its designed size; THIRD PR T10: as tall as the caption word above it (it was 0.042: smaller than the captions in a wide font)
BADGE_TOP = 0.64                 # W11 (the desk's ruling (b)): the badge stands under the captions, its box from here down, never touching their last line ...
BADGE_LOW = 0.80                 # ... and its box never past this share of the height (TYPE_CAP's end: the platform's buttons below)
BADGE_SPAN = (0.044, 0.82)       # JOINB J9: ... and its box between these shares of the width (YouTube's own drawing of a vertical video's safe area: 48 px left, 192 px right of 1080 - the Shorts player's buttons stand on the right), centred on that space; the words set smaller to fit, never under least_size (the readable floor wins, and type_report says so)
FILL_TOL = 48                    # THIRD PR T10: how far (each channel, 0-255) a coloured word's fill may drift in the made file and still be read as its fill (text_height)
FONT = "Anton"                   # JOIN5: the ASS Fontname of every style of words a scenes Short burns in (a test names another INSTALLED font to prove the measuring)
RATIO_SAFE = 0.47                # JOIN5: the capitals' height per ASS size when the measurement cannot be made (below every figure GitHub measured for Anton, 0.485)
PROBE = "HOME WATER"             # JOIN5: the capitals the measurement draws (round and flat letters, as a caption has)
TABLE = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,!?%'-:;&$/+#()"     # JOIN5: the letters whose widths _table measures (a lower-case letter counts as its capital)
PITCH_GAP = 0.004                # JOIN5: the gap between the edges of two lines of one block, a share of the height (libass would step a whole ASS size: twice the capitals in Anton)
TOP_LINES = 2                    # JOIN5 (the desk): the top line is at most two lines at a time; a longer promise is shown in pages of two lines inside the format's first seconds
TITLE_Y = 0.03                   # LOOK G19 (the desk, 13 Dec 2026): when the top line leaves it SETTLES to one compact line kept to the last frame (SHORT_TITLE_KEPT_ON) - its ink from this share of the height ...
TITLE_FS = 0.042                 # ... at this size (a share of the height, as TOP_FS), the top line's face and colours (its words: kept_line) ...
TITLE_MIN_FS = 0.034             # ... set smaller to hold its one line down to this, never under it; above the labels' highest ink or not kept (header)
HEAD_TOP = 0.018                 # G19 (the desk's ruling 18:32): with the name mark in the Short, two tiers - the mark's ink from here, the kept line under it; no ink above it
MARK_INK_MIN = 0.014             # ... to fit, the mark's size steps down first, its ink (letters and outline) never under this share of the height ...
TIER_GAP = (0.008, 0.004)        # ... then the gap between the two tiers, from the first share down to the second; then the kept line's size (to TITLE_MIN_FS)
_TYPE = {}                       # JOIN5: the measurement, once per run for a font, a fonts folder and a frame height
_STYLE_FMT = ("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, "
              "Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
STILL_REPORT_PCT = 20.0          # THIRD PR T8 (WS4): a Short still for this share of its length or more is REPORTED (hits 5 of 30, non-hits 12 of 30); whether it
                                 # holds is decided after the first real Shorts - nothing is held on it today
OPEN_S = 3.0                     # the first seconds that must move (camera push or motion in the picture) - the owner's verdict: six still seconds
OPEN_TRAVEL_MIN = 0.02           # the least mean change (share of 255 grey levels) between the first frame and the frame at OPEN_S
CUT_MIN = 0.06                   # a scene change on the file: the mean change between two neighbouring frames (share of 255) at least this ...
CUT_RATIO = 3.0                  # ... and this many times the change around it (a camera move changes every frame a little, a cut once a lot)
BED_UNDER = (6.0, 26.0)          # the music bed sits this many dB under the voice: under 6 it fights the words, over 26 nobody hears it
ACCENT_DB = 6.0                  # an accent on a scene change is at least this many dB above the bed
BED_RMS = 0.1                    # the bed's own level before the mix (accents excluded)
TEXTURE_UNDER_DB = 9.0           # COMPANY C5: the place's texture under a scene (sound.texture) sits this many dB under the music (BED_RMS), whatever its kind
RISE_S = 2.0                     # COMPANY C5: the rise into the payoff (sound.impact_run_up) climbs this many seconds ...
RISE_PEAK = 0.60                 # ... to this peak before the mix (its last half second about 6 dB over the music)
HIT_PEAK = 1.00                  # COMPANY C5: the hit on the verdict and on the scene that turns (the impact's boom and the long video's gavel), its peak before the mix (its first half second about 9 dB over the music)
HIT_S = 1.4                      # ... and how long it rings
HUSH_S = 0.30                    # COMPANY C5: the short silence before a hit (the impact recipe's near-silence, at a Short's length): the music drops to HUSH_GAIN
HUSH_GAIN = 0.12
_STOP = set("the a an and or of to in on at by for with from into onto over under your you yours this that these those what if it its is are was were be "
            "been happened happens happen appeared appears appear just than then there their they them his her our out up down very one".split())


def on(fmt):
    """Is `fmt` a Short format whose camera is 'scenes' (A, B, C)?"""
    return str((FMT.SHORTS.get(str(fmt or "")) or {}).get("camera") or "") == "scenes"


def not_part(fmt):
    """The evidence of a scenes check on a Short of another format: it is no check of that Short (shorts2._not_checked skips it)."""
    return f"not part of format {fmt} ({FMT.short_name(fmt) or 'not a Short format'}): judged only on a Short whose camera is scenes"


def _content(text):
    """The content words of `text`, lower case, a plural s taken off (so 'black holes' meets 'black hole')."""
    out = set()
    for w in re.findall(r"[a-z]+", str(text or "").lower()):
        if len(w) < 3 or w in _STOP: continue
        out.add(w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w)
    return out


_UNITS = (("millisecond", 0.001), ("ms", 0.001), ("second", 1.0), ("sec", 1.0), ("s", 1.0), ("minute", 60.0), ("min", 60.0), ("hour", 3600.0), ("hr", 3600.0),
          ("h", 3600.0), ("day", 86400.0), ("week", 604800.0), ("wk", 604800.0), ("month", 2629800.0), ("mo", 2629800.0), ("year", 31557600.0), ("yr", 31557600.0),
          ("decade", 315576000.0), ("centur", 3155760000.0), ("millenni", 31557600000.0), ("d", 86400.0), ("w", 604800.0), ("m", 60.0))
_MULT = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12}
_THOUSANDS = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?"        # REVIEW1 S6: "1,000 years" is a thousand years, never 1.0


def clock_s(label):
    """The time a scene label of format A names, in seconds ('0.3 ms', '3 minutes', '6 days', '2 million years', '1,000 years', '3 hrs'); None = no
    time in it. REVIEW1 S6: the ONE reading of a scene's time (shortvoice reads its levels with it): the first number and its unit anywhere in the
    label, a thousands comma, a plural unit ('hrs', 'yrs', 'mins'), up to a trillion."""
    m = re.search(r"(" + _THOUSANDS + r"|\d+(?:[.,]\d+)?)\s*(thousand|million|billion|trillion)?\s*([a-z]+)", str(label or "").lower())
    if not m: return None
    raw = m.group(1); n = float(raw.replace(",", "")) if re.fullmatch(_THOUSANDS, raw) else float(raw.replace(",", "."))
    num = n * _MULT.get(m.group(2) or "", 1.0); unit = m.group(3); one = unit[:-1] if len(unit) > 1 and unit.endswith("s") else unit
    for name, sec in _UNITS:
        if unit == name or one == name or (len(name) > 2 and unit.startswith(name)): return num * sec
    return None


def day_min(label):
    """The clock of the day a scene label of format B names, in minutes ('07:00', '9:30 pm', REVIEW1 S6: '6 AM'); None = no clock in it."""
    m = re.match(r"^\s*(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?\s*$", str(label or "").lower())
    if not m or (m.group(2) is None and not m.group(3)) or int(m.group(1)) > 23 or int(m.group(2) or 0) > 59: return None
    if m.group(3) and not 1 <= int(m.group(1)) <= 12: return None
    h = int(m.group(1)) % 12 + (12 if m.group(3).startswith("p") else 0) if m.group(3) else int(m.group(1))
    return h * 60 + int(m.group(2) or 0)


def day_of(premise):
    """The day of format B's series a new Short of `premise` tells: one more than the Shorts of format B on that premise that went out or are on
    their way out (REVIEW1 S5: made and not kept - a kept part is a day no viewer saw)."""
    from whatifs import shorts2 as SH
    p = " ".join(str(premise or "").split()).lower()
    return 1 + sum(1 for r in SH._rows() if r.get("format") == "B" and SH._made(r) and not SH._kept(r) and " ".join(str(r.get("premise") or "").split()).lower() == p)


def beats_of(sc):
    return [b for b in ((sc or {}).get("beats") or []) if isinstance(b, dict)]


# ------------------------------------------------------------------ FORM E: the one counter of a counted event, read from what the writer gave each scene
_READING = re.compile(r"(?<![\w.])([+-]?)(\d[\d,]*(?::\d{1,2})+|\d[\d,]*(?:\.\d+)?)")

def reading(text):
    """FORM E: what a counter's reading says: {"value", "before", "after", "parts", "digits", "comma", "pad", "signed"} - its number ('23:28' and
    '17:36:00' as their smallest unit, '4,000', '1.5', '+3', '-6'), the words round it, and how the number is written; None = no number in it."""
    t = " ".join(str(text or "").split()); m = _READING.search(t)
    if not m: return None
    raw = m.group(2); parts = raw.replace(",", "").split(":"); v = float(parts[0])
    for p in parts[1:]: v = v * 60 + float(p)
    return {"value": -v if m.group(1) == "-" else v, "signed": m.group(1) == "+", "before": t[:m.start()], "after": t[m.end():], "parts": len(parts), "digits": len(parts[0].split(".")[1]) if "." in parts[0] else 0, "comma": "," in raw, "pad": len(parts) > 1 and len(parts[0]) == 2 and parts[0][0] == "0"}

def _same_count(a, b):
    """Do two readings count the same thing - the same words and unit, written the same way?"""
    k = lambda r: (r["before"].strip().upper(), r["after"].strip().upper(), r["parts"])
    return bool(a and b) and k(a) == k(b)

def counter(sc):
    """FORM E: THE COUNTER OF A COUNTED EVENT, scene by scene: ([{"from": reading, "to": reading}], problems). A scene's counter starts at its own
    "count" and runs to the next scene's, or - on the last scene, and where the next scene counts something else - to its own "count_to". It has a
    reading in every scene, moves one way and never stands still, and changes what it counts at most once: what the writer's order says (formats)."""
    beats = beats_of(sc); at = [reading(b.get("count")) for b in beats]; out, p = [], []
    none = [str(i + 1) for i, r in enumerate(at) if r is None]
    if none: return [], [f"scene(s) {', '.join(none[:6])} have no counter (\"count\": its words and one number with its unit - SOUND ARRIVES IN 23:28)"]
    long_ = [str(i + 1) for i, r in enumerate(at) if len((r["before"] + " " + r["after"]).split()) > COUNT_WORDS]
    if long_: p.append(f"scene(s) {', '.join(long_[:6])} have a counter of more than {COUNT_WORDS} words beside its number")
    turns = 0
    for i, r in enumerate(at):
        nxt = at[i + 1] if i + 1 < len(at) else None
        if _same_count(r, nxt): out.append({"from": r, "to": nxt}); continue
        turns += nxt is not None; end = reading(beats[i].get("count_to"))
        if not _same_count(r, end): p.append(f"scene {i + 1} needs \"count_to\": what the same counter reads as " + ("the Short ends" if nxt is None else "it runs out, before the next scene counts something else")); end = r
        out.append({"from": r, "to": end})
    if turns > 1: p.append(f"the counter changes what it counts {turns} times (once at most, when it has run out)")
    way = 0
    for i, s in enumerate(out):
        d = s["to"]["value"] - s["from"]["value"]; new = i > 0 and not _same_count(out[i - 1]["from"], s["from"]); way = 0 if new else way
        if d == 0:
            if s["to"] is not s["from"]: p.append(f"the counter stands still in scene {i + 1} ({_said(s['from'])} to {_said(s['to'])}): it runs in every scene")
        elif way and (d > 0) != (way > 0): p.append(f"the counter turns back in scene {i + 1} ({_said(s['from'])} to {_said(s['to'])}): it moves ONE way, up or down"); break
        else: way = d
    return out, p

def _said(r): return (r["before"] + shown(r, r["value"]) + r["after"]).strip()

def shown(r, value):
    """The number `value` written the way the reading `r` writes its own: a clock as a clock, its thousands comma, its decimals, its plus sign."""
    sign = "-" if round(value, r["digits"]) < 0 else "+" if r["signed"] else ""; value = abs(value)
    if r["parts"] > 1:
        v, out = int(value), []
        for _ in range(r["parts"] - 1): out.insert(0, f"{v % 60:02d}"); v //= 60
        return sign + ":".join([f"{v:02d}" if r["pad"] else str(v)] + out)
    return sign + (f"{value:,.{r['digits']}f}" if r["comma"] or value >= 10000 else f"{value:.{r['digits']}f}")

COUNT_WORDS = 4                  # FORM E: the most words beside the counter's number: one line on a phone

def _event_report(sc, beats, ev):
    """FORM E: what its script must hold beside every scenes Short's rules - exactly what its order says (formats.SHORT_BRIEF["E"], the row's "event"):
    the title one what-if question that can stand on the screen all film, the one place, the counter, the headlines, sentences one clip can cover."""
    p = [x for x in FMT.d_title_issues((sc or {}).get("title")) if "speak to the viewer" not in x]
    if not str((sc or {}).get("place") or "").strip(): p.append("no place: \"place\" says where all of it is seen from and in what light")
    p += counter(sc)[1]; heads = [(i + 1, str(b.get("label") or "").split()) for i, b in enumerate(beats) if i]
    n = sum(1 for _i, w in heads if w); long_ = [str(i) for i, w in heads if len(w) > ev["label_words"]]
    if n < ev["labels"]: p.append(f"{n} headline labels (at least {ev['labels']} scenes after the first carry one)")
    if long_: p.append(f"scene(s) {', '.join(long_)} have a label of more than {ev['label_words']} words")
    much = [str(i + 1) for i, b in enumerate(beats) if len(str(b.get("line") or "").split()) > ev["scene_words"]]
    if much: p.append(f"scene(s) {', '.join(much)} have more than {ev['scene_words']} words: one clip covers one sentence of about five seconds")
    return p

def story_report(sc, fmt):
    """THE STORY FOLLOWS FROM THE TITLE'S QUESTION (owner's verdict of 10 Dec, point 3): {scenes, subject, labels, verdict, problems} of a script in a
    scenes format - the scene count inside the format's range; the thing the title asks about named (the subject) and in the title; every scene's
    picture showing it; every scene after the first under a label of the time passed, climbing; the verdict two words; the last line unfinished."""
    f = FMT.SHORTS[fmt]; beats = beats_of(sc); p = []; lo, hi = f["scenes"]; ev = FMT.event(fmt)
    if not lo <= len(beats) <= hi: p.append(f"{len(beats)} scenes (format {fmt}: {lo} to {hi})")
    subj = " ".join(str((sc or {}).get("subject") or "").split()); keys = _content(subj)
    if not keys: p.append("no subject: the thing the title asks about is not named")
    else:
        if not keys & _content((sc or {}).get("title")): p.append(f"the title does not ask about the subject '{subj}'")
        off = [str(i + 1) for i, b in enumerate(beats) if not ev and not keys & _content(b.get("picture")) and not b.get("slate")]      # the desk, 22 Dec: a launch slate's first picture was judged with its title, in its own words - the code keeps it, so a rewrite could never mend it
        if off: p.append(f"scene(s) {', '.join(off[:6])} do not show the subject '{subj}': every scene follows from the title's question")
    labels = [str(b.get("label") or "").strip() for b in beats[1:]]
    if f.get("label") == "clock":
        secs = [clock_s(x) for x in labels]
        bad = [str(i + 2) for i, x in enumerate(secs) if x is None]
        if bad: p.append(f"scene(s) {', '.join(bad[:6])} carry no time passed as their label (a number and a unit: 0.3 seconds, 3 minutes, 6 days)")
        elif f.get("stages"): p += _stages_report(beats, secs, labels, f)          # PART B C: a stage's scenes share their label; the stages climb
        elif any(b <= a for a, b in zip(secs, secs[1:])): p.append("the time passed does not climb from scene to scene: " + " -> ".join(labels[:10]))
    if f.get("label") == "hour":
        mins = [day_min(x) for x in labels]
        bad = [str(i + 2) for i, x in enumerate(mins) if x is None]
        if bad: p.append(f"scene(s) {', '.join(bad[:6])} carry no clock of the day as their label (07:00, 09:30)")
        elif any(b <= a for a, b in zip(mins, mins[1:])): p.append("the clock of the day does not climb from scene to scene: " + " -> ".join(labels[:16]))
    if f.get("label") == "count":                                           # STAGE 1 D3: a counted what-if - a number in every label, the count moving one way
        nums = [(lambda m: float(m.group(0).replace(",", "")) if m else None)(re.search(_THOUSANDS + r"|\d+(?:\.\d+)?", x)) for x in labels]
        bad = [str(i + 2) for i, x in enumerate(nums) if x is None]
        if bad: p.append(f"scene(s) {', '.join(bad[:6])} carry no count as their label (a number with its word or unit: 60 seconds, Day 3, Step 2)")
        elif len(set(nums)) < 2: p.append("the count never moves: every label carries the same number")
        elif any(b < a for a, b in zip(nums, nums[1:])) and any(b > a for a, b in zip(nums, nums[1:])): p.append("the count turns back: " + " -> ".join(labels[:20]) + " (it moves ONE way, up or down)")
    if ev: p += _event_report(sc, beats, ev)                                # FORM E: every picture is the one place (the code says it: looks.words), so a scene that does not name the subject is no fault
    if f.get("ending") != "next_day":                                       # PART B C (the desk, 12 Dec 2026, from the count of 1,168 small-channel Shorts: 0 of 35
        no = SERIES_NO.search(" ".join(str((sc or {}).get("title") or "").split()))      # numbered series passed 100,000, 7 of 10 faded); B's title names its day by its own rule
        if no: p.append(f"the title carries a part or day number ('{no.group(0)}'): a numbered series does not break out on a small channel - one title, one whole idea")
    if f.get("ending") == "next_day":
        n = int((sc or {}).get("day") or 1); title = " ".join(str((sc or {}).get("title") or "").split())
        if not title.lower().startswith("your") or not re.search(rf"\bday {n}\b", title, re.I): p.append(f"the title '{title[:60]}' is not the series' stem ('Your ...') naming its part, Day {n}")
        if len(str((sc or {}).get("bar") or "").split()) != 1: p.append("no bar: one word for what fills through the day (OXYGEN, HEAT, LOAD)")
        last = str(beats[-1].get("line") or "").lower() if beats else ""
        if "tomorrow" not in last and f"day {n + 1}" not in last: p.append("the last line does not say what tomorrow brings")
    verdict = " ".join(str((sc or {}).get("verdict") or "").split())
    if f.get("ending") == "whole":                                          # PART B C: the whole story - told to its end, nothing held back
        if len(verdict.split()) != 2: p.append(f"the verdict is {len(verdict.split())} words ('{verdict[:40]}'); it is the answer to the title's question in exactly two words")
        last = str(beats[-1].get("line") or "").strip().rstrip("\"')") if beats else ""
        if last.endswith(("...", "\u2026")) or not last.endswith((".", "!", "?")) or not re.search(r"\byou(r|rs)?\b", last, re.I):
            p.append("the last line is not finished: the story ends in one whole sentence spoken to 'you', with a full stop, never '...'")
        title = " ".join(str((sc or {}).get("title") or "").split())
        if not title.endswith("?"):                                         # THE ONE PR (the desk): the form the title CAME OUT as is judged, never the arm drawn (U7) - a statement:
            if len(title.split()) > 13 or WHOLE_PEG.search(title): p.append(f"the title '{title[:70]}' is not ONE plain statement of at most 13 words with no date, holiday or news in it")
        elif not re.match(r"what if\b", title, re.I) or len(title.split()) > 13 or WHOLE_PEG.search(title):
            p.append(f"the title '{title[:70]}' is not ONE plain 'What if ...' question of at most 13 words with no date, holiday or news in it")
        tail = [str(b.get("line") or "") for b in beats[-int((f.get("tail") or (3, 4))[1]):]]
        said = "\n".join([title] + [str(b.get("line") or "") for b in beats])
        m = WHOLE_POINTER.search(said) or re.search(r"\btomorrow\b", "\n".join(tail), re.I)
        if m: p.append(f"it points to another video ('{m.group(0)}'): the whole story is told inside this Short, nothing held back")
    if f.get("ending") == "unfinished":
        if len(verdict.split()) != 2: p.append(f"the verdict is {len(verdict.split())} words ('{verdict[:40]}'); it is the answer to the title's question in exactly two words")
        last = str(beats[-1].get("line") or "").strip() if beats else ""
        if not last.endswith("..."): p.append("the last line is finished; it is left unfinished ('...') so that the end runs into the start")
    # UPDATE 1 U7 / G14 (THE ONE PR, the desk's ruling): the title arm's FORM ('you' or 'your' in its first three words, no question mark, one or two words in
    # CAPITALS) is the writer's instruction only - never a hold and never a rewrite: a title that came out in the other form is kept when it passes the rules
    # above, and the learning records the form it came out as (brain.title_pattern reads the title itself; shorts2.title_form counts made titles by _form_of).
    if ev: return {"scenes": len(beats), "subject": subj, "labels": labels, "verdict": "", "counts": [_said(s["from"]) for s in counter(sc)[0]], "problems": p[:6]}
    return {"scenes": len(beats), "subject": subj, "labels": labels, "verdict": verdict, "problems": p[:6]}


WHOLE_POINTER = re.compile(r"\b(full video|part (?:2|two|ii)\b|next time|next video|watch next|to be continued|stay tuned|follow (?:for|me|us)|link in)", re.I)      # PART B C
WHOLE_PEG = re.compile(r"\b(january|february|march|april|june|july|august|september|october|november|december|christmas|halloween|easter|new year|valentine|"
                       r"thanksgiving|diwali|holi|ramadan|eid|hanukkah|black friday|(?:19|20)\d\d|today|tonight's news|breaking)\b", re.I)      # PART B C: no date, holiday or news peg
SERIES_NO = re.compile(r"\b(?:part|pt|day|ep|episode|chapter|vol|season)\.?\s*#?\s*\d+\b|#\s*\d+\b|\(\s*\d+\s*/\s*\d+\s*\)|\bpart\s+(?:two|three|four|five|ii|iii|iv)\b", re.I)      # PART B C: a part or day number


def _stages_report(beats, secs, labels, f):
    """PART B C: the stages of a whole story - every scene after the first carries the time passed; the scenes of a stage (a run of the same time)
    share it, the stages climb (never back), there are at least f["stages"][0] of them before the verdict's scenes, each of about 4 to 7 scenes (3 to 8
    held), and the turn (wrong, right) sits inside ONE middle stage. `secs`/`labels` are of beats[1:]."""
    p = []
    if any(b < a for a, b in zip(secs, secs[1:])): return ["the time passed runs backwards: " + " -> ".join(dict.fromkeys(labels))]
    roles = [str(b.get("role") or "").strip().lower() for b in beats[1:]]
    k = next((i for i, r in enumerate(reversed(roles)) if r != "verdict"), len(roles)); body = list(zip(secs, roles))[:len(roles) - k]
    runs = []
    for i, (t, r) in enumerate(body):
        if runs and runs[-1][0] == t: runs[-1][1].append(i)
        else: runs.append([t, [i]])
    lo = int((f.get("stages") or (5, 6))[0])
    if len(runs) < lo: p.append(f"only {len(runs)} stage(s) before the verdict: format C tells {lo} or {lo + 1} stages, each a later time passed shared by all its scenes, climbing")
    small = [str(j + 1) for j, (_t, ix) in enumerate(runs) if not 3 <= len(ix) <= 8]
    if small and len(runs) >= lo: p.append(f"stage(s) {', '.join(small[:6])} have too few or too many scenes: a stage is 4 to 7 scenes under one label")
    turn = list(f.get("turn") or ())
    if turn:
        at = [j for j, (_t, ix) in enumerate(runs) if any(body[i][1] == turn[0] for i in ix)]
        if at and (at[0] == 0 or at[0] == len(runs) - 1 or not any(body[i][1] == turn[1] for i in runs[at[0]][1])):
            p.append(f"the turn ({turn[0]}, {turn[1]}) is not inside one middle stage: put both scenes in a stage that is neither the first nor the last, under its label")
    return p


def story_issues(sc, fmt):
    """For the writers' one fix: the story's problems as one instruction ([] = none, or not a scenes format). J1 (the join): a first sentence that
    holds no question and no 'you' (hooks.stake) is one more instruction of the fix, never a hold - a long video that opens on this Short keeps the
    Short's first sentence as its own first line only when it holds one; without it that long video runs the hook lab (V4's repair C25)."""
    if not on(fmt): return []
    from whatifs import hooks as HK
    r = story_report(sc, fmt); out = []
    if r["problems"]:
        out.append("THE STORY: " + "; ".join(r["problems"]))      # JOB 5: each problem says what to do; a tail of format A's rules told B to leave its last line unfinished
    beats = beats_of(sc); first = str(beats[0].get("line") or "").strip() if beats else ""
    if FMT.event(fmt): return out + _surprise_words(beats, FMT.event(fmt))      # FORM E: its first sentence need not say 'you' (the five model films do not)
    if first and not HK.stake(first):
        out.append(f"THE FIRST SENTENCE: '{first[:80]}' does not speak to the viewer. Say it to 'you' (your table, you step out), the same picture and the same length")
    return out


def _surprise_words(beats, ev):
    """FORM E: where its two surprises stand, as ONE instruction for the writer's fix - words, never a hold ([] = in their places)."""
    at = {str(b.get("surprise") or "").strip(): i for i, b in enumerate(beats, 1)}; p = []
    if at.get("1", 0) > ev["first_by"]: p.append(f"the first is scene {at['1']}: tell it by the third scene (about second 13)")
    if at.get("2") and (at["2"] - 1) / len(beats) < ev["late"]: p.append(f"the second, the bigger one, is scene {at['2']} of {len(beats)}: keep it for the last third of the scenes")
    return ["THE SURPRISES: " + "; ".join(p)] if p else []


def scene_picture(sc, b):
    """What a scene's made picture shows: the subject first (every scene follows from the title's question), then the scene's own picture."""
    subj = " ".join(str((sc or {}).get("subject") or "").split()); pic = " ".join(str(b.get("picture") or b.get("line") or "").split())
    return pic if not subj or b.get("slate") or _content(subj) & _content(pic) else f"{subj}: {pic}"      # a slate's judged picture is drawn in its own words


def _edges(beats, units, total):
    """Where each scene begins on the real timeline: in the middle of the pause between two lines (the voice job makes one unit a sentence)."""
    from whatifs.voice import parse_script
    spans, k = [], 0
    for b in beats:
        line = str(b.get("line") or "").strip(); n = len(parse_script(f"[{FMT.SHORT_VOICE}] {line}")) if line else 0
        spans.append((k, k + n - 1)); k += n
    edges = [0.0]
    for i in range(1, len(beats)):
        a, b = spans[i - 1][1], spans[i][0]
        if 0 <= a < len(units) and 0 <= b < len(units): edges.append(round((float(units[a]["end"]) + float(units[b]["start"])) / 2, 2))
        else: edges.append(round(total * i / max(1, len(beats)), 2))
    return edges


# ------------------------------------------------------------------ FORM E: the plan of a counted event - whole clips, one place, one counter
COUNT_STEP_S = 0.2               # the counter is drawn again this often

def event_plan(sc, tl, fmt):
    """FORM E: THE PICTURES OF A COUNTED EVENT, planned by code from the script and the REAL timeline: every scene is ONE whole bought clip of the
    cell's kind, played at most STRETCH_MAX slower - the first scene two (its row's open_pics: the event, then seen closer), a scene longer than one
    clip may cover two as well; the last seconds are the first clip played backwards (the loop, free). No view is cut out of a clip, nothing is a
    still moved by code, and the month's share never thins it: the money door asks at the plan's own price, the Short is made whole or not at all.
    Every shot carries the one place, that nobody is on screen, and what went on in the scene before (looks.words, looks.clip_words)."""
    from whatifs import looks as LK
    from whatifs.org import shortseat as SEAT
    f = FMT.SHORTS[fmt]; ev = FMT.event(fmt); units = tl.get("units") or []; beats = beats_of(sc)
    total = round(float(tl.get("duration") or (float(units[-1]["end"]) + 0.6 if units else 0)), 2); edges = _edges(beats, units, total)
    kind_s = LK.clip_s(); cover = kind_s * SEAT.STRETCH_MAX
    loop_at = round(max(edges[-1] + 1.0, total - min(max(0.0, S("SHORT_LOOP_S", float)), kind_s, total)), 2)
    shots, was = [], ""
    for bi, a in enumerate(edges):
        e = edges[bi + 1] if bi + 1 < len(edges) else loop_at; L = e - a
        if L < 0.05: continue
        b = beats[bi]; doing = LK.move_of(b)
        n = max(math.ceil(L / cover - 1e-6), min(ev["open_pics"], int(L / OPEN_SHOT_MIN_S)) if not bi else 1)
        for q in range(n):
            s = {"i": len(shots), "beat": bi, "scene": bi, "src": "picture", "start": round(a + L * q / n, 2), "end": round(a + L * (q + 1) / n, 2) if q + 1 < n else round(e, 2),
                 "picture": scene_picture(sc, b) + (MORE_SHOTS[min(q, len(MORE_SHOTS) - 1)] if q else ""), "said": str(b.get("line") or "").strip(), "frame": "wide", "body": False, "sight": True,
                 "view": "close", "label": str(b.get("label") or "").strip() if bi else "", "role": str(b.get("role") or "").strip().lower(), "figure": False, "nobody": True,
                 "place": " ".join(str((sc or {}).get("place") or "").split()), "type": "kling", "buy": kind_s}
            if doing and q < 2: s["doing"] = doing      # as form D: a detail or a far view may not hold what moves
            if was and not q: s["before"] = was
            s["slow"] = round(max(1.0, (s["end"] - s["start"]) / kind_s), 4); shots.append(s)
        was = doing or was
    if shots:
        z = shots[-1]; ln = total - z["end"]
        shots.append(dict({k: z[k] for k in ("beat", "scene", "label", "role", "place")}, i=len(shots), type="kling", src="loop", loop=True, start=z["end"], end=total, picture=shots[0]["picture"], said="",
                          frame="wide", body=False, sight=True, figure=False, nobody=True, buy=0, slow=round(max(1.0, ln / max(0.1, min(ln, kind_s))), 4)))
    scenes = [{"start": a, "end": edges[i + 1] if i + 1 < len(edges) else loop_at, "label": str(beats[i].get("label") or "").strip() if i else "", "role": str(beats[i].get("role") or "").strip().lower()} for i, a in enumerate(edges)]
    runs = counter(sc)[0]; count = [{"start": s["start"], "end": s["end"], "from": r["from"], "to": r["to"]} for s, r in zip(scenes, runs)]
    if count: count[-1]["end"] = total                              # it runs on over the loop, to the last frame
    upto = S("SHORT_OPEN_S", float); early = sum(1 for s in shots[:-1] if s["start"] < upto - 1e-6)
    return {"format": fmt, "seconds": total, "shots": shots, "scenes": scenes, "loop_at": shots[-1]["start"] if shots else total, "top_s": total, "counter": count,
            "sounds": moments(shots, fmt, total, (sc or {}).get("subject")), "captions": {"on": True, "margin": float(f.get("caption_margin") or S("REEL_CAPTION_MARGIN_PCT", float)), "words": int(f.get("caption_words") or 1)},
            "promise": {"text": " ".join(str((sc or {}).get("title") or "").split()), "at": 0.0}, "verdict": "",      # the question on top IS the title, whole, from the first frame to the last
            "open": {"clips": early, "pictures": early, "target": OPEN_TARGET, "all": len(shots) - 1 if shots else 0}}      # P1's record; and shorts2.make's rule: a picture of the opening nobody could read is never moved as a still


def counter_steps(pl):
    """FORM E: the counter as it is drawn: [(start, end, words before, number, words after)], a new one every COUNT_STEP_S from the first frame to the
    last. The number moves evenly inside its scene and a run ends on its own last reading (0:00). A run too slow to be seen moving in whole numbers
    (six hours in fifteen seconds) shows a decimal, two at most: something changes every half second. A clock stays a clock."""
    out, c, runs = [], (pl or {}).get("counter") or [], []
    for x in c:
        if runs and _same_count(runs[-1][-1]["from"], x["from"]): runs[-1].append(x)
        else: runs.append([x])
    for r in runs:
        rate = abs(r[-1]["to"]["value"] - r[0]["from"]["value"]) / max(0.1, float(r[-1]["end"]) - float(r[0]["start"])); d = max(max(x["from"]["digits"], x["to"]["digits"]) for x in r)
        while r[0]["from"]["parts"] == 1 and rate > 0 and d < 2 and rate * 0.5 < 10 ** -d: d += 1
        for x in r: x_ = dict(x["from"], digits=d); out.append((x, x_))
    c, out = [dict(x, **{"from": x_}) for x, x_ in out], []
    for k, x in enumerate(c):
        a, e, r0, r1 = float(x["start"]), float(x["end"]), x["from"], x["to"]; n = max(1, math.ceil((e - a) / COUNT_STEP_S - 1e-6))
        last = k + 1 == len(c) or not _same_count(r0, c[k + 1]["from"])
        for j in range(n):
            number = shown(r1, r1["value"]) if last and j + 1 == n else shown(r0, r0["value"] + (r1["value"] - r0["value"]) * j / n)      # a run ends on its own last reading, as the writer wrote it
            out.append((round(a + (e - a) * j / n, 3), round(a + (e - a) * (j + 1) / n, 3), r0["before"], number, r0["after"]))
    return out


def event_report(pl, fmt):
    """FORM E: what its plan must hold, before any money ([] = all of it, or another form): every shot a whole moving clip played at most STRETCH_MAX
    slower, the first scene in two pictures, and the counter on the screen from the first frame to the last without a hole."""
    from whatifs.org import shortseat as SEAT
    ev = FMT.event(fmt)
    if not ev: return []
    told = [s for s in (pl or {}).get("shots") or [] if s.get("src") != "loop"]; c = (pl or {}).get("counter") or []; end = float((pl or {}).get("seconds") or 0); p = []
    p += [f"the shot at {float(s['start']):g} s is not a whole moving clip" for s in told if s.get("type") != "kling" or s.get("src") != "picture"][:3]
    slow = max((float(s.get("slow") or 1.0) for s in told), default=1.0)
    if slow > SEAT.STRETCH_MAX + 1e-3: p.append(f"a clip is played {(slow - 1) * 100:.0f}% slower than it was made (never more than {(SEAT.STRETCH_MAX - 1) * 100:.0f}%)")
    if sum(1 for s in told if s.get("beat") == 0) < ev["open_pics"]: p.append(f"the first scene has fewer than {ev['open_pics']} pictures")
    edges = [0.0] + [float(x["end"]) for x in c]; hole = next((a for a, x in zip(edges, c) if abs(float(x["start"]) - a) > 0.02), None)
    if not c or hole is not None or abs(edges[-1] - end) > 0.02: p.append(f"the counter is not on the screen {'at all' if not c else f'from {edges[-1] if hole is None else hole:g} s'} (it runs from the first frame to the last)")
    return p


def plan(sc, tl, fmt):
    """THE PICTURES OF A SCENES SHORT, by code from the script and the REAL voice timeline (no model, nothing paid): one picture a scene, a scene
    from the middle of the pause before its first sentence to the middle of the pause after its last (the first from 0.0); the first scene a paid
    clip of the hero model, then more paid clips spread over the scenes while their seconds fit SHORT_CLIP_S_MAX (the same clip seconds as a
    Short of S1), every other scene a made picture moved by the camera library; the loop is the first clip played backwards for at most SHORT_LOOP_S.
    P1 (22 Dec 2026, SHORT_MOTION_ON): in form D EVERY row that starts before SHORT_OPEN_S is a paid clip (opening: a long scene there becomes two
    pictures), whatever the budget - the money door asks again at the plan's own price - and the clips the share still pays are spread after them."""
    if FMT.event(fmt): return event_plan(sc, tl, fmt)      # FORM E: whole clips, one place, one counter
    from whatifs import clips as CL, governor as G, looks as LK
    from whatifs.org import shortseat as SEAT
    f = FMT.SHORTS[fmt]; units = tl.get("units") or []; beats = beats_of(sc)
    total = round(float(tl.get("duration") or (float(units[-1]["end"]) + 0.6 if units else 0)), 2)
    edges = _edges(beats, units, total)
    kind_s = LK.clip_s() if fmt == "D" else 0.0      # STAGE 1 D6: a form-D clip is its KIND's own seconds (cell SHORT_CLIP_KIND), never the clip market's
    back = kind_s or (float(CL.buy(min(edges[1] if len(edges) > 1 else total, SEAT.clip_max()))[1]) if CL.hero() else SEAT.CLIP_S)
    loop_at = round(max(edges[-1] + 1.0, total - min(max(0.0, S("SHORT_LOOP_S", float)), back, total)), 2)
    from whatifs import beat as BEAT
    if BEAT.on(fmt): loop_at = BEAT.loop_start(edges[-1], loop_at, total)      # THE BEAT SHEET (22 Dec 2026): a last shot too short to be seen starts a little earlier
    rows = [(edges[i], edges[i + 1] if i + 1 < len(edges) else loop_at, i) for i in range(len(edges))]      # (start, end, its beat)
    moving = bool(kind_s) and S("SHORT_MOTION_ON", bool); budget = max(0.0, G.d_clip_s() if fmt == "D" else G.short_clip_s_max())      # P1: form D buys its share of the month (governor.d_clip_s), every other form as before
    upto = S("SHORT_OPEN_S", float) if moving else 0.0
    if moving: rows = opening(rows, kind_s * SEAT.STRETCH_MAX, upto, G.open_pics(int(budget // kind_s)))
    elif kind_s and rows and rows[0][1] - rows[0][0] > kind_s * SEAT.STRETCH_MAX + 1e-6:      # JOB 30 E5: A CLIP IS NEVER SLOWED PAST STRETCH_MAX - a first line longer than its clip may cover takes a SECOND shot instead (the clip at its own speed, then a new picture of the same scene)
        a0, e0, _ = rows[0]; cut = round(a0 + kind_s, 2); rows[:1] = [(a0, cut, 0), (cut, e0, 0)]
    def bought(i): return kind_s or (float(CL.buy(rows[i][1] - rows[i][0])[1]) if CL.hero() else SEAT.CLIP_S)
    def covered(i): return not kind_s or rows[i][1] - rows[i][0] <= kind_s * SEAT.STRETCH_MAX + 1e-6      # D6: a clip of a fixed length is planned only where it covers its scene (played at most STRETCH_MAX slower); the first scene's is always paid
    first = [i for i, r in enumerate(rows) if i == 0 or r[0] < upto - 1e-6]; at0 = max(0, len(first) - 1)      # P1: the opening's rows (the first row alone with the switch off); the later clips are spread from its last one on
    paid, spent, order = set(first) or {0}, sum(bought(i) for i in first), []      # hook (the tools join part B, the desk's ruling: the count is never reduced): SHORT_CLIP_S_MAX, or fewer seconds while the month's gap is bridged past its reserve; the first scene's clip is always paid
    for m in range(2, len(rows) - at0 + 1):
        for j in range(m):
            x = at0 + int(round(j * (len(rows) - at0) / m))
            if at0 < x < len(rows) and x not in order: order.append(x)
    for x in order:
        if covered(x) and spent + bought(x) <= budget + 1e-6: paid.add(x); spent += bought(x)
    shots, stills = [], 0; dress = str((beats[0] if beats else {}).get("clothes") or "") if fmt == "D" else ""      # the desk, 22 Dec: a slate row's own clothes, on every shot that shows the man (looks._lead)
    for i, (a, e, bi) in enumerate(rows):
        if e - a < 0.05: continue
        b = beats[bi]; nth = sum(1 for s in shots if s["beat"] == bi)      # E5: the second shot of a first line - its own picture of the same scene
        base = {"i": len(shots), "beat": bi, "scene": bi, "src": "picture", "start": round(a, 2), "end": round(e, 2), "picture": scene_picture(sc, b) + (MORE_SHOTS[min(nth, len(MORE_SHOTS) - 1)] if nth else ""),
                "said": str(b.get("line") or "").strip(), "frame": "wide", "body": False, "sight": True, "view": "close", "label": str(b.get("label") or "").strip(),
                "role": str(b.get("role") or "").strip().lower(), **({"figure": LK.shows_figure(b)} if fmt == "D" else {})}      # STAGE 1 D5: does a form-D picture show the figure (looks.shows_figure)
        if dress and base["figure"]: base["clothes"] = dress
        doing = LK.move_of(b) if fmt == "D" and nth < 2 else ""      # CLIP WORDS (22 Dec 2026): what moves in this picture, for its clip ("move" on a shot is the still's camera) - the second picture shows the scene closer; one detail of it, or it from far away, may not hold what moves
        if doing and (not b.get("slate") or LK.shows_move(doing, base["picture"])): base["doing"] = doing      # ... and a slate's first picture is fixed: a move of something it does not hold is left out
        if i in paid: n = kind_s or CL.buy(e - a)[1]; shots.append(dict(base, type="kling", buy=n, slow=round(max(1.0, (e - a) / n), 4)))
        else: shots.append(dict(base, type="still", move=SEAT.STILL_MOVES[stills % len(SEAT.STILL_MOVES)], buy=0, slow=1.0)); stills += 1
    if shots:
        ln = total - shots[-1]["end"]
        shots.append({"i": len(shots), "beat": shots[-1]["beat"], "scene": shots[-1]["scene"], "type": "kling", "src": "loop", "loop": True, "start": shots[-1]["end"], "end": total,
                      "picture": shots[0]["picture"], "said": "", "frame": "wide", "body": False, "sight": True, "buy": 0, "label": shots[-1]["label"], "role": shots[-1]["role"],
                      "slow": round(max(1.0, ln / max(0.1, min(ln, float(shots[0]["buy"] or 1)))), 4)})
    scenes = []
    for s in shots:                                                 # one scene a BEAT: a first line in two shots (E5) is still one scene
        if s.get("src") == "loop": continue
        if scenes and scenes[-1].pop("_beat") == s["beat"]: scenes[-1].update(end=s["end"], _beat=s["beat"]); continue
        scenes.append({"start": s["start"], "end": s["end"], "label": s["label"], "role": s["role"], "_beat": s["beat"]})
    if scenes: scenes[-1].pop("_beat", None)
    sounds = moments(shots, fmt, total, (sc or {}).get("subject")); shots = paced(shots, fmt, total) if f.get("pace") else views(shots)      # UPDATE 1 U17: the scenes and their sounds as planned, then each scene's views (D6: a form with a pace of its own - at that pace)
    return {"format": fmt, "seconds": total, "shots": shots, "scenes": scenes, "loop_at": shots[-1]["start"] if shots else total, "top_s": float(f.get("top_s") or 3.0),
            "sounds": sounds,      # COMPANY C5: make() renders them beside the bed, short_bed measures the bed outside them
            "captions": {"on": True, "margin": float(f.get("caption_margin") or S("REEL_CAPTION_MARGIN_PCT", float)), "words": int(f.get("caption_words") or 1)},      # STAGE 1 D9: a form may name its own place (D)
            "promise": {"text": " ".join(str((sc or {}).get("promise") or "").split()), "at": 0.0},
            "verdict": " ".join(str((sc or {}).get("verdict") or "").split()) if f.get("ending") in ("unfinished", "whole") else "",      # PART B C: stamped on a whole story too
            **({"open": {"clips": len(first), "pictures": len(first), "target": OPEN_TARGET, "all": len(paid)}} if moving else {}),      # P1 (beat row 4): what the opening holds beside its target of five - a record, never a gate
            **({"promise": {"text": f"DAY {int((sc or {}).get('day') or 1)}", "at": 0.0}, "bar": " ".join(str((sc or {}).get("bar") or "").split()[:1]).upper()}
               if f.get("ending") == "next_day" else {}), **kept_name(sc, f)}      # LOOK G19: the Short's own short name for its kept line (cell on only)


SECOND_SHOT = ", seen closer and from another side"      # JOB 30 E5: what the second shot of a long first line adds to its scene's picture words
MORE_SHOTS = ("", SECOND_SHOT, ", one detail of it filling the frame", ", seen from far away")      # P1: ... and the third and fourth picture of one opening scene
OPEN_SCENE_S = 4.5               # P1 (P1_RULING, question 6): an opening scene longer than this is shown as two pictures
OPEN_TARGET = 5                  # P1 (P1_RULING 2.3): the different pictures the best Shorts of the niche show in their first nine seconds - a target on the Short's row, never a gate
OPEN_SHOT_MIN_S = 1.0            # P1: a picture of the opening is never cut shorter than this to reach a count

def shows(shots, s):
    """The number of the shot whose PICTURE shot `s` shows: a view's scene (`of`), and where a passed neighbour stands in for a picture that never passed
    (shorts2._picture_road: `stands`), that neighbour. Two shots with one answer are one picture to a viewer."""
    k = s.get("of") if s.get("src") == "same" else s.get("i")
    return next((x["stands"] for x in shots if x.get("i") == k and x.get("stands") is not None), k)

def opening(rows, cover, upto, pics):
    """P1: the rows (start, end, beat) of a form-D plan with its opening cut into pictures - a scene that starts before `upto` and is longer than
    OPEN_SCENE_S (or than one clip may cover) becomes two equal rows (more only where two clips cannot cover it); then the longest opening row is
    halved until `pics` rows start before `upto`. Rows from `upto` on stay as they are."""
    out = []
    for a, e, b in rows:
        n = max(2, math.ceil((e - a) / cover - 1e-6)) if a < upto - 1e-6 and e - a > min(OPEN_SCENE_S, cover) + 1e-6 else 1
        cuts = [a] + [round(a + (e - a) * q / n, 2) for q in range(1, n)] + [e]; out += [(x, y, b) for x, y in zip(cuts, cuts[1:])]
    while sum(1 for r in out if r[0] < upto - 1e-6) < pics:
        can = [i for i, (a, e, _b) in enumerate(out) if (a + e) / 2 < upto - 1e-6 and (e - a) / 2 >= OPEN_SHOT_MIN_S]
        if not can: break
        i = max(can, key=lambda q: out[q][1] - out[q][0]); a, e, b = out[i]; mid = round((a + e) / 2, 2); out[i:i + 1] = [(a, mid, b), (mid, e, b)]
    return out
VIEW_ZOOM_STEP = 0.2             # UPDATE 1 U17: each later view of a clip is this much closer (a crop of the same clip: 1.2, 1.4, at most VIEW_ZOOM_MAX)
VIEW_ZOOM_MAX = 1.6

def views(shots, step=None):
    """UPDATE 1 U17 (SHORT_VIEW_S): the winners show a new view every 1.2 to 2 s, a scenes Short one picture a scene (3 to 4 s). A scene longer than
    1.2 x SHORT_VIEW_S is cut into views of about that length, each the SAME picture or clip in a new framing (src 'same', part 1, 2..., `of` = its
    scene's first view): a moving still's later view is its picture punched in (detail) under the other library move, a clip's later view the clip
    running on, cropped closer. Nothing is bought: no new picture, no new clip (scene_s keeps the clip the scene buys). 0 = one view a scene."""
    from whatifs.org import shortseat as SEAT
    if step is None:                                                # STAGE 1 D6: a form with a pace of its own names its step (paced); the cell and the cold start are no part of it
        step = S("SHORT_VIEW_S", float)
        if step <= 0: return shots
        from whatifs import coldstart as COLD
        if COLD.mode() == "pace": step = min(step, COLD.PACE_VIEW_S)      # 13 Dec ruling: cold start's PACE reading - a new view every 1.5 s
    out = []
    for s in shots:
        a0, L = float(s["start"]), float(s["end"]) - float(s["start"])
        n = math.ceil(L / step - 1e-6) if s.get("src") != "loop" and L > step * 1.2 else 1
        first = len(out)
        for q in range(n):
            v = dict(s, i=len(out), start=round(a0 + L * q / n, 2), end=round(a0 + L * (q + 1) / n, 2) if q + 1 < n else s["end"])
            if n > 1: v.update(scene_at=round(a0, 2), scene_s=round(L, 2))
            if q:
                v.update(src="same", part=q, of=first, buy=0)
                if s.get("type") == "still":
                    mv = SEAT.STILL_MOVES; v.update(move=mv[(mv.index(s["move"]) + q) % len(mv)] if s.get("move") in mv else s.get("move"), detail=q % 2 == 1)
                else: v["zoom"] = round(min(VIEW_ZOOM_MAX, 1.0 + VIEW_ZOOM_STEP * q), 2)
            out.append(v)
    return out


def paced(shots, fmt, total):
    """STAGE 1 D6: THE VIEWS OF A FORM WITH A PACE OF ITS OWN (its row's `pace`: form D). The scenes are cut into views (views) at a step taken from
    the top of the pace's median band down, a tenth of a second at a time, and the first plan that meets the pace's numbers (pace_report) is the
    plan; none does = the top step's plan, and the short gate says what is missing before any picture is paid (short_shape). Nothing is bought."""
    from whatifs import beat as BEAT
    if BEAT.on(fmt): return BEAT.paced(shots, fmt, total)      # THE BEAT SHEET (22 Dec 2026): the plan nearest the top Shorts' pace, not the first inside the judge's band
    lo, hi = FMT.pace(fmt)["median_s"]; first = None
    for k in range(int(round((hi - lo) * 10)) + 1):
        v = views(shots, step=round(hi - 0.1 * k, 2)); first = first or v
        if pace_report({"shots": v, "seconds": total}, fmt)["in_pace"]: return v
    return first


def explains(shot):
    """STAGE 1 D6: does this shot EXPLAIN what is said under it, as far as code can RECOGNISE it - its picture names a thing its own line names (a
    content word of both), or it shows the thing alone, no person in the picture (form D's mark `figure` False, looks.shows_figure)."""
    return shot.get("figure") is False or bool(_content(shot.get("picture")) & _content(shot.get("said")))


def pace_report(pl, fmt):
    """STAGE 1 D6: THE PACE OF A PLAN, before any money - the code numbers the film judge reads on the finished file (its median shot, its longest,
    its first change, its last shot, the changes per 10 s in every third), read here on the plan's shots (a view is a shot: a new framing), and the
    share of the told shots that explain what is said (explains; the loop is no told shot). {shots, per_60s, median_s, longest_s, first_s, last_s,
    thirds, explain, in_pace, problems}; {'na': why} for a form without a pace of its own. The numbers are the film judge's own table (formats.pace reads
    filmjudge.GATES): never fitted, never typed twice."""
    pc = FMT.pace(fmt)
    if not pc: return {"na": f"format {fmt} has no pace of its own"}
    shots = [s for s in (pl or {}).get("shots") or [] if isinstance(s, dict)]; dur = float((pl or {}).get("seconds") or (shots[-1].get("end") if shots else 0) or 0)
    if not shots or dur <= 0: return {"shots": 0, "per_60s": 0.0, "median_s": 0.0, "longest_s": 0.0, "first_s": 0.0, "last_s": 0.0, "thirds": [], "explain": 0.0, "in_pace": False, "problems": ["there is no picture plan"]}
    cuts = [float(s["start"]) for s in shots[1:] if 0.05 < float(s["start"]) < dur - 0.05]; edges = [0.0] + cuts + [dur]; ln = [b - a for a, b in zip(edges, edges[1:])]
    third = dur / 3.0; rates = [round(10.0 * sum(1 for c in cuts if i * third <= c < (i + 1) * third) / third, 2) for i in range(3)]
    med, longest, first, last = (round(x, 2) for x in (statistics.median(ln), max(ln), cuts[0] if cuts else dur, ln[-1])); (lo, hi), p = pc["median_s"], []
    if not lo <= med <= hi: p.append(f"the median shot is {med:g} s ({lo:g} to {hi:g} s)")
    if longest > pc["longest_s"]: p.append(f"one shot stays {longest:g} s (at most {pc['longest_s']:g} s)")
    if first > pc["first_s"]: p.append(f"the first change comes at {first:g} s (by {pc['first_s']:g} s)")
    if last > pc["last_s"]: p.append(f"the last shot is {last:g} s long (at most {pc['last_s']:g} s)")
    if min(rates) < pc["third_per_10s"]: p.append(f"a third of the Short changes {min(rates):g} times in 10 s (at least {pc['third_per_10s']:g} in every third)")
    told = [s for s in shots if s.get("src") != "loop"]; ex = round(sum(1 for s in told if explains(s)) / len(told), 2) if told else 0.0; in_pace = not p
    if told and sum(1 for s in told if explains(s)) < pc["explain"] * len(told):
        p.append(f"{sum(1 for s in told if explains(s))} of {len(told)} shots explain what is said (at least one shot in four): in more scenes let the picture show the thing its own line names, or the thing alone with no person in it")
    from whatifs.org import shortseat as SEAT
    slow = max((float(s.get("slow") or 1.0) for s in shots if s.get("type") == "kling"), default=1.0)      # JOB 30 E5: a clip is never slowed past STRETCH_MAX (30%) - held here, before any picture is paid
    if slow > SEAT.STRETCH_MAX + 1e-3: p.append(f"a clip is played {(slow - 1) * 100:.0f}% slower than it was made (never more than {(SEAT.STRETCH_MAX - 1) * 100:.0f}%)")
    if (pl or {}).get("open"):                                             # P1 (beat row 4, HARD): every shot before SHORT_OPEN_S is a moving clip, never under SHORT_OPEN_FLOOR of them - held here before any picture is paid; the target of five pictures is never read here
        upto, least = S("SHORT_OPEN_S", float), max(1, S("SHORT_OPEN_FLOOR", int)); early = [s for s in shots if s.get("src") == "picture" and float(s["start"]) < upto - 1e-6]; n = sum(1 for s in early if s.get("type") == "kling")
        p += [f"the shot at {float(s['start']):g} s is not a moving clip (every shot before {upto:g} s is one)" for s in early if s.get("type") != "kling"]
        if n < least: p.append(f"the opening has {n} moving clip{'s' if n != 1 else ''} (at least {least})")
    return {"shots": len(ln), "per_60s": round(len(ln) * 60.0 / dur, 1), "median_s": med, "longest_s": longest, "first_s": first, "last_s": last, "thirds": rates, "explain": ex, "in_pace": in_pace, "problems": p}


def moments(shots, fmt, total, subject=""):
    """COMPANY C5 (audit S-d; his item 623: "background and moment enhancing sounds"): what whatifs/sound.py makes for long videos, chosen by code from
    what each scene says and where it stands in the story (nothing downloaded, nothing paid). {"textures": [[kind, start, end]] - the place's texture
    from the scene's words (sound.guess), else the scene before's, else the subject's, one run a kind; "rise": [start, end] - a rise into the payoff (A:
    the verdict; B: the evening that says what tomorrow brings); "hits": [{"at", "why"}] - a hit on A's verdict and on the scene where B turns (its
    wrong way), the music hushed for HUSH_S before it; "skip": the spans where the bed is not meant to sound (the rise, the hush and the ring) - the
    bed is measured outside them (bed_report)}. {} for fewer than two scenes."""
    from whatifs import sound as SD
    f = FMT.SHORTS[fmt]; sc = [s for s in shots or [] if s.get("src") != "loop"]
    if len(sc) < 2: return {}
    starts = [float(s["start"]) for s in sc]; runs, last = [], SD.guess(subject)
    for i, s in enumerate(sc):
        k = SD.guess(f"{s.get('said') or ''} {s.get('picture') or ''}") or last or ""; last = k or last
        if runs and runs[-1][0] == k: continue
        if runs: runs[-1][2] = starts[i]
        runs.append([k, starts[i], float(total)])
    pay = len(sc) - 1; hits = []
    if f.get("ending") == "whole":                                         # PART B C: the rise into the verdict's FIRST scene; a hit where each stage begins
        rl = [str(s.get("role") or "") for s in sc]; k = next((i for i, r in enumerate(reversed(rl)) if r != "verdict"), len(rl)); pay = len(sc) - k if 0 < k < len(sc) else len(sc) - 1
        hits += [{"at": starts[i], "why": "stage"} for i in range(1, pay) if i == 1 or str(sc[i].get("label") or "") != str(sc[i - 1].get("label") or "")]
    if f.get("ending") in ("unfinished", "whole"): hits.append({"at": starts[pay], "why": "verdict"})
    turn = next((i for i, s in enumerate(sc) if f.get("turn") and s.get("role") == f["turn"][0]), None)
    if turn is not None and all(abs(h["at"] - starts[turn]) > 0.01 for h in hits): hits.append({"at": starts[turn], "why": "turn"})
    hits.sort(key=lambda h: h["at"])
    end = starts[pay] - (HUSH_S if any(h["at"] == starts[pay] for h in hits) else 0.0); a = max(starts[pay - 1] + 0.2, end - RISE_S)
    rise = [round(a, 2), round(end, 2)] if end - a >= 0.5 else []
    skip = ([[rise[0], round(starts[pay], 2)]] if rise else []) + [[round(h["at"] - HUSH_S - 0.05, 2), round(h["at"] + HIT_S, 2)] for h in hits]
    return {"textures": [[k, round(a_, 2), round(b_, 2)] for k, a_, b_ in runs if k], "rise": rise, "hits": hits, "skip": skip}


def hush(n, sounds, sr=48000):
    """TOOLS S1: the gain of the short silence before each of the plan's hits (the same shape _layers gives the music: HUSH_GAIN for HUSH_S before
    the hit), for the clips' own sounds; None when the plan has no hit."""
    hits = (sounds or {}).get("hits") or []
    if not hits: return None
    t = np.arange(n) / sr; g = np.ones(n)
    for h in hits:
        at = float(h["at"]); g *= np.interp(t, [at - HUSH_S - 0.05, at - HUSH_S, at - 0.01, at], [1.0, HUSH_GAIN, HUSH_GAIN, 1.0])
    return g


def _layers(n, sounds, seed, sr=48000, keep=None):
    """COMPANY C5: (texture, moments, gain) - the samples of the plan's sounds (`moments`) for a bed of n samples: the textures TEXTURE_UNDER_DB under the music, the
    rise at RISE_PEAK, each hit at HIT_PEAK, and the gain that hushes the music HUSH_S before each hit."""
    from whatifs import sound as SD
    tex, fx, gain = np.zeros(n), np.zeros(n), np.ones(n); t = np.arange(n) / sr; sd = sounds or {}
    for k, (kind, a, b) in enumerate(sd.get("textures") or []):
        i0, i1 = int(float(a) * sr), min(n, int(float(b) * sr))
        if i1 - i0 < int(0.3 * sr): continue
        x = SD.texture(kind, (i1 - i0) / sr, f"{seed}|scene{k}", sr).mean(1)[:i1 - i0]; x *= BED_RMS * 10 ** (-TEXTURE_UNDER_DB / 20) / (np.sqrt(np.mean(x ** 2)) + 1e-9)
        tex[i0:i0 + len(x)] += x * min(1.0, 0.5 / (np.abs(x).max() + 1e-9))      # a sparse texture (a tick, a heartbeat) never peaks over 0.5
    if keep is not None: tex *= keep[:n]                        # TOOLS S1: a clip's own sound (clipsound) takes the texture's place for its seconds
    r = sd.get("rise") or []
    if len(r) == 2 and float(r[1]) - float(r[0]) > 0.1:
        x = SD.impact_run_up(float(r[1]) - float(r[0]), f"{seed}|rise", sr)[:, 0]; i0 = int(float(r[0]) * sr); e = min(n, i0 + len(x)); fx[i0:e] += x[:e - i0] * RISE_PEAK
    for h in sd.get("hits") or []:
        at = float(h["at"]); m = int(HIT_S * sr); key = f"{seed}|{h.get('why')}"
        gain *= np.interp(t, [at - HUSH_S - 0.05, at - HUSH_S, at - 0.01, at], [1.0, HUSH_GAIN, HUSH_GAIN, 1.0])
        boom = SD.impact_layers(key, sr)[:m, 0]; gav = SD.foley("gavel", key, sr)[:m, 0]
        x = 0.8 * boom / (np.abs(boom).max() + 1e-9); x[:len(gav)] += gav / (np.abs(gav).max() + 1e-9)
        x *= np.minimum(1.0, (m - np.arange(m)) / (0.3 * sr)); x *= HIT_PEAK / (np.abs(x).max() + 1e-9)
        i0 = int(at * sr); e = min(n, i0 + m)
        if e > i0: fx[i0:e] += x[:e - i0]
    return tex, fx, gain


# ------------------------------------------------------------------ the words on screen: big, one pair (A) at a time
def _clean(text): return re.sub(r"\{[^}]*\}|[{}\\]", "", str(text or ""))


def _ts(t):
    t = max(0.0, float(t)); h, m = int(t // 3600), int(t % 3600 // 60); return f"{h}:{m:02d}:{t % 60:05.2f}"


_END = re.compile(r"(\.\.\.|[.!?])[\"')\]]*$")


def _sentence_groups(ws, n, fits=None):
    """J3 (the desk's call, his item 619 "understandable"): the words of ONE sentence in groups of n or n + 1 words (two or three); a shorter group
    only as the sentence's last. Of the splits that keep that rule, the cheapest: a letter over the one-line length (PAIR_CHARS, the group then set
    that much smaller) costs 1, a group of three 0.5, a last group of one 1.5 - so "THIS MORNING." is one group, set a little smaller.
    JOIN5: with `fits` (does a group hold its one line at the least size the floor allows? see `_fits`), a group that does not costs 1000 and a
    shorter group inside the sentence becomes possible at 20 - so a pair too wide for the line at the floor is shown a word at a time, never set
    under the floor; a sentence whose groups all fit is grouped exactly as before."""
    L = len(ws); best = [None] * L + [(0.0, [])]
    def cost(g, i):
        t = " ".join(_clean(x["w"]) for x in g); ch = len(t)
        c = 1.0 * max(0, ch - PAIR_CHARS) + (0.5 if len(g) > n else 0.0) + (1.5 if len(g) < n else 0.0)
        if fits is not None:
            r = fits(t.upper())
            if r > 1.0: c += 100.0 + 1000.0 * (r - 1.0)              # the more it overruns, the dearer: a word alone overruns least
            if len(g) < n and i + len(g) < L: c += 20.0 + 3.0 / max(1, ch)      # of two places for a word alone, the longer word ("STOPPED", never "A")
        return c
    for i in range(L - 1, -1, -1):
        ks = {n, n + 1, L - i} if L - i < n else {n, n + 1}
        if fits is not None: ks |= set(range(1, min(n, L - i) + 1))
        for k in sorted(ks):
            if i + k > L or best[i + k] is None: continue
            c = cost(ws[i:i + k], i) + best[i + k][0]
            if best[i] is None or c < best[i][0] - 1e-9: best[i] = (c, [ws[i:i + k]] + best[i + k][1])
    return best[0][1] if best[0] else [ws[i:i + 1] for i in range(L)]


def lit_colour():
    """THE ONE PR E3 (13 Dec): the house accent (shorts2._accent, the kit's amber) as an ASS override colour &HBBGGRR&."""
    from whatifs.shorts2 import _accent
    r, g, b = _accent()[0]
    return "&H%02X%02X%02X&" % (b, g, r)

def lit_words(words, starts, a, e, colour):
    """THE ONE PR E3 (13 Dec): a caption group of two or more words with the word being spoken in the accent - the same line, the same words and
    widths, the same event and timing; only the colour moves (an instant \\t at each word's start, back to white at the next word's). One word, or
    times that do not match the words: the words as they were."""
    ws = words.split()
    if len(ws) < 2 or len(ws) != len(starts): return words
    ms = [max(0, int(round((float(t) - a) * 1000))) for t in starts] + [max(0, int(round((e - a) * 1000)))]
    return " ".join("{\\1c&HFFFFFF&\\t(%d,%d,\\1c%s)\\t(%d,%d,\\1c&HFFFFFF&)}%s" % (ms[k], ms[k] + 1, colour, max(ms[k] + 1, ms[k + 1]), max(ms[k] + 2, ms[k + 1] + 1), w)
                    for k, w in enumerate(ws))

def mark_spans(loop_at):
    """THE ONE PR S1: [(start, end)] of the name mark - from MARK_AT[0] for MARK_AT[1] seconds and over the last MARK_END_S seconds before the loop,
    never before MARK_AT[0]; two spans less than a second apart are one, a span under half a second none."""
    out = []
    for a, e in ((MARK_AT[0], MARK_AT[0] + MARK_AT[1]), (float(loop_at) - MARK_END_S, float(loop_at))):
        a, e = max(MARK_AT[0], a), min(float(loop_at), e)
        if e - a < 0.5: continue
        if out and a - out[-1][1] < 1.0: out[-1] = (out[-1][0], max(out[-1][1], e))
        else: out.append((a, e))
    return out


def caption_groups(units, n, fits=None, times=False):
    """[(start, end, words)] of the captions: J3 - two or three words a group (n = the format's caption_words), a group of one word only at the end
    of a sentence (_sentence_groups), each group from its first word until the next group starts (inside its unit) or its last word ends.
    JOIN5: `fits` (ass and type_report pass the same, from the measured font) - a pair too wide for the line at the floor goes a word at a time,
    each word on screen from its own start (the times are the words' own)."""
    out = []
    for u in units or []:
        ws = [w for w in (u.get("words") or []) if isinstance(w, dict) and str(w.get("w") or "").strip()]
        if not ws:
            parts = str(u.get("text") or "").split(); d = (float(u["end"]) - float(u["start"])) / max(1, len(parts))
            ws = [{"w": p, "s": float(u["start"]) + i * d, "e": float(u["start"]) + (i + 1) * d} for i, p in enumerate(parts)]
        gs, cur = [], []
        for w in ws:
            cur.append(w)
            if _END.search(str(w["w"]).strip()): gs += _sentence_groups(cur, max(1, n), fits); cur = []
        if cur: gs += _sentence_groups(cur, max(1, n), fits)
        for j, g in enumerate(gs):
            end = float(gs[j + 1][0]["s"]) if j + 1 < len(gs) else float(g[-1]["e"]) + 0.12
            out.append((float(g[0]["s"]), max(float(g[0]["s"]) + 0.08, end), " ".join(_clean(x["w"]).upper() for x in g))
                       + ((tuple(float(x["s"]) for x in g),) if times else ()))      # THE ONE PR E3: times=True adds each word's start (ass lights the spoken word)
    return out


def fonts_dir():
    """JOIN5: the fonts folder libass is handed (shorts2.make hands the same): fonts/ where the workflows fetched the film's font, else the system's."""
    return os.path.abspath("fonts") if os.path.isdir("fonts") else "/usr/share/fonts"


def _q(p):
    """A path as an ffmpeg filter argument (Windows dev laptops only: a drive colon breaks it - as shorts2.make quotes it)."""
    return "'" + p.replace("\\", "/").replace(":", "\\:") + "'" if os.name == "nt" else p


def measure(H):
    """JOIN5 (PR 15's online check: with the real Anton the words were 3.3-3.9% of the frame height where the laptops' stand-in font drew them over
    4): HOW TALL libass REALLY DRAWS CAPITALS with the font it will use (FONT, from fonts_dir) - one frame, PROBE at two known ASS sizes on a frame of
    the run's height, read with type_report's own ruler (text_height). {font, ratio: the capitals' height per ASS size (the smaller of the two),
    top: the capitals' top under the line's top, adv: a letter's width, both per ASS size, k: libass's width over PIL's on the film's font file
    (only where that file is here), measured}. Once per run (cached). If ffmpeg cannot draw it: ratio RATIO_SAFE, measured False (written on the
    Short's record by short_type; the check of the made file stays the judge)."""
    import tempfile
    fd = fonts_dir(); H = int(H); key = (FONT, fd, H)
    if key in _TYPE: return _TYPE[key]
    out = {"font": FONT, "ratio": RATIO_SAFE, "top": 0.25, "adv": None, "k": None, "measured": False}
    try:
        Wc = 2 * H; sz = (int(H * 0.065), int(H * 0.10)); ys = (int(H * 0.05), int(H * 0.45)); bands = ((0, int(H * 0.40)), (int(H * 0.40), H))
        st = "Style: P%d,%s,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,%d,3,8,40,40,%d,1\n"      # as the Cap style: bold, the edge, spacing 1
        with tempfile.TemporaryDirectory() as td:
            a = os.path.join(td, "probe.ass")
            with open(a, "w", encoding="utf-8", newline="\n") as fh:
                fh.write("[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nPlayResX: %d\nPlayResY: %d\n\n[V4+ Styles]\n" % (Wc, H) + _STYLE_FMT
                         + "".join(st % (i, FONT, s, max(3, s // 9), y) for i, (s, y) in enumerate(zip(sz, ys)))
                         + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                         + "".join(f"Dialogue: 0,0:00:00.00,0:00:01.00,P{i},,0,0,0,,{PROBE}\n" for i in range(len(sz))))
            raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c=0x808080:s={Wc}x{H}:d=0.1", "-vf", f"ass={_q(a)}:fontsdir={_q(fd)}",
                                  "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=120).stdout
        if len(raw) < Wc * H * 3: raise RuntimeError("ffmpeg drew no frame")
        img = np.frombuffer(raw[:Wc * H * 3], np.uint8).reshape(H, Wc, 3); rs, ts, ws = [], [], []
        for s, y, (b0, b1) in zip(sz, ys, bands):
            th = text_height(img, b0, b1); white = img[b0:b1].min(2) >= 215; rows = np.where(white.any(1))[0]; cols = np.where(white.any(0))[0]
            if not th or not len(rows): raise RuntimeError(f"no capitals found at size {s}")
            rs.append(th / s); ts.append((b0 + int(rows[0]) - y) / s); ws.append((int(cols[-1]) - int(cols[0]) + 1) / s)
        if not 0.2 <= min(rs) <= 0.95: raise RuntimeError(f"the capitals measured {min(rs):.3f} of the size")
        out.update(ratio=round(min(rs), 4), top=round(sum(ts) / len(ts), 4), adv=round(max(ws) / len(PROBE), 4), measured=True)
        if os.path.exists(ANTON):
            pil = _pil_len(PROBE)
            if pil > 0: out["k"] = round(max(ws) / pil, 4)
        try: out["w"] = _table(fd)
        except Exception as e: out["why"] = ("letter widths not measured: " + re.sub(r"\s+", " ", str(e)))[:160]
    except Exception as e:
        out["why"] = re.sub(r"\s+", " ", str(e))[:160]
    _TYPE[key] = out; return out


def _table(fd):
    """JOIN5: {letter: its width per ASS size} as libass draws FONT in bold (its own shaping and emboldening, no letter spacing): one frame, each
    letter of TABLE six times in a cell of its own, the space from 'H H H H H H' less 'HHHHHH'. _width adds them up for a line."""
    import tempfile
    s, cw, rh, nc = 60, 400, 110, 5
    cells = [c * 6 for c in TABLE] + ["H H H H H H"]; Wt, Ht = cw * nc, rh * ((len(cells) + nc - 1) // nc)
    with tempfile.TemporaryDirectory() as td:
        a = os.path.join(td, "table.ass")
        with open(a, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nPlayResX: %d\nPlayResY: %d\n\n[V4+ Styles]\n" % (Wt, Ht) + _STYLE_FMT
                     + "Style: T,%s,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n" % (FONT, s)
                     + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
                     + "".join("Dialogue: 0,0:00:00.00,0:00:01.00,T,,0,0,0,,{\\an7\\pos(%d,%d)}%s\n" % ((i % nc) * cw + 20, (i // nc) * rh + 15, t)
                               for i, t in enumerate(cells)))
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c=black:s={Wt}x{Ht}:d=0.1", "-vf", f"ass={_q(a)}:fontsdir={_q(fd)}",
                              "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=120).stdout
    if len(raw) < Wt * Ht * 3: raise RuntimeError("ffmpeg drew no frame")
    ink = np.frombuffer(raw[:Wt * Ht * 3], np.uint8).reshape(Ht, Wt, 3).max(2) >= 128; wd = []
    for i in range(len(cells)):
        cols = np.where(ink[(i // nc) * rh:(i // nc + 1) * rh, (i % nc) * cw:(i % nc + 1) * cw].any(0))[0]
        wd.append(int(cols[-1]) - int(cols[0]) + 1 if len(cols) else 0)
    w = {c: round(wd[i] / 6.0 / s, 4) for i, c in enumerate(TABLE) if wd[i]}
    if len(w) < 30 or "H" not in w or not wd[-1]: raise RuntimeError("letters missing from the frame")
    w[" "] = round(max(0.0, (wd[-1] - wd[TABLE.index("H")]) / 5.0 / s), 4)
    return w


def _pil_font():
    if not hasattr(_pil_font, "f"):
        from PIL import ImageFont
        _pil_font.f = ImageFont.truetype(ANTON, 1000)
    return _pil_font.f


def _pil_len(text): return float(_pil_font().getlength(text)) / 1000.0


def _least(H, m, pct): return int(math.ceil(H * float(pct) / 100.0 / max(0.05, float(m.get("ratio") or RATIO_SAFE))))


def sizes(H, m):
    """JOIN5: {style: ASS size} - each style's designed size, raised so that its capitals are at least SHORT_TYPE_AIM_PCT of the frame height by
    the measured ratio (`m`, measure); never smaller than the designed size."""
    aim = _least(H, m, S("SHORT_TYPE_AIM_PCT", float))
    return {k: max(int(H * f), aim) for k, f in (("Cap", CAP_FS), ("Top", TOP_FS), ("Label", LABEL_FS), ("Stamp", STAMP_FS), ("Bar", BAR_FS), ("Badge", BADGE_FS))}


def least_size(H, m):
    """JOIN5: the smallest ASS size a line may be set at to fit its width: capitals midway between SHORT_TYPE_MIN_PCT (the floor) and
    SHORT_TYPE_AIM_PCT by the measured ratio - the floor with room for the measuring error and the check's rounding. Under it: wrap or regroup."""
    return _least(H, m, (S("SHORT_TYPE_MIN_PCT", float) + S("SHORT_TYPE_AIM_PCT", float)) / 2.0)


def _width(text, s, W, H, m):
    """JOIN5: the pixels one line of `text` takes at ASS size `s`, its edge and shadow included: the film's font file's own widths (PIL) scaled by
    the measurement (PIL's em is not libass's) where that file is here; else the measured width of a letter; unmeasured, LINE_CHARS letters at
    the captions' designed size (J3's stand-in rule). First of all, where measure made it: libass's own width of each letter (_table), added up,
    with the styles' 1 px letter spacing (a letter it did not measure counts as the widest)."""
    o = 2 * max(3, int(s) // 9) + 3; w = m.get("w")
    if w:
        wide = max(w.values())
        return (sum(w.get(c, w.get(c.upper(), wide)) for c in text) * s + len(text)) * 1.04 + o
    if os.path.exists(ANTON):
        try: return _pil_len(text) * s * float(m.get("k") or 1.0) * 1.04 + o
        except Exception: pass
    if m.get("adv"): return len(text) * float(m["adv"]) * s * 1.10 + o
    return len(text) * s * (W - 80) / (LINE_CHARS * CAP_FS * H) + o


def _fit(text, size, avail, W, H, m, peak=1.0):
    """JOIN5: the largest ASS size, at most `size`, at which `text` holds one line `avail` pixels wide at its largest moment (`peak`: a pop)."""
    s = int(size)
    if _width(text, s * peak, W, H, m) <= avail: return s
    s = int(s * avail / _width(text, s * peak, W, H, m))
    while s > 1 and _width(text, s * peak, W, H, m) > avail: s -= 1
    return max(1, s)


def avail_of(W):
    """JOIN5: the width a line of words may take: the frame less a side margin each side (40 of 1080, the styles' own, in proportion on a smaller frame)."""
    return W - 2 * max(8, int(round(W * 40 / 1080)))


def _fits(W, H, m):
    """JOIN5: how far a caption group overruns its one line at the least size (least_size): 1 or less = it holds - the rule ass and type_report
    group the captions by."""
    lo = least_size(H, m)
    return lambda t: _width(t, lo, W, H, m) / float(avail_of(W))


def _wrap(text, size, avail, W, H, m, peak=1.0, most=0):
    """JOIN5: (lines, size) - `text` on the fewest lines (broken at words, the widest as narrow as it can be) that hold a line `avail` pixels wide at
    the words' largest moment (`peak`), at a size from `size` down to least_size - never under it; only a single word wider than the line at that
    size, or a text that needs more than `most` lines (0: no limit), is set at the size that holds it (short_type measures the made file)."""
    import itertools
    ws = text.split() or [text]; lo = least_size(H, m); best = ([text], _fit(text, size, avail, W, H, m, peak))
    for n in range(1, (min(most, len(ws)) if most else len(ws)) + 1):
        cand = None
        for cut in itertools.combinations(range(1, len(ws)), n - 1):
            b = (0,) + cut + (len(ws),); ls = [" ".join(ws[b[j]:b[j + 1]]) for j in range(n)]
            w = max(_width(x, size * peak, W, H, m) for x in ls)
            if cand is None or w < cand[0]: cand = (w, ls)
        best = (cand[1], min(_fit(x, size, avail, W, H, m, peak) for x in cand[1]))
        if best[1] >= lo: return best
    return best


def _fs(s, base):
    """The size tag of a line set at `s` in a style of `base` (none when it keeps the style's size)."""
    return "{\\fs%d}" % s if s != base else ""


def _pitch(s, H, m):
    """JOIN5: the step from one line of a block to the next: the capitals, both edges and PITCH_GAP (libass's own step is the whole ASS size)."""
    return int(round(float(m["ratio"]) * s + 2 * max(3, int(s) // 9) + PITCH_GAP * H))


def _block(lines, s, y_ink, H, m):
    """JOIN5: [(box top, line)] of a block whose first capitals start at `y_ink`, and the row its last line's edge ends on."""
    y0 = int(round(y_ink - float(m["top"]) * s)); p = _pitch(s, H, m)
    end = y0 + (len(lines) - 1) * p + int(round((float(m["top"]) + float(m["ratio"])) * s)) + max(3, int(s) // 9)
    return [(y0 + k * p, ln) for k, ln in enumerate(lines)], end


def kept_name(sc, f):
    """LOOK G19 (the desk's ruling 18:32): {"kept": {names, marker}} on the plan with SHORT_TITLE_KEPT_ON - the Short's own short names for its kept
    line where the top line does not hold one line or is only a marker (format B's DAY n), first to last: B's series stem (its title less its day),
    then the subject (the writer's shortest field naming what the Short is about, at most four words). No new call, no new field. Off: {}."""
    if not S("SHORT_TITLE_KEPT_ON", bool): return {}
    marker = f.get("ending") == "next_day"
    names = [[k, " ".join(str((sc or {}).get(k) or "").split())] for k in (("series", "subject") if marker else ("subject",))]
    return {"kept": {"names": [x for x in names if x[1]], "marker": marker}}


def kept_line(pl, W, H, m):
    """LOOK G19 (the desk's ruling 18:32): (line, the largest ASS size up to TITLE_FS it holds one line at, where it came from) of the kept line, in
    this order: the full top line if it holds at TITLE_MIN_FS or more (never a top line that is a marker: B's DAY n); else the Short's first name
    (kept_name) that holds; only else cut at a word with "..." (never mid-word; the top line, else the first name). None = nothing to keep."""
    avail, hi, lo = avail_of(W), int(H * TITLE_FS), int(H * TITLE_MIN_FS); kp = pl.get("kept") or {}
    pr = "" if kp.get("marker", bool(pl.get("bar"))) else _clean((pl.get("promise") or {}).get("text")).upper()
    cands = ([("top line", pr)] if pr else []) + [(k, _clean(v).upper()) for k, v in kp.get("names") or [] if _clean(v).strip()]
    for src, text in cands:
        if _fit(text, hi, avail, W, H, m) >= lo: return text, _fit(text, hi, avail, W, H, m), src
    ws = cands[0][1].split() if cands else []
    while len(ws) > 1 and _width(" ".join(ws) + "...", lo, W, H, m) > avail: ws = ws[:-1]
    return (" ".join(ws) + "...", lo, "cut") if ws and _width(" ".join(ws) + "...", lo, W, H, m) <= avail else None


def header(s, W, H, m, room, ms=0):
    """LOOK G19: where the kept line (at ASS size `s`) stands - ((size, box top, ink top, ink end), mark), rows in pixels to a fraction (libass
    places a \\pos at a fraction of a pixel), every ink edge included, its last row by `room`. No name mark in the Short (ms 0): the kept line
    alone, its ink from TITLE_Y, set smaller for the room down to TITLE_MIN_FS. With the mark (its S1 size `ms`; the desk's ruling 18:32): two
    tiers from HEAD_TOP (no ink above it) - the mark, then the kept line; to fit, the mark's size steps down (its ink never under MARK_INK_MIN),
    then the gap between the tiers (TIER_GAP), then the kept line's size; mark = (size, box top, ink top, ink end). None = it does not fit."""
    r, tp, lo = float(m["ratio"]), float(m["top"]), int(H * TITLE_MIN_FS)
    def th(s_): return r * s_ + 2 * max(3, int(s_) // 9)                   # the kept line's ink: its capitals and its edge (the Top style's)
    def mh(s_): return r * s_ + 2 * max(2, int(s_) // 16)                  # the mark's ink: its capitals and its own thin outline (the Mark style's)
    top, gap = (HEAD_TOP * H, TIER_GAP[0] * H) if ms else (TITLE_Y * H, 0.0)
    def tier(): return mh(ms) + gap if ms else 0.0
    def need(): return top + tier() + th(s) + 0.02                           # the hundredths a \pos is written to
    while ms and need() > room and ms > 1 and mh(ms - 1) >= MARK_INK_MIN * H: ms -= 1
    while ms and need() > room and gap > TIER_GAP[1] * H: gap = max(TIER_GAP[1] * H, gap - 1)
    while need() > room and s > lo: s -= 1
    if need() > room: return None
    y1 = top + tier()
    def at(y): return math.ceil(y * 100 - 1e-6) / 100.0                  # a box top to the hundredth, never above where its ink may start
    kept = (s, at(y1 + max(3, s // 9) - tp * s), y1, y1 + th(s) + 0.01)
    return kept, ((ms, at(top + max(2, ms // 16) - tp * ms), top, top + mh(ms) + 0.01) if ms else None)


EVENT_LEAST_FS = 0.034           # FORM E: the counter's own words are never set smaller than this share of the height (the kept line's least size): then they get a line of their own

EVENT_GAP = 0.008                # FORM E: the gap between the question, the counter and the headline, a share of the height

def _lined(text, size, most, avail, W, H, m):
    """FORM E: (lines, size) - `text` on at most `most` lines at the largest size up to `size` they hold; of equals the fewest lines, the widest one shortest."""
    import itertools
    ws = text.split() or [text]; best = None
    for n in range(1, min(most, len(ws)) + 1):
        for cut in itertools.combinations(range(1, len(ws)), n - 1):
            b = (0,) + cut + (len(ws),); ls = [" ".join(ws[b[j]:b[j + 1]]) for j in range(n)]; key = (min(_fit(x, size, avail, W, H, m) for x in ls), -n, -max(map(len, ls)))
            if best is None or key > best[0]: best = (key, ls)
    return best[1], best[0][0]

def event_words(pl, W, H, m, sz):
    """FORM E: the words above the picture, all film, one under the other in the band that carries words (TYPE_TOP, EVENT_GAP between two blocks): the QUESTION in at most two lines at
    the kept line's size; the COUNTER, its number at the size of a label with its words beside it (over it when one line cannot hold both), its left
    edge fixed so that nothing but the number moves; and the scene's HEADLINE under it, as large as the room left holds in one or two lines. Returns
    (dialogue lines, {question_band, counter_band, label_band, mark_none}): the bands as shares of the height, for the record."""
    avail, x, gap, floor = avail_of(W), W // 2, EVENT_GAP * H, TYPE_TOP[1] * H; ev, total = [], float(pl["seconds"]); hi, lo = int(H * TITLE_FS), int(H * EVENT_LEAST_FS)
    edge = lambda s: max(3, int(s) // 9); band = lambda a, b: [round(a / H, 4), round(b / H, 4)]; tag = lambda s: "{\\fs%d\\bord%d}" % (s, edge(s)); wide = lambda t, s: _width(t, s, W, H, m) if t.strip() else 0.0
    def say(a, e, style, at, text, an=8, px=x): ev.append(f"Dialogue: 2,{_ts(a)},{_ts(e)},{style},,0,0,0,,{{\\an{an}\\pos({px},{at})}}{text}")
    top = TITLE_Y * H; ls, s = _lined(_clean((pl.get("promise") or {}).get("text")).upper(), hi, TOP_LINES, avail, W, H, m); blk, low = _block(ls, s, top + edge(s), H, m); q = band(top, low)
    for y, ln in blk: say(0, total + 1.0, "Top", y, tag(s) + ln)
    runs = {}                                                     # the steps of each run of the same words: one left edge a run
    for a, e, b, n, c in counter_steps(pl): runs.setdefault((_clean(b).strip().upper(), _clean(c).strip().upper()), []).append((a, e, n))
    top, big, end = low + gap, sz["Label"], low
    for (b, c), st in runs.items():
        num = max(wide(n, big) for _a, _e, n in st); s = hi
        while s > lo and wide(b + " ", s) + num + wide(" " + c, s) > avail: s -= 1
        beside = not b or wide(b + " ", s) + num + wide(" " + c, s) <= avail; y0 = top
        if not beside:                                            # its words on a line of their own over the number
            s = _fit(b, hi, avail, W, H, m); blk, over = _block([b], s, top + edge(s), H, m); say(st[0][0], st[-1][1], "Count", blk[0][0], tag(s) + b); y0 = over + gap
        w = (wide(b + " ", s) if beside else 0.0) + num + wide(" " + c, s); blk, low = _block([""], big, y0 + edge(big), H, m); end = max(end, low)
        for a, e, n in st: say(a, e, "Count", blk[0][0], (tag(s) + b + " " if b and beside else "") + tag(big) + n + (tag(s) + " " + c if c else ""), 7, int((W - w) / 2) + edge(big))
    cnt = band(top, end); top = end + gap; end = top
    for i, sc_ in enumerate(pl.get("scenes") or []):
        text = _clean(sc_.get("label")).upper(); best = None
        for n in (1, 2) if text else ():                          # one line or two, whichever stands larger in the room that is left
            ls, s = _lined(text, big, n, avail, W, H, m)
            while s > 1 and _block(ls, s, top + edge(s), H, m)[1] > floor: s -= 1
            if best is None or s > best[1]: best = (ls, s)
        if not best: continue
        blk, low = _block(best[0], best[1], top + edge(best[1]), H, m); end = max(end, low)
        for y, ln in blk: say(sc_["start"], total if i + 1 == len(pl["scenes"]) else sc_["end"], "Label", y, tag(best[1]) + ln)
    return ev, {"question_band": q, "counter_band": cnt, "label_band": band(top, end), "mark_none": "the question and the counter stand in its place all film"}


def ass(tl, path, pl, W, H):
    """The words a scenes Short burns in: the top line (the promise) for the format's first seconds, each scene's label (the time passed) at the top
    from the second scene on, the verdict stamped on the last scene in the house accent, and the captions - big, white, a thick black edge,
    `captions.words` words at a time, one line. Returns `path`.
    JOIN5: every style's size comes from the MEASURED font (measure, sizes): capitals at least SHORT_TYPE_AIM_PCT of the frame; a line too wide is set
    smaller only down to least_size, then wrapped (the top line in pages of TOP_LINES lines; a label or the stamp onto two lines; B's label over its bar
    stays one line) or, for the captions, regrouped; every block is placed by code at a tight step from the place its capitals start today, and B's label over the bar and
    the bar itself go under whatever stands above them. What was measured and the sizes go on pl["type"] (short_type writes them on the record)."""
    from whatifs.shorts2 import _accent
    _rgb, acc = _accent()
    m = measure(H)
    k = float((pl.get("mend") or {}).get("type_k") or 1.0)    # STAGE 1B J7: the words measured too small on the made file - the font's measure scaled, every size and floor larger alike
    sz = sizes(H, m)
    if k > 1: m = dict(m, ratio=float(m.get("ratio") or RATIO_SAFE) / k); sz = {n: int(math.ceil(v * k)) for n, v in sz.items()}
    cap, top, lab, stp, bfs = sz["Cap"], sz["Top"], sz["Label"], sz["Stamp"], sz["Bar"]
    margin = float((pl.get("captions") or {}).get("margin") or 0.38); x = W // 2; avail = avail_of(W)
    def ink(y, fs): return y + float(m["top"]) * int(H * fs)       # where the capitals of a style start today (its line's top and its designed size)
    def edge(s): return max(3, int(s) // 9)
    ev = []; top_s = float(pl.get("top_s") or 3.0); scenes = pl.get("scenes") or []; loop_at = float(pl.get("loop_at") or pl.get("seconds") or 0)
    low = last = 0                                             # the lowest row the words above B's bar reach; the last scene's label ends on
    live = event_words(pl, W, H, m, sz) if pl.get("counter") else None      # FORM E: the question, the counter and the headline, in its own places
    if live: ev += live[0]
    pr = "" if live else _clean((pl.get("promise") or {}).get("text")).upper()
    if pr:                                                     # JOIN5: the promise in pages of at most TOP_LINES lines, each page its share of the first seconds by its letters
        lines, s = _wrap(pr, top, W - 2 * int(W * 0.04), W, H, m)
        pages = [lines[i:i + TOP_LINES] for i in range(0, len(lines), TOP_LINES)]; n_all = sum(len(" ".join(p)) for p in pages); t = 0.0
        for j, pg in enumerate(pages):
            e = top_s if j == len(pages) - 1 else t + top_s * len(" ".join(pg)) / max(1, n_all)
            blk, end = _block(pg, s, ink(H * 0.035, TOP_FS), H, m); low = max(low, end)
            for y, ln in blk: ev.append(f"Dialogue: 2,{_ts(t)},{_ts(e)},Top,,0,0,0,,{{\\an8\\pos({x},{y})}}{_fs(s, top)}{ln}")      # above the band that never carries words
            t = e
    def pop(lines, s, peak, ms):                               # JOIN5: the pop as large as `peak` but never past the line (the words rest at their size; only the pop gives way)
        k = int(100 * peak)
        while k > 100 and any(_width(ln_, s * k / 100.0, W, H, m) > avail for ln_ in lines): k -= 1
        return "{\\fscx%d\\fscy%d\\t(0,%d,\\fscx100\\fscy100)}" % (k, k, ms) if k > 100 else ""
    for k, sc_ in enumerate([] if live else scenes):
        if k and _clean(sc_.get("label")).upper() == _clean(scenes[k - 1].get("label")).upper(): continue      # PART B C: a stage's label stays up once, it pops when it changes
        j = k
        while j + 1 < len(scenes) and _clean(scenes[j + 1].get("label")).upper() == _clean(sc_.get("label")).upper(): j += 1
        a = max(float(sc_["start"]), top_s if pr else 0.0); e = loop_at if j == len(scenes) - 1 else float(scenes[j]["end"])
        lb = _clean(sc_.get("label")).upper()
        if lb and e - a > 0.1:                                 # REVIEW1 S10: fitted at its pop (125%); JOIN5: wrapped at its size, never under least_size, the pop no wider than the line
            lines, s = _wrap(lb, lab, avail, W, H, m, 1.0, 1 if pl.get("bar") else 2); pp = pop(lines, s, 1.25, 180)      # one line over B's bar (its clock of the day), two at most
            blk, end = _block(lines, s, ink(H * 0.07, LABEL_FS), H, m); low = max(low, end); last = end if j == len(scenes) - 1 else last
            for y, ln in blk: ev.append(f"Dialogue: 2,{_ts(a)},{_ts(e)},Label,,0,0,0,,{{\\an8\\pos({x},{y})}}{_fs(s, lab)}{pp}{ln}")
    vd = _clean(pl.get("verdict")).upper(); stamp = {}
    if vd and scenes:
        a = max(0.0, min(float(scenes[-1]["start"]) + 0.3, loop_at - STAMP_READ_S))      # D8: it always shows, long enough to be read
        if loop_at - a > 0.3:                                  # REVIEW1 S10: fitted at 160%; JOIN5: wrapped at its size, never under least_size, the pop no wider than the line
            lines, s = _wrap(vd, stp, avail, W, H, m, 1.0, 2); pp = pop(lines, s, 1.6, 220)
            y_ink = max(ink(H * 0.15, STAMP_FS), last + edge(s) + PITCH_GAP * H); blk, _end = _block(lines, s, y_ink, H, m)      # JOIN5: under the last scene's label
            for y, ln in blk: ev.append(f"Dialogue: 3,{_ts(a)},{_ts(loop_at)},Stamp,,0,0,0,,{{\\an8\\pos({x},{y})}}{_fs(s, stp)}{pp}{ln}")
            stamp = {"stamp_band": [round((y_ink - 0.006 * H) / H, 4), round((_end + 0.004 * H) / H, 4)], "stamp_at": [round(a, 3), round(loop_at, 3)], "stamp_s": s}      # THIRD PR T10: where type_report reads it
    bar = _clean(pl.get("bar")).upper(); band = None
    if bar and scenes:                                         # format B: the word that fills, its share climbing every half second, and the bar under it
        s = _fit(f"{bar} 100%", bfs, avail, W, H, m)           # REVIEW1 S10: one size for the whole run, fitted at its widest; JOIN5: one line always (a second would
                                                               # push the bar into the band): its ONE word (shortab.plan) holds it over least_size; short_type judges the file
        y_ink = max(ink(H * BAR_Y, BAR_FS), low + edge(s))      # JOIN5: under the label (or the top line) above it, edge to edge
        blk, end = _block([bar], s, y_ink, H, m)
        band = [round((y_ink - 0.006 * H) / H, 4), round((end + 0.004 * H) / H, 4)]
        x0, bw, bh = int(W * 0.2), int(W * 0.6), max(6, int(H * 0.018)); y = max(int(H * BAR_BOX_Y), end + int(PITCH_GAP * H)); t, fin = 0.0, loop_at
        fs = _fs(s, bfs)
        while t < fin - 0.05:
            e = min(fin, t + 0.5); pct = int(round(100 * min(1.0, e / max(0.5, fin))))
            ev.append(f"Dialogue: 2,{_ts(t)},{_ts(e)},Bar,,0,0,0,,{{\\an8\\pos({x},{blk[0][0]})}}{fs}{bar} {pct}%")
            ev.append(f"Dialogue: 0,{_ts(t)},{_ts(e)},Box,,0,0,0,,{{\\an7\\pos({x0},{y})\\1c&H202020&\\p1}}m 0 0 l {bw} 0 {bw} {bh} 0 {bh}{{\\p0}}")
            ev.append(f"Dialogue: 1,{_ts(t)},{_ts(e)},Box,,0,0,0,,{{\\an7\\pos({x0},{y})\\1c{acc}\\p1}}m 0 0 l {max(2, int(bw * pct / 100))} 0 {max(2, int(bw * pct / 100))} {bh} 0 {bh}{{\\p0}}")
            t = e
    for k, sc_ in enumerate(scenes):                           # format B: the one wrong way and right way, as a badge on its scene
        tag = {"wrong": ("WRONG WAY", "&H002020D0"), "right": ("RIGHT WAY", "&H0030A030")}.get(str(sc_.get("role") or ""))
        if tag: ev.append(f"Dialogue: 3,{_ts(sc_['start'])},{_ts(sc_['end'])},Badge,,0,0,0,,{{\\3c{tag[1]}\\4c{tag[1]}}}{tag[0]}")
    fits = _fits(W, H, m); cap_ws = []; lit = lit_colour() if S("SHORT_CAPTION_LIT_ON", bool) else ""
    from whatifs import beat as BEAT
    early = BEAT.on(pl.get("format"))                              # THE BEAT SHEET (22 Dec 2026): the first spoken words stand on the very first frame
    for a, e, words, starts in caption_groups(tl.get("units") or [], int((pl.get("captions") or {}).get("words") or 1), fits, times=True):
        if early: a, early = 0.0, False
        s = _fit(words, cap, avail, W, H, m); fs = _fs(s, cap)      # J3: a group wider than the line is set smaller to fit it (JOIN5: grouped so it stays over least_size)
        ev.append(f"Dialogue: 1,{_ts(a)},{_ts(e)},Cap,,0,0,0,,{fs}{lit_words(words, starts, a, e, lit) if lit else words}"); cap_ws.append(_width(words, s, W, H, m))
    mk, mk_style = {}, ""                                          # THE ONE PR S1 (the owner's pointer, 13 Dec): the channel's own name, small and half-transparent, at the top
    name = _clean(channel_name()).upper() if S("SHORT_NAME_MARK_ON", bool) and not live else ""      # line's place (its words gone by then), above the labels - never over any other words
    spans = mark_spans(loop_at) if name and scenes else []
    ms = _fit(name, max(8, int(round(H * MARK_PCT / 100.0 / max(0.05, float(m["ratio"]))))), int(W * MARK_W), W, H, m) if spans else 0
    hd, kp_ty, kp_style = None, {}, ""                         # LOOK G19 (the desk, 13 Dec 2026): when the top line leaves it does not leave - it SETTLES to one compact line
    if pr and S("SHORT_TITLE_KEPT_ON", bool):                   # (kept_line: the top line, else the Short's name, only else cut) kept to the last frame, the loop join included,
        fin = max(loop_at, float(pl.get("seconds") or 0)) + 1.0; kl = kept_line(pl, W, H, m)      # under the name mark (two tiers, header) and above every label - nothing under it moves
        hd = header(kl[1], W, H, m, ink(H * 0.07, LABEL_FS) - 0.5 - edge(lab) - PITCH_GAP * H, ms) if kl and fin - top_s > 0.1 else None
        if hd:
            ev.append(f"Dialogue: 2,{_ts(top_s)},{_ts(fin)},Kept,,0,0,0,,{{\\an8\\pos({x},{hd[0][1]})}}{kl[0]}")
            kp_style = "Style: Kept,%s,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,%d,3,8,40,40,%d,1\n" % (FONT, hd[0][0], edge(hd[0][0]), int(H * TITLE_Y))
            kp_ty = {"title_band": [round(hd[0][2] / H, 4), round(hd[0][3] / H, 4)], "title_at": [round(top_s, 3), round(fin, 3)], "title_s": hd[0][0], "title_line": kl[0], "title_from": kl[2]}
        else: kp_ty = {"title_none": "nothing to keep at its least size" if not kl else "no room above the labels at the least sizes"}
    if spans:
        if hd and hd[1]: ms, mk_y, end_m, blk_m = hd[1][0], hd[1][2] + max(2, hd[1][0] // 16), hd[1][3], [(hd[1][1], name)]      # G19: the header's upper tier
        else: mk_y = ink(H * 0.035, TOP_FS); blk_m, end_m = _block([name], ms, mk_y, H, m)
        if end_m <= ink(H * 0.07, LABEL_FS) - edge(lab) - PITCH_GAP * H:      # its lowest ink above the labels' highest (their edge) by the gap between two blocks
            al = "&H%02X&" % int(round(255 * (1.0 - max(0.0, min(1.0, S("SHORT_NAME_MARK_OPACITY", float))))))
            for a, e in spans: ev.append(f"Dialogue: 0,{_ts(a)},{_ts(e)},Mark,,0,0,0,,{{\\an8\\pos({x},{blk_m[0][0]})\\alpha{al}\\fad({MARK_FADE_MS},{MARK_FADE_MS})}}{name}")
            mk_style = "Style: Mark,%s,%d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,%d,0,8,40,40,%d,1\n" % (FONT, ms, max(2, ms // 16), int(H * 0.035))
            mk = {"mark_band": [round((mk_y - 0.006 * H) / H, 4), round((end_m + 0.004 * H) / H, 4)], "mark_at": [[round(a, 3), round(e, 3)] for a, e in spans], "mark_s": ms}
            if hd and hd[1]: mk["mark_band"] = [round(hd[1][2] / H, 4), round(hd[1][3] / H, 4)]      # G19: in the header, its ink itself (no ink above HEAD_TOP)
        else: mk = {"mark_none": "no room above the labels"}
    style = "Style: %s,%s,%d,%s,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,%d,%d,%d,40,40,%d,1\n"
    under = max(0.0, 1.0 - float(m["top"]) - float(m["ratio"]))      # JOIN5: the font's depth under the capitals, per size: the captions stand on today's baseline and grow upwards, never into the band above them
    cap_mv = max(0, int(round(H * margin - under * (cap - int(H * CAP_FS)))))
    bo = max(4, int(H * 0.012)); bgs = sz["Badge"]                  # W11: the badge's box reaches `bo` round its line (BorderStyle 3)
    badge_y = max(int(H * BADGE_TOP), H - cap_mv + edge(cap) + 3 + 2 * bo)      # its box's top at least `bo` under the captions' last line, their edge and shadow
    bgs = max(least_size(H, m), min(bgs, int(H * BADGE_LOW) - bo - badge_y))     # a very short font's aim past BADGE_LOW: set smaller, never under least_size
    bl, br = int(round(W * BADGE_SPAN[0])) + bo, int(round(W * BADGE_SPAN[1])) - bo      # JOINB J9: the words' room inside the box's span (its edge `bo` each side)
    bw_ = max(("WRONG WAY", "RIGHT WAY"), key=lambda t: _width(t, bgs, W, H, m))
    bgs = max(least_size(H, m), min(bgs, _fit(bw_, bgs, br - bl, W, H, m)))      # set smaller to hold the span, never under least_size
    b_wide = _width(bw_, bgs, W, H, m) > br - bl                   # the floor won: the box reaches past the span (type_report's one row)
    cap_low = (H - cap_mv + edge(cap)) / float(H)                  # THIRD PR T8 (WS1): the captions' lowest ink (they stand on the margin and grow upwards)
    cap_n = {"cap_lines": len(cap_ws), "cap_past_w": sum(1 for w_ in cap_ws if x + w_ / 2.0 > W * BADGE_SPAN[1]),      # WS1: centred caption lines past
             "cap_past_h": len(cap_ws) if cap_low > BADGE_LOW else 0}                                                  # 0.82 W and 0.80 H - counted, never held
    head = ("[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nPlayResX: %d\nPlayResY: %d\n\n[V4+ Styles]\n" % (W, H) + _STYLE_FMT
            + style % ("Cap", FONT, cap, "&H00FFFFFF", edge(cap), 3, 2, cap_mv)
            + style % ("Top", FONT, top, "&H00FFFFFF", edge(top), 3, 8, int(H * 0.07))
            + style % ("Label", FONT, lab, "&H00FFFFFF", edge(lab), 3, 8, int(H * 0.07))
            + (style % ("Count", FONT, lab, "&H00FFFFFF", edge(lab), 3, 8, int(H * 0.07)) if live else "")
            + style % ("Stamp", FONT, stp, acc, edge(stp), 4, 8, int(H * 0.15))
            + style % ("Bar", FONT, bfs, "&H00FFFFFF", edge(bfs), 3, 8, int(H * BAR_Y))
            + "Style: Box,%s,10,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n" % FONT
            + "Style: Badge,%s,%d,&H00FFFFFF,&H00FFFFFF,&H002020D0,&H002020D0,1,0,0,0,100,100,1,0,3,%d,0,8,%d,%d,%d,1\n" % (FONT, bgs, bo, bl, W - br, badge_y) + mk_style + kp_style
            + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    bdg = [round((badge_y - bo) / H, 4), round((badge_y + bgs + bo) / H, 4)] if any(str(x.get("role") or "") in ("wrong", "right") for x in scenes) else None
    pl["type"] = dict({k: m.get(k) for k in ("font", "ratio", "top", "adv", "k", "w", "measured", "why") if m.get(k) is not None}, sizes=dict(sz, Badge=bgs), least=least_size(H, m), H=H,
                      **({"bar_band": band} if band else {}), **({"badge_band": bdg} if bdg else {}), **({"badge_wide": True} if bdg and b_wide else {}), **cap_n, **stamp, **mk, **kp_ty, **(live[1] if live else {}))      # W11: where the badge's box stands, for type_report; JOINB J9: the floor won
    with open(path, "w", encoding="utf-8", newline="\n") as fh: fh.write(head + "\n".join(ev) + "\n")
    return path


# ------------------------------------------------------------------ the sound: a music bed made by code, an accent on every scene change
def music_bed(total, cuts, seed, path, sr=48000, sounds=None, keep=None):
    """THE MUSIC UNDER A SCENES SHORT, synthesized (nothing downloaded, nothing bought): a minor four-chord pad (i, VI, III, VII) in a key and tempo
    of the Short's own id, a bass note on every beat and a soft pulse, sounding from the first sample; an accent (a knock a phone plays and a low
    body) on the first frame and on every scene change (`cuts`). The bed is BED_RMS loud before the mix (shortab.mix sets it under the voice).
    COMPANY C5: with `sounds` (the plan's `moments`) the place's texture under each scene, the rise into the payoff and the hits, beside the music
    (the music alone keeps BED_RMS). Returns (path, 'music')."""
    try:                                                        # tools V3: ElevenLabs' music, rise and hit from the library (eleven.short_bed); None = the bed below, made by code, whole
        from whatifs import eleven as EL
        got = EL.short_bed(total, cuts, seed, path, sr, sounds, **({"keep": keep} if keep is not None else {})) if EL.sound_on() else None      # the tools join: TOOLS S1's keep (a clip's own sound takes the texture's seconds) reaches the bought bed too
        if got: return got
    except Exception as e:
        from whatifs.core import log; log(f"the ElevenLabs bed was not used ({str(e)[:160]}): the code-made bed, whole", "WARN")
    import hashlib, soundfile as sf
    h = int(hashlib.md5(f"{seed}|music".encode()).hexdigest()[:8], 16); rng = np.random.default_rng(h)
    n = max(2, int(float(total) * sr)); t = np.arange(n) / sr
    root = (57, 52, 55, 50, 53)[h % 5]; bpm = (96, 100, 104, 108)[(h // 5) % 4]; beat = 60.0 / bpm; bar = 4 * beat
    prog = ((0, 3, 7), (-4, 0, 3), (3, 7, 10), (-2, 2, 5))
    def hz(m): return 440.0 * 2 ** ((m - 69) / 12.0)
    pad = np.zeros(n); bass = np.zeros(n); kick = np.zeros(n); hat = np.zeros(n)
    for b in range(int(math.ceil(total / bar)) + 1):
        i0, i1 = int(b * bar * sr), min(n, int((b + 1) * bar * sr))
        if i1 <= i0: break
        tt = t[i0:i1] - t[i0]; env = (np.minimum(1.0, tt / 0.03) if b else np.ones(len(tt))) * (0.75 + 0.25 * np.exp(-tt * 1.5))
        for st in prog[b % 4]:
            f0 = hz(root + st)
            for hm, w in ((1, 1.0), (2, 0.45), (3, 0.22), (4, 0.12)): pad[i0:i1] += w * env * (np.sin(2 * np.pi * f0 * hm * t[i0:i1]) + 0.6 * np.sin(2 * np.pi * f0 * hm * 1.004 * t[i0:i1]))
        for q in range(4):
            j0 = i0 + int(q * beat * sr); j1 = min(i1, j0 + int(beat * sr))
            if j1 <= j0: continue
            u = t[j0:j1] - t[j0]; fb = hz(root + prog[b % 4][0] - 12)
            bass[j0:j1] += np.sin(2 * np.pi * fb * u) * np.exp(-u * 5) + 0.3 * np.sin(4 * np.pi * fb * u) * np.exp(-u * 8)
            if q in (0, 2): kick[j0:j1] += np.sin(2 * np.pi * (45 + 50 * np.exp(-u * 25)) * u) * np.exp(-u * 9)
            k0 = j0 + int(beat * sr / 2); k1 = min(i1, k0 + int(0.05 * sr))
            if k1 > k0: hat[k0:k1] += np.diff(rng.standard_normal(k1 - k0 + 1)) * np.exp(-(t[k0:k1] - t[k0]) * 80)
    if not S("SHORT_BED_PAD_ON", bool):                         # UPDATE 1 U13: beat-led - the chord is plucked on every beat and dies away inside it (no held note)
        pad = np.zeros(n)
        for b in range(int(math.ceil(total / bar)) + 1):
            for q in range(4):
                j0 = int((b * bar + q * beat) * sr); j1 = min(n, j0 + int(beat * sr))
                if j1 <= j0: continue
                u = t[j0:j1] - t[j0]
                for st in prog[b % 4]: pad[j0:j1] += np.sin(2 * np.pi * hz(root + st) * u) * np.exp(-u * 9) * np.minimum(1.0, u / 0.004)
    pad /= np.sqrt(np.mean(pad ** 2)) + 1e-9
    bed = 0.55 * pad + 0.35 * bass + 0.3 * kick + 0.05 * hat
    bed *= BED_RMS / (np.sqrt(np.mean(bed ** 2)) + 1e-9)
    if sounds:                                                  # COMPANY C5: the moment's sounds beside the music (the hush dims the music and the texture only)
        tex, fx, gain = _layers(n, sounds, seed, sr, keep); bed = (bed + tex) * gain + fx
    def accent(at):
        m = int(0.16 * sr); u = np.arange(m) / sr
        s = 0.55 * np.sin(2 * np.pi * 900 * u) * np.exp(-u * 40) + 0.35 * rng.standard_normal(m) * np.exp(-u * 70) + 0.45 * np.sin(2 * np.pi * 70 * u) * np.exp(-u * 20)
        i0 = int(at * sr); e = min(n, i0 + m)
        if e > i0: bed[i0:e] += s[:e - i0] * 1.2
    for at in [0.0] + [float(c) for c in cuts or []]: accent(at)
    ramp = max(1, int(0.004 * sr)); bed[:ramp] *= np.linspace(0, 1, ramp)
    if S("SHORT_END_WITHIN_DB", float) <= 0:                    # UPDATE 1 U14: no fade-out at the end (the loop joins); 0 = the tail fades as before
        tail = min(n, int(0.25 * sr)); bed[-tail:] *= np.linspace(1, 0.2, tail)
    sf.write(path, np.stack([bed, bed], 1).astype(np.float32), sr); return path, "music"


def mix(bed, voice, out, under_db=None, clips=None, sounds=None):
    """The voice over the bed: the bed set `under_db` (SHORT_BED_UNDER_DB) under the voice's speaking level and held there (no pumping), the
    voice placed at 0.0 as the voice job made it; the sum scaled down only if it would clip; its stems written beside it (stem_paths). Returns `out`."""
    import soundfile as sf
    x, r = sf.read(bed, dtype="float64")
    if x.ndim > 1: x = x.mean(1)
    v, vr = sf.read(voice, dtype="float64")
    if v.ndim > 1: v = v.mean(1)
    if vr != r: v = np.interp(np.linspace(0, len(v) - 1, int(len(v) * r / vr)), np.arange(len(v)), v)
    loud = np.abs(v) > 0.02 * (np.max(np.abs(v)) + 1e-9); vr_ = float(np.sqrt(np.mean(v[loud] ** 2))) if loud.any() else 0.1
    g = vr_ * 10 ** (-float(S("SHORT_BED_UNDER_DB", float) if under_db is None else under_db) / 20.0) / BED_RMS
    bd = x * g; y = bd.copy(); e = min(len(y), len(v)); y[:e] += v[:e]; cl = None
    if clips:                                                   # TOOLS S1: each clip's own sound, under the voice and ducked under its words (clipsound.layer)
        from whatifs import clipsound as CS
        cl = CS.layer(len(y), r, clips, v[:len(y)], gain=hush(len(y), sounds, r)); y += cl      # ... and hushed with the music before each hit (the moment stays the moment)
    pk = float(np.max(np.abs(y))) + 1e-9; k = 0.89 / pk if pk > 0.89 else 1.0
    if pk > 0.89: y *= 0.89 / pk
    sf.write(out, np.stack([y, y], 1).astype(np.float32), r)
    try:                                                        # SOUND S2: the stems beside the mix, as mixed (check short_bed reads them when the pauses are too short)
        vo = np.zeros(len(y)); vo[:e] = v[:e]; st = stem_paths(out)
        for name, z in (("bed", bd), ("voice", vo)) + ((("clips", cl),) if cl is not None else ()): sf.write(st[name], (np.asarray(z, np.float64) * k).astype(np.float32), r, subtype="FLOAT")
    except Exception as ex:
        from whatifs.core import log; log(f"the Short's stems were not written ({str(ex)[:120]}): check short_bed reads the file alone", "WARN")
    return out


def stem_paths(out):
    """SOUND S2: where shortab.mix writes the stems of a Short's mix, beside it (mono, as mixed: the same gains and final scale the mix got) -
    {"bed": the music bed with its moments and accents, "voice": the guide, "clips": the clips' own sounds (only when there are some)}."""
    b = os.path.splitext(str(out))[0]
    return {"bed": b + "_bed.wav", "voice": b + "_voice.wav", "clips": b + "_clips.wav"}


LUFS_BAND = (-16.0, -12.0)      # UPDATE 1 U15: check short_sound fails a made Short only outside it (43 of 54 winning Shorts sit between -16 and -13)
END_S = 0.3                     # UPDATE 1 U14: the end of a Short that must not fade (the loop's join)
END_LIFT_MAX_DB = 24.0          # ... lifted at most this much (a silent tail is never made loud: it has nothing to lift)

def loudness(path):
    """UPDATE 1 U15: (integrated loudness LUFS, true peak dBTP) of a sound or video file, read by ffmpeg's EBU R128 meter; (None, None) unread."""
    pr = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", "-i", str(path), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, timeout=600)
    i = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", pr.stderr); p = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", pr.stderr)
    def num(v):
        try: return float(v)
        except (TypeError, ValueError): return None
    return (num(i[-1]) if i else None), (num(p[-1]) if p else None)

def _speaking(x, units, sr):
    """The RMS of the sound while the guide speaks (inside each sentence, 80 ms from its edges); None without a sentence."""
    seg = [x[max(0, int((float(u["start"]) + 0.08) * sr)):max(0, int((float(u["end"]) - 0.08) * sr))] for u in units or [] if float(u["end"]) - float(u["start"]) > 0.2]
    seg = [s for s in seg if len(s)]
    return float(np.sqrt(np.mean(np.concatenate(seg) ** 2))) if seg else None

def end_db(path, units, sr=16000):
    """UPDATE 1 U14 ON THE MADE FILE: how many dB the last END_S seconds sit under the guide's speaking level (None when not measured)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, timeout=600).stdout
    x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0; sp = _speaking(x, units, sr)
    if sp is None or len(x) < int(END_S * sr): return None
    return round(20 * math.log10(sp / (float(np.sqrt(np.mean(x[-int(END_S * sr):] ** 2))) + 1e-12)), 1)

def master(path, units, stems=None):
    """UPDATE 1 U14 + U15: the Short's mixed sound made ready, in place, with gain alone (the voice over the bed keeps its own balance):
    (1) no fade-out - when the last END_S s sit more than SHORT_END_WITHIN_DB under the speaking level, the sound after the last word is lifted (a
    0.15 s ramp) to 1 dB inside it; (2) loudness - one gain to SHORT_LUFS integrated, lowered so the true peak stays at SHORT_TRUE_PEAK_DB or under.
    Each step only with its cell above 0; SOUND S2: the same lift and gain on each of `stems` (the mix's stem files), so they stay as the file got
    them. Returns {end_db, lufs, peak} as made (None where not measured). Never raises."""
    import soundfile as sf
    out = {"end_db": None, "lufs": None, "peak": None}; env_, gain_, done = None, 1.0, False
    try:
        y, r = sf.read(path, dtype="float64"); mono = y.mean(1) if y.ndim > 1 else y
        within = S("SHORT_END_WITHIN_DB", float); sp = _speaking(mono, units, r); k = int(END_S * r)
        if within > 0 and sp and len(mono) > k and units:
            tail = float(np.sqrt(np.mean(mono[-k:] ** 2))) + 1e-12; under = 20 * math.log10(sp / tail)
            if under > within:
                g = 10 ** (min(END_LIFT_MAX_DB, under - within + 1.0) / 20.0); a = min(len(mono) - k, int(float(units[-1]["end"]) * r)); ramp = max(1, min(int(0.15 * r), len(mono) - a))
                env = np.ones(len(mono)); env[a:a + ramp] = np.linspace(1.0, g, ramp); env[a + ramp:] = g
                y = y * (env[:, None] if y.ndim > 1 else env); env_ = env
        if S("SHORT_LUFS", float) < 0:
            sf.write(path, y.astype(np.float32), r); lu, pk = loudness(path)
            if lu is not None and pk is not None:
                gain = min(S("SHORT_LUFS", float) - lu, S("SHORT_TRUE_PEAK_DB", float) - pk); y = y * 10 ** (gain / 20.0); gain_ = 10 ** (gain / 20.0)
        sf.write(path, y.astype(np.float32), r); done = True
        if S("SHORT_LUFS", float) < 0: out["lufs"], out["peak"] = loudness(path)
        m2 = y.mean(1) if y.ndim > 1 else y; sp2 = _speaking(m2, units, r)
        if sp2 and len(m2) > k: out["end_db"] = round(20 * math.log10(sp2 / (float(np.sqrt(np.mean(m2[-k:] ** 2))) + 1e-12)), 1)
    except Exception as e:
        from whatifs.core import log; log(f"the Short's sound was not mastered ({str(e)[:160]}): it goes on as mixed", "WARN")
    for q in (stems or []) if done else []:                     # SOUND S2: each stem as the file got it
        try:
            z, zr = sf.read(q, dtype="float64")
            if env_ is not None: z = z * np.pad(env_, (0, max(0, len(z) - len(env_))), mode="edge")[:len(z)]
            sf.write(q, (z * gain_).astype(np.float32), zr, subtype="FLOAT")
        except Exception as e:
            from whatifs.core import log; log(f"a stem of the Short's sound was not mastered with it ({str(e)[:120]}): check short_bed finds it apart from the file", "WARN")
    return out


# ------------------------------------------------------------------ the checks that read the MADE file
def _probe(path):
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=120)
    w, h = (int(x) for x in pr.stdout.strip().split(",")[:2]); return w, h


FRAME_TRIES = 3                  # SOUND S4 (the desk's ruling, 13 Dec 2026): a frame of a made file read short is read again, in all this many times ...
FRAME_WAIT_S = 0.5               # ... this long apart; still short, the check that asked FAILS "the frame at X s could not be read" (never 0% words)


def _frame(path, t, w, h):
    """One frame of a made file at second t (h x w x 3, RGB). SOUND S4: ffmpeg's exit and the read's length are checked - a short read (a busy
    machine) is tried again, FRAME_TRIES in all; still short it raises "the frame at X s could not be read", never None, so a check that could not
    look fails with those words (check short_type: "could not measure: ...") and never reads 0% words."""
    import time
    why = ""
    for k in range(FRAME_TRIES):
        if k: time.sleep(FRAME_WAIT_S)
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=120)
        if r.returncode == 0 and len(r.stdout or b"") >= w * h * 3: return np.frombuffer(r.stdout[:w * h * 3], np.uint8).reshape(h, w, 3)
        why = f"ffmpeg exit {r.returncode}, {len(r.stdout or b'')} of {w * h * 3} bytes"
    raise RuntimeError(f"the frame at {t:g} s could not be read ({why}, {FRAME_TRIES} tries)")


def text_height(img, y0, y1, boxed=False, fill=None):
    """The height in pixels of the tallest line of burned-in words between rows y0 and y1: rows where at least two runs of white are edged by
    black on both sides (the words' fill and their thick edge), joined over gaps of two rows. 0 = no words found.
    TOOLS PART B W11: boxed=True reads format B's badge instead - white letters in a box of strong colour (its red or green): the edge is a
    coloured pixel, never black, so the captions' black-edged words are never read as the badge, nor the badge as captions.
    THIRD PR T10: fill=(r, g, b) reads words of that fill instead of white (the verdict's stamp, in the house accent): every channel within
    FILL_TOL of it, the same black edge."""
    if img is None: return 0
    sub = img[y0:y1].astype(np.int16)
    white = (np.abs(sub - np.array(fill, np.int16)).max(2) <= FILL_TOL) if fill is not None else sub.min(2) >= 215
    black = (sub.max(2) - sub.min(2) >= 60) & (sub.min(2) <= 120) if boxed else sub.max(2) <= 60
    d = max(3, int(img.shape[0] * 0.012)); hh, ww = white.shape
    cb = np.cumsum(np.pad(black, ((0, 0), (d + 1, d + 1))).astype(np.int32), axis=1)
    idx = np.arange(ww)
    left = cb[:, idx + d] - cb[:, idx]; right = cb[:, idx + 2 * d + 1] - cb[:, idx + d + 1]
    prev = np.pad(white, ((0, 0), (1, 0)))[:, :-1]; nxt = np.pad(white, ((0, 0), (0, 1)))[:, 1:]
    starts = (white & ~prev & (left > 0)).sum(1); ends = (white & ~nxt & (right > 0)).sum(1)
    rows = np.minimum(starts, ends) >= 2
    best = run = gap = 0
    for r in rows:
        if r: run += gap + 1; gap = 0; best = max(best, run)
        elif run:
            gap += 1
            if gap > 2: run = gap = 0
    return int(best)


def type_report(path, pl, units):
    """POINT 1 ON THE MADE FILE: {top_pct, cap_pct, problems} - the height of the top line (inside the format's first seconds) and of the captions (the
    middle of up to five caption groups, the median taken) as a share of the frame height; each at least SHORT_TYPE_MIN_PCT.
    JOIN5: the captions grouped as `ass` grouped them (the measurement it wrote on pl["type"], else measured here), B's label read where `ass` put
    it, and `type`: the font drawn, its measured ratio and letter width (short_type writes them on the Short's record)."""
    w, h = _probe(path); mn = S("SHORT_TYPE_MIN_PCT", float); p = []
    ty = (pl or {}).get("type") if isinstance((pl or {}).get("type"), dict) and (pl or {}).get("type", {}).get("ratio") else None
    m = ty or measure(h)
    top_s = float((pl or {}).get("top_s") or 3.0)
    top = text_height(_frame(path, min(1.0, top_s / 2), w, h), int(h * TYPE_TOP[0]), int(h * TYPE_TOP[1]))
    gs = caption_groups(units, int(((pl or {}).get("captions") or {}).get("words") or 1), _fits(w, h, m)); pick = gs[1:6] if len(gs) > 2 else gs
    bb = (m.get("badge_band") or [None, None])[:2]                   # W11: format B's badge stands under the captions - their band ends where its box starts
    caps = sorted(text_height(_frame(path, (a + e) / 2, w, h), int(h * TYPE_CAP[0]), int(h * min(TYPE_CAP[1], float(bb[0] or TYPE_CAP[1])))) for a, e, _ in pick)
    cap = caps[len(caps) // 2] if caps else 0
    tp, cp = round(100.0 * top / h, 1), round(100.0 * cap / h, 1)
    if tp < mn - 1e-9: p.append(f"the top line is {tp:g}% of the frame height (at least {mn:g}%)")
    if cp < mn - 1e-9: p.append(f"the captions are {cp:g}% of the frame height (at least {mn:g}%)")
    out = {"top_pct": tp, "cap_pct": cp, "min_pct": mn, "problems": p,
           "type": {k: m.get(k) for k in ("font", "ratio", "adv", "k", "measured", "why") if m.get(k) is not None}}
    if (pl or {}).get("bar"):                                  # J3: the label over B's bar ("PANIC 40%"), in the same frames as the captions
        y0, y1 = (m.get("bar_band") or [BAR_Y - 0.006, BAR_Y + BAR_FS + 0.004])[:2]      # JOIN5: where ass put it
        bars = sorted(text_height(_frame(path, (a + e) / 2, w, h), int(h * float(y0)), int(h * float(y1))) for a, e, _ in pick)
        out["bar_pct"] = bp = round(100.0 * (bars[len(bars) // 2] if bars else 0) / h, 1)
        if bp < mn - 1e-9: p.append(f"the label over its bar is {bp:g}% of the frame height (at least {mn:g}%)")
    if bb[0] is not None:                                      # W11: the badge measured as its own block, in the middle of each scene that carries it
        tags = [x for x in ((pl or {}).get("scenes") or []) if str(x.get("role") or "") in ("wrong", "right")]
        bh_ = sorted(text_height(_frame(path, (float(x["start"]) + float(x["end"])) / 2, w, h), int(h * float(bb[0])), min(h, int(h * float(bb[1])) + 1), boxed=True) for x in tags)
        out["badge_pct"] = gp = round(100.0 * (bh_[0] if bh_ else 0) / h, 1)
        if gp < mn - 1e-9: p.append(f"the badge (WRONG WAY / RIGHT WAY) is {gp:g}% of the frame height (at least {mn:g}%)")
        if m.get("badge_wide"):                                # JOINB J9: one plain row - the readable floor won over the player's buttons (not a problem: the words stay readable)
            out["badge_row"] = f"the badge (WRONG WAY / RIGHT WAY) is set at its readable floor and its box still reaches past {BADGE_SPAN[1]:g} of the width, near the player's buttons: the floor wins"
    if m.get("stamp_band"):                                    # THIRD PR T10: the verdict's stamp measured as its own block (its fill the house accent), once its pop has settled
        from whatifs.shorts2 import _accent
        (y0, y1), (a, e) = m["stamp_band"][:2], m.get("stamp_at") or [0.0, 0.0]
        t = min(float(e) - 0.05, float(a) + max(0.3, (float(e) - float(a)) / 2.0))
        out["stamp_pct"] = sp = round(100.0 * text_height(_frame(path, t, w, h), max(0, int(h * float(y0))), min(h, int(h * float(y1)) + 1), fill=_accent()[0]) / h, 1)
        if sp < mn - 1e-9: p.append(f"the verdict's stamp is {sp:g}% of the frame height (at least {mn:g}%)")
    if m.get("cap_lines") is not None:                         # THIRD PR T8 (WS1): one plain row - how many caption lines pass the player's buttons (never a problem)
        out["cap_lines"], out["cap_past_w"], out["cap_past_h"] = int(m["cap_lines"]), int(m.get("cap_past_w") or 0), int(m.get("cap_past_h") or 0)
        out["cap_row"] = (f"{out['cap_past_w']} of {out['cap_lines']} caption lines reach past {BADGE_SPAN[1]:g} of the width (the player's buttons), "
                          f"{out['cap_past_h']} past {BADGE_LOW:g} of the height")
    return out


def open_report(path):
    """POINT 2 ON THE MADE FILE: {cells, moving, least, travel, problems} - every half second of the first OPEN_S seconds changes (SHORT_CHANGE_MIN,
    the motion ladder's own measure, in the band that never carries words) and the frame at OPEN_S is at least OPEN_TRAVEL_MIN away from frame 1
    (a camera push or motion in the picture, not a shimmer)."""
    from whatifs import motion as MOT
    fr, dur = MOT._read(path, MOT.BAND); cells = MOT._cells(fr, 0.0, min(OPEN_S, dur), MOT.GAP_SHORT); lim = S("SHORT_CHANGE_MIN", float); p = []
    still = [c for c, ch in cells if ch < lim]
    k = min(len(fr) - 1, max(1, int(round(OPEN_S * MOT.READ_FPS)) - 1)) if len(fr) else 0
    travel = round(float(np.mean(np.abs(fr[k] - fr[0]))) / 255.0, 3) if len(fr) > 1 else 0.0
    if not cells: p.append("the first seconds of the file cannot be measured")
    if still: p.append(f"{len(still)} of {len(cells)} half seconds of the first {OPEN_S:g} s do not move (at {', '.join(f'{c:g}' for c in still[:6])} s)")
    if travel < OPEN_TRAVEL_MIN: p.append(f"the frame at {OPEN_S:g} s is only {travel:g} away from frame 1 (at least {OPEN_TRAVEL_MIN:g}): no push, no motion in the picture")
    runs, cur = [], 0                                          # THIRD PR T8 (WS4): the whole Short - its still stretches (RUN half seconds in a row or more: one quiet
    for _c, ch in MOT._cells(fr, 0.0, dur, MOT.GAP_SHORT) + [(None, lim)]:      # half second is no freeze), as a share of its length; reported, never a problem
        if ch < lim: cur += 1
        else: runs, cur = runs + ([cur] if cur >= MOT.RUN else []), 0
    still_s = sum(runs) * MOT.CELL_S
    return {"cells": len(cells), "moving": len(cells) - len(still), "least": round(min((ch for _, ch in cells), default=0.0), 3), "travel": travel, "problems": p,
            "still_pct": round(100.0 * still_s / dur, 1) if dur else 0.0, "still_long_s": max(runs, default=0) * MOT.CELL_S}


def cuts_of(path, until, strength=False):
    """The scene changes of a made file before second `until`: the moments the band that never carries words jumps (CUT_MIN and CUT_RATIO);
    strength = True (SOUND S1): [(second, the jump)] - how far over the floor each cut is."""
    fps = 30.0; w, h = 64, 24
    raw = subprocess.run(["ffmpeg", "-v", "error", "-t", f"{max(0.1, until):.3f}", "-i", path, "-vf", f"fps={fps:g},crop=iw:ih*0.22:0:ih*0.30,scale={w}:{h}:flags=area,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, timeout=600).stdout
    n = len(raw) // (w * h)
    if n < 3: return []
    fr = np.frombuffer(raw[:n * w * h], np.uint8).reshape(n, h, w).astype(np.float32) / 255.0
    d = np.mean(np.abs(np.diff(fr, axis=0)), axis=(1, 2)); out = []
    for k in range(len(d)):
        near = np.concatenate([d[max(0, k - 6):k], d[k + 1:k + 7]])
        if d[k] >= CUT_MIN and d[k] >= CUT_RATIO * (float(np.median(near)) if len(near) else 0.0): out.append((round((k + 1) / fps, 2), round(float(d[k]), 3)) if strength else round((k + 1) / fps, 2))
    return out


def scenes_report(path, pl, fmt):
    """POINT 3 ON THE MADE FILE: {found, planned, cuts, problems, weakest, floor} - the scenes counted on the file (its cuts before the loop, plus
    one) are the scenes the plan holds, and their count is inside the format's range. SOUND S1: `weakest` = the smallest jump of a cut found at a
    planned scene change (None without one), `floor` = CUT_MIN - how near the pictures come to the floor (reported, never a limit)."""
    sc = (pl or {}).get("scenes") or []; loop_at = float((pl or {}).get("loop_at") or (pl or {}).get("seconds") or 0); lo, hi = FMT.SHORTS[fmt]["scenes"]
    own = [float(s["start"]) for s in sc]
    first = {}                                                         # BATCH 2: where each scene of the shot list begins - only a LATER picture of the same scene is its second one; a picture of a scene the plan does not hold is a scene too many
    for s in (pl or {}).get("shots") or []: first.setdefault(s.get("beat"), float(s["start"]))
    vw = [float(s["start"]) for s in (pl or {}).get("shots") or [] if s.get("part") or (s.get("src") == "picture" and own and float(s["start"]) > first[s.get("beat")] + 0.02 and not any(abs(float(s["start"]) - x) <= 0.02 for x in own))]      # UPDATE 1 U17: a cut between two views of one scene is no new scene; P1: nor is the cut to a scene's second picture (before, a Short with one was held on its finished file)
    raw = cuts_of(path, loop_at - 0.1, strength=True); ps = [float(s["start"]) for s in sc[1:]]
    cuts = [c for c, _d in raw if c > 0.15 and not any(abs(c - x) <= 0.2 for x in vw)]; found = len(cuts) + 1; p = []
    at = [dd for c, dd in raw if c > 0.15 and any(abs(c - x) <= 0.2 for x in ps)]
    st = [float(s["start"]) for s in sc]      # T1 (job 26): every planned start has its cut; any other jump is named with its scene
    miss = [(k + 2, x) for k, x in enumerate(ps) if not any(abs(c - x) <= 0.2 for c, _d in raw if c > 0.15)]
    extra = [(c, max([k for k, x in enumerate(st) if x <= c] or [0]) + 1) for c in cuts if not any(abs(c - x) <= 0.2 for x in ps)]
    for k, x in miss: p.append(f"scene {k} (planned at {x:g} s) is missing: no cut within 0.2 s of its start")
    if extra: p.append(f"{found} scenes found on the file, the plan holds {len(sc)} (" + ", ".join(f"an unplanned jump at {c:g} s inside scene {k}" for c, k in extra) + ")")
    elif found != len(sc): p.append(f"{found} scenes found on the file, the plan holds {len(sc)} (cuts at {', '.join(f'{c:g}' for c in cuts[:12])} s)")
    if not lo <= found <= hi: p.append(f"{found} scenes (format {fmt}: {lo} to {hi})")
    if FMT.event(fmt): p = [f"an unplanned jump at {c:g} s inside scene {k}" for c, k in extra]      # FORM E: one place in one light, two of its five model films have no cut at all - a planned change nobody can see is said (unseen), never held
    return {"unseen": len(miss), "found": found, "planned": len(sc), "cuts": cuts, "problems": p, "weakest": min(at) if at else None, "floor": CUT_MIN, "missing": miss, "extra": extra}


def _db(x): return round(20 * math.log10(max(1e-6, float(np.sqrt(np.mean(x ** 2))) if len(x) else 1e-6)), 1)


def bed_spans(units, pl):
    """[(start, end)] - where check short_bed measures the bed: the pauses between the guide's sentences, away from the first frame and every scene
    change, outside the plan's `sounds.skip` (COMPANY C5: the rise, the hush and the hits; TOOLS S1: the clip sounds). From the plan and the voice
    timeline alone (bed_report reads the file there; clipsound keeps room for it before the file is made)."""
    cuts = [float(s["start"]) for s in ((pl or {}).get("scenes") or [])[1:]]
    us = [(float(u["start"]), float(u["end"])) for u in units or []]
    spans = []
    gaps = [(0.0, us[0][0])] + [(us[i][1], us[i + 1][0]) for i in range(len(us) - 1)] if us else []
    for a, b in gaps:
        a += 0.03; b -= 0.03; marks = [0.0] + cuts
        for c in marks:
            if a <= c + 0.18 and c - 0.03 <= b:
                if c - 0.03 - a > 0.04: spans.append((a, c - 0.03))
                a = max(a, c + 0.18)
        if b - a > 0.04: spans.append((a, b))
    sd = (pl or {}).get("sounds") or {}
    for x0, x1 in sd.get("skip") or []:                         # COMPANY C5: the bed is measured where it is meant to sound - never in a rise, a hit's short silence or its ring
        spans = [q for a, b in spans for q in ((a, min(b, float(x0))), (max(a, float(x1)), b)) if q[1] - q[0] > 0.04]
    return spans


def bed_report(path, units, pl, sr=16000):
    """POINT 4 ON THE MADE FILE: {voice_db, bed_db, under_db, accents, changes, problems} - the file's level while the guide speaks against its level
    in the pauses away from a scene change and outside the plan's rise, hush and hits (COMPANY C5: the bed alone): the bed BED_UNDER dB under the voice; and on every scene change an accent at least
    ACCENT_DB above the bed. Decoded from the file itself (ffmpeg), the whole band. SOUND S2: with less than BED_MIN_S of such pause (the tight gaps
    of SHORT_GAP_MAX_S) and the mix's stems at hand (stems_at_hand), the two levels are read on the stems - the voice's while it speaks, the bed's
    over the whole Short away from every scene change, the rise, the hush and the hits - and the file must carry that bed (carry_report: within
    CARRY_DB of its stems at the same pause instants); an older file without stems is read as before."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, timeout=600).stdout
    x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0; p = []
    cuts = [float(s["start"]) for s in ((pl or {}).get("scenes") or [])[1:]]
    def seg(a, b): return x[max(0, int(a * sr)):max(0, int(b * sr))]
    us = [(float(u["start"]), float(u["end"])) for u in units or []]
    voice = np.concatenate([seg(a + 0.08, b - 0.08) for a, b in us if b - a > 0.2] or [np.zeros(0)])
    sd = (pl or {}).get("sounds") or {}
    spans = bed_spans(units, pl); st = None
    if sum(b - a for a, b in spans) < _bed_min() - 1e-9: st = stems_at_hand(pl)       # SOUND S2: too little pause to read the bed on the file - its stems, when at hand
    if st is None:
        quiet = [seg(a, b) for a, b in spans]
        bed = np.concatenate(quiet or [np.zeros(0)]); vdb, bdb = _db(voice), _db(bed)
    else:
        z = {k: _pcm(q, sr) for k, q in st.items()}; n = min([len(x)] + [len(q) for q in z.values()])
        z = {k: q[:n] for k, q in z.items()}; rest = z["voice"] + z["clips"] if "clips" in z else z["voice"]
        def zseg(q, a, b): return q[max(0, int(a * sr)):max(0, int(b * sr))]
        vdb = _db(np.concatenate([zseg(z["voice"], a + 0.08, b - 0.08) for a, b in us if b - a > 0.2] or [np.zeros(0)]))
        bed = np.concatenate([zseg(z["bed"], a, b) for a, b in stem_spans(pl, us[-1][1] if us else n / sr)] or [np.zeros(0)]); bdb = _db(bed)
        carry = carry_report(x[:n], z["bed"], rest, us, n / sr, sr)
    under = round(vdb - bdb, 1)
    hits = 0; tops = []
    for c in cuts:
        w = seg(c - 0.04, c + 0.12); step = int(0.03 * sr)
        top = max((_db(w[i:i + step]) for i in range(0, max(1, len(w) - step), step // 2)), default=-120.0); tops.append(top)
        if top >= bdb + ACCENT_DB: hits += 1
    if not len(voice): p.append("no voice was measured on the file")
    if not len(bed): p.append("no pause without a scene change to measure the bed in")
    elif bdb <= -60: p.append(f"no bed: the pauses are {bdb:g} dBFS")
    elif not BED_UNDER[0] <= under <= BED_UNDER[1]: p.append(f"the bed is {under:g} dB under the voice (from {BED_UNDER[0]:g} to {BED_UNDER[1]:g} dB)")
    if hits < len(cuts): p.append(f"an accent on {hits} of {len(cuts)} scene changes (every one)")
    if st is not None and carry["frames"] == 0: p.append("no pause on the file to prove it carries the bed its stems hold")
    elif st is not None and abs(carry["db"]) > CARRY_DB: p.append(f"the file does not carry the bed its stems hold: {carry['db']:+.1f} dB against them at the same "
                                                                   f"{carry['seconds']:g} s of pause (within {CARRY_DB:g} dB)")
    r = sd.get("rise") or []
    return {"voice_db": vdb, "bed_db": bdb, "under_db": under, "accents": hits, "changes": len(cuts), "problems": p, "accent_db": tops,
            "hit_db": [_db(seg(float(h["at"]), float(h["at"]) + 0.5)) for h in sd.get("hits") or []], "rise_db": _db(seg(float(r[0]), float(r[1]))) if len(r) == 2 else None,
            **({"read": "stems", "carry_db": carry["db"], "carry_s": carry["seconds"], "pause_s": round(sum(b - a for a, b in spans), 2)} if st is not None else {})}


CARRY_DB = 3.0                   # SOUND S2: the file's level in the pauses within this many dB of its stems' at the same instants (it carries the bed)
CARRY_FRAME_S = 0.02             # ... compared 20 ms at a time
CARRY_BED_OVER = 2.0             # ... where the bed's energy is at least this many times the voice's and the clips' together (the bed is what sounds there)


def _bed_min():
    from whatifs import clipsound as CS
    return CS.BED_MIN_S


def _pcm(path, sr):
    """A sound file decoded the way bed_report decodes the made file (ffmpeg, one channel, `sr`): like with like."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, timeout=600).stdout
    return np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0


def stems_at_hand(pl):
    """SOUND S2: the stems shortab.mix wrote for this Short and shorts2.make named in its plan ({"bed", "voice"[, "clips"]} paths), when the bed's
    and the voice's files are on disk; None otherwise (an older file: check short_bed reads the file alone)."""
    st = (pl or {}).get("stems")
    if not isinstance(st, dict) or not all(os.path.isfile(str(st.get(k) or "")) for k in ("bed", "voice")): return None
    return {k: str(st[k]) for k in ("bed", "voice", "clips") if st.get(k) and os.path.isfile(str(st[k]))}


def stem_spans(pl, total):
    """SOUND S2: where the bed's stem is read - the Short up to `total` (its last word: the sound after it may be lifted, UPDATE 1 U14) by
    bed_spans' own rule (away from the first frame and every scene change, outside the rise, the hush and the hits); the clips' sounds are not in
    the bed's stem, so their seconds count."""
    sd = dict((pl or {}).get("sounds") or {}); cl = sd.get("clips") or []; sd["skip"] = [q for q in sd.get("skip") or [] if q not in cl]
    return [(a, min(b, total)) for a, b in bed_spans([{"start": total, "end": total}], dict(pl or {}, sounds=sd)) if min(b, total) - a > 0.04]


def carry_report(x, bed, rest, us, total, sr=16000):
    """SOUND S2: does the made file carry the bed its stems hold? At every pause between the guide's sentences (and before the first), however
    short, 20 ms at a time where the bed is what sounds there (CARRY_BED_OVER), the file's level against the stems' sum at the SAME instants (a
    quiet moment of a beat-led bed is quiet in both). Never after the last word: the end lift (UPDATE 1 U14) sets that level, not the bed.
    {db: file minus stems, seconds, frames}."""
    m = int(CARRY_FRAME_S * sr); ex = es = 0.0; k = 0
    gaps = [(0.0, us[0][0])] + [(us[i][1], us[i + 1][0]) for i in range(len(us) - 1)] if us else [(0.0, total)]
    for a, b in gaps:
        i, j = max(0, int((a + 0.03) * sr)), min(len(x), int((b - 0.03) * sr))
        for f in range(i, j - m + 1, m):
            eb, er = float(np.sum(bed[f:f + m] ** 2)), float(np.sum(rest[f:f + m] ** 2))
            if eb <= 1e-10 * m or eb < CARRY_BED_OVER * er: continue
            ex += float(np.sum(x[f:f + m] ** 2)); es += float(np.sum((bed[f:f + m] + rest[f:f + m]) ** 2)); k += 1
    return {"db": round(10 * math.log10((ex + 1e-12) / (es + 1e-12)), 1) if k else 0.0, "seconds": round(k * CARRY_FRAME_S, 2), "frames": k}
