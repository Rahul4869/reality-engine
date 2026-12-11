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
import math, os, re, subprocess
import numpy as np
from whatifs import formats as FMT
from whatifs.core import S

TYPE_TOP = (0.02, 0.30)          # the share of the height the top line and the labels stand in (above the band that never carries words)
TYPE_CAP = (0.45, 0.80)          # the share of the height the captions stand in (above the platform's buttons)
CAP_FS = 0.080                   # the captions' font size, as a share of the frame height (S1/S2/S3: 0.042 - the owner's verdict of 10 Dec: far too small)
TOP_FS = 0.068                   # the top line's font size (it wraps to a second line, never runs off the frame)
LABEL_FS = 0.058                 # the scene label's font size (the time passed)
STAMP_FS = 0.075                 # the verdict's stamp
PAIR_CHARS = 12                  # J3: the letters a caption group should keep under when it is chosen (_sentence_groups); each group is fitted to its one line by _fit, never wrapped into the picture's band
LINE_CHARS = 10                  # J3: the letters a caption line holds at CAP_FS without the film's own font (the stand-in font is wider than Anton)
ANTON = os.path.join("fonts", "Anton-Regular.ttf")      # the font of the burned-in words, as make() hands libass its folder (shorts2.make)
BAR_FS = 0.070                  # J3: the label over B's bar ("PANIC 40%"), as tall as the top line - it was 0.034 (2.5% of the frame measured, the least is 4)
BAR_Y = 0.135                    # J3: the top of that label (under the clock of the day, which ends near 0.13)
BAR_BOX_Y = 0.212                # J3: the top of the bar itself, under its label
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
    """Is `fmt` a Short format whose camera is 'scenes' (A, B)?"""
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


def story_report(sc, fmt):
    """THE STORY FOLLOWS FROM THE TITLE'S QUESTION (owner's verdict of 10 Dec, point 3): {scenes, subject, labels, verdict, problems} of a script in a
    scenes format - the scene count inside the format's range; the thing the title asks about named (the subject) and in the title; every scene's
    picture showing it; every scene after the first under a label of the time passed, climbing; the verdict two words; the last line unfinished."""
    f = FMT.SHORTS[fmt]; beats = beats_of(sc); p = []; lo, hi = f["scenes"]
    if not lo <= len(beats) <= hi: p.append(f"{len(beats)} scenes (format {fmt}: {lo} to {hi})")
    subj = " ".join(str((sc or {}).get("subject") or "").split()); keys = _content(subj)
    if not keys: p.append("no subject: the thing the title asks about is not named")
    else:
        if not keys & _content((sc or {}).get("title")): p.append(f"the title does not ask about the subject '{subj}'")
        off = [str(i + 1) for i, b in enumerate(beats) if not keys & _content(b.get("picture"))]
        if off: p.append(f"scene(s) {', '.join(off[:6])} do not show the subject '{subj}': every scene follows from the title's question")
    labels = [str(b.get("label") or "").strip() for b in beats[1:]]
    if f.get("label") == "clock":
        secs = [clock_s(x) for x in labels]
        bad = [str(i + 2) for i, x in enumerate(secs) if x is None]
        if bad: p.append(f"scene(s) {', '.join(bad[:6])} carry no time passed as their label (a number and a unit: 0.3 seconds, 3 minutes, 6 days)")
        elif any(b <= a for a, b in zip(secs, secs[1:])): p.append("the time passed does not climb from scene to scene: " + " -> ".join(labels[:10]))
    if f.get("label") == "hour":
        mins = [day_min(x) for x in labels]
        bad = [str(i + 2) for i, x in enumerate(mins) if x is None]
        if bad: p.append(f"scene(s) {', '.join(bad[:6])} carry no clock of the day as their label (07:00, 09:30)")
        elif any(b <= a for a, b in zip(mins, mins[1:])): p.append("the clock of the day does not climb from scene to scene: " + " -> ".join(labels[:16]))
    if f.get("ending") == "next_day":
        n = int((sc or {}).get("day") or 1); title = " ".join(str((sc or {}).get("title") or "").split())
        if not title.lower().startswith("your") or not re.search(rf"\bday {n}\b", title, re.I): p.append(f"the title '{title[:60]}' is not the series' stem ('Your ...') naming its part, Day {n}")
        if len(str((sc or {}).get("bar") or "").split()) != 1: p.append("no bar: one word for what fills through the day (OXYGEN, HEAT, LOAD)")
        last = str(beats[-1].get("line") or "").lower() if beats else ""
        if "tomorrow" not in last and f"day {n + 1}" not in last: p.append("the last line does not say what tomorrow brings")
    verdict = " ".join(str((sc or {}).get("verdict") or "").split())
    if f.get("ending") == "unfinished":
        if len(verdict.split()) != 2: p.append(f"the verdict is {len(verdict.split())} words ('{verdict[:40]}'); it is the answer to the title's question in exactly two words")
        last = str(beats[-1].get("line") or "").strip() if beats else ""
        if not last.endswith("..."): p.append("the last line is finished; it is left unfinished ('...') so that the end runs into the start")
    return {"scenes": len(beats), "subject": subj, "labels": labels, "verdict": verdict, "problems": p[:6]}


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
    if first and not HK.stake(first):
        out.append(f"THE FIRST SENTENCE: '{first[:80]}' does not speak to the viewer. Say it to 'you' (your table, you step out), the same picture and the same length")
    return out


def scene_picture(sc, b):
    """What a scene's made picture shows: the subject first (every scene follows from the title's question), then the scene's own picture."""
    subj = " ".join(str((sc or {}).get("subject") or "").split()); pic = " ".join(str(b.get("picture") or b.get("line") or "").split())
    return pic if not subj or _content(subj) & _content(pic) else f"{subj}: {pic}"


def plan(sc, tl, fmt):
    """THE PICTURES OF A SCENES SHORT, by code from the script and the REAL voice timeline (no model, nothing paid): one picture a scene, a scene
    from the middle of the pause before its first sentence to the middle of the pause after its last (the first from 0.0); the first scene a paid
    clip of the hero model, then more paid clips spread over the scenes while their seconds fit SHORT_CLIP_S_MAX (the same clip seconds as a
    Short of S1), every other scene a made picture moved by the camera library; the loop is the first clip played backwards for at most SHORT_LOOP_S."""
    from whatifs import clips as CL
    from whatifs.org import shortseat as SEAT
    from whatifs.voice import parse_script
    f = FMT.SHORTS[fmt]; units = tl.get("units") or []; beats = beats_of(sc)
    total = round(float(tl.get("duration") or (float(units[-1]["end"]) + 0.6 if units else 0)), 2)
    spans, k = [], 0
    for b in beats:
        line = str(b.get("line") or "").strip(); n = len(parse_script(f"[{FMT.SHORT_VOICE}] {line}")) if line else 0
        spans.append((k, k + n - 1)); k += n
    edges = [0.0]
    for i in range(1, len(beats)):
        a, b = spans[i - 1][1], spans[i][0]
        if 0 <= a < len(units) and 0 <= b < len(units): edges.append(round((float(units[a]["end"]) + float(units[b]["start"])) / 2, 2))
        else: edges.append(round(total * i / max(1, len(beats)), 2))
    back = float(CL.buy(min(edges[1] if len(edges) > 1 else total, SEAT.clip_max()))[1]) if CL.hero() else SEAT.CLIP_S
    loop_at = round(max(edges[-1] + 1.0, total - min(max(0.0, S("SHORT_LOOP_S", float)), back, total)), 2)
    rows = [(edges[i], edges[i + 1] if i + 1 < len(edges) else loop_at) for i in range(len(edges))]
    def bought(i): return float(CL.buy(rows[i][1] - rows[i][0])[1]) if CL.hero() else SEAT.CLIP_S
    paid, spent, budget, order = {0}, bought(0) if rows else 0.0, max(0.0, S("SHORT_CLIP_S_MAX", float)), []
    for m in range(2, len(rows) + 1):
        for j in range(m):
            x = int(round(j * len(rows) / m))
            if 0 < x < len(rows) and x not in order: order.append(x)
    for x in order:
        if spent + bought(x) <= budget + 1e-6: paid.add(x); spent += bought(x)
    shots, stills = [], 0
    for i, (a, e) in enumerate(rows):
        if e - a < 0.05: continue
        b = beats[i]
        base = {"i": len(shots), "beat": i, "scene": i, "src": "picture", "start": round(a, 2), "end": round(e, 2), "picture": scene_picture(sc, b),
                "said": str(b.get("line") or "").strip(), "frame": "wide", "body": False, "sight": True, "view": "close", "label": str(b.get("label") or "").strip(),
                "role": str(b.get("role") or "").strip().lower()}
        if i in paid: n = CL.buy(e - a)[1]; shots.append(dict(base, type="kling", buy=n, slow=round(max(1.0, (e - a) / n), 4)))
        else: shots.append(dict(base, type="still", move=SEAT.STILL_MOVES[stills % len(SEAT.STILL_MOVES)], buy=0, slow=1.0)); stills += 1
    if shots:
        ln = total - shots[-1]["end"]
        shots.append({"i": len(shots), "beat": shots[-1]["beat"], "scene": shots[-1]["scene"], "type": "kling", "src": "loop", "loop": True, "start": shots[-1]["end"], "end": total,
                      "picture": shots[0]["picture"], "said": "", "frame": "wide", "body": False, "sight": True, "buy": 0, "label": shots[-1]["label"], "role": shots[-1]["role"],
                      "slow": round(max(1.0, ln / max(0.1, min(ln, float(shots[0]["buy"] or 1)))), 4)})
    scenes = [{"start": s["start"], "end": s["end"], "label": s["label"], "role": s["role"]} for s in shots if s.get("src") != "loop"]
    return {"format": fmt, "seconds": total, "shots": shots, "scenes": scenes, "loop_at": shots[-1]["start"] if shots else total, "top_s": float(f.get("top_s") or 3.0),
            "sounds": moments(shots, fmt, total, (sc or {}).get("subject")),      # COMPANY C5: make() renders them beside the bed, short_bed measures the bed outside them
            "captions": {"on": True, "margin": S("REEL_CAPTION_MARGIN_PCT", float), "words": int(f.get("caption_words") or 1)},
            "promise": {"text": " ".join(str((sc or {}).get("promise") or "").split()), "at": 0.0},
            "verdict": " ".join(str((sc or {}).get("verdict") or "").split()) if f.get("ending") == "unfinished" else "",
            **({"promise": {"text": f"DAY {int((sc or {}).get('day') or 1)}", "at": 0.0}, "bar": " ".join(str((sc or {}).get("bar") or "").split()[:1]).upper()}
               if f.get("ending") == "next_day" else {})}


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
    if f.get("ending") == "unfinished": hits.append({"at": starts[pay], "why": "verdict"})
    turn = next((i for i, s in enumerate(sc) if f.get("turn") and s.get("role") == f["turn"][0]), None)
    if turn is not None: hits.append({"at": starts[turn], "why": "turn"})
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


def _sentence_groups(ws, n):
    """J3 (the desk's call, his item 619 "understandable"): the words of ONE sentence in groups of n or n + 1 words (two or three); a shorter group
    only as the sentence's last. Of the splits that keep that rule, the cheapest: a letter over the one-line length (PAIR_CHARS, the group then set
    that much smaller) costs 1, a group of three 0.5, a last group of one 1.5 - so "THIS MORNING." is one group, set a little smaller."""
    L = len(ws); best = [None] * L + [(0.0, [])]
    def cost(g):
        ch = len(" ".join(_clean(x["w"]) for x in g)); return 1.0 * max(0, ch - PAIR_CHARS) + (0.5 if len(g) > n else 0.0) + (1.5 if len(g) < n else 0.0)
    for i in range(L - 1, -1, -1):
        for k in sorted({n, n + 1, L - i} if L - i < n else {n, n + 1}):
            if i + k > L or best[i + k] is None: continue
            c = cost(ws[i:i + k]) + best[i + k][0]
            if best[i] is None or c < best[i][0] - 1e-9: best[i] = (c, [ws[i:i + k]] + best[i + k][1])
    return best[0][1] if best[0] else [ws[i:i + 1] for i in range(L)]


def caption_groups(units, n):
    """[(start, end, words)] of the captions: J3 - two or three words a group (n = the format's caption_words), a group of one word only at the end
    of a sentence (_sentence_groups), each group from its first word until the next group starts (inside its unit) or its last word ends."""
    out = []
    for u in units or []:
        ws = [w for w in (u.get("words") or []) if isinstance(w, dict) and str(w.get("w") or "").strip()]
        if not ws:
            parts = str(u.get("text") or "").split(); d = (float(u["end"]) - float(u["start"])) / max(1, len(parts))
            ws = [{"w": p, "s": float(u["start"]) + i * d, "e": float(u["start"]) + (i + 1) * d} for i, p in enumerate(parts)]
        gs, cur = [], []
        for w in ws:
            cur.append(w)
            if _END.search(str(w["w"]).strip()): gs += _sentence_groups(cur, max(1, n)); cur = []
        if cur: gs += _sentence_groups(cur, max(1, n))
        for j, g in enumerate(gs):
            end = float(gs[j + 1][0]["s"]) if j + 1 < len(gs) else float(g[-1]["e"]) + 0.12
            out.append((float(g[0]["s"]), max(float(g[0]["s"]) + 0.08, end), " ".join(_clean(x["w"]).upper() for x in g)))
    return out


def _fit(words, size, W):
    """J3: the share of `size` at which one caption group fits its one line (the frame less the style's margins and edges): measured on the font the
    film is drawn with (fonts/Anton-Regular.ttf, which the workflows fetch; PIL's size is at least libass's, so the fit errs small); without that
    file, LINE_CHARS letters a line (the wider stand-in font a laptop or the test run draws with)."""
    avail = W - 80 - 2 * max(3, int(size) // 9)
    try:
        if os.path.exists(ANTON):
            from PIL import ImageFont
            return min(1.0, avail / max(1.0, float(ImageFont.truetype(ANTON, max(1, int(size))).getlength(words))))
    except Exception: pass
    return min(1.0, LINE_CHARS / max(1, len(words)))


def _fit_tag(text, size, W, H, peak=1.0):
    """REVIEW1 S10: '' when `text`, in a style of `size`, fits its one line at its largest moment (`peak`: a pop of 125% or 160%); else the size tag
    that makes it fit - measured as `_fit` measures a caption (on the film's font; without it, LINE_CHARS letters at the captions' size, scaled)."""
    s = float(size) * peak
    k = _fit(text, s, W) if os.path.exists(ANTON) else min(1.0, LINE_CHARS * (CAP_FS * H) / max(1.0, s) / max(1, len(text)))
    return f"{{\\fs{max(1, int(size * k))}}}" if k < 1.0 else ""


def ass(tl, path, pl, W, H):
    """The words a scenes Short burns in: the top line (the promise) for the format's first seconds, each scene's label (the time passed) at the top
    from the second scene on, the verdict stamped on the last scene in the house accent, and the captions - big, white, a thick black edge,
    `captions.words` words at a time, one line. Returns `path`."""
    from whatifs.shorts2 import _accent
    _rgb, acc = _accent()
    cap, top, lab, stp = (int(H * x) for x in (CAP_FS, TOP_FS, LABEL_FS, STAMP_FS)); margin = float((pl.get("captions") or {}).get("margin") or 0.38)
    style = "Style: %s,Anton,%d,%s,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,1,0,1,%d,%d,%d,40,40,%d,1\n"
    head = ("[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nPlayResX: %d\nPlayResY: %d\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n" % (W, H)
            + style % ("Cap", cap, "&H00FFFFFF", max(3, cap // 9), 3, 2, int(H * margin))
            + style % ("Top", top, "&H00FFFFFF", max(3, top // 9), 3, 8, int(H * 0.07))
            + style % ("Label", lab, "&H00FFFFFF", max(3, lab // 9), 3, 8, int(H * 0.07))
            + style % ("Stamp", stp, acc, max(3, stp // 9), 4, 8, int(H * 0.15))
            + style % ("Bar", int(H * BAR_FS), "&H00FFFFFF", max(3, int(H * BAR_FS) // 9), 3, 8, int(H * BAR_Y))
            + "Style: Box,Anton,10,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
            + "Style: Badge,Anton,%d,&H00FFFFFF,&H00FFFFFF,&H002020D0,&H002020D0,1,0,0,0,100,100,1,0,3,%d,0,8,40,40,%d,1\n" % (int(H * 0.042), max(4, int(H * 0.012)), int(H * 0.245))
            + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    ev = []; top_s = float(pl.get("top_s") or 3.0); scenes = pl.get("scenes") or []; loop_at = float(pl.get("loop_at") or pl.get("seconds") or 0)
    pr = _clean((pl.get("promise") or {}).get("text")).upper()
    if pr: ev.append(f"Dialogue: 2,{_ts(0)},{_ts(top_s)},Top,,{int(W * 0.04)},{int(W * 0.04)},{int(H * 0.035)},,{{\\q1}}{pr}")      # wrapped (up to three lines), above the band that never carries words
    pop = "{\\fscx125\\fscy125\\t(0,180,\\fscx100\\fscy100)}"
    for k, s in enumerate(scenes):
        a = max(float(s["start"]), top_s if pr else 0.0); e = loop_at if k == len(scenes) - 1 else float(s["end"])
        lb = _clean(s.get("label")).upper()
        if lb and e - a > 0.1: ev.append(f"Dialogue: 2,{_ts(a)},{_ts(e)},Label,,0,0,0,,{_fit_tag(lb, lab, W, H, 1.25)}{pop}{lb}")      # REVIEW1 S10: fitted at its pop
    vd = _clean(pl.get("verdict")).upper()
    if vd and scenes:
        a = float(scenes[-1]["start"]) + 0.3
        if loop_at - a > 0.3: ev.append(f"Dialogue: 3,{_ts(a)},{_ts(loop_at)},Stamp,,0,0,0,,{_fit_tag(vd, stp, W, H, 1.6)}{{\\fscx160\\fscy160\\t(0,220,\\fscx100\\fscy100)}}{vd}")      # REVIEW1 S10: fitted at 160%
    bar = _clean(pl.get("bar")).upper()
    if bar and scenes:                                         # format B: the word that fills, its share climbing every half second, and the bar under it
        x0, bw, bh, y = int(W * 0.2), int(W * 0.6), max(6, int(H * 0.018)), int(H * BAR_BOX_Y); t, end = 0.0, loop_at
        bfs = _fit_tag(f"{bar} 100%", int(H * BAR_FS), W, H)       # REVIEW1 S10: one size for the whole run, fitted at its widest
        while t < end - 0.05:
            e = min(end, t + 0.5); pct = int(round(100 * min(1.0, e / max(0.5, end))))
            ev.append(f"Dialogue: 2,{_ts(t)},{_ts(e)},Bar,,0,0,0,,{bfs}{bar} {pct}%")
            ev.append(f"Dialogue: 0,{_ts(t)},{_ts(e)},Box,,0,0,0,,{{\\an7\\pos({x0},{y})\\1c&H202020&\\p1}}m 0 0 l {bw} 0 {bw} {bh} 0 {bh}{{\\p0}}")
            ev.append(f"Dialogue: 1,{_ts(t)},{_ts(e)},Box,,0,0,0,,{{\\an7\\pos({x0},{y})\\1c{acc}\\p1}}m 0 0 l {max(2, int(bw * pct / 100))} 0 {max(2, int(bw * pct / 100))} {bh} 0 {bh}{{\\p0}}")
            t = e
    for k, s in enumerate(scenes):                             # format B: the one wrong way and right way, as a badge on its scene
        tag = {"wrong": ("WRONG WAY", "&H002020D0"), "right": ("RIGHT WAY", "&H0030A030")}.get(str(s.get("role") or ""))
        if tag: ev.append(f"Dialogue: 3,{_ts(s['start'])},{_ts(s['end'])},Badge,,0,0,0,,{{\\3c{tag[1]}\\4c{tag[1]}}}{tag[0]}")
    for a, e, words in caption_groups(tl.get("units") or [], int((pl.get("captions") or {}).get("words") or 1)):
        k = _fit(words, cap, W); fs = f"{{\\fs{max(1, int(cap * k))}}}" if k < 1.0 else ""      # J3: a group wider than the line is set smaller to fit it
        ev.append(f"Dialogue: 1,{_ts(a)},{_ts(e)},Cap,,0,0,0,,{fs}{words}")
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
    tail = min(n, int(0.25 * sr)); bed[-tail:] *= np.linspace(1, 0.2, tail)
    sf.write(path, np.stack([bed, bed], 1).astype(np.float32), sr); return path, "music"


def mix(bed, voice, out, under_db=None, clips=None, sounds=None):
    """The voice over the bed: the bed set `under_db` (SHORT_BED_UNDER_DB) under the voice's speaking level and held there (no pumping), the
    voice placed at 0.0 as the voice job made it; the sum scaled down only if it would clip. Returns `out`."""
    import soundfile as sf
    x, r = sf.read(bed, dtype="float64")
    if x.ndim > 1: x = x.mean(1)
    v, vr = sf.read(voice, dtype="float64")
    if v.ndim > 1: v = v.mean(1)
    if vr != r: v = np.interp(np.linspace(0, len(v) - 1, int(len(v) * r / vr)), np.arange(len(v)), v)
    loud = np.abs(v) > 0.02 * (np.max(np.abs(v)) + 1e-9); vr_ = float(np.sqrt(np.mean(v[loud] ** 2))) if loud.any() else 0.1
    g = vr_ * 10 ** (-float(S("SHORT_BED_UNDER_DB", float) if under_db is None else under_db) / 20.0) / BED_RMS
    y = x * g; e = min(len(y), len(v)); y[:e] += v[:e]
    if clips:                                                   # TOOLS S1: each clip's own sound, under the voice and ducked under its words (clipsound.layer)
        from whatifs import clipsound as CS
        y += CS.layer(len(y), r, clips, v[:len(y)], gain=hush(len(y), sounds, r))      # ... and hushed with the music before each hit (the moment stays the moment)
    pk = float(np.max(np.abs(y))) + 1e-9
    if pk > 0.89: y *= 0.89 / pk
    sf.write(out, np.stack([y, y], 1).astype(np.float32), r); return out


# ------------------------------------------------------------------ the checks that read the MADE file
def _probe(path):
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=120)
    w, h = (int(x) for x in pr.stdout.strip().split(",")[:2]); return w, h


def _frame(path, t, w, h):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, t):.3f}", "-i", path, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, timeout=120).stdout
    return np.frombuffer(raw[:w * h * 3], np.uint8).reshape(h, w, 3) if len(raw) >= w * h * 3 else None


def text_height(img, y0, y1):
    """The height in pixels of the tallest line of burned-in words between rows y0 and y1: rows where at least two runs of white are edged by
    black on both sides (the words' fill and their thick edge), joined over gaps of two rows. 0 = no words found."""
    if img is None: return 0
    sub = img[y0:y1].astype(np.int16); white = sub.min(2) >= 215; black = sub.max(2) <= 60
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
    middle of up to five caption groups, the median taken) as a share of the frame height; each at least SHORT_TYPE_MIN_PCT."""
    w, h = _probe(path); mn = S("SHORT_TYPE_MIN_PCT", float); p = []
    top_s = float((pl or {}).get("top_s") or 3.0)
    top = text_height(_frame(path, min(1.0, top_s / 2), w, h), int(h * TYPE_TOP[0]), int(h * TYPE_TOP[1]))
    gs = caption_groups(units, int(((pl or {}).get("captions") or {}).get("words") or 1)); pick = gs[1:6] if len(gs) > 2 else gs
    caps = sorted(text_height(_frame(path, (a + e) / 2, w, h), int(h * TYPE_CAP[0]), int(h * TYPE_CAP[1])) for a, e, _ in pick)
    cap = caps[len(caps) // 2] if caps else 0
    tp, cp = round(100.0 * top / h, 1), round(100.0 * cap / h, 1)
    if tp < mn - 1e-9: p.append(f"the top line is {tp:g}% of the frame height (at least {mn:g}%)")
    if cp < mn - 1e-9: p.append(f"the captions are {cp:g}% of the frame height (at least {mn:g}%)")
    out = {"top_pct": tp, "cap_pct": cp, "min_pct": mn, "problems": p}
    if (pl or {}).get("bar"):                                  # J3: the label over B's bar ("PANIC 40%"), in the same frames as the captions
        bars = sorted(text_height(_frame(path, (a + e) / 2, w, h), int(h * (BAR_Y - 0.006)), int(h * (BAR_Y + BAR_FS + 0.004))) for a, e, _ in pick)
        out["bar_pct"] = bp = round(100.0 * (bars[len(bars) // 2] if bars else 0) / h, 1)
        if bp < mn - 1e-9: p.append(f"the label over its bar is {bp:g}% of the frame height (at least {mn:g}%)")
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
    return {"cells": len(cells), "moving": len(cells) - len(still), "least": round(min((ch for _, ch in cells), default=0.0), 3), "travel": travel, "problems": p}


def cuts_of(path, until):
    """The scene changes of a made file before second `until`: the moments the band that never carries words jumps (CUT_MIN and CUT_RATIO)."""
    fps = 30.0; w, h = 64, 24
    raw = subprocess.run(["ffmpeg", "-v", "error", "-t", f"{max(0.1, until):.3f}", "-i", path, "-vf", f"fps={fps:g},crop=iw:ih*0.22:0:ih*0.30,scale={w}:{h}:flags=area,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, timeout=600).stdout
    n = len(raw) // (w * h)
    if n < 3: return []
    fr = np.frombuffer(raw[:n * w * h], np.uint8).reshape(n, h, w).astype(np.float32) / 255.0
    d = np.mean(np.abs(np.diff(fr, axis=0)), axis=(1, 2)); out = []
    for k in range(len(d)):
        near = np.concatenate([d[max(0, k - 6):k], d[k + 1:k + 7]])
        if d[k] >= CUT_MIN and d[k] >= CUT_RATIO * (float(np.median(near)) if len(near) else 0.0): out.append(round((k + 1) / fps, 2))
    return out


def scenes_report(path, pl, fmt):
    """POINT 3 ON THE MADE FILE: {found, planned, cuts, problems} - the scenes counted on the file (its cuts before the loop, plus one) are the scenes
    the plan holds, and their count is inside the format's range."""
    sc = (pl or {}).get("scenes") or []; loop_at = float((pl or {}).get("loop_at") or (pl or {}).get("seconds") or 0); lo, hi = FMT.SHORTS[fmt]["scenes"]
    cuts = [c for c in cuts_of(path, loop_at - 0.1) if c > 0.15]; found = len(cuts) + 1; p = []
    if found != len(sc): p.append(f"{found} scenes found on the file, the plan holds {len(sc)} (cuts at {', '.join(f'{c:g}' for c in cuts[:12])} s)")
    if not lo <= found <= hi: p.append(f"{found} scenes (format {fmt}: {lo} to {hi})")
    return {"found": found, "planned": len(sc), "cuts": cuts, "problems": p}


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
    ACCENT_DB above the bed. Decoded from the file itself (ffmpeg), the whole band."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True, timeout=600).stdout
    x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0; p = []
    cuts = [float(s["start"]) for s in ((pl or {}).get("scenes") or [])[1:]]
    def seg(a, b): return x[max(0, int(a * sr)):max(0, int(b * sr))]
    us = [(float(u["start"]), float(u["end"])) for u in units or []]
    voice = np.concatenate([seg(a + 0.08, b - 0.08) for a, b in us if b - a > 0.2] or [np.zeros(0)])
    sd = (pl or {}).get("sounds") or {}
    quiet = [seg(a, b) for a, b in bed_spans(units, pl)]
    bed = np.concatenate(quiet or [np.zeros(0)]); vdb, bdb = _db(voice), _db(bed); under = round(vdb - bdb, 1)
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
    r = sd.get("rise") or []
    return {"voice_db": vdb, "bed_db": bdb, "under_db": under, "accents": hits, "changes": len(cuts), "problems": p, "accent_db": tops,
            "hit_db": [_db(seg(float(h["at"]), float(h["at"]) + 0.5)) for h in sd.get("hits") or []], "rise_db": _db(seg(float(r[0]), float(r[1]))) if len(r) == 2 else None}
