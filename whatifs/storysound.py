"""THE STORY ROAD, its sound (Rs 0, on the voice's real times): place, breath and every action are real recordings (CC0), each on the frame of its cause; heart, silence and the music that follows the heart by code. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import functools, hashlib, json, os, re
import numpy as np

_SR = 48000
FPS = 30                        # shorts2.FPS: every heartbeat and every hit falls on a frame of the picture
SILENCE_S = 0.5                 # MOODS.md: half a second of nothing before the strongest moment
EARLY_S = 0.4                   # a new room is heard this long before its picture: the bridge between two places
ROOM_OUT_S = 0.5                # ... and is gone this fast when we go inside a body; it comes back as slowly
HEART_IN, HEART_OUT = 0.67, 0.3      # the heart's peak on the bed's scale (shortab.BED_RMS = 0.1): from inside a body, and beside a room
ROOM_UNDER, HIT_PEAK, BREATH_PEAK = 0.18, 0.4, 0.12      # the room beside the music; a hit; a breath
ALONE = 0.55                    # ... and where the music is out: there the place carries the film, still under the sounds placed in it
UNDER_DB = 4.5                  # where nobody speaks the music lies this far under the voice (shortab.mix's under_db for a story): the finished coffee date's own balance, whose quiet half seconds are music and heart
TAIL_S, TAIL_LEFT, TAIL_NEAR_S = 0.25, 0.15, 0.3      # a sound that outlasts its own picture falls to this share, in this time, when somebody speaks then; one that begins so near the cut belongs to the next picture
DUCK_DB, DUCK_HITS = 10.5, 0.62 # ... and under every word the music goes this much lower, heart and hits by this share of it (measured in the hand-made film's mix)
OVER_DB, OVER_EDGE_S, OVER_MOST_DB = 3.1, 0.08, 20.0      # a drowned line: what lies under it goes down there until the line stands 3 dB over it (a hair more, for the rounding), with edges of 80 ms, and never by more: a hit is softer, not gone
RECORDED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "sounds")      # real recordings, CC0 (list.json: name, what, maker, source, licence; "place": true = it goes round as a room): the ONLY sounds
# of places, things and bodies. A sound made by code is none: of nine, a blind ear named one (24 Dec 2026). A new recording is a file and its line in list.json ("level": how loud, 1 = as the others; a stand-in lies lower), no code
BODY = ("heart", "breath")      # recordings a script never places: the heart and breath columns do
STOP, GO = "stop", "go"         # two marks a script places like a sound: on this frame the place and all that still sounds is cut dead; on this one it is back
TWO_HEARTS = 0.42               # two hearts out of step: the second one so many of its own periods later
JOINED_AT = 0.6                 # ... they beat as one from this share of the beat on
AWAY_LEAST = 0.12               # a heart one walks away from: how much of it is left at the end
CAST = {      # a figure's own voice, by its kind (storyshort.VOICES): a name of eleven.LASTING, nothing to buy; chosen from the list, heard by nobody yet
    "HE": "Lawrence",
    "SHE": "Elara",
    "MAN": "Finley",
    "WOMAN": "Florence",
    "BIGMAN": "Sawyer",      # our deepest; Caleb when Sawyer tells the film himself (storyvoice.voices)
    "OLDMAN": "Wyatt",
    "OLDWOMAN": "Alicia",
    "CHILD": "Jade",
    "NARRATOR": "",      # the voice that tells the Shorts, whichever it is (storyvoice.voices)
}
ROOMS = ((r"car park", "street"), (r"cafe|restaurant|party|bar\b|dinner|crowd|guests|school|class|market|square", "talk"), (r"rain|storm", "rain"), (r"\bpark\b|garden|pigeons?\b|birds?\b", "park"), (r"wind(?!ow)|sky|roof|cliff|sea\b|beach|mountain", "wind"), (r"fountain|water|river|pool|shower|\bbath\b", "water"),
         (r"street|traffic|city|crossing|road|car\b|train|bus\b|station", "street"), (r"hospital|clinic", "ward"), (r"office|shop|store|lift|kitchen", "hum"), (r"", "air"))
ROOTS = {"PLAYFUL": 60, "EPIC": 50, "TENDER": 57, "MYSTERY": 52}


def _rng(*key): return np.random.default_rng(int(hashlib.md5("|".join(str(k) for k in key).encode()).hexdigest()[:8], 16))
def frame(t): return round(max(0.0, float(t)) * FPS) / FPS
def _hz(m): return 440.0 * 2 ** ((m - 69) / 12.0)
def _peak(x, p=1.0): return x * (p / (float(np.max(np.abs(x))) + 1e-9)) if len(x) else x
def _rms(x, r): return x * (r / (float(np.sqrt(np.mean(x ** 2))) + 1e-9)) if len(x) else x

@functools.lru_cache(maxsize=None)
def library():
    """{name: its line} of every recording we have."""
    with open(os.path.join(RECORDED, "list.json"), encoding="utf-8") as f: return {x["name"]: x for x in json.load(f)["sounds"]}

def placed():
    """The names a script may place on a frame: what we have a recording of, and the two marks. One more recording of a sound ("of") is no name of its own; one that is heard as something else ("off" = why) is placed by nobody; one made for a single film ("film") is offered to no other."""
    return sorted(n for n, x in library().items() if not any(x.get(k) for k in ("place", "of", "off", "film")) and n not in BODY) + [STOP, GO]

def sisters(name):
    """The sister recordings of a name ("of" in list.json), without the name itself."""
    base = str((library().get(str(name or "")) or {}).get("of") or name or "")
    return sorted(n for n, x in library().items() if x.get("of") == base and n != name)


def _shift(x, semitones):
    """The same recording pitched by `semitones` (resampled, so its length follows, its peak kept); 0 = the recording itself."""
    if not semitones or x is None or not len(x):
        return x
    out = max(1, int(round(len(x) / 2 ** (float(semitones) / 12.0))))
    y = np.interp(np.linspace(0, len(x) - 1, out), np.arange(len(x)), np.asarray(x, dtype=np.float64))
    peak, cur = float(np.max(np.abs(x))), float(np.max(np.abs(y))) if len(y) else 0.0
    return y * (peak / cur) if cur > 1e-12 else y


def recording(what, sid):
    """Which recording this story hears for that name: a breath or a laugh of which we have several is another one in the next film, and one and the same in one film."""
    if str(what or "").strip().lower() == "breath_in_deep":      # a deep breath reads as a spray can: a figure's breath takes breath_in and its sisters (the name itself stays allowed)
        what = "breath_in"
    kin = [what] + [n for n, x in library().items() if x.get("of") == what]
    if len(kin) == 1: return what
    from whatifs import storyshort as ST
    d = json.loads(ST._file("first.json")); told = d["stories"]; k = told.index(f"{sid}.json") + d.get("breaths_from", 0) if f"{sid}.json" in told else int(hashlib.md5(f"{sid}|{what}".encode()).hexdigest()[:8], 16)
    return kin[k % len(kin)]

LEAD_MOST_S, LEAD_KEPT_S = 0.2, 0.06      # K19: a sigh began 1.46 s into its file, a meow 1.32: each was heard so long after the frame of its cause
def _from_onset(x):
    """The recording from just before it sounds (its first sample within 20 dB of its peak); a lead of LEAD_MOST_S or less stays."""
    on = int(np.argmax(np.abs(x) >= 0.1 * np.max(np.abs(x))))
    if on <= LEAD_MOST_S * _SR: return x
    y = np.array(x[on - int(LEAD_KEPT_S * _SR):]); k = int(0.005 * _SR); y[:k] *= np.linspace(0.0, 1.0, k); return y

@functools.lru_cache(maxsize=None)
def _rec(name):
    """One of our recordings, its samples at _SR, peak 1; None = it is not there or cannot be read: that sound is left out (track says so)."""
    try:
        import soundfile as sf
        x, r = sf.read(os.path.join(RECORDED, f"{name}.ogg"), dtype="float64"); x = x if x.ndim == 1 else x.mean(1); return _peak(x if (library().get(name) or {}).get("place") else _from_onset(x)) if r == _SR and len(x) else None
    except Exception: return None

STROKE_WITHIN_S = 0.6      # an attack that comes later than this is no stroke of the recording but something that happens in it
def first_stroke(x, rate=_SR):
    """The second of a recording's first hard stroke: where its level first reaches half its loudest, out of something at most half as loud (or out of nothing), stepped back to the foot of that rise.
    Never the loudest place: in a long sound that comes late. 0 = it swells into that level or reaches it after STROKE_WITHIN_S: it has no stroke and is placed by its start."""
    w = max(1, int(0.004 * rate)); top = float(np.max(np.abs(x))) if len(x) else 0.0
    env = np.array([np.abs(x[i:i + w]).max() for i in range(0, min(len(x), int((STROKE_WITHIN_S + 0.1) * rate)), w)])
    i = next((k for k in range(len(env)) if env[k] >= 0.5 * top > 0), None)
    if i is None or i * w > STROKE_WITHIN_S * rate or (i >= 5 and env[i - 5:i].min() > 0.5 * env[i]): return 0.0
    j = i
    while j > 0 and i - j < 3 and env[j - 1] >= 0.2 * top: j -= 1
    return j * w / rate


def stroke(name, x=None, pitch=0):
    """A recording's first hard stroke, measured once and kept on its line of list.json ("stroke"); one without a line is measured from the samples that are laid (x, already pitched by `pitch`)."""
    kept = (library().get(str(name or "")) or {}).get("stroke")
    if kept is not None: return float(kept) / 2 ** (float(pitch or 0) / 12.0)
    x = _rec(str(name or "")) if x is None else x
    return 0.0 if x is None else first_stroke(x)


def _put(out, at, x, g=1.0):
    i = int(round(at * _SR)); e = min(len(out), i + len(x))
    if 0 <= i < e: out[i:e] += x[:e - i] * g


# ------------------------------------------------------------------ what is heard when: from the script and the voice's real times
def mood_at(st, k):
    """The mood of beat k (from 1): its own when it has one, else the main one, the second one from its turn on, the main one again from back_beat on."""
    m = st["mood"]; mine = st["beats"][k - 1].get("mood")
    return mine or (m["second"] if m["second"] and m["turn_beat"] <= k and not (m.get("back_beat") and k >= m["back_beat"]) else m["main"])

MUSIC_TRIES = {4: "turn", 5: "first beat", 6: "turn"}      # 24 Dec 2026: nobody has counted whether a film is better with its music from the first second or from the turn: our first films try both, each says so on its row; not film 2 (FLOAT: the spoon that falls silent is its answer) and not film 3 (SHOES was heard and taken as it is)
def music_try(n, st): return "" if st.get("directed") else MUSIC_TRIES.get(n, "")      # a directed paper places its music itself and wins over a try

def _on(st): return next((k for k, b in enumerate(st["beats"], 1) if b["sound"]["music"] != "out"), 0)      # the beat in which its paper lets the music begin, 0 = never

def music_at(st, k):
    """What the music does in beat k: as the paper says, but in a film that tries where it begins (its field music_from): from the first beat, or not before the turn."""
    how, on, own = st.get("music_from"), _on(st), st["beats"][k - 1]["sound"]["music"]
    if how == "first beat" and (not on or k < on): return "bed"
    return "out" if how == "turn" and on == 1 and k < (st["mood"]["turn_beat"] or max(2, round(0.6 * len(st["beats"])))) else own

def _beats(st, clock):
    """[(k, beat, start, end, [its shots' clock])] - the clock is one {beat, start, end} a shot, in the film's order."""
    out = []
    for k, b in enumerate(st["beats"], 1):
        own = [c for c in clock if c["beat"] == k]; out.append((k, b, float(own[0]["start"]), float(own[-1]["end"]), own))
    return out

def _hearts(bs):
    """[(time, how loud 0..1, beat)] of every heartbeat, on frames: the rate slides from the beat's first number to its second; a heart that goes on from the beat before keeps its step."""
    out, last = [], None
    for k, b, a, e, own in bs:
        s = b["sound"]
        if not s["heart"]: last = None; continue
        r0, r1 = s["heart"]; rate = lambda t: r0 + (r1 - r0) * min(1.0, max(0.0, (t - a) / max(0.1, e - a))); loud = HEART_IN if s["inside_of"] else HEART_OUT
        t = last + 60.0 / r0 if last is not None else a + 0.1
        while t < a - 1e-6: t += 60.0 / r0
        mine = []
        while t < e - 0.05: mine.append(t); last = t; t += 60.0 / rate(t)
        gap = next((float(own[s["silence"] - 1]["start"]) for _ in (0,) if s["silence"]), a + JOINED_AT * (e - a))
        if s["event"] == "miss" and mine: mine.remove(min(mine, key=lambda x: abs(x - gap)))
        for t in mine:
            p = (t - a) / max(0.1, e - a); g = loud * (1 - (1 - AWAY_LEAST) * p if s["event"] == "away" else 1.0); out.append((frame(t), g, k))
            if s["event"] in ("join", "apart"):
                d = TWO_HEARTS * (1.0 if s["event"] == "apart" else max(0.0, 1 - p / JOINED_AT)) * 60.0 / rate(t)
                if frame(t + d) < e: out.append((frame(t + d), g * 0.8, k))      # 0 apart = the same frame: one beat, louder
    return out

def score(st, clock, total):
    """All that is heard, as times: {hearts, pulses, inside, silences, rooms, music, hits, backwards, dead, shut, breaths}: a sound played backwards ENDS on its frame; dead = where the place is cut off; shut = from there to where it is back: no music plays in it (L24), the body goes on. The one place that reads the script's sound column."""
    bs = _beats(st, clock); total = float(total); out = {"hearts": _hearts(bs), "inside": [], "silences": [], "rooms": [], "music": [], "hits": [], "backwards": [], "dead": [], "breaths": [], "total": total}; marks = []
    for k, b, a, e, own in bs:
        s = b["sound"]
        if s["inside_of"]: out["inside"].append((a, e))
        if s["silence"]: t = float(own[s["silence"] - 1]["start"]); out["silences"].append((max(0.0, t - SILENCE_S), t))
        if s["room"] and not s["inside_of"]:
            r = out["rooms"]; early = a - EARLY_S if k > 1 else 0.0
            if r and r[-1][2] == s["room"] and abs(r[-1][1] - a) < 1e-6: r[-1] = (r[-1][0], e, s["room"])
            else: r.append((max(0.0, early), e, s["room"]))
        m = (a, e, mood_at(st, k), music_at(st, k)); q = out["music"]
        if q and q[-1][2:] == m[2:] and m[3] != "out": q[-1] = (q[-1][0], e, m[2], m[3])
        else: q.append(m)
        for h in s["hits"]:
            c = own[h["shot"] - 1]; planned = b["shots"][h["shot"] - 1]["seconds"]; real = float(c["end"]) - float(c["start"])
            (marks if h["what"] in (STOP, GO) else out["backwards" if h.get("backwards") else "hits"]).append((frame(float(c["start"]) + min(real - 0.05, h["at"] * real / max(0.1, planned))), recording(h["what"], st.get("id") or "")))
        if s["breath"]:
            rate = (s["heart"] or [72, 72]); t = a + 0.5
            while t < e - 0.6: p = (t - a) / max(0.1, e - a); out["breaths"].append((round(t, 3), 0.5 + 0.5 * p)); t += 60.0 / (rate[0] + (rate[1] - rate[0]) * p) * 3.5
    for t, what in marks:
        if what == STOP and not (out["dead"] and out["dead"][-1][1] == total): out["dead"].append((t, total))
        if what == GO and out["dead"]: out["dead"][-1] = (out["dead"][-1][0], min(t, out["dead"][-1][1]))
    out["shut"] = [(a, b) for a, b in out["dead"] if b < total - 1e-6]      # from a stop to its go
    first = next((r[2] for r in out["rooms"] if r[0] == 0.0), "")
    if first and (not out["rooms"] or out["rooms"][-1][2] != first): out["rooms"].append((max(0.0, total - EARLY_S), total, first))      # the end runs back into second 0
    out["pulses"] = sorted({t for t, _g, k in out["hearts"] if st["beats"][k - 1]["sound"]["inside_of"] and not any(a - 1e-6 <= t < e - 1e-6 for a, e in out["silences"])})
    return out


# ------------------------------------------------------------------ the sounds themselves
def room_kind(words):
    from whatifs import breath as BR
    new = BR.new_sound(); return next(k for rx, k in ROOMS if re.search(rx if new else rx.replace("wind(?!ow)", "wind"), str(words or "").lower()))

PLACE = {"talk": "cafe", "wind": "high_wind", "water": "river", "hum": "office"}      # a kind of room whose recording has another name than the kind
def place(words):
    """Which recorded place a room's words mean: the one whose whole name stands in them (the longest name first), else the one of their kind; it may not be there."""
    w = str(words or "").lower().replace("car park", "street"); said = set(re.findall(r"[a-z]+", w)); kind = PLACE.get(room_kind(w), room_kind(w))
    mine = [n for n, x in library().items() if x.get("place") and set(n.split("_")) <= said]; most = max((n.count("_") for n in mine), default=0); mine = [n for n in mine if n.count("_") == most]
    return kind if kind in mine or not mine else mine[0]

def _tame(c):
    """A recording with its loudest knocks turned down: a 10 ms peak more than 9 dB over the recording's own median peak is brought to that, sample by sample (the gain never rises inside a loud block)."""
    w = int(0.01 * _SR); m = len(c) // w
    if m < 3: return c
    peaks = np.max(np.abs(np.asarray(c)[:m * w].reshape(m, w)), axis=1); med = float(np.median(peaks))
    if med <= 1e-12: return c
    g = np.minimum(1.0, (med * 10 ** (9 / 20)) / np.maximum(peaks, 1e-12))
    g = np.minimum(g, np.minimum(np.roll(g, 1), np.roll(g, -1))); g[0] = min(g[0], g[1]); g[-1] = min(g[-1], g[-2])
    return c * np.interp(np.arange(len(c)), (np.arange(m) + 0.5) * w, g)

def room(words, n, rng):
    """The place as one hears it, n samples, the level of the music (shortab.BED_RMS). Shorter than its recording: the recording from a random place, as before. Longer: pieces of 2.5..5 s from random places joined with equal-power crossfades of 0.4 s (never the same piece twice running), its loudest knocks tamed (_tame), so no clatter comes round again. None = we have none of it."""
    from whatifs.shortab import BED_RMS
    c = _rec(place(words))
    if c is None: return None
    if n <= len(c): return _rms(np.resize(np.roll(c, -int(rng.integers(len(c)))), n), BED_RMS)
    c = _tame(c); fade = int(0.4 * _SR); out = np.zeros(n); filled = 0; prev = None
    while filled < n:
        plen = max(1, min(int(rng.uniform(2.5, 5.0) * _SR), len(c))); start = 0
        for _try in range(20):
            start = int(rng.integers(0, len(c) - plen + 1)) if len(c) > plen else 0
            if prev is None or (start, plen) != prev: break
        prev = (start, plen); piece = c[start:start + plen]
        if not filled:
            m = min(len(piece), n); out[:m] = piece[:m]; filled = m; continue
        at = filled - fade; m = min(len(piece), n - at)
        if m <= 0: break
        k = min(fade, m)
        if k > 0:
            w = np.linspace(0, np.pi / 2, k); out[at:at + k] = out[at:at + k] * np.cos(w) + piece[:k] * np.sin(w)
        if m > k: out[at + k:at + m] = piece[k:m]
        filled = at + m
    return _rms(out, BED_RMS)

@functools.lru_cache(maxsize=512)
def _note(m, sec, kind):
    """One note: pluck (a string under a finger), keys (a piano), box (a music box), glass, low (a bass), drum. The strings, the piano and the box are the hand-made film's own (its mix.py)."""
    n = int(sec * _SR); t = np.arange(n) / _SR; f = _hz(m); on = np.minimum(1.0, t / 0.004); off = np.minimum(1.0, (n - np.arange(n)) / (0.05 * _SR))
    if kind == "pluck":                                         # Karplus and Strong: a short noise that runs round and loses its edge
        p = int(_SR / f); r = _rng(m, "string").uniform(-1, 1, p); k = max(int(0.45 * p / 6), 1); r = np.convolve(np.r_[r, r], np.ones(k) / k, "same")[:p]; y = np.zeros(n + p); y[:p] = r - r.mean(); g = 0.5 ** (p / _SR / (sec * 0.22))
        for i in range(p, n + p, p): e = min(i + p, n + p); q = y[i - p:i]; y[i:e] = (g * (0.55 * q + 0.45 * np.r_[q[-1], q[:-1]]))[:e - i]
        x = np.interp(np.arange(n) * (f * p / _SR), np.arange(n), y[:n] * off); X = np.fft.rfft(x); h = np.fft.rfftfreq(n, 1 / _SR)
        return _peak(np.fft.irfft(X / np.sqrt(1 + (0.7 * f / np.maximum(h, 1e-3)) ** 6) / np.sqrt(1 + (h / 5200) ** 8), n))
    if kind in ("keys", "box"):
        parts, up, die = (((1, 1), (2, .42), (3, .20), (4, .11), (5, .06), (6, .03)), .006, 1.15) if kind == "keys" else (((1, 1), (3.0, .22), (5.4, .10)), .002, .75)
        return 0.6 * off * np.minimum(1.0, t / up) * sum(g * np.sin(2 * np.pi * f * h * np.sqrt(1 + .0003 * h * h) * t + h) * np.exp(-t / (die / (1 + .55 * (h - 1)))) for h, g in parts)
    if kind == "glass": return np.minimum(1.0, t / 0.05) * sum(w * np.sin(2 * np.pi * f * h * t) * np.exp(-t * d) for h, w, d in ((1, 1, 1.6), (2.76, 0.4, 2.4), (5.4, 0.15, 4)))
    if kind == "low": return on * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(4 * np.pi * f * t) + 0.35 * np.sin(8 * np.pi * f * t) * np.exp(-t * 6)) * np.exp(-t * 4)
    return np.sin(2 * np.pi * np.cumsum(52 + 60 * np.exp(-t * 22)) / _SR) * np.exp(-t * 6) + 0.25 * np.sin(2 * np.pi * 180 * t) * np.exp(-t * 20)

@functools.lru_cache(maxsize=32)
def _pad(notes, sec, up, down, bright=1700):
    """Bowed strings on `notes`: they grow in `up` seconds and leave in `down`, about peak 1 for a chord."""
    n = int(sec * _SR); t = np.arange(n) / _SR; x = np.zeros(n)
    for m in notes:
        for d in (-.07, .02, .08): f = _hz(m + d); ph = 2 * np.pi * f * t + .0025 * f / 5 * np.sin(2 * np.pi * 5 * t + m); x += sum(np.sin(h * ph + m * h) / h ** 1.3 * np.exp(-(_hz(m) * h / bright) ** 2) for h in range(1, 9))
    return x / len(notes) / 3 * np.minimum(1.0, t / up) * np.clip((sec - t) / down, 0.0, 1.0)

BEAT_S = 0.6                    # a playful bar's beat: the speed of a heart that likes somebody (100 a minute)
CHORDS = {"PLAYFUL": ((48, 60, 64, 67), (45, 60, 64, 69), (41, 60, 65, 69), (43, 59, 65, 67)), "TENDER": ((41, 57, 64, 69), (45, 57, 60, 64), (38, 57, 60, 65), (43, 55, 59, 65), (41, 57, 60, 64), (43, 55, 59, 62))}
SONG = (76, None, 79, 76, 72, None, None, 74, None, 77, 76, 74, 71, None, 74, None)

PIECES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "story", "music")      # pieces of music a film may be laid on (list.json: name, file, moods, maker, from, licence, sha256); 48 kHz, longer than a film
@functools.lru_cache(maxsize=None)
def pieces():
    """The pieces of music we have; none = every mood's music is made by code (tune)."""
    try:
        with open(os.path.join(PIECES, "list.json"), encoding="utf-8") as f: return json.load(f)["pieces"]
    except FileNotFoundError: return []

MUSIC_KIND = "music_played"      # row kind on tab Stories: remembers which piece each film played per mood so consecutive films do not repeat

def _music_store():
    """The store (tab Stories) when reachable, else None (behave as before)."""
    try:
        from whatifs import core
        return core.store()
    except Exception:
        return None

def _music_history(mood, own=""):
    """({film_name: its first piece}, [piece_names oldest->newest, without those of film `own`: drawn again it ranks them as the first time]) for this mood from tab Stories; ({}, []) when there is no store."""
    st = _music_store()
    if st is None:
        return {}, []
    try:
        rows = [r for r in st.rows("Stories") if str(r.get("kind") or "") == MUSIC_KIND]
    except Exception:
        return {}, []
    by_film, recent = {}, []
    for r in rows:
        if str(r.get("well") or "") != mood:
            continue
        pname, mark = str(r.get("note") or "").strip(), len(recent)
        fid = ""
        try:
            d = json.loads(r.get("json") or "{}")
            if isinstance(d, dict):
                fid = str(d.get("name") or "")
                pname = pname or str(d.get("piece") or "").strip()
                parts = d.get("pieces")
                if isinstance(parts, list) and parts:
                    recent.extend(str(p) for p in parts if p)
                elif pname:
                    recent.append(pname)
            elif pname:
                recent.append(pname)
        except (TypeError, ValueError):
            if pname:
                recent.append(pname)
        if not fid:
            rid = str(r.get("id") or "")
            fid = rid.split("|", 1)[0] if "|" in rid else rid
        if fid and pname and fid not in by_film:
            by_film[fid] = pname
        if own and fid == own:
            del recent[mark:]
    return by_film, recent

GREAT = ("epic_endgame_choir", "epic_boss_battle")      # RULES 39: the two pieces the biggest deed of a film may take, the best first

def deed_piece(name, readable=lambda x: True):
    """RULES 39: the great piece (its row of the list) for the biggest deed of film `name`: the one it had before, else the one this
    channel heard less lately; None = neither is on the shelf."""
    shelf = {x.get("name"): x for x in pieces() if x.get("name") in GREAT and readable(x)}
    if not shelf:
        return None
    fid = str(name or "").strip()
    st = _music_store()
    try:
        mine = next((str(r.get("note")) for r in st.rows("Stories") if str(r.get("kind") or "") == MUSIC_KIND and str(r.get("id") or "").startswith(f"{fid}|deed|")), "") if st and fid else ""
    except Exception:
        mine = ""
    if mine in shelf:
        return shelf[mine]
    last_at = {p: i for i, p in enumerate(_music_history("EPIC", fid)[1])}
    return shelf[min((n for n in GREAT if n in shelf), key=lambda n: last_at.get(n, -1))]

def remember(name, mood, piece_name, deed=False):
    """Record in tab Stories that film `name` played `piece_name` for `mood` (deed: as its biggest deed's piece), once a piece. The first one stays the film's own (old film redrawn)."""
    fid, pname = str(name or "").strip(), str(piece_name or "").strip()
    if not fid or not pname or pname == "tune":
        return
    st = _music_store()
    if st is None:
        return
    try:
        from whatifs.core import iso
        rid = f"{fid}|deed|{pname}" if deed else f"{fid}|{mood}|{pname}"
        rows = st.rows("Stories")
        existing = next((r for r in rows if str(r.get("kind") or "") == MUSIC_KIND and str(r.get("id") or "") == rid), None)
        if existing is not None:
            return
        st.append("Stories", [{
            "ts": iso(),
            "kind": MUSIC_KIND,
            "id": rid,
            "well": mood,
            "note": pname,
            "json": json.dumps({"name": fid, "mood": mood, "piece": pname}, separators=(",", ":")),
        }])
    except Exception:
        return

def _choices(mood, name, story=""):
    mine = [x for x in pieces() if mood in x["moods"]]
    if not mine:
        return []
    k = int(_rng(name, mood, "piece").integers(len(mine)))
    order = mine[k:] + mine[:k]
    by_film, recent = _music_history(mood, str(name or "").strip())
    kept = by_film.get(str(name or "").strip()) if name else None
    if not recent and not kept:
        return sorted(order, key=lambda x: story not in x.get("stories", ()))
    last_at = {p: i for i, p in enumerate(recent)}
    def _rank(x):
        pn = x.get("name")
        is_kept = 0 if (kept and pn == kept) else 1
        is_story = 0 if (story and story in x.get("stories", ())) else 1
        return (is_kept, is_story, last_at.get(pn, -1))
    return sorted(order, key=_rank)

def choice(mood, name, story=""):
    """The piece piece() plays, as the list tells of it (maker, from, licence); None = made by code."""
    return next(iter(_choices(mood, name, story)), None)

def piece(mood, n, name, story=""):
    """The first n samples of a piece of this mood that lasts so long, the film's `name` picks which (the same film, the same piece), one that names this story first; None = we have none: tune() makes it."""
    import soundfile as sf
    for x in _choices(mood, name, story):
        try: y, r = sf.read(os.path.join(PIECES, x["file"]), dtype="float64", frames=n)
        except Exception as e: from whatifs.core import log, scrub; log(f"the piece of music {x['name']} could not be read ({scrub(e)[:80]})", "WARN"); continue
        if r == _SR and len(y) >= n:
            remember(name, mood, x["name"])
            return y if y.ndim == 1 else y.mean(1)
    return None

def tune(mood, n, rng):
    """The mood's music by code (MOODS.md), n samples at shortab.BED_RMS: PLAYFUL plucked strings and finger clicks, EPIC a low drum and voices that grow, TENDER one
    piano with a music box, MYSTERY a pulse and a glass tone. No vocals with words, no held noise over the voice."""
    from whatifs.shortab import BED_RMS
    x = np.zeros(n); root = ROOTS[mood]; sec = n / _SR
    if mood == "PLAYFUL":
        click = _rec("snap")
        for b in range(int(sec / BEAT_S) + 1):
            c = CHORDS[mood][(b // 4) % 4]; t = b * BEAT_S; tone = SONG[b % 16]
            if b % 2 == 0: _put(x, t, _note(c[0] - (0 if b % 4 == 0 or c[0] <= 45 else 5), 0.55, "pluck"), 1.26)
            else:
                for i, m in enumerate(c[1:]): _put(x, t + 0.006 * i, _note(m, 0.3, "pluck"), 0.63)
                if click is not None: _put(x, t, click, 0.35)
            if tone: _put(x, t, _note(tone, 0.45, "pluck"), 0.89); _put(x, t, _note(tone, 0.9, "box"), 0.32)
    elif mood == "EPIC":
        q = 60 / 84; prog = ((0, 7, 12, 15), (-4, 3, 8, 12), (3, 10, 15, 19), (-2, 5, 10, 14)); bar = 4 * q
        for i in range(int(sec / q) + 1): _put(x, i * q, _note(0, 0.7, "drum"), 1.6 if i % 4 == 0 else 0.8 if i % 4 == 2 else 0.35)
        for b in range(int(sec / bar) + 1): _put(x, b * bar, _pad(tuple(root + s for s in prog[b % 4]), bar + 0.3, 0.25, 0.4, 2400), 1.2 + 1.8 * min(1.0, b * bar / max(sec, 1.0)))
    elif mood == "TENDER":
        bar = 2.4
        for b in range(int(sec / bar) + 1):
            c = CHORDS[mood][b % 6]
            for j, m in enumerate(c): _put(x, b * bar + 0.03 * j, _note(m, bar + 1.2, "keys"), 1.0 if j == 0 else 0.7)
            for j, m in enumerate((c[-1] + 12, c[-2] + 12)): _put(x, b * bar + (1 + j) * bar / 3, _note(m, 2.2, "box"), 0.7)
    else:
        q = 60 / 72; bell = (12, 15, 19, 14)
        for i in range(int(sec / q) + 1):
            _put(x, i * q, _note(root - 12 + (0 if (i // 8) % 2 == 0 else -4), 0.7, "low"), 0.9 if i % 2 == 0 else 0.5)
            if i % 4 == 2: _put(x, i * q, _note(root + bell[(i // 4) % 4], 2.4, "glass"), 0.5)
    return _rms(x, BED_RMS)

def heart_tune(times, mood, n):
    """The music while we are inside a body: a low note under every heartbeat, from the third one a plucked note, from the sixth its octave - layer by layer, louder to the top."""
    x = np.zeros(n); root = ROOTS[mood]; minor = mood != "PLAYFUL"; steps = (0, 3 if minor else 4, 7, 12, 7, 15 if minor else 16, 12, 7)
    for i, t in enumerate(times):
        g = 0.55 + 0.45 * i / max(1, len(times) - 1); _put(x, t, _note(root - 12 + (0, 0, -4 if minor else -3, -5)[(i // 4) % 4], 0.8, "low"), 0.16 * g)
        if i >= 2: _put(x, t, _note(root + steps[i % 8], 0.9, "pluck" if mood in ("PLAYFUL", "EPIC") else "keys"), 0.16 * g)
        if i >= 5: _put(x, t, _note(root + 12 + steps[(i + 2) % 8], 0.7, "glass" if mood == "MYSTERY" else "pluck"), 0.08 * g)
    return x

def two(event, mood, sec):
    """What the strings say when two hearts meet or part, `sec` seconds: `join` opens into the major and grows, `apart` and `away` bend into the minor and stay; None for the rest."""
    if event not in ("join", "apart", "away") or sec < 1.0: return None
    root = ROOTS[mood]; return _pad(tuple(root + s for s in ((-7, 0, 5, 9, 17) if event == "join" else (-3, 0, 4, 9))), sec, min(1.2, 0.6 * sec), min(0.7, 0.3 * sec), 2400 if event == "join" else 1300)


# ------------------------------------------------------------------ from where a line is heard
WHERE = {"far": (0.55, 320.0, 3200.0, 0.45, 0.5), "unseen": (0.95, 90.0, 4600.0, 0.12, 0.2)}      # how loud, the pitches that are left of it, how long the place answers and how strongly (an ear has not judged it yet)

def heard(x, sr, how):
    """A spoken line as it sounds from there: softer, without its edges, and with what the place throws back, so that it is wider and rings on after its last word. "" = as it was spoken."""
    if not how or not len(x): return x
    g, lo, hi, sec, wet = WHERE[how]; m = int(sec * sr); n = len(x) + m; X = np.fft.rfft(np.asarray(x, np.float64), 2 * n); f = np.fft.rfftfreq(2 * n, 1 / sr); X *= g / np.sqrt(1 + (lo / np.maximum(f, 1.0)) ** 4) / np.sqrt(1 + (f / hi) ** 8)
    t = np.arange(m) / sr; r = _rng(how, "place").standard_normal(m) * np.exp(-6.9 * t / sec) * (t > 0.011); r *= wet / np.sqrt(np.sum(r ** 2)); return np.fft.irfft(X * (1 + np.fft.rfft(r, 2 * n)), 2 * n)[:n].astype(np.asarray(x).dtype)


# ------------------------------------------------------------------ all of it as one track
def _gate(n, spans, up, down):
    """1 inside the spans, 0 outside: opened in `up` seconds, closed in `down` seconds (both inside the neighbour's time, never inside the span)."""
    t = np.arange(n) / _SR; g = np.zeros(n)
    for a, b in spans: g = np.maximum(g, np.interp(t, [a - up, a, b, b + down], [0.0, 1.0, 1.0, 0.0]))
    return g

def curve(sc, n):
    """How much of the clips' own sounds is heard, sample by sample: none from inside a body and none in a silence."""
    g = 1.0 - _gate(n, sc["inside"], 0.0, ROOM_OUT_S); t = np.arange(n) / _SR
    for a, _b in sc["inside"]: m = (t >= a) & (t < a + ROOM_OUT_S); g[m] = np.maximum(g[m], 1 - (t[m] - a) / ROOM_OUT_S)
    return np.clip(g, 0, 1) * hush(sc, n)

def hush(sc, n):
    """0 in every silence, 1 elsewhere, 8 ms at its edges."""
    return 1.0 - _gate(n, [(a + 0.008, b - 0.008) for a, b in sc["silences"]], 0.008, 0.008)

def closed(sc, units):
    """[(from, to)] inside a stop and its go in which nothing is ordered to be heard: no line, no sound of its own, no heart and no breath. There it has to be as silent as in a silence (storyrun.heard)."""
    busy = sorted([(float(u["start"]), float(u["end"]) + 0.1) for u in units] + [(t - 0.05, t + 1.5) for t, _w in sc.get("hits", []) + sc.get("backwards", [])] + [(t - 0.05, t + 0.6) for t, *_x in sc.get("hearts", [])] + [(t - 0.05, t + 1.6) for t, _g in sc.get("breaths", [])]); out = []
    for a, b in sc.get("shut", []):
        for p, q in busy + [(b, b)]:
            if q <= a: continue
            if p > a: out.append((a, min(p, b)))
            a = max(a, q)
            if a >= b: break
    return out

def under(voice, n):
    """The music's gain under the voice: DUCK_DB lower while somebody speaks, back up within about half a second. voice = the file of the voices, or None (nobody speaks)."""
    if not voice: return np.ones(n)
    import soundfile as sf
    v, r = sf.read(voice, dtype="float64"); v = v if v.ndim == 1 else v.mean(1); blk = _SR // 1000; k = max(1, r // 1000); m = len(v) // k
    if not m: return np.ones(n)
    p = np.sqrt((v[:m * k].reshape(m, k) ** 2).mean(1)); p = p / (float(np.sqrt(np.mean(p[p > 0.05 * p.max()] ** 2))) + 1e-9) if p.max() > 0 else p      # 1 = the speaking level
    e = np.empty(m); at, u, d = 0.0, float(np.exp(-1 / 6.0)), float(np.exp(-1 / 260.0))
    for i in range(m): c = u if p[i] > at else d; at = c * at + (1 - c) * p[i]; e[i] = at
    down = np.clip((20 * np.log10(e + 1e-6) + 28.5) / 14.0, 0.0, 1.0); return np.interp(np.arange(n), (np.arange(m) + 0.5) * blk, 10 ** (-down * DUCK_DB / 20.0), right=1.0)

HOLE_S, HOLE_DB = 0.6, -29.0    # so long nothing may be heard but in a silence of the story; softer than this beside the music is nothing (-50 dBFS in the finished film)
def _holes(out, voice, sc, n):
    """[(from, to)] in which nothing at all is heard though the story orders no silence there (25 Dec 2026: the first finished film was dead from 32.2 to 33.9 s): longer than HOLE_S, the half second after a place was cut dead left out.
    Where its paper says both when all stops and when it goes on, the silence between them is ordered."""
    import soundfile as sf
    from whatifs.shortab import BED_RMS
    w = _SR // 50; m = n // w; loud = lambda x, r: np.sqrt((x[:len(x) // (r // 50) * (r // 50)].reshape(-1, r // 50) ** 2).mean(1)); e = loud(out[:m * w], _SR)
    if voice:
        v, r = sf.read(voice, dtype="float64"); v = loud(v if v.ndim == 1 else v.mean(1), r)[:m]; top = v[v > 0.05 * v.max()] if len(v) and v.max() > 0 else []
        if len(top): e[:len(v)] = np.maximum(e[:len(v)], v * BED_RMS * 10 ** (UNDER_DB / 20) / float(np.sqrt(np.mean(top ** 2))))
    dead = e < BED_RMS * 10 ** (HOLE_DB / 20); t = np.arange(m) / 50.0; found = []; k = 0
    for a, b in sc["inside"]: dead[(t >= a) & (t < b)] = False      # inside a body only the body is heard
    for a, b in sc["dead"]:
        if b < sc["total"] - 1e-6: dead[(t >= a) & (t < b)] = False
    while k < m:
        j = k
        while j < m and dead[j]: j += 1
        if j - k > HOLE_S * 50: found.append((max([k / 50] + [a + SILENCE_S for a, _b in sc["dead"] if k / 50 <= a + 0.02 < j / 50]), j / 50))
        k = max(j, k + 1)
    return [(a, b) for a, b in found if b - a > 0.05]

def track(st, clock, total, seed, path, keep=None, music=None, voice=None):
    """THE STORY'S SOUND UNDER ITS VOICES, written to `path` (mono as stereo, on the scale shortab.mix expects: the music at shortab.BED_RMS where nobody speaks). `keep` = 0
    where a clip's own sound takes the room's place (clipsound.keep); `music(mood, n)` = the mood's bought music or None; `voice` = the voices' file: music, room, heart and
    hits go down under its words. What we have no recording of is left out, never made ("left_out"). Returns {path, kind, score, curve, left_out}: the curve goes with the clips' own sounds, score["pulses"] to the picture that swells with the heart."""
    import soundfile as sf
    from whatifs.shortab import BED_RMS
    sc = score(st, clock, total); n = max(2, int(float(total) * _SR)); rng = _rng(seed, "story"); out = np.zeros(n); mus = np.zeros(n); low = under(voice, n); none = set(); live = 1.0 - _gate(n, sc["dead"], 0.003, 0.003)
    alone = ROOM_UNDER + (ALONE - ROOM_UNDER) * _gate(n, [(a, b) for a, b, _m, how in sc["music"] if how == "out"], 0.02, 0.25)
    for a, b, words in sc["rooms"]:
        i0, i1 = int(a * _SR), min(n, int((b + ROOM_OUT_S) * _SR))
        if i1 - i0 < 100: continue
        x = room(words, i1 - i0, rng)
        if x is None: none.add(place(words)); continue
        x = x * live[i0:i1] * alone[i0:i1] * _gate(i1 - i0, [(EARLY_S * 0.75 if a > 0 else 0.0, b - a)], EARLY_S * 0.75, ROOM_OUT_S); out[i0:i1] += x * (np.asarray(keep[i0:i1]) if keep is not None and len(keep) >= i1 else 1.0)
    beds, since = {}, {}; on = _on(st); own = next((int(a * _SR) for k, _b, a, _e, _o in _beats(st, clock) if k == on), n) if st.get("music_from") == "first beat" else 0; cut = 1.0 - _gate(n, sc["shut"], 0.003, 0.003); cut[:own] = np.minimum(cut[:own], live[:own])      # music stops dead with the place; what begins before its paper says does so to its own first beat
    for a, b, mood, how in sc["music"]:
        if how == "out": continue
        i0, i1 = int(a * _SR), min(n, int((b + 0.25) * _SR))
        if how == "heart": x = heart_tune([t for t in sc["pulses"] if a - 1e-6 <= t < b], mood, n); out += x; mus += x; continue
        if mood not in beds: got = music(mood, n) if music else None; since[mood] = i0 if got is not None and len(got) >= n else 0; beds[mood] = _rms(np.asarray(got[:n], np.float64), BED_RMS) if got is not None and len(got) >= n else tune(mood, n, rng)
        x = beds[mood][i0 - since[mood]:i1 - since[mood]] * cut[i0:i1] * _gate(i1 - i0, [(0.02 if a > 0 else 0.0, b - a)], 0.02, 0.25); out[i0:i1] += x; mus[i0:i1] += x
    for k, b, a, e, _own in _beats(st, clock):
        x = two(b["sound"]["event"], mood_at(st, k), e - a - 0.1)
        if x is not None: c = cut[int(round(a * _SR)):][:len(x)]; x = x[:len(c)] * c; _put(out, a, x, 0.33); _put(mus, a, x, 0.33)
    out = out * low; body = np.zeros(n)
    for t, what, g in [(t, "heart", g) for t, g, _k in sc["hearts"]] + [(t, "breath", BREATH_PEAK * g) for t, g in sc["breaths"]] + [(t, what, HIT_PEAK) for t, what in sc["hits"]] + [(t, "<" + what, HIT_PEAK) for t, what in sc["backwards"]]:
        x = _rec(what.lstrip("<"))
        if x is None: none.add(what.lstrip("<")); continue
        if what[0] == "<": x = x[::-1][-max(1, int(t * _SR)):]; t -= len(x) / _SR
        end = next((a for a, _b in sc["dead"] if a > t + 1e-6), None) if what not in BODY else None      # what still sounds when all is cut dead ends there
        if end is not None and int((end - t) * _SR) < len(x): x = x[:max(1, int((end - t) * _SR))]; x = x * _gate(len(x), [(0.0, len(x) / _SR - 0.003)], 0.003, 0.003)
        gone = next((float(c["end"]) for c in clock if float(c["end"]) > t + TAIL_NEAR_S), float(total)) if what not in BODY and what[0] != "<" else t; i, j = int((gone - t) * _SR), int(gone * _SR)
        if 0 < i < len(x) and j < n and low[j:j + len(x) - i].min() < 0.9: x = x * np.interp(np.arange(len(x)) / _SR, [i / _SR, i / _SR + TAIL_S], [1.0, TAIL_LEFT])
        _put(body, t, x, g * library().get(what.lstrip("<"), {}).get("level", 1.0))
    if none: from whatifs.core import log; log(f"a story's sound: no recording of {', '.join(sorted(none))}: left out", "WARN")
    out += body * (1.0 - (1.0 - low) * DUCK_HITS)
    for a, b in _holes(out * hush(sc, n), voice, sc, n):      # the place is heard there, softly: the one before it, else the first one
        words = next((r[2] for r in reversed(sc["rooms"]) if r[0] <= a), sc["rooms"][0][2] if sc["rooms"] else ""); i0, i1 = int(a * _SR), min(n, int((b + 0.1) * _SR)); x = room(words, i1 - i0, rng) if words else None
        if x is not None: out[i0:i1] += x * ROOM_UNDER * _gate(i1 - i0, [(0.1, b - a)], 0.1, 0.1)
    mus *= low; ramp = max(1, int(0.004 * _SR)); only = os.path.splitext(path)[0] + "_music.wav"
    for x in (out, mus): x *= hush(sc, n); x[:ramp] *= np.linspace(0, 1, ramp)
    sf.write(path, np.stack([out, out], 1).astype(np.float32), _SR, subtype="FLOAT"); sf.write(only, mus.astype(np.float32), _SR, subtype="FLOAT")
    return {"path": path, "music": only, "kind": "story", "score": sc, "curve": curve(sc, n), "left_out": sorted(none)}

def tracks(t, snd, wd, g=None):
    """The film's sound as three files in `wd`, for its archive (ladder.keep): sound_voice, sound_music and sound_effects.flac, each as loud as it stands in the mix `snd` (before the film's last loudness); together they are that mix. g = what a drowned line made softer (softer). A film is never lost for them."""
    import soundfile as sf
    from whatifs.shortab import stem_paths
    try:
        bed, voice = (sf.read(stem_paths(snd)[k], dtype="float64")[0] for k in ("bed", "voice")); g = 1.0 if g is None else g; x = sf.read(t["path"], dtype="float64")[0][:, 0] * g
        mus = sf.read(t["music"], dtype="float64")[0] * g * float(np.dot(x, bed) / max(1e-12, np.dot(x, x)))
        for name, y in (("voice", voice), ("music", mus), ("effects", bed - mus)): sf.write(os.path.join(wd, f"sound_{name}.flac"), y, _SR, subtype="PCM_24")
    except Exception as e:
        from whatifs.core import log; log(f"the film's voices, music and effects were not kept as files of their own ({str(e)[:120]})", "WARN")

def db(x, r, a, b):
    """How loud a sound is from a to b, in dB."""
    y = x[int(a * r):int(b * r)]; return 20 * np.log10(np.sqrt(np.mean(y ** 2)) + 1e-9) if len(y) else -180.0

def over(v, r1, bed, r2, units):
    """[(how many dB the line stands over what lies under it, its words)] of every spoken line."""
    return [(db(v, r1, u["start"], u["end"]) - db(bed, r2, u["start"], u["end"]), u["text"]) for u in units]

def softer(snd, units):
    """A DROWNED LINE COSTS NO FILM (24 Dec 2026). (what lies under the voices, sample by sample: 1 = as it was; the lines it goes down for; the file of the mix that has it so) of a fresh mix, from its stems; (None, [], "") when
    every line is heard. Everything under such a line goes down together, in that line and its edges only; an edge never reaches into another line."""
    import soundfile as sf
    from whatifs.shortab import stem_paths
    st = stem_paths(snd); (v, r), (b, rb) = sf.read(st["voice"], dtype="float64"), sf.read(st["bed"], dtype="float64"); g, said = np.ones(len(b)), []
    for u, (d, text) in zip(units, over(v, r, b, rb, units)):
        if d >= 0: continue
        a, e = float(u["start"]), float(u["end"]); up = min([OVER_EDGE_S] + [a - x["end"] for x in units if x["end"] <= a and x is not u]); down = min([OVER_EDGE_S] + [x["start"] - e for x in units if x["start"] >= e and x is not u])
        g = np.minimum(g, 1.0 - (1.0 - 10 ** (-min(OVER_MOST_DB, OVER_DB - d) / 20.0)) * _gate(len(b), [(a, e)], max(0.004, up), max(0.004, down))); said.append(text)
    if not said: return None, [], ""
    twin = os.path.splitext(snd)[0] + "_soft.wav"; sf.write(twin, (v + b * g).astype(np.float32), r, subtype="FLOAT"); return g, said, twin

def laid(snd, g, twin):
    """The softer places laid into the finished mix, and into its bed's stem: every sample outside them stays the very number it was."""
    import soundfile as sf
    from whatifs.shortab import stem_paths
    y, r = sf.read(snd, dtype="int16"); z = np.clip(np.round(sf.read(twin, dtype="float64")[0] * 32768), -32768, 32767).astype(np.int16); m = g < 1.0; y[m] = z[m, None]; sf.write(snd, y, r)
    bed = stem_paths(snd)["bed"]; b, r = sf.read(bed, dtype="float32"); b[m] *= g[m].astype(np.float32); sf.write(bed, b, r, subtype="FLOAT")

def loud(path, twin=""):
    """A story's finished mix brought to the Short's loudness, in place: one gain, and what stands over half of full scale is bent, not cut (a heart as loud as a voice would else keep the
    whole film quiet: MEASURED -17.3 LUFS with gain alone, 23 Dec 2026). shortab.master makes the last fraction. twin = a second mix (softer) that gets the very same gain and bend. Returns the loudness it came to, None = left as it was."""
    import soundfile as sf
    from whatifs.core import S
    from whatifs.shortab import loudness
    want = S("SHORT_LUFS", float); lu = loudness(path)[0] if want < 0 else None
    if lu is None or lu >= want: return lu
    y, r = sf.read(path, dtype="float64"); g = 1.0; bend = lambda z: np.where(np.abs(z) > 0.5, np.sign(z) * (0.5 + 0.35 * np.tanh((np.abs(z) - 0.5) / 0.35)), z)
    for _k in (0, 1, 2):
        g *= 10 ** (min(9.0, want - lu) / 20.0); z = bend(y * g); sf.write(path, z.astype(np.float32), r); lu = loudness(path)[0]
        if lu is None or want - lu < 0.3: break
    if twin: sf.write(twin, bend(sf.read(twin, dtype="float64")[0] * g).astype(np.float32), r, subtype="FLOAT")
    return lu

def plain_clock(st):
    """The story's own planned times, for a listen before there is a voice: one {beat, start, end} a shot."""
    out = []; t = 0.0
    for k, b in enumerate(st["beats"], 1):
        for x in b["shots"]: out.append({"beat": k, "start": round(t, 3), "end": round(t + x["seconds"], 3)}); t += x["seconds"]
    return out


def main(argv):
    """python -m whatifs.storysound <story id> <out.wav>: the sound of a story of the first list, without its voices (Rs 0)."""
    from whatifs import storyshort as ST
    st = next((x for x in ST.first_list() if x["id"] == argv[0]), None) if len(argv) == 2 else None
    if not st: raise SystemExit("python -m whatifs.storysound <" + " | ".join(x["id"] for x in ST.first_list()) + "> <out.wav>")
    ck = plain_clock(st); r = track(st, ck, ck[-1]["end"], st["id"], argv[1]); s = r["score"]
    print(f"{argv[1]}: {ck[-1]['end']:.1f} s, {len(s['hearts'])} heartbeats, {len(s['hits'])} hits, {len(s['silences'])} silences, rooms: {', '.join(dict.fromkeys(x[2] for x in s['rooms']))}")


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
