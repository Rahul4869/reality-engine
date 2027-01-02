"""THE STORY ROAD, its voices: the narrator and each figure in its own voice, each line in its tone, and the film's clock made from the words as they were really spoken. See docs/CURRENT/SYSTEM.md."""
# Called by shorts2.voice for a story only. The voice is eleven.ElevenBackend, as for every Short (its money doors, its cache, its word timings); new here: more than one speaker, the tones, and the clock. A shot
# lasts as long as the story planned it, or as long as its words need; nobody speaks in a silence; a line marked `spare` is left out when the film would run past its length.
from __future__ import annotations
import hashlib, json, os, re, shutil, subprocess, tempfile
import numpy as np
from whatifs.core import S, log, set_setting
from whatifs import storyshort as ST, storysound as SS, breath as BR
from whatifs.voice import SR

# A story's tone -> the seller's audio tag. ElevenLabs' v4 page (best practices, read 23 Dec 2026) names [whispers] [laughs] [curious] [excited] [exhales] [mischievously] and says that descriptions of
# a state work as well. A tone without a mark is said as the voice says it.
MARKS = {"quiet": "[quietly]", "whisper": "[whispers]", "low": "[quietly]", "calm": "[calmly]", "warm": "[warmly]", "soft": "[softly]", "smile": "[smiling]", "amused": "[amused]", "wicked": "[mischievously]", "laughing": "[laughs]",
         "quick": "[excited]", "surprised": "[surprised]", "breathless": "[breathless]", "rising": "[excited]", "breaking": "[tearful]", "stiff": "[nervously]",
         "friend": "[incredulous, like telling a friend]"}      # of three ways to say a joke's line this one was heard as funny; "in awe" made it solemn, and laughter ordered as a word brought a gasp (25 Dec 2026)
PLAIN = MARKS["calm"]
TOLD = {w: f"[{m}]" for w, m in (p.split(":") for p in ("urgent:urgent afraid:afraid scared:afraid stunned:stunned awed:awed dread:afraid troubled:troubled defiant:defiant delighted:delighted triumphant:triumphant sure:excited "
        "angry:defiant shout:excited warns:urgent teases:mischievously begs:tearful orders:urgent confesses:nervously dares:defiant calls-out:shouting").split())}      # K19: a long film's own words (telling.DIVIDE, the voice guide), each said with a tag already known: a new one waits to be heard
NO_FEELING = ("sing", "sings", "singing", "calm", "close", "none", "neutral", "normal", "empty")      # ... no feeling at all
OWN = {w: f"[{tag}]" for tag, words in (("tearful", "sad sorrow grief grieving crying cries sobbing hurt heartbroken broken begging pleading"), ("defiant", "furious rage angry fierce bitter annoyed cold demanding firm commanding"),
       ("excited", "excited happy joyful glad thrilled eager"), ("triumphant", "proud"), ("nervously", "nervous anxious worried uneasy hesitant shaky"), ("afraid", "terrified frightened fearful panicked"),
       ("urgent", "desperate hurried rushed"), ("mischievously", "mocks mocking teasing sly playful cheeky sarcastic smug"), ("warmly", "tender gentle loving kind comforting"),
       ("surprised", "shocked amazed astonished curious"), ("whispers", "whispering hushed"), ("laughs", "laughing giggling")) for w in words.split()}
def _own_word(tone):
    """K19: the writer is free in its "one word for the voice": a feeling in another word is said with the known tag nearest to it (a new tag waits to be heard); "" = no feeling we know."""
    t = str(tone or "").strip().lower(); return "" if t in NO_FEELING else OWN.get(t, "")
FIRST_S, LEAD_S, TAIL_S = 0.05, 0.12, 0.13      # before a film's first word, before a beat's first word, after its last one
SAME_S, OTHER_S = 0.18, 0.28                    # between two lines of one speaker, of two
PRESS = ((1.0, 0), (0.95, 0), (0.9, 0), (0.9, 1), (0.8, 1), (0.7, 1), (0.6, 1))      # a film that runs long: the share of its wordless time that is kept, and whether its spare line is left out
PACE_MOST = 1.1                                 # ... and then all of it a little faster, the pitch kept (the film that was cut by hand on 23 Dec 2026 is spoken 1.03 to 1.15 times as fast as it was made)

OTHER = "Caleb"      # who speaks for a figure whose voice is the narrator's in this film

SLOW_MOST, NEVER_FASTER, TIMELESS = 1.06, ("LOVE", "UNCANNY"), re.compile(r"awe|dread|love|loving|tender|longing", re.I)      # 1 Jan 2027: a passage told slower than the book's range is told faster by so much at most; never where the slowness is the feeling
def _pace_of(words, tones, kind=""):
    """How much faster a narrator's passage is laid: 1 = as it was spoken. Counted while they speak: a pause is no slowness."""
    if len(words) < 8 or kind in NEVER_FASTER or any(TIMELESS.search(str(t or "")) for t in tones): return 1.0
    held = sum(max(0.0, b[1] - a[2] - BR.PAUSE_S) for a, b in zip(words, words[1:])); told = len(words) / max(.1, words[-1][2] - words[0][1] - held)
    return round(min(SLOW_MOST, max(1.0, ST.PACE[0] / told)), 3)

def _ear(text, ear):
    """The words as they are sent: a name the paper spells for the ear (people's "ear") is sent so."""
    for name, said in (ear or {}).items(): text = re.sub(r"(?<!\w)" + re.escape(name) + r"(?!\w)", lambda _m: said, text)
    return text

def _eye(word, ear):
    """... and as they are shown: the name's true spelling."""
    for name, said in (ear or {}).items(): word = re.sub(r"(?<!\w)" + re.escape(said) + r"(?!\w)", lambda _m: name, word)
    return word

def voices(st):
    """{speaker: the seller's voice}: the narrator speaks with the Shorts' own voice (cell SHORT_VOICE_D), a figure with the one of its kind, or with the narrator's own."""
    from whatifs import eleven as EL
    mine = EL.short_voice() or EL.DEFAULT_VOICE
    out, used = {"NARRATOR": mine}, {mine}
    for f in st["figures"]:
        if not f["voice"]: continue
        kind = f["voice"]
        v = EL.figure_voice(SS.CAST[kind]) if SS.CAST[kind] else mine
        if SS.CAST[kind] and v in used:
            v = next((c for c in (OTHER, EL.CLOSEST.get(v), *EL.LASTING) if c and c not in used), v)
        out[f["id"]] = f["own"] if f.get("own") in EL.KIDS else v; used.add(v)      # own: a child's own voice (comicfilm._story); the one behind it is given to nobody else
    return out

def _units(st):
    """The story's lines as they are spoken. All lines of one speaker are ONE take: a line that follows another of his always brings a tone, the plain one where its paper names none: before a tone he rested in 103 of 103 places of our own takes, before a mere space not always (25 Dec 2026)."""
    from whatifs.voice import Unit
    out, spoke = [], set()
    for k, b in enumerate(st["beats"], 1):
        for l in b["lines"]: u = Unit(_ear(l["say"], st.get("ear")), speaker=l["who"], beat=k, direction=l["tone"]); u.mark, u.heard = MARKS.get(l["tone"], "") or TOLD.get(str(l["tone"]).strip().lower(), "") or _own_word(l["tone"]) or (PLAIN if l["who"] in spoke else ""), l.get("heard", ""); spoke.add(l["who"]); u.mark = BR.brief(u.mark) if BR.few([l["say"]]) else u.mark; out.append((u, bool(l.get("spare"))))
    if BR.on():      # T1: the narrator's passage is one request with one mark at its head (breath.py)
        before = tuple(st.get("before") or ())      # the marks of the narrator's passage before this one; for a piece of a long film those the piece before it ended with
        for n, run in enumerate(BR.passages(BR.of_story(st))):
            for i in run: out[i][0].passage = n
            if out[run[0]][0].speaker == ST.NARRATOR:
                said = BR.of_story(st)
                for i, w in zip(run, BR.turns([dict(said[i], tone=out[i][0].direction) for i in run])): u = out[i][0]; u.mark, u.take, u.stab = w, n, BR.STABILITY      # RULES 72: his feeling turns inside the one take
                out[run[0]][0].mark = BR.mark([out[run[0]][0].direction], st.get("power"), BR.few(out[i][0].text for i in run))
                if st["uneven"] if "uneven" in st else BR.uneven():      # a film keeps the reading its first piece was paid in
                    items = [dict(said[i], tone=out[i][0].direction) for i in run]; marks, joined = BR.weighed(items, BR.turns(items)); low = BR.lands(items)
                    for j, i in enumerate(run): u = out[i][0]; u.mark, u.lands, u.sent = marks[j], j == low, u.text.rstrip()[:-1] + "," if j in joined else None
                    out[run[0]][0].mark = BR.fresh(BR.head(items, st.get("power"), bool(st.get("first")) and n == 0, **({"humour": st["humour"]} if st.get("humour") else {})), before); before = (out[run[0]][0].mark, next(u.mark for i in reversed(run) if (u := out[i][0]).mark))
                if st["plain"] if "plain" in st else BR.plain():      # one steady reading: where he joins and where he rests stays, no word says how
                    for i in run: out[i][0].mark, out[i][0].stab = "", BR.PLAIN_STABILITY
    return out

def last_marks(st):
    """The first and the last mark of the narrator's last passage in a story; he says nothing in it: what stood before it."""
    us = [u for u, _s in _units(st) if u.speaker == ST.NARRATOR and getattr(u, "take", None) is not None]; marks = [u.mark for u in us if u.take == us[-1].take and u.mark]
    return (marks[0], marks[-1]) if marks else tuple(st.get("before") or ())

def _part(secs, mine, lead, tail):
    """One run of shots without a silence in it: (its lines' starts, its shots' lengths). A line begins on the shot it belongs to. Words that need more than the whole run make their own shots longer, from the one they begin on to the one the next words
    begin on: the others keep their length and their line (L24, 25 Dec 2026: the whole run was stretched, and the lines left their pictures)."""
    n, m, secs = len(mine), len(secs), list(secs); own = [i * m // n for i in range(n)]
    def place(grow):
        out, e = [], 0.0
        for i, (_q, who, d) in enumerate(mine):
            at = e + (0.0 if not i else SAME_S if who == mine[i - 1][1] else OTHER_S)
            if not i or own[i] != own[i - 1] or not grow: at = max(at, sum(secs[:own[i]]) + lead)
            out.append(at); e = at + d; to = own[i + 1] if i + 1 < n else m; room = sum(secs[own[i]:to]); need = e + (tail if to == m else 0.0) - sum(secs[:own[i]])
            if grow and to > own[i] and need > room: secs[own[i]:to] = [x * need / room for x in secs[own[i]:to]]
        return out, e + tail if n else tail if tail > TAIL_S else 0.0
    plan = sum(secs); out, need = place(False)
    if n and need > plan: out, _need = place(True)
    return out, secs if n else [x * max(1.0, need / plan) for x in secs]

def _runs(secs, mine, waits, lead, end):
    """These shots and lines as one run, or as two when a line waits for a later shot of its own: what stands before that one keeps its length."""
    a = next((i for i, x in enumerate(waits) if x > 1), None)
    if a is None: return [(secs, mine, lead, end)]
    c = min(waits[a], len(secs)) - 1; return [(secs[:c], mine[:a], lead, TAIL_S), (secs[c:], mine[a:], lead, end)]

def lay(st, lines, left_out=(), share=1.0):
    """THE CLOCK: ({line: its start}, [{beat, start, end} a shot], total). lines = [(beat, speaker, seconds, the shot of its beat it waits for, and how many seconds before its beat it may begin)] in the story's order. A shot lasts as planned, or as long as its words need;
    before the shot that a silence stands in front of, nobody speaks for its half second. share = how much of the planned time without words is kept."""
    starts, clock, t, beats, still = {}, [], 0.0, st["beats"], SS.SILENCE_S + 0.03; early = lambda i: float(lines[i][4] or 0) if len(lines[i]) > 4 else 0.0; said, by = 0.0, ""      # where the last words ended, and whose they were
    for k, b in enumerate(beats, 1):
        mine = [(i, row[1], row[2]) for i, row in enumerate(lines) if row[0] == k and i not in left_out]; waits = [row[3] if len(row) > 3 else 1 for i, row in enumerate(lines) if row[0] == k and i not in left_out]; secs = [float(x["seconds"]) * share for x in b["shots"]]; n, m = len(mine), len(secs); cut = max(0, b["sound"]["silence"] - 1)
        end = still if k < len(beats) and beats[k]["sound"]["silence"] == 1 else TAIL_S; lead = FIRST_S if k == 1 else LEAD_S
        if cut:      # the words before the silence, and the words after it: by the shots they name, or shared out when none names one
            if max(waits, default=1) > 1: a = next((i for i, x in enumerate(waits) if x > cut), n)
            else: a = min(n, max(1, round(n * cut / m))) if n > 1 else int(n == 1 and lead + mine[0][2] + still <= sum(secs[:cut]))
            runs = _runs(secs[:cut], mine[:a], waits[:a], lead, still) + _runs(secs[cut:], mine[a:], [x - cut for x in waits[a:]], LEAD_S, end)
        else: runs = _runs(secs, mine, waits, lead, end)
        for r, run in enumerate(runs):
            ahead = 0.0
            if not r and run[1] and early(run[1][0][0]) and b["sound"]["silence"] != 1:      # its first line begins over the shot before, as far as the words before it leave room
                i, w, d = run[1][0]; ahead = max(0.0, min(early(i), t - said - (SAME_S if w == by else OTHER_S)))
                if ahead: run = (run[0], [(i, w, max(0.0, d - ahead - run[2])), *run[1][1:]], *run[2:])
            at, real = _part(*run)
            for (i, w, _d), x in zip(run[1], at): starts[i] = t + x if not ahead or i != run[1][0][0] else t - ahead; said, by = starts[i] + lines[i][2], w
            for x in real: clock.append({"beat": k, "start": SS.frame(t), "end": SS.frame(t + x)}); t += x
            t = clock[-1]["end"]
    return starts, clock, t

FLOOR_DB, LIFT_DB = 4.0, 5.0      # board L27 (help desk 4, 24 Dec 2026): a line may lie so far under the narrator's others, and is lifted by so much at most
def _heard_db(x):
    """How loud a line is where somebody speaks: its pauses do not count. None = nothing is there."""
    from whatifs import voice as V
    w = int(0.02 * V.SR); n = len(x) // w; f = np.mean(np.asarray(x, np.float64)[:n * w].reshape(n, w) ** 2, 1)
    top = f.max(initial=0.0); return 10 * float(np.log10(f[f > top * 10 ** -2.8].mean())) if top > 1e-9 else None

def lifts(parts, who):
    """The gain (dB) of each line: 0 for one that is loud enough; one more than FLOOR_DB under the middle of the narrator's other lines is lifted to there, by LIFT_DB at most. A whisper stays a whisper that a phone still gives out."""
    db = [_heard_db(x) for x in parts]; out = []
    for i, d in enumerate(db):
        others = [y for j, y in enumerate(db) if j != i and who[j] == ST.NARRATOR and y is not None]
        out.append(min(LIFT_DB, max(0.0, float(np.median(others)) - FLOOR_DB - d)) if others and d is not None else 0.0)
    return out

HEARD_HZ = (200.0, 4000.0)      # 1 Jan 2027: a line's level is measured where a phone and an ear hear it: a deep voice, loud only in its lowest tones, counted as loud and came out too soft
def _where_heard(a, sr):
    """What of a line lies in HEARD_HZ."""
    if len(a) < 64: return a
    n = 1 << int(np.ceil(np.log2(2 * len(a)))); f = np.fft.rfftfreq(n, 1 / sr); lo, hi = HEARD_HZ; g = np.clip((f - lo * .85) / (lo * .15), 0, 1) * np.clip((hi * 1.15 - f) / (hi * .15), 0, 1); return np.fft.irfft(np.fft.rfft(a, n) * g, n)[:len(a)]


def _speaking_db(x):
    """How loud a line is on its speaking steps (10 ms RMS steps over -30 dB under the line's own upper quarter: its pauses do not count). None = nothing is there."""
    from whatifs import voice as V
    a = np.asarray(x, np.float64).ravel(); a = _where_heard(a, V.SR) if BR.new_sound() else a; w = max(1, int(0.01 * V.SR)); m = len(a) // w
    if not m: return 20 * float(np.log10(np.sqrt(np.mean(a ** 2)) + 1e-12)) if len(a) and np.max(np.abs(a)) > 1e-9 else None
    r = np.sqrt(np.mean(a[:m * w].reshape(m, w) ** 2, axis=1)); top = float(np.sqrt(np.mean(np.sort(r)[::-1][:max(1, int(np.ceil(m / 4)))] ** 2)))
    if top <= 1e-12: return None
    sp = r[r > top * 10 ** (-30 / 20)]
    return 20 * float(np.log10(np.sqrt(np.mean(sp ** 2)) + 1e-12)) if len(sp) else None

LEVEL_DB, QUIET_DB, LOUD_DB = 1.0, 1.0, 3.0      # so far may a line lie from its speaker's median: any calm one, a quiet one too (1 Jan 2027: a whisper is heard by its breath, not by being lost under the music), a loud one over it
QUIET_TONES, LOUD_TONES = ("whisper", "quiet", "low", "soft", "close", "hush", "tender", "breath", "breaking", "murmur", "sad"), ("shout", "yell", "scream", "loud", "angry", "panic", "surprised", "laugh", "furious")

def speaker_gains(parts, who, tones=()):
    """The gain (dB) of each line, measured on its speaking steps (_speaking_db): only what lies further from its own speaker's median than LEVEL_DB is brought back to that line, so the play inside it stays; a quiet tone may lie
    QUIET_DB under, a loud one LOUD_DB over it; a line that is not there gets nothing."""
    db = [_speaking_db(x) for x in parts]; out = [0.0] * len(parts)
    for sp in dict.fromkeys(who):
        mine = [d for i, d in enumerate(db) if who[i] == sp and d is not None]
        if len(mine) < 2: continue
        med = float(np.median(mine))
        for i, d in enumerate(db):
            if who[i] != sp or d is None: continue
            tone = str(tones[i] if i < len(tones) else "").lower(); level, quiet = (LEVEL_DB, QUIET_DB) if BR.new_sound() else (1.5, 4.0); lo = quiet if any(w in tone for w in QUIET_TONES) else level; hi = LOUD_DB if any(w in tone for w in LOUD_TONES) else level
            out[i] = max(-24.0, min(24.0, min(max(d, med - lo), med + hi) - d))
    return out

def _faster(x, pace, base):
    """A line spoken `pace` times as fast, its pitch kept."""
    import subprocess
    from whatifs import voice as V
    a, b = base + "_a.wav", base + "_b.wav"; V._write_wav(a, x, V.SR); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", a, "-af", f"atempo={pace:.4f}", "-ar", str(V.SR), "-ac", "1", "-c:a", "pcm_f32le", b], check=True, timeout=120)
    import soundfile as sf
    y = sf.read(b, dtype="float32")[0]; os.remove(a); os.remove(b); return y

KEPT = ("kept_voice.wav", "kept_voice.json")      # the spoken story beside the film's pieces, in their archive too (storypics.save): a job that was killed after its voice had to pay it again (25 Dec 2026)
AGE_FILTERS = {      # 27 Dec 2026: heard and judged by ear per voice kind of storysound.CAST (every other kind and NARRATOR: untouched byte for byte)
    "HUGE": "rubberband=pitch=0.81:formant=shifted:pitchq=quality:channels=together,aecho=0.9:0.6:45|80:0.16|0.09",      # 1 Jan 2027: a being the paper marks "huge": its own voice, larger, with a short room behind the word; never a second voice under it
    "CHILD": "rubberband=pitch=1.33484:formant=shifted:pitchq=quality:channels=together",      # only where no pair was measured (lifts_of)
    "MAN": "rubberband=pitch=0.89090:formant=shifted:pitchq=quality:channels=together",
    "OLDMAN": "rubberband=pitch=0.89090:formant=shifted:pitchq=quality:channels=together,vibrato=f=6:d=0.12",
    "OLDWOMAN": "rubberband=pitch=0.94387:formant=preserved:pitchq=quality:channels=together,vibrato=f=7:d=0.18,tremolo=f=6.5:d=0.18",
}
AGE_LEAD_S, AGE_TAIL_S, AGE_PAD_S, AGE_EDGE_S = 0.05, 0.12, 0.2, 0.03
# 1 Jan 2027: the seller's lasting voices hold no child, so a child of nine was heard as a grown woman. Who is a child or a teen (a figure's "age", else its voice CHILD) is made younger by two measures:
# a shorter throat (the formants) and a higher pitch, cells VOICE_CHILD_THROAT and VOICE_CHILD_PITCH: the pair for nine years, chosen by ear of four (1 Jan 2027: 1.18 and 1.45 let the work on it be heard, more
# is a toy, none is a grown woman). More of it for a smaller child, less for a bigger one (YOUNG). One pair a person for the whole film, so nobody's voice jumps between two pieces.
YOUNG = ((5, 1.25), (9, 1.0), (13, 0.6), (17, 0.3))      # years -> how much of the pair: 1.16 and 1.375 at five, 1.08 and 1.18 at thirteen
CHILD_YEARS, TEEN_YEARS = 9, 15      # who is called a child or a teen and no more
CHILD_BAND = (240.0, 310.0)      # Hz: where the median of a child's calm lines ends; a voice that is high already is pushed no further
TEEN_MOST = {"he": 190.0, "she": 260.0}      # ... and the most for a teen, by the voice it is made from
CHILD_PITCH_MOST, LOW_VOICE_HZ = 1.45, 170.0      # from here on the work on it is heard; a voice under this is a man's
VOICE_HZ = {"Jade": 211.0, "Elara": 208.0}      # measured on their own calm takes (24 Dec 2026): what is taken while a piece holds no calm line of theirs
CHILD_LINE = (230.0, 330.0)      # Hz: a calm line of a child that comes out outside this is made once more, nearer; a cried or whispered one stays as it was acted
CHILD_LID_DB, CHILD_EDGE = 4.0, "equalizer=f=3900:t=h:w=2400:g=-2.5"      # a child's shout lies at most so far over its own speech, and a little less of it where it cuts (3 to 5 kHz)
SHOUT_S = 0.4      # ... measured over so long: a shouted word, not one vowel
CALM_LEAST_S = 0.8      # so much calm voiced speech is needed for a measure of its own
CRIED = ("quick", "surpris", "breathless", "rising", "breaking", "laugh", "whisper", "shout", "yell", "loud", "excite", "afraid", "scare", "terrif", "panic", "angr", "furious", "scream", "cry", "cries", "cried", "sob", "begs", "begg", "urgen", "desperat", "triumph", "delight", "thrill", "defian", "tear")      # the beginnings of the words for a line that is not said calmly
GAP_AFTER_S, GAP_BEFORE_S, GAP_MIN_S = 0.25, 0.12, 0.3
_SOUND_TAG_RE = re.compile(r"\b(laugh\w*|chuckle\w*|giggle\w*|snort\w*|sigh\w*|breath\w*|exhal\w*|inhal\w*|gasp\w*|sob\w*|cry\w*|weep\w*|pant\w*|cough\w*|groan\w*|yawn\w*|huff\w*|puff\w*|sniff\w*)\b", re.I)
_HAS_RB = None
_NO_RB_LOGGED = False


def has_rubberband():
    """True when this machine's ffmpeg includes the rubberband audio filter (cached)."""
    global _HAS_RB
    if _HAS_RB is not None: return _HAS_RB
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True, timeout=15)
        _HAS_RB = "rubberband" in (r.stdout or "")
    except Exception:
        _HAS_RB = False
    return _HAS_RB


def voice_hz(x, sr):
    """(the median pitch in Hz of what is voiced in x, the seconds it was read from); (0.0, 0.0) = nothing voiced."""
    x = np.asarray(x, np.float64); step = max(1, int(sr // 16000)); n = (len(x) // step) * step
    if n: x = x[:n].reshape(-1, step).mean(1)
    sr = sr / step; w, h = int(0.045 * sr), int(0.01 * sr); lo, hi = int(sr / 600), int(sr / 75)
    if len(x) < w + h: return 0.0, 0.0
    loud = 0.5 * float(np.sqrt(np.mean(x ** 2))); got = []
    for i in range(0, len(x) - w, h):
        f = x[i:i + w]
        if loud <= 0 or np.sqrt(np.mean(f ** 2)) < loud: continue
        a = np.fft.irfft(np.abs(np.fft.rfft((f - f.mean()) * np.hanning(w), 2 * w)) ** 2)[:w]; k = lo + int(np.argmax(a[lo:hi]))
        if a[0] > 0 and a[k] > 0.35 * a[0]: got.append(sr / k)
    return (float(np.median(got)), len(got) * h / sr) if got else (0.0, 0.0)


def lift_of(years, hz):
    """(throat, pitch) for somebody of so many years whose calm lines lie at hz (0 = not measured)."""
    share = float(np.interp(years, *zip(*YOUNG))); t, p = (max(1.0, min(CHILD_PITCH_MOST, 1 + (x - 1) * share)) for x in (S("VOICE_CHILD_THROAT", float), S("VOICE_CHILD_PITCH", float)))
    lo, hi = CHILD_BAND if years < 13 else (0.0, TEEN_MOST["he" if 0 < hz < LOW_VOICE_HZ else "she"])
    if hz > 0:
        if hz * p > hi: p = max(1.0, hi / hz)
        elif hz * p < lo: p = min(CHILD_PITCH_MOST, lo / hz)
    return round(t, 4), round(p, 4)


def younger(t, p, sr):
    """The filters of it: first throat and pitch up together, then the pitch alone to where it belongs. Without rubberband the plain way: played faster, its time given back; coarser, yet never a grown voice."""
    if has_rubberband(): return ",".join(f"rubberband=pitch={x:.5f}:formant={f}:pitchq=quality:transients=smooth:channels=together" for x, f in ((t, "shifted"), (p / t, "preserved")))
    f = (t * p) ** 0.5; return f"asetrate={int(round(sr * f))},aresample={sr},atempo={1 / f:.5f}"


def ages_of(st):
    """{figure: years} of who is under 18: by its own "age" (years, "child", "teen"), else a figure that speaks with the voice CHILD is a child."""
    def years(f):
        a = f.get("age"); a = {"child": CHILD_YEARS, "teen": TEEN_YEARS, "grown": 99}.get(a, a)
        return a if isinstance(a, int) and not isinstance(a, bool) else CHILD_YEARS if str(f.get("voice") or "").upper() == "CHILD" else 99
    return {str(f.get("id") or ""): n for f in st.get("figures") or () if (n := years(f)) < 18}


def _calm(row, meta): return not any(w.startswith(CRIED) for w in re.findall(r"[a-z]+", str((meta or {}).get("direction") or row.get("direction") or "").lower()))


def lifts_of(raw, sr, rows, ages, metas=None, had=None, sold=None):
    """{figure: [throat, pitch]} for who is young: what the film has for it already (had), else measured on its calm lines here, else from its seller's voice (VOICE_HZ), else on all its lines."""
    from whatifs import eleven as EL
    out = {}
    for who, age in (ages or {}).items():
        voice = str((sold or {}).get(who) or (sold or {}).get(who.upper()) or "")      # the seller's side writes the speakers in capitals
        if voice in EL.KIDS: continue      # a child's own voice: never bent
        mine = [(r, metas[i] if metas and i < len(metas) else None) for i, r in enumerate(rows) if str(r.get("speaker") or "").upper() == who.upper()]
        if not mine: continue
        if isinstance((had or {}).get(who), (list, tuple)) and len(had[who]) == 2: out[who] = [float(x) for x in had[who]]; continue
        part = lambda rs: np.concatenate([raw[int(float(r["start"]) * sr):int(float(r["end"]) * sr)] for r in rs]) if rs else np.zeros(0, np.float32)
        hz, s = voice_hz(part([r for r, m in mine if _calm(r, m)]), sr)
        if s < CALM_LEAST_S: hz = VOICE_HZ.get(voice) or voice_hz(part([r for r, _m in mine]), sr)[0]
        out[who] = list(lift_of(age, hz)); log(f"storyvoice: the voice of somebody of {age} years lay at {hz:.0f} Hz: throat {out[who][0]:g}, pitch {out[who][1]:g}", "INFO")
    return out


def _has_sound_tag(meta, row):
    """True when a line's own mark, direction, events/curve/tag, or inline [tag] asks for a sound (laugh, breath, sigh, etc.)."""
    m = meta or {}
    parts = [str(m.get("mark") or ""), str(m.get("direction") or row.get("direction") or ""), str(m.get("tag") or row.get("tag") or "")]
    for k in ("events", "curve"):
        parts.extend(str(x) for x in (m.get(k) or ()))
    txt = str(m.get("text") if m.get("text") is not None else row.get("text") or "")
    parts.extend(re.findall(r"\[([^\]]+)\]", txt))
    return any(_SOUND_TAG_RE.search(p) for p in parts if p)


def _set_in_time(y, seg, sr):
    """y moved by up to 40 ms so that its loudness runs with seg's: the filters give the sound back some 10 ms early or late, and a mouth would show it."""
    h = max(1, int(0.002 * sr)); m = min(len(y), len(seg)) // h; k = 20
    if m <= 4 * k: return y
    a, b = (np.sqrt(np.mean(np.asarray(v[:m * h], np.float64).reshape(m, h) ** 2, 1)) for v in (seg, y)); a, b = a - a.mean(), b - b.mean()
    d = max(range(-k, k + 1), key=lambda j: (float(np.dot(a[k:m - k], b[k + j:m - k + j])), -abs(j))) * h
    return y if not d else np.concatenate([y[d:], np.zeros(d, y.dtype)]) if d > 0 else np.concatenate([np.zeros(-d, y.dtype), y[:d]])


def _filter_piece(seg, sr, af, align=False):
    """Treat one line's slice through ffmpeg with 0.2 s leading silence pad, exact sample length, matched RMS, and 30 ms soft edges."""
    import soundfile as sf
    n = len(seg)
    if n <= 0: return seg.copy()
    pad = int(round(AGE_PAD_S * sr))
    padded = np.concatenate([np.zeros(pad, np.float32), np.asarray(seg, np.float32)])
    with tempfile.TemporaryDirectory(prefix="sv_age_") as td:
        src, dst = os.path.join(td, "in.wav"), os.path.join(td, "out.wav")
        sf.write(src, padded, sr, subtype="FLOAT")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-ar", str(sr), "-ac", "1", "-c:a", "pcm_f32le", dst], check=True, timeout=120)
        y, _r = sf.read(dst, dtype="float32")
        if y.ndim > 1: y = y.mean(1).astype(np.float32)
    y = y[pad:pad + n]
    if len(y) < n: y = np.pad(y, (0, n - len(y))).astype(np.float32)
    if align: y = _set_in_time(y, seg, sr)
    r_in = float(np.sqrt(np.mean(np.asarray(seg, np.float64) ** 2)))
    r_out = float(np.sqrt(np.mean(np.asarray(y, np.float64) ** 2)))
    if r_in > 1e-9 and r_out > 1e-9: y = (y * (r_in / r_out)).astype(np.float32)
    if (high := float(np.abs(y).max())) > 1.0: y = (y * (.97 / high)).astype(np.float32)      # it would be cut flat where it is written (_write_wav)
    edge = min(int(round(AGE_EDGE_S * sr)), n // 2)
    if edge > 0:
        w = (0.5 - 0.5 * np.cos(np.pi * np.linspace(0.0, 1.0, edge, dtype=np.float64))).astype(np.float32)
        y = y.copy()
        y[:edge] = seg[:edge] * (1.0 - w) + y[:edge] * w
        y[n - edge:] = y[n - edge:] * (1.0 - w) + seg[n - edge:] * w
    return y


def _child_line(seg, sr, pair, y):
    """A child's calm line that came out outside CHILD_LINE, lifted once more by the measured difference: (the line, what to note or "")."""
    was = voice_hz(y, sr)[0]; lo, hi = CHILD_LINE
    if not was or lo <= was <= hi: return y, ""
    p = max(1.0, min(CHILD_PITCH_MOST, pair[1] * (lo / was if was < lo else hi / was)))
    if abs(p - pair[1]) > 0.005: y = _filter_piece(seg, sr, younger(pair[0], p, sr), align=True)
    now = voice_hz(y, sr)[0]; return y, "" if lo - 5 <= now <= hi + 5 else f"{now:.0f} Hz"


def _lid(y, sr, level):
    """y with nothing louder over SHOUT_S than CHILD_LID_DB over level (the rms of the child's calm speech); what lies under it is not touched."""
    w = max(1, int(SHOUT_S * sr)); p = np.cumsum(np.concatenate([np.zeros(w // 2 + 1), np.asarray(y, np.float64) ** 2, np.zeros(w - w // 2)])); now = np.sqrt(np.maximum(p[w:w + len(y)] - p[:len(y)], 0) / w)
    g = np.minimum(1.0, level * 10 ** (CHILD_LID_DB / 20) / np.maximum(now, 1e-9)); return y if g.min() >= 1.0 else (y * g).astype(np.float32)


def _speech_level(raw, sr, rows, metas, who):
    """The rms of who's calm lines on their speaking steps in this track, None under CALM_LEAST_S of them."""
    got = [raw[int(float(r["start"]) * sr):int(float(r["end"]) * sr)] for i, r in enumerate(rows) if str(r.get("speaker") or "") == who and _calm(r, metas[i] if metas and i < len(metas) else None)]
    return 10 ** (db / 20) if sum(map(len, got)) >= CALM_LEAST_S * sr and (db := _speaking_db(np.concatenate(got))) is not None else None


def _own_level(y, sr):
    """... of a piece in which the child only shouts: its own middle level less LOUD_DB, for that is where the film's join sets a shouted line over the speech of the other pieces (speaker_gains)."""
    w = max(1, int(0.01 * sr)); m = len(y) // w; r = np.sqrt(np.mean(np.asarray(y[:m * w], np.float64).reshape(m, w) ** 2, 1)) if m else np.zeros(1); r = r[r > r.max() * 10 ** (-30 / 20)]
    return float(np.median(r)) * 10 ** (-LOUD_DB / 20) if len(r) else None      # the middle one of its speaking steps: one cried word does not raise it


def age_track(raw, sr, rows, kinds, metas=None, lifts=None, ages=None, notes=None):
    """Apply per-line age filters (storysound.CAST kind) and inter-line gap silencing on a copy of the assembled track before loudness. lifts = {speaker: [throat, pitch]} of who is a child or a teen (lifts_of); ages says which; notes takes a child's calm line that stays outside CHILD_LINE."""
    global _NO_RB_LOGGED
    if not S("STORY_AGES_ON", bool) or not len(raw) or not rows: return raw
    out = np.array(raw, dtype=np.float32, copy=True)
    total_s = len(out) / float(sr)
    bounds = []
    for r in rows:
        ws = r.get("words") or []
        w0 = float(ws[0]["s"]) if ws else float(r.get("start", 0.0))
        w1 = float(ws[-1]["e"]) if ws else float(r.get("end", w0))
        bounds.append((w0, max(w0, w1)))
    row_kinds = []
    for r in rows:
        sp = str(r.get("speaker") or "")
        row_kinds.append(str(kinds.get(sp) or kinds.get(sp.upper()) or "").upper())
    young = {str(k).upper(): younger(*v, sr) for k, v in (lifts or {}).items()}; hers = [young.get(str(r.get("speaker") or "").upper()) for r in rows]
    if any(hers) or any(k in AGE_FILTERS for k in row_kinds):
        if not has_rubberband():
            if not _NO_RB_LOGGED:
                _NO_RB_LOGGED = True
                log("storyvoice: ffmpeg has no rubberband filter; keeping untreated voices" + (", a child's made younger the plain way" if any(hers) else ""), "WARN")
        if any(hers) or has_rubberband():
            prev_end_s = 0
            for idx, (r, kind) in enumerate(zip(rows, row_kinds)):
                af = hers[idx] or (AGE_FILTERS.get(kind) if has_rubberband() else None)
                if not af: continue
                w0, w1 = bounds[idx]
                prev_w1 = bounds[idx - 1][1] if idx > 0 else 0.0
                next_w0 = bounds[idx + 1][0] if idx + 1 < len(rows) else total_s
                lo_lim = (prev_w1 + w0) / 2.0 if (idx > 0 and prev_w1 < w0) else (prev_w1 if idx > 0 else 0.0)
                hi_lim = (w1 + next_w0) / 2.0 if (idx + 1 < len(rows) and w1 < next_w0) else (next_w0 if idx + 1 < len(rows) else total_s)
                t_lo = max(0.0, lo_lim, w0 - AGE_LEAD_S)
                t_hi = min(total_s, hi_lim, w1 + AGE_TAIL_S)
                i0 = max(prev_end_s, int(round(t_lo * sr)))
                i1 = min(len(out), int(round(t_hi * sr)))
                if i1 <= i0: continue
                try:
                    who = str(r.get("speaker") or ""); small = hers[idx] and (ages or {}).get(who, 99) < 13; calm = _calm(r, metas[idx] if metas and idx < len(metas) else None)
                    y = _filter_piece(raw[i0:i1], sr, af + ("," + CHILD_EDGE if small and not calm else ""), align=bool(hers[idx]))
                    if small and (level := _speech_level(raw, sr, rows, metas, who) or _own_level(y, sr)): y = _lid(y, sr, level)
                    if small and calm:
                        y, odd = _child_line(raw[i0:i1], sr, lifts[who], y)
                        if odd: log(f"storyvoice: line {idx + 1}, a child's, stays at {odd} after its second lift", "WARN"); notes is not None and notes.append(f"{who}, a child, speaks at {odd}")
                    out[i0:i1] = y
                except (OSError, subprocess.SubprocessError) as e:
                    if not _NO_RB_LOGGED:
                        _NO_RB_LOGGED = True
                        log(f"storyvoice: ffmpeg rubberband filter failed ({type(e).__name__}); keeping untreated voice", "WARN")
                    break
                prev_end_s = i1
    for idx in range(len(rows) - 1):
        g0 = bounds[idx][1] + GAP_AFTER_S
        g1 = bounds[idx + 1][0] - GAP_BEFORE_S
        if g1 - g0 < GAP_MIN_S or rows[idx].get("passage") is not None and rows[idx].get("passage") == rows[idx + 1].get("passage"): continue
        m0 = metas[idx] if metas and idx < len(metas) else None
        m1 = metas[idx + 1] if metas and idx + 1 < len(metas) else None
        if _has_sound_tag(m0, rows[idx]) or _has_sound_tag(m1, rows[idx + 1]): continue
        s0, s1 = max(0, int(round(g0 * sr))), min(len(out), int(round(g1 * sr)))
        if s1 <= s0: continue
        edge = min(int(round(AGE_EDGE_S * sr)), (s1 - s0) // 2)
        if edge > 0:
            t = np.linspace(0.0, 1.0, edge, dtype=np.float64)
            out[s0:s0 + edge] *= (0.5 * (1.0 + np.cos(np.pi * t))).astype(np.float32)
            out[s1 - edge:s1] *= (0.5 * (1.0 - np.cos(np.pi * t))).astype(np.float32)
        out[s0 + edge:s1 - edge] = 0.0
    return out


# K30 J (30 Dec 2026, the first real film): the bought voice said a passage twice; 2.7 s of speech belonged to no word of the clock
OVER_S, UNDER_DB, STEP_S = 0.5, 20.0, 0.02      # more speech than this between two words is nobody's; a breath lies more than UNDER_DB under the voice
PAST_END_S, PAST_START_S, STILL_S = 0.6, 0.3, 0.08      # the seller's word times are off (an end by 0.6 s at worst, a start by 0.23): so far a word's own sound may run past them, up to the first stillness
PAUSE_MOST_S = 0.6      # what stays of the silence between two words where speech is cut out
ORDERED_MOST_S = 1.6      # so long an ordered sound (a gasp, a laugh) may be: where one is ordered it stays

def _levels(x, sr):
    """(the rms of each 20 ms window, the loud level: the mean of the loudest quarter of them)."""
    step = int(STEP_S * sr); n = len(x) // step
    r = np.sqrt(np.mean(np.asarray(x[:n * step], np.float64).reshape(n, step) ** 2, 1)); return r, float(np.mean(np.sort(r)[::-1][:max(1, n // 4)]))

def worded_s(x, sr, gone):
    """The seconds of speech that words cover: the windows above a tenth of the loud level, less the unworded ones."""
    r, top = _levels(x, sr); return float(np.sum(r >= top * 10 ** (-UNDER_DB / 20))) * STEP_S - sum(g[2] for g in gone)

WORDS_KEPT = 0.85      # a second take with less extra speech wins only when it lost no words: so much of the first one's worded speech it has at least

def unworded(x, sr, words, blind=()):
    """[(from, to, seconds of speech)]: what to cut out of a passage's wave for speech that no word covers, between two words, before the first and after the last. words = [(word, start, end)] in order.
    A word's own sound that runs past its time is never cut; the silence around the cut stays, PAUSE_MOST_S at most. Nothing is cut in a gap of `blind` (k = after the k-th word)."""
    step = int(STEP_S * sr); n = len(x) // step
    if n < 3 or not words: return []
    r, top = _levels(x, sr)
    loud, air = (r >= top * 10 ** (-db / 20) for db in (UNDER_DB, BR.QUIET_DB))      # speech; and any sound at all, a breath too
    still, tail, head, most = (int(round(t / STEP_S)) for t in (STILL_S, PAST_END_S, PAST_START_S, PAUSE_MOST_S))
    def breath(ids):
        """The first window of a sound of its own met going outward from the cut speech through `ids`, beyond a stillness; None = there is none."""
        hushed = False
        for c in ids:
            if not air[c]: hushed = True
            elif hushed: return c
    def edge(ids, back):
        """Where the word's own sound stops, searched from its time outward through the windows `ids`: the first stillness, else the quietest place."""
        for c in range(len(ids) - still + 1):
            if not loud[list(ids[c:c + still])].any(): return ids[c] + back
        return min(ids, key=lambda k: r[k]) + back
    ends = [0.0] + [e for _w, _s, e in words]; starts = [s for _w, s, _e in words] + [len(x) / sr]; out = []
    for k, (a, b) in enumerate(zip(ends, starts)):
        if k in blind: continue
        i, j = min(n, int(np.ceil(a / STEP_S - 1e-6))), min(n, int(b / STEP_S + 1e-6))
        if k and i < j: i = edge(range(i, min(i + tail, j)), 0)
        if k == len(words): j = n
        elif i < j: j = edge(range(j - 1, max(j - head, i) - 1, -1), 1)
        said = [c for c in range(i, j) if loud[c]]
        if len(said) * STEP_S <= OVER_S + 1e-9: continue
        before, after = said[0] - i, j - said[-1] - 1
        first = min(before, max(most // 2, most - after)); last = min(after, most - first)
        t, u = breath(range(said[0] - 1, i + first - 1, -1)), breath(range(said[-1] + 1, j - last))
        end = u * STEP_S if u is not None else (len(x) / sr if k == len(words) else j * STEP_S) - last * STEP_S
        out.append(((i + first if t is None else t + 1) * STEP_S, end, len(said) * STEP_S))
    return out

def cut_out(x, sr, gone):
    """(the wave without the stretches `gone`, the clock: a second of the old wave -> its second in the new one). 5 ms at each edge are softened: no cut clicks."""
    y = np.array(x, np.float32); keep = np.ones(len(y), bool); soft = int(0.005 * sr)
    for a, b, _s in gone:
        i, j = int(round(a * sr)), min(len(y), int(round(b * sr))); keep[i:j] = False
        m = min(soft, i); y[i - m:i] *= np.linspace(1, 0, m, dtype=np.float32)
        m = min(soft, len(y) - j); y[j:j + m] *= np.linspace(0, 1, m, dtype=np.float32)
    return y[keep], lambda t: t - sum(min(max(t - a, 0.0), b - a) for a, b, _s in gone)

def _spare(gone, ordered):
    """The stretches to cut: in a line that orders a sound (ordered = [(from, to)]) its one short stretch is that sound and stays."""
    left = list(gone)
    for a, b in ordered:
        one = next((g for g in left if a - 0.05 <= (g[0] + g[1]) / 2 < b and g[2] <= ORDERED_MOST_S), None)
        if one: left.remove(one)
    return left

def _orders(mark, text): return _has_sound_tag({"mark": str(mark).replace("breathless", ""), "text": text}, {})

def _first_anew(ep, units, run):
    """True the first time this passage of this film is asked for again. It is written down BEFORE the call: a job killed in it never pays a second take twice."""
    try:
        key = "k" + hashlib.sha256(json.dumps([ep, [units[i].text for i in run]]).encode()).hexdigest()[:15]; had = str(S("VOICE_ANEW") or "").split()
        if key in had: return False
        set_setting("VOICE_ANEW", " ".join(had[-59:] + [key])); return True
    except Exception as e: log(f"the voice of {ep}: a second take could not be written down ({type(e).__name__}): none is asked", "WARN", ep); return False

def _said_once(be, units, run, take, ep):
    """A passage with only its own words in it: (wave, words, cuts). More than two places with other speech = it is spoken once more (inside the film's stop, which counts TTS_RETAKES), the better one stays.
    Only where the seller itself timed every line to its end: a guessed clock would cut words."""
    def heard_in():
        x, ws, at = take()
        if not all((getattr(be, "words", None) or {}).get(i) and i not in getattr(be, "guessed", ()) for i in run): return x, ws, at, [], False
        before = lambda j: ([0.0] + [e for _w, _s, e in ws])[sum(len(be.words[i]) for i in run[:j])]      # an ordered sound may open its line: the border between two lines can fall after it
        ordered = [(before(j), at[j + 1]) for j, i in enumerate(run) if _orders(getattr(units[i], "mark", ""), units[i].text)]
        return x, ws, at, _spare(unworded(x, SR, ws), ordered), True
    x, ws, at, gone, _t = heard_in(); found, again = len(gone), ""
    if found > 2 and S("TTS_RETAKES", int) > 0 and hasattr(be, "again") and _first_anew(ep, units, run):
        new = be.again(run, units); again = "; a second take did not come"
        if new:
            old = {i: (be.parts[i], be.words.get(i)) for i in run}
            for i, (a, w) in new.items(): be.parts[i], be.words[i] = a, w
            x2, ws2, at2, gone2, timed = heard_in()
            if timed and sum(g[2] for g in gone2) < sum(g[2] for g in gone) and worded_s(x2, SR, gone2) >= WORDS_KEPT * worded_s(x, SR, gone): x, ws, at, gone, again = x2, ws2, at2, gone2, "; spoken once anew, the new one stays"
            else:
                for i, (a, w) in old.items(): be.parts[i], be.words[i] = a, w
                again = "; spoken once anew, the first one stays"
    if not found: return x, ws, at
    secs = sum(b - a for a, b, _s in gone); x, moved = cut_out(x, SR, gone)
    from whatifs import firsttry as FT
    if again: FT.learn("voice", "speech nobody wrote", ep)      # more than two places: it was asked a second time
    log(f"the voice of {ep}: speech nobody wrote in {found} places{again}; {secs:.1f} s cut out", "WARN", ep)
    return x, [(w, moved(s), moved(e)) for w, s, e in ws], [moved(t) for t in at]

def written_only(x, sr, units, lines):
    """A voice that is kept from before, cut the same way at its join (free): (wave, units, seconds cut, the clock). lines = its own lines in the units' order, for the sounds they order."""
    same = lambda t: t
    if not units or not all("passage" in u for u in units): return x, units, 0.0, same
    ws = [(w["w"], w["s"], w["e"]) for u in units for w in u["words"] if str(w["w"]).strip()]
    ordered, last = [], 0.0
    for u, l in zip(units, lines):
        if _orders(MARKS.get(str(l.get("tone") or ""), "") or _own_word(l.get("tone")), str(l.get("say") or "")): ordered.append((last, u["end"]))      # from the word before: the sound may open its line
        last = max([last, *(w["e"] for w in u["words"] if str(w["w"]).strip())])
    of = [u["passage"] for u in units for w in u["words"] if str(w["w"]).strip()]
    blind = {k for k in range(2, len(ws) + 1) if (k == len(ws) or of[k] != of[k - 1]) and ws[k - 1][1] - ws[k - 2][2] < 0.002}      # a take's last word laid end to end with the one before may be a guess (eleven.map_units): nothing is cut after it
    gone = _spare(unworded(x, sr, ws, blind), ordered)
    if not gone: return x, units, 0.0, same
    secs = sum(b - a for a, b, _s in gone); x, moved = cut_out(x, sr, gone); t = lambda v: round(moved(v), 3)
    log(f"a kept voice: speech nobody wrote in {len(gone)} places; {secs:.1f} s cut out", "WARN")
    return x, [dict(u, start=t(u["start"]), end=t(u["end"]), words=[dict(w, s=t(w["s"]), e=t(w["e"])) for w in u["words"]]) for u in units], secs, moved

def _kept_written_only(v, st):
    """A Short's voice kept from before K30 J, cut the same way at no cost: its words and its shots move with it."""
    if v.get("own_words"): return v
    import soundfile as sf
    try:
        x, sr = sf.read(v["wav"], dtype="float32"); said = [l for i, l in enumerate(ST.spoken(st)) if i not in (v.get("left_out") or ())]
        x, units, gone, moved = written_only(x, sr, v["timeline"]["units"], said)
        if not gone: return v
        clock = [dict(c, start=SS.frame(moved(c["start"])), end=SS.frame(moved(c["end"]))) for c in v["clock"]]
        total = clock[-1]["end"] = max(clock[-1]["end"], SS.frame(min(float(st.get("least") or 0), v["seconds"])))      # a Short under its least is held: the last picture stays
        tl = dict(v["timeline"], units=units, duration=total); sf.write(v["wav"], np.pad(x, (0, max(0, int(round(total * sr)) - len(x)))), sr)
        with open(os.path.join(os.path.dirname(v["wav"]), "voice_timeline.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(tl, f, indent=1)
        return dict(v, timeline=tl, seconds=total, clock=clock, secs=[round(c["end"] - c["start"], 3) for c in clock], own_words=True)
    except Exception as e: log(f"the kept voice was not looked through ({type(e).__name__}): it goes out as it was kept", "WARN"); return v

def _passages(be, units, ep="", kind=""):
    """The breath: each passage's lines joined again to the piece of the take they were cut from, only its pauses made short: ([[lines]], [wave], [[(word, start, end)]], [the seconds of its cuts])."""
    from whatifs import voice as V
    runs = {}
    for i, u in enumerate(units): runs.setdefault(u.passage, []).append(i)
    waves, words, cuts = [], [], []
    for run in runs.values():
        def take(run=run):
            xs, ws, at = [], [], [0.0]
            for i in run:
                a, w = be.take(i, units[i]); xs.append(a); ws += [(x["w"], at[-1] + x["s"], at[-1] + x["e"]) for x in w]; at.append(at[-1] + len(a) / V.SR)
            return np.concatenate(xs), ws, at
        x, ws, at = _said_once(be, units, run, take, ep)
        rests = [n - 1 for j, i in enumerate(run) if getattr(units[i], "lands", False) and (n := sum((s + e) / 2 < at[j] for _w, s, e in ws))]      # the word before each landing, counted in the take that stays
        x, ws, at = BR.tighten(x, V.SR, ws, at, kind, rests); x, lead = V._trim(x, info=True); total = len(x) / V.SR; inside = lambda t: min(max(t - lead, 0.0), total)
        waves.append(x); words.append([(w, inside(s), inside(e)) for w, s, e in ws]); cuts.append([0.0] + [inside(t) for t in at[1:-1]] + [total])
    return list(runs.values()), waves, words, cuts

def _lines_of(runs, waves, words, cuts, n):
    """(wave, words) a line, cut out of its passage: laid one after the other they are the passage again."""
    from whatifs import voice as V
    parts, out = [None] * n, [None] * n
    for run, x, ws, at in zip(runs, waves, words, cuts):
        k = 0
        for j, i in enumerate(run):
            a, b = at[j], at[j + 1]; parts[i] = x[int(round(a * V.SR)):int(round(b * V.SR))]; mine = []
            while k < len(ws) and (j == len(run) - 1 or (ws[k][1] + ws[k][2]) / 2 < b): mine.append((ws[k][0], max(0.0, ws[k][1] - a), max(0.0, ws[k][2] - a))); k += 1
            out[i] = mine
    return parts, out

def _said_of(st, kind):
    """What the voice and its clock were made from: the lines with their tones, who speaks them, and the lengths and silences they are laid on."""
    return hashlib.sha256(json.dumps([kind, voices(st), ST.LEN_S, [[b["lines"], [x["seconds"] for x in b["shots"]], b["sound"]["silence"]] for b in st["beats"]]], sort_keys=True).encode()).hexdigest()      # the ages are not in it: a voice that is paid and kept is never bought again for them

def _kept(wd, key):
    """The voice an earlier try of this film paid for, when it says the same words in the same voices; None = there is none."""
    wav, js = (os.path.join(wd, n) for n in KEPT)
    try:
        with open(js, encoding="utf-8") as f: d = json.load(f)
        if key not in (d["key"], d["voice"].get("key_new")): return None
        out = os.path.join(wd, "voice.wav"); shutil.copyfile(wav, out)
        with open(os.path.join(wd, "voice_timeline.json"), "w", encoding="utf-8", newline="\n") as f: json.dump(d["voice"]["timeline"], f, indent=1)
        return dict(d["voice"], wav=out, key=key, kept=True)
    except (OSError, ValueError, KeyError, TypeError): return None

def keep(v, wd):
    """The voice laid beside the film's pieces for a next try. True = it is new and has to go into their archive. Never raises."""
    if v.get("kept") or not v.get("key"): return False
    try:
        wav, js = (os.path.join(wd, n) for n in KEPT); shutil.copyfile(v["wav"], wav)
        with open(js, "w", encoding="utf-8", newline="\n") as f: json.dump({"key": v["key"], "voice": {k: x for k, x in v.items() if k not in ("wav", "key")}}, f)
        return True
    except Exception as e: log(f"the voice was not laid beside the film's pieces ({type(e).__name__}): a next try speaks it again", "WARN"); return False

def _reworded(st, new):
    """Lines the seller would not say and that were told anew (flagged.py): the story itself says the words that are spoken, so its letters, captions and pictures follow them."""
    said = ST.spoken(st)
    for i, t in (new or {}).items(): said[int(i)]["say"] = t

def speak(st, ep, wd, anew=0):
    """The story spoken: {"wav", "timeline", "seconds", "clock", "secs", "left_out", "pace"}, the timeline as voice.narrate writes it (one unit a line, a time for every word). Raises voice.NewVoiceOnce when the voice cannot
    speak now: the Short keeps its story and is voiced again later; storyshort.Held when its words do not fit into the longest film allowed, before any picture is paid. anew = another take of the same words (another seed)."""
    from whatifs import eleven as EL, looks as LK, voice as V, voiceq as VQ
    us = _units(st); units = [u for u, _s in us]; model = lambda k: (LK.VOICE_KINDS.get(k) or ("", "v4"))[1] or "v4"; kind = model(LK.voice_now()[0])
    with EL.forcing("eleven", kind):
        key = _said_of(st, kind)
        first = _said_of(st, model(LK.voice_pick()[0]))
        if not LK._PIN and first != key and not _kept(wd, key) and _kept(wd, first): key = first      # a Short's voice paid for before its model ended: it is used, never bought twice
        if was := _kept(wd, key): log(f"Short {ep}: its voice was paid for by an earlier try and is used again", "INFO", ep); _reworded(st, was.get("reworded")); return _kept_written_only(was, st)
        if not EL.wanted(short=True): raise V.NewVoiceOnce("the Shorts' voice could not speak: no key, or the month's ElevenLabs money of its plan is used up")
        try: be = EL.ElevenBackend(voices(st), episode=f"{ep}|short", take=True); be.figures = {f["id"] for f in st["figures"] if f["voice"] != ST.NARRATOR}; be.whole = True; be.seed += int(anew); be.ear, be.opens, be.as_is, be.room = st.get("ear") or {}, bool(st.get("first")), bool(st.get("as_is")), st.get("room"); be.prime(units)
        except Exception as e:
            from whatifs.core import scrub
            raise V.NewVoiceOnce(f"the Shorts' voice could not speak: {scrub(e)[:160]}") from e
        told = getattr(be, "reworded", None) or {}; _reworded(st, told)
    breath = BR.on()
    if breath:
        runs, waves, heard, cuts = _passages(be, units, ep, st.get("power")); who = [units[r[0]].speaker for r in runs]
        fast = [_pace_of(ws, [units[i].direction for i in r], st.get("power")) if w == ST.NARRATOR else 1.0 for ws, r, w in zip(heard, runs, who)]; os.makedirs(wd, exist_ok=True)
        waves = [_faster(x, f, os.path.join(wd, "slow")) if f > 1.01 else x for x, f in zip(waves, fast)]; heard = [[(w, s / f, e / f) for w, s, e in ws] if f > 1.01 else ws for ws, f in zip(heard, fast)]; cuts = [[c / f for c in at] if f > 1.01 else at for at, f in zip(cuts, fast)]
        level = {w: VQ.take_gain([x for x, v in zip(waves, who) if v == w]) for w in set(who)}; waves = [x * np.float32(10 ** ((level[w] or 0.0) / 20)) for x, w in zip(waves, who)]
        up = lifts(waves, who); waves = [a * np.float32(10 ** (g / 20)) for a, g in zip(waves, up)]      # one gain a passage: inside a take only silence is touched
        even = speaker_gains(waves, who, ["" if w == ST.NARRATOR else units[r[0]].direction for r, w in zip(runs, who)]); waves = [VQ.limiter(a * np.float32(10 ** (g / 20)), V.SR, S("VOICE_PEAK_DBFS", float)) for a, g in zip(waves, even)]
        parts, words = _lines_of(runs, waves, heard, cuts, len(units))
    else:
        parts, words = [], []; level = {w: VQ.take_gain([V._trim(np.asarray(be.parts[i], np.float32)) for i, u in enumerate(units) if u.speaker == w]) for w in {u.speaker for u in units}}      # each speaker levelled as one: a whisper stays a whisper
        for i, u in enumerate(units):
            a, w = be.take(i, u); a, lead = V._trim(a, info=True); parts.append(a * np.float32(10 ** ((level[u.speaker] or 0.0) / 20)))
            words.append([(x["w"], max(0.0, x["s"] - lead), max(0.0, x["e"] - lead)) for x in w])
        up = lifts(parts, [u.speaker for u in units]); parts = [a * np.float32(10 ** (g / 20)) for a, g in zip(parts, up)]
        even = speaker_gains(parts, [u.speaker for u in units], [u.direction for u in units]); parts = [a * np.float32(10 ** (g / 20)) for a, g in zip(parts, even)]      # one gain a speaker had (take_gain above) cannot mend his lines against each other: each line now stands near his median
        parts = [VQ.limiter(a, V.SR, S("VOICE_PEAK_DBFS", float)) for a in parts]
        if any(up): log(f"Short {ep}: lifted, for they lay too far under the narrator: " + ", ".join(f"line {i} by {g:.1f} dB" for i, g in enumerate(up, 1) if g), "INFO", ep)
    spare = [i for i, (_u, s) in enumerate(us) if s]; early = [l.get("early", 0) for l in ST.spoken(st)]; waits = [l.get("shot", 1) for l in ST.spoken(st)]; most = ST.LEN_S[1]
    timed = lambda pace, share, out: BR.lay(st, [(u.passage, len(a) / V.SR / pace) for u, a in zip(units, parts)], out, share) if breath else lay(st, [(u.beat, u.speaker, len(a) / V.SR / pace, s, e) for u, a, s, e in zip(units, parts, waits, early)], out, share)
    for pace, share, cut in [(1.0, *p) for p in PRESS] + [(p, *PRESS[-1]) for p in (1.04, 1.07, PACE_MOST)]:      # too long: the wordless moments a little shorter, then the spare line, then shorter still, then all of it a little faster
        out = spare if cut else []
        if timed(pace, share, out)[2] <= most: break
    else:
        from whatifs import firsttry as FT
        FT.refused("writer", "its words were too long to be spoken in the longest Short: write fewer words", ep, "fallback"); raise ST.Held(f"its words need {timed(pace, share, out)[2]:.1f} s, spoken a little faster and without its spare line: {most:g} s is the most")
    os.makedirs(wd, exist_ok=True); base = os.path.join(wd, "voice")
    if pace > 1.0 and breath: parts, words = _lines_of(runs, [_faster(x, pace, base) for x in waves], [[(w, s / pace, e / pace) for w, s, e in ws] for ws in heard], [[c / pace for c in at] for at in cuts], len(units))
    elif pace > 1.0: parts = [_faster(x, pace, base) for x in parts]; words = [[(w, s / pace, e / pace) for w, s, e in ws] for ws in words]
    starts, clock, total = timed(1.0, share, out)
    floor = min(float(st.get("least") or 0), sum(float(x["seconds"]) for b in st["beats"] for x in b["shots"])) if breath else 0.0
    if total < floor: clock[-1]["end"] = total = SS.frame(floor)      # a Short under its least is held (storyshort.HOLD_S): the last picture stays; nothing goes into the voice
    raw = np.zeros(int(round(total * V.SR)), np.float32); rows = []
    for i, u in enumerate(units):
        if i in out: continue
        a = starts[i]; n = int(a * V.SR + (0.5 if breath else 0.0)); x = parts[i][:max(0, len(raw) - n)]; y = SS.heard(x, V.SR, units[i].heard)[:max(0, len(raw) - n)]; raw[n:n + len(y)] += y; e = a + len(x) / V.SR; was = rows[-1]["end"] if rows else 0.0
        rows.append({"i": len(rows), "text": _eye(u.text, st.get("ear")), "tag": "none", "speaker": u.speaker, "speed": pace, "curve": [], "show": [], "start": round(a, 3), "end": round(e, 3), "words": [{"w": _eye(w, st.get("ear")), "s": round(a + s, 3), "e": round(min(e, a + z), 3)} for w, s, z in words[i]],
                     "pause_before": round(a - was, 3), "pause_before_reasons": ["direction"], "pause_after": 0.0, "pause_after_reasons": [], "beat": u.beat - 1, "direction": u.direction, "stress": "", "loud": 0, **({"passage": u.passage} if breath else {}), **({"lands": True} if breath and getattr(u, "lands", False) else {})})
    kinds = {str(f.get("id") or ""): str(f.get("voice") or "").upper() for f in (st.get("figures") or []) if f.get("id")} | {str(f["id"]): "HUGE" for f in (st.get("figures") or []) if f.get("id") and f.get("huge") is True}
    metas = [{"mark": getattr(u, "mark", ""), "direction": u.direction, "text": u.text, "tag": getattr(u, "tag", ""), "events": getattr(u, "events", ()), "curve": getattr(u, "curve", ())} for i, u in enumerate(units) if i not in out]
    lift = lifts_of(raw, V.SR, rows, ages_of(st), metas, st.get("lift"), be.spk) if S("STORY_AGES_ON", bool) else {}
    odd = []; raw = age_track(raw, V.SR, rows, kinds, metas, lifts=lift, ages=ages_of(st), notes=odd)
    V._write_wav(base + "_raw.wav", raw, V.SR); V._master(base + "_raw.wav", base + ".wav"); os.remove(base + "_raw.wav")
    tl = {"style": "story", "humanized": True, "duration": round(total, 3), "units": rows, "engine": "eleven", "engine_note": "", "align": be.align, "tts_stats": be.stats, "eleven_voices": dict(be.spk), "eleven_notes": list(be.notes), "voice_fallback": [], **({"lift": lift} if lift else {}), **({"lift_odd": odd} if odd else {})}
    with open(base + "_timeline.json", "w", encoding="utf-8", newline="\n") as f: json.dump(tl, f, indent=1)
    log(f"Short {ep}: {len(rows)} lines in {len(be.spk)} voices, {total:.1f} s" + (f"; left out for its length: line {', '.join(str(i + 1) for i in out)}" if out else "") + (f"; spoken {pace:g} times as fast" if pace > 1.0 else ""), "INFO", ep)
    return {"wav": base + ".wav", "timeline": tl, "seconds": round(total, 3), "clock": clock, "secs": [round(c["end"] - c["start"], 3) for c in clock], "left_out": out, "pace": pace, "key": key, "own_words": True, **({"reworded": {str(i): t for i, t in told.items()}, "key_new": _said_of(st, kind)} if told else {})}
