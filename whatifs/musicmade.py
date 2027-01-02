"""MUSIC MADE FOR THIS FILM: a composer's paper from the told story, one instrumental piece a great moment, heard once and cut so that its rise meets the moment; the library where that fails. See docs/CURRENT/SYSTEM.md."""
# Google's Lyria 4 through the Gemini API (pages "Pricing" and "Generate and edit music with Lyria", read 31 Dec 2026): $0.10 a request, about 45 s to 5 min, 48 kHz stereo MP3, "instrumental only" asked in the words.
# Its terms (Gemini API Additional Terms, effective 23 March 2026): Google claims no ownership of what is generated, forbids no commercial use, and may make similar music for others; every file carries a SynthID mark.
# The composer (one short ask of our own reader) reads the story; the order to the maker holds plain musical words and seconds, never a name or a sentence of it.
# Heard 31 Dec 2026: the maker follows the ORDER of events, not the seconds (25 to 45 s beside them), so each piece has one great moment, found by its loudness.
# NO FILM IS LOST TO MUSIC: nothing here raises into a film but one thing: a job with too few minutes left hands the film to the next job (Waits, WAITS_MOST times), which makes it then.
from __future__ import annotations
import hashlib, math, os, re, subprocess, tempfile

import numpy as np

from whatifs.core import FAKE, S, iso, log, scrub, store

KIND = "music_made"              # the sellers' kind (samplekinds)
FIT_S = 285.0                    # one piece covers at most so much of a film: the maker gives 300 s, the rest is room to cut it onto its moment
SPARE_S, SONG_MOST_S = 12.0, 300.0
FLAT_DB = 2.0                    # a piece whose ordered stretches differ by less than this, where the paper asked for changes, is flat
ASK_MOST_INR, ASK_OUT = 4.0, 800      # the composer's asks of one film at most, in rupees; its answer with its thought, in tokens
READERS = ("story_reader", "gem_pro")      # the scene director's reader or Gemini Pro at medium: whichever is cheaper today
JOIN_S, REF_S = 2.0, 30          # two pieces cross over in so long; so much of the first one is the next one's reference (Google: a style window of about 30 s)
TRIES = 2                        # a bad piece is made once again, then the library
NEED_MIN = 12                    # no piece is begun with fewer minutes left of the job
LOUD_DB, CLIPPED, SILENT_DB, END_SHARE, SHORT_SHARE, VOICE_WORDS = -9.0, 0.001, -45.0, 0.5, 0.8, 4
SEEN = "music_piece"             # row kind on tab Stories: the film a piece was made for; a NEW piece that was heard before is refused, and only _borrow lays one again
MADE_UP = {"you", "thank", "thanks", "bye", "music", "the", "oh", "ah", "mm", "hmm", "uh", "yeah"}      # what a speech reader writes down over music alone
KIND_WORDS = {"POWER": "a story about a great power", "WISH": "a wish come true, a comedy", "DANGER": "survival against great danger", "LOVE": "a love story", "MYSTERY": "a mystery",
              "NATURE": "the wonder and force of nature", "ESCAPE": "an escape", "DETECTIVE": "a detective case", "TIME": "a story about time", "MIND": "a game of minds",
              "THRONE": "a struggle for a throne", "RISE": "somebody small rising", "UNCANNY": "something uncanny"}
MOOD_WORDS = {"EPIC": "driving and epic", "MYSTERY": "tense and mysterious", "TENDER": "tender and warm", "PLAYFUL": "light and playful"}
LAID = {}                        # film id -> its made music at storysound's rate, for the mix that is being made now (score.wave, comicfilm.music)


# ------------------------------------------------------------------ is it wanted, and what it costs
def on(total):
    """A long film, the cell, and Google's key."""
    from whatifs import samplekinds as SK, score as SC
    return bool(S("FILM_MUSIC_MADE_ON", bool)) and float(total or 0) > SC.LONG_S and bool(SK._key("google"))


def _new():
    from whatifs import breath as BR
    return BR.new_sound()
def pieces_n(total): return 4 if (float(total) > 855 if _new() else float(total) >= 360) else 3      # one great moment a piece; three cover up to 855 s (3 x FIT_S), which leaves the fourth's price for a second try (1 Jan 2027; it was four from 360 s on)


def price_usd():
    from whatifs import sellers as SL
    return SL.usd(KIND)


def most_pieces():
    """So many pieces the cell of the most a film's music may cost (FILM_MUSIC_MAX_USD) pays for."""
    return max(0, int(float(S("FILM_MUSIC_MAX_USD") or 0) / price_usd() + 1e-9))


def most_inr():
    """The music's room in a film's price at most (costguard's line), in rupees."""
    return most_pieces() * price_usd() * S("USD_INR", float) if S("FILM_MUSIC_MADE_ON", bool) else 0.0


def usual_inr(total=525.0):
    """The music's usual rupees in one film, nothing while its cell is off."""
    return min(pieces_n(total), most_pieces()) * price_usd() * S("USD_INR", float) if S("FILM_MUSIC_MADE_ON", bool) else 0.0


def planned(total):
    """The pieces a film of `total` seconds orders: two or three, fewer where the cell pays fewer and they still cover it, else none (the library)."""
    n = min(pieces_n(total), most_pieces())
    return n if n * SONG_MOST_S >= float(total) else 0


def _looks_most_inr(p):
    """What the film's last looks may cost over their usual price: its music never takes the room of the check (31 Dec 2026: bought first, it left the check Rs 18 short, and a finished film was given up)."""
    from whatifs import paintalive as PA
    return PA._last_looks_inr(p.get("seconds"))


def left_inr(p):
    """What this film's music would still cost at today's price, nothing once it is ordered. It is kept free by no gate: it is bought last, out of what the stop has left, so it never takes a scene's
    room; only the stronger scene director gives way for it (flowplan.carries)."""
    from whatifs import comicfilm as CF
    total = float(p.get("seconds") or CF.ORDER_S[1])
    if p.get("music") is not None or not on(total) or not planned(total): return 0.0
    return planned(total) * price_usd() * S("USD_INR", float) + ASK_MOST_INR


# ------------------------------------------------------------------ the composer's paper: written by one who has read the story, checked and mended by code
def _mm(t): return f"{int(round(t)) // 60}:{int(round(t)) % 60:02d}"


def strongest(script, clock):
    """[(second, seconds of quiet before it)] of the film's three strongest moments, the strongest first: the deep one, then the climaxes and strikes, then the later ones."""
    from whatifs import stagesound as SO
    lines = SO._lines_of(script); every = SO.moments(script)
    if not every and (m := SO.told_moment(script, clock, [])): every = [m]
    deep = SO.deep_index(every, lines); got = []
    mark = lambda i: isinstance(i, int) and 0 <= i < len(lines) and isinstance(lines[i], dict) and (lines[i].get("climax") or lines[i].get("strike"))
    for k, m in enumerate(every):
        h = SO.lands(m, clock)
        if h is not None:
            a, _b = SO.hush_window(h, m, k == deep)
            got.append((0 if k == deep else 1 if mark(m.get("line")) else 2, -h, h, max(1, round(h - a))))
    for i in range(len(lines)):
        if mark(i) and (h := SO.lands({"line": i, "word": 0}, clock)) is not None: got.append((3, -h, h, 1))
    out = []
    for _rank, _neg, h, quiet in sorted(got):
        if len(out) < 3 and all(abs(h - x) > 10 for x, _q in out): out.append((round(h, 2), quiet))
    return out


COMPOSER = (
    "You are the composer of an animated story film for grown-ups. Read the story as it is told, line by line with the second each line begins, and write your paper for the music under the narrator's voice. "
    "Plain musical words only: no name of a person or a place, no sentence or phrase of the story, no artist, no song.\n"
    "Give: theme = the one feeling the main theme must leave behind; instruments = 4 to 6 that fit this kind of story AND this world (a film of another kind must not sound like this one); "
    "pace; first_five_seconds = how it begins, already inside the action, never a slow fade in; "
    "stretches = 8 to 14, covering second 0 to the last second without a hole, each change on the second of a line where the story turns, each with feeling, full (sparse, medium or full) and speed (slow, moving or fast); "
    "moments = the 3 or 4 great moments, spread over the film: one in the first 40 seconds, one near the middle, the greatest with at least 10 seconds of film after it; never on a joke or in a tender talk; "
    "each with at (the second it lands), quiet (1.5 to 3 seconds of near silence before it) and greatest (true for one); "
    "ending = resolved (under the last line) or open (only when the story ends on a question).\n"
    'Answer with JSON only: {"theme": "", "instruments": [""], "pace": "", "first_five_seconds": "", "stretches": [{"from": 0, "to": 40, "feeling": "", "full": "", "speed": ""}], "moments": [{"at": 0, "quiet": 2, "greatest": false}], "ending": ""}')
INSTRUMENTS = ("french horn", "alto flute", "bamboo flute", "bass clarinet", "cor anglais", "double bass", "felt piano", "music box", "hammered dulcimer", "frame drum", "hand drum", "bass drum", "tubular bells", "church bells",
               "acoustic guitar", "nylon guitar", "electric guitar", "bass guitar", "synth pad", "synth bass", "analog synth", "hang drum", "string section", "strings", "violin", "viola", "cello", "harp", "piano", "celesta",
               "glockenspiel", "vibraphone", "marimba", "xylophone", "flute", "piccolo", "oboe", "clarinet", "bassoon", "horns", "horn", "trumpet", "trombone", "tuba", "brass", "woodwinds", "timpani", "taiko", "snare", "cymbals",
               "percussion", "drums", "shaker", "tabla", "sitar", "oud", "erhu", "guzheng", "koto", "shakuhachi", "duduk", "accordion", "harmonium", "mandolin", "banjo", "fiddle", "bagpipes", "kalimba", "theremin", "waterphone",
               "organ", "bells", "dulcimer", "drone")
TOUCH = frozenset("low soft muted solo warm distant bowed plucked deep small big dark bright hushed tremolo pizzicato slow rolling brushed quiet heavy light high wooden".split())
FEELINGS = frozenset((
    "dread fear fearful unease uneasy tension tense suspense wonder wonderful awe chase urgency urgent danger dangerous loss grief sorrow sorrowful mourning hope hopeful triumph triumphant joy joyful relief tender tenderness warm warmth "
    "love longing loneliness lonely mystery mysterious curiosity curious playful mischief calm peace peaceful stillness still resolve resolute courage brave defiance defiant anger angry menace menacing horror despair desperate desperation "
    "anticipation excitement excited wistful nostalgia melancholy bittersweet pride proud determination determined shock surprise confusion doubt guilt regret gratitude release exhaustion cold isolation vast vastness majesty majestic serene "
    "serenity foreboding alarm panic struggle fight flight escape discovery homecoming farewell victory defeat sacrifice faith rising falling comedy comic irony secrecy stealth waiting anxious heroic ominous eerie gentle fragile soaring solemn "
    "restless driving epic light dark grave quiet growing building fading slowly sudden breathless relentless dreamlike intimate grand bold sharp heavy soft bright strange uncanny trembling swelling open bare lost found held "
    "stubborn fierce cautious tentative searching racing surging mounting lingering aching yearning reverent ancient vivid stark raw deep distant near weight patient hard hard-won won bitter sweet dawn night morning storm water fire air earth iron glass").split())
PACE = frozenset("slow very fast steady moderate moving driving lilting flowing pulse heartbeat march waltz free about beats beat minute bpm quicker slower unhurried relentless walking rolling three four time even then quickening".split())
ACTION = frozenset("begins begin already motion once hit pulse strike strikes surging racing inside action full first beat ostinato pattern rising figure running urgent stab swell sweep".split())
LINKS = frozenset("and with then to of into but a an the more less still from in on at no not against over under through after before toward beneath without by for that its is as than".split())
KIND_SOUND = {"POWER": (("french horn", "low strings", "timpani", "trombone", "taiko"), "steady and heavy"), "WISH": (("clarinet", "pizzicato strings", "marimba", "accordion", "celesta"), "light and moving"),
              "DANGER": (("low strings", "taiko", "french horn", "bass clarinet", "frame drum"), "driving"), "LOVE": (("felt piano", "solo cello", "harp", "warm strings", "clarinet"), "slow and flowing"),
              "MYSTERY": (("vibraphone", "bass clarinet", "bowed double bass", "celesta", "muted trumpet"), "slow and even"), "NATURE": (("alto flute", "harp", "warm strings", "french horn", "marimba"), "unhurried"),
              "ESCAPE": (("pizzicato strings", "snare", "cello", "french horn", "hand drum"), "fast"), "DETECTIVE": (("muted trumpet", "double bass", "vibraphone", "brushed snare", "clarinet"), "walking"),
              "TIME": (("music box", "felt piano", "cello", "glockenspiel", "synth pad"), "even, like a clock"), "MIND": (("marimba", "analog synth", "pizzicato strings", "bass clarinet", "piano"), "measured and even"),
              "THRONE": (("brass", "church bells", "low strings", "frame drum", "oboe"), "slow march"), "RISE": (("piano", "violin", "acoustic guitar", "bass drum", "strings"), "quickening"),
              "UNCANNY": (("waterphone", "bowed vibraphone", "low drone", "harp", "bass clarinet"), "slow and free")}
ANY_SOUND = (("piano", "strings", "clarinet", "harp", "hand drum"), "moving")
ARC = (("urgent and uneasy", "medium", "fast"), ("curious wonder", "sparse", "moving"), ("rising unease", "medium", "moving"), ("tense searching", "medium", "moving"), ("struggle and danger", "full", "fast"),
       ("quiet loss", "sparse", "slow"), ("fragile hope", "sparse", "slow"), ("driving chase", "full", "fast"), ("soaring triumph", "full", "moving"), ("warm release", "medium", "slow"))      # where a stretch's own lines say nothing
MARKS = {"sorrow": ("tender sorrow", "sparse", "slow"), "warm": ("tender and warm", "sparse", "slow"), "fear": ("tense and mysterious", "medium", "moving"), "anger": ("angry and driving", "full", "fast"),
         "joy": ("light and playful", "medium", "moving"), "wonder": ("wonder and awe", "medium", "slow")}
FACES = {"sad": "sorrow", "crying": "sorrow", "scared": "fear", "afraid": "fear", "angry": "anger", "happy": "joy", "laughing": "joy", "surprised": "wonder", "awed": "wonder"}


def _times(clock):
    """[(second it starts, second it ends)] of every line."""
    words = (clock or {}).get("words") or []
    return [(float(words[x["first"]]["t0"]), float(words[x["last"]]["t1"])) for x in (clock or {}).get("lines") or []]


def _plain(text, vocab, names):
    """Only the plain musical words of a text, in its order: never a name, never a sentence of the story."""
    got = [w for w in re.findall(r"[a-z]+(?:-[a-z]+)?|\d{2,3}", str(text or "").lower()) if w not in names and (w in vocab or w in LINKS or (w.isdigit() and vocab is PACE))]
    while got and got[-1] in LINKS: got.pop()
    while got and got[0] in LINKS: got.pop(0)
    return " ".join(got[:12]) if any(w not in LINKS for w in got) else ""


def _instrument(text):
    low = " " + " ".join(re.findall(r"[a-z]+", str(text or "").lower())) + " "
    for name in INSTRUMENTS:
        if f" {name} " in low:
            before = low.split(f" {name} ")[0].split()[-2:]
            return " ".join([w for w in before if w in TOUCH] + [name])
    return ""


def _soft(script, times, t):
    """Is the second `t` in a joke or a tender talk? A line marked as a turn, a strike or a danger never is."""
    from whatifs import score as SC, stagesound as SO
    lines = SO._lines_of(script); i = max([k for k, (a, _b) in enumerate(times) if a <= t + 0.05] or [0])
    l = lines[i] if i < len(lines) and isinstance(lines[i], dict) else {}
    if l.get("climax") or l.get("strike") or SO._truthy(l.get("danger")): return False
    return l.get("felt") == "warm" or any(SC._token_mood(x) in ("PLAYFUL", "TENDER") for x in [SC._tok(l.get("face"))] + SC._words_of(l.get("tone")) if x)


def _moments(got, total, script, times, hushes):
    """The great moments, mended: on their lines and on the film's own hushes, the greatest with 10 s after it, none in the last 8 s, none on a joke or a tender talk, 20 s apart, one in the first 40 s, one near the middle."""
    starts = [a for a, _b in times]; soft = lambda t: _soft(script, times, t)
    near = lambda t, lo=0.0, hi=None: min((x for x in starts if lo <= x <= (total - 10 if hi is None else hi)), key=lambda x: (soft(x), abs(x - t)), default=None)
    m = []
    for x in got:
        try: at = float(x["at"]); quiet = min(3.0, max(1.5, float(x.get("quiet") or 2)))
        except (TypeError, ValueError, KeyError): continue
        if not 0 <= at <= total: continue
        line = min(starts, key=lambda y: abs(y - at), default=at); m.append({"at": line if abs(line - at) <= 4 else at, "quiet": quiet, "rank": 0 if x.get("greatest") is True else 2})
    if m and not any(x["rank"] == 0 for x in m): m[-1]["rank"] = 0
    for x in m:
        h = next((h for h, _q in hushes if abs(h - x["at"]) <= 10), None)
        if h is not None: x["at"], x["hush"] = h, True
    if hushes and hushes[0][0] <= total - 10:      # the film's deepest hush IS the greatest moment: the hush and the rise fall on one second
        h = hushes[0][0]; m = [x for x in m if x["rank"] and abs(x["at"] - h) >= 20] + [{"at": h, "quiet": 3.0 if not m else max(x["quiet"] for x in m), "rank": 0, "hush": True}]
    for x in m:
        if x["rank"] == 0 and x["at"] > total - 10: x["at"] = near(total - 10, 0, total - 10) or max(0.0, total - 12); x.pop("hush", None)
        if not x.get("hush") and soft(x["at"]):
            other = near(x["at"], x["at"] - 20, min(total - 10, x["at"] + 20))
            if other is not None and not soft(other): x["at"] = other
            elif x["rank"]: x["rank"] = 9
    keep = []
    for x in sorted((x for x in m if x["rank"] < 9 and x["at"] <= total - 8), key=lambda x: (x["rank"], x["at"])):
        if all(abs(x["at"] - y["at"]) >= 20 for y in keep): keep.append(x)
    for lo, hi, want in ((6.0, 40.0, 25.0), (0.35 * total, 0.65 * total, 0.5 * total)):
        held = [x for x in keep if (x["at"] <= hi if lo == 6.0 else lo <= x["at"] <= hi)]
        if held: held[0]["slot"] = True; continue
        at = near(want, lo, hi)
        if at is None or any(x["rank"] == 0 and abs(x["at"] - at) < 20 for x in keep): continue
        keep = [x for x in keep if abs(x["at"] - at) >= 20] + [{"at": at, "quiet": 2.0, "rank": 1, "slot": True}]
    while len(keep) < 3:
        room = [x for x in starts if 6 <= x <= total - 10 and all(abs(x - y["at"]) >= 20 for y in keep)]
        if not room: break
        keep.append({"at": max(room, key=lambda x: (not soft(x), min([abs(x - y["at"]) for y in keep] or [x]))), "quiet": 2.0, "rank": 2})
    order = sorted(keep, key=lambda x: (x["rank"] != 0, not x.get("slot"), x["rank"], x["at"]))      # which are kept where fewer pieces are bought: the greatest, the first 40 s, the middle
    return [{"at": round(x["at"], 2), "quiet": x["quiet"], "great": x["rank"] == 0, "keep": k} for k, x in sorted(enumerate(order[:4]), key=lambda kx: kx[1]["at"])]


def _stretches(got, total, times):
    """[(from, to, feeling, full, speed)] without a hole, each change on a line; None = a hole or too few: not a paper."""
    rows = []
    for x in got or []:
        try: a, b = max(0.0, float(x["from"])), min(total, float(x["to"]))
        except (TypeError, ValueError, KeyError): continue
        if b > a: rows.append((a, b, x))
    out, cur = [], 0.0
    for a, b, x in sorted(rows, key=lambda r: r[0]):
        if a - cur > 8: return None
        if b - cur >= 3: out.append([cur, b, x]); cur = b
    if not out or cur < total - 8: return None
    out[-1][1] = total
    for k in range(1, len(out)):
        t = min((a for a, _b in times), key=lambda y: abs(y - out[k][0]), default=out[k][0])
        if abs(t - out[k][0]) <= 5 and out[k - 1][0] + 3 <= t <= out[k][1] - 3: out[k - 1][1] = out[k][0] = t
    while len(out) > 14:
        k = min(range(1, len(out)), key=lambda k: out[k][1] - out[k][0]); out[k - 1][1] = out[k][1]; del out[k]
    if len(out) < 5: return None
    full = {"sparse": "sparse", "thin": "sparse", "medium": "medium", "full": "full", "big": "full", "dense": "full"}; speed = {"slow": "slow", "moving": "moving", "medium": "moving", "fast": "fast", "quick": "fast"}
    return [[round(a, 2), round(b, 2), str(x.get("feeling") or ""), full.get(str(x.get("full") or "").strip().lower(), "medium"), speed.get(str(x.get("speed") or "").strip().lower(), "moving")] for a, b, x in out]


def read_paper(raw, script, clock, total):
    """The composer's answer checked and mended (small faults by code); None = no readable paper."""
    if not isinstance(raw, dict) or not isinstance(raw.get("moments"), list) or not isinstance(raw.get("instruments"), list): return None
    from whatifs import tellkind as TK
    times = _times(clock); total = float(total); parts = _stretches(raw.get("stretches") if isinstance(raw.get("stretches"), list) else [], total, times)
    if not parts: return None
    names = {w for who in ((script.get("paper") or {}).get("people") or []) if isinstance(who, dict) for w in re.findall(r"[a-z]+", str(who.get("name") or "").lower())}
    sound, pace = KIND_SOUND.get(TK.of(script.get("paper")), ANY_SOUND)
    said = list(dict.fromkeys(filter(None, (_instrument(x) for x in raw["instruments"] if not names & set(re.findall(r"[a-z]+", str(x).lower()))))))[:6]
    said += [x for x in sound if x not in said][:max(0, 4 - len(said))]
    for k, x in enumerate(parts): x[2] = _plain(x[2], FEELINGS | TOUCH, names) or (parts[k - 1][2] if k else "tense")
    moments = _moments(raw["moments"], total, script, times, strongest(script, clock))
    last = str((_lines(script) or [""])[-1]).strip()
    return {"theme": _plain(raw.get("theme"), FEELINGS | TOUCH, names), "instruments": said, "pace": _plain(raw.get("pace"), PACE, names) or pace, "opening": _plain(raw.get("first_five_seconds"), FEELINGS | ACTION | PACE | TOUCH | {w for name in INSTRUMENTS for w in name.split()}, names),
            "stretches": parts, "moments": moments, "open": last.endswith("?")}      # open only, and always, when the story ends on a question


def _lines(script):
    from whatifs import stagesound as SO
    return [str(x.get("say") or x.get("text") or "") if isinstance(x, dict) else str(x) for x in SO._lines_of(script)]


def _mark(line):
    """What a line's own marks say of its feeling; "" = nothing."""
    from whatifs import stagesound as SO
    if not isinstance(line, dict): return ""
    if line.get("felt") == "warm": return "warm"
    if SO._truthy(line.get("sad")): return "sorrow"
    if SO._truthy(line.get("danger")) or line.get("felt") == "suspense": return "fear"
    return next((FACES[w] for w in re.findall(r"[a-z]+", f"{line.get('face') or ''} {line.get('tone') or ''}".lower()) if w in FACES), "")


def code_paper(script, clock, total):
    """Today's way, mended, where no readable paper came: ten stretches on the film's own lines, each with the feeling its lines are marked with (else the place in the story), the kind's own instruments, the moments spread and none at the end."""
    from whatifs import stagesound as SO, tellkind as TK
    total = float(total); times = _times(clock); lines = SO._lines_of(script); sound, pace = KIND_SOUND.get(TK.of(script.get("paper")), ANY_SOUND)
    cuts = [0.0]
    for k in range(1, len(ARC)):
        t = min((a for a, _b in times), key=lambda x: abs(x - total * k / len(ARC)), default=total * k / len(ARC))
        if t - cuts[-1] >= 5 and total - t >= 5: cuts.append(round(t, 2))
    parts = []
    for k, (a, b) in enumerate(zip(cuts, cuts[1:] + [total])):
        marks = [_mark(line) for line, (t, _e) in zip(lines, times) if a - 0.05 <= t < b - 0.05]; top = max(set(marks) - {""}, key=lambda m: (marks.count(m), m), default="")
        feeling, full, speed = MARKS[top] if top and marks.count(top) >= 0.4 * len(marks) else ARC[round(k * (len(ARC) - 1) / max(1, len(cuts) - 1))]
        if parts and parts[-1][2] == feeling: parts[-1][1] = round(b, 2)
        else: parts.append([round(a, 2), round(b, 2), feeling, full, speed])
    hushes = strongest(script, clock)
    return {"theme": "", "instruments": list(sound), "pace": pace, "opening": "", "stretches": parts,
            "moments": _moments([{"at": h, "quiet": q, "greatest": k == 0} for k, (h, q) in enumerate(hushes)], total, script, times, hushes), "open": str((_lines(script) or [""])[-1]).strip().endswith("?")}


def _ask(role, prompt, system, episode):
    from whatifs import comicwrite as CW, models as M
    was = list(M.STEP_EFFORT); M.STEP_EFFORT[:] = ["medium", role]
    try: return CW._door(role, prompt, system, max_tokens=1600, episode=episode, step="composer")
    finally: M.STEP_EFFORT[:] = was


def compose(p, script, clock, total, ask=None):
    """The film's composer's paper: asked at most twice, never over ASK_MOST_INR, inside the film's stop, every paid answer kept; code_paper where no readable one came."""
    from whatifs import comicfilm as CF, comicwrite as CW, firsttry as FT, governor as G, models as M, storymix as MX, tellkind as TK, worse as WS
    kept = p["music"]
    if kept.get("paper"): return kept["paper"]
    prompt = (f"KIND: {KIND_WORDS.get(TK.of(script.get('paper')), 'a drama')}\n{MX.music(script.get('paper'))}THE FILM LASTS {total:.0f} SECONDS.\nTHE STORY AS IT IS TOLD (the second each line begins | the line):\n"
              + "\n".join(f"{a:.0f}|{line}" for (a, _b), line in zip(_times(clock), _lines(script))))
    tokens = (len(COMPOSER) + len(prompt)) // 4; role = min(READERS, key=lambda r: CW.price(r, (tokens, ASK_OUT))); est = CW.price(role, (tokens, ASK_OUT))
    for k in range(2):
        key = f"{p['id']}|composer|{hashlib.sha256(prompt.encode()).hexdigest()[:16]}|{k}"; got = CF.look_kept(key)
        if got is None:
            if kept.get("ask_inr", 0.0) + est > ASK_MOST_INR + 1e-9 or not CF._fits(p, est + _looks_most_inr(p), "pictures") or not G.extras_allowed(est, kind="film", ref=p["id"])[0]: break
            M.forget_call()
            try: got = (ask or _ask)(role, prompt + (f"\n{said}" if (said := FT.taught("composer")) else ""), COMPOSER, p["id"])      # the kept answer's name stays that of the story alone
            except Exception as e: log(f"comic film {p['id']}: the composer's paper could not be read ({type(e).__name__}: {scrub(e)[:80]})", "WARN", p["id"])
            cost = float(M.last_call().get("usd") or 0) * S("USD_INR", float)
            kept["ask_inr"] = round(kept.get("ask_inr", 0.0) + cost, 2); CF._keep(p)
            if got is None and cost <= 0: continue      # nothing was paid: nothing is kept, the second ask follows
            CF.keep_look(key, got if got is not None else {"unreadable": True})
        paper = read_paper(got, script, clock, total)
        if paper: kept.update(paper=paper, by="composer"); CF._keep(p); return paper
        FT.learn("composer", "unreadable", p["id"], "fallback")
        break      # K83: a paid paper nobody can read is not paid for again: code writes it (code_paper)
    log(f"comic film {p['id']}: no readable composer's paper: its music is ordered by code", "WARN", p["id"])
    WS.note(p, "code_music")
    kept.update(paper=code_paper(script, clock, total), by="code"); CF._keep(p); return kept["paper"]


# ------------------------------------------------------------------ the orders: one piece a great moment, built by code from the paper
def _seams(moments, parts, times, total):
    """Where one piece gives way to the next: on a line of the quietest stretch between their two moments."""
    rank = {"sparse": 0, "medium": 1, "full": 2}; out = [0.0]
    for x, y in zip(moments, moments[1:]):
        lo, hi = x["at"] + 10, y["at"] - 6; mid = (x["at"] + y["at"]) / 2
        cands = [(a, a - times[k - 1][1] if k else 0.0) for k, (a, _b) in enumerate(times) if lo <= a <= hi] or [(mid, 0.0)]
        full = lambda t: next((rank[f] for a, b, _fe, f, _s in parts if a <= t < b), 1)
        out.append(round(min(cands, key=lambda c: (full(c[0]), -round(c[1], 1), abs(c[0] - mid)))[0], 2))
    return out + [round(float(total), 2)]


def _words(paper, kind, k, n, a, b, m, secs):
    """One piece's order, in the ORDER of its events (the maker follows the order, not the seconds): the stretches with the one great moment where it falls."""
    line = lambda x, y, f: [f"{_mm(x - a)} to {_mm(y - a)}: {f[2]}, {f[3]}, {f[4]}."] if y - x > 2 else []
    great = (f"At about {_mm(m['at'] - a)}: near silence for {m['quiet']:g} seconds, then the music rises at once and hard: the one great moment of this part"
             + (", the greatest of the whole film, the theme at its fullest." if m["great"] else "."))
    events, told = [], False
    for f in paper["stretches"]:
        x, y = max(f[0], a), min(f[1], b, a + secs)      # nothing is listed past the length ordered
        if not told and x <= m["at"] < y: events += line(x, m["at"], f) + [great] + line(m["at"], y, f); told = True
        else: events += line(x, y, f)
    late = m["at"] - a >= secs      # a great moment after the piece's end is not ordered of it
    if not told and not late: events.append(great)
    theme = ("One clear main theme that a viewer could hum: state it early and keep coming back to it." if k == 0 else "The main theme of the attached recording returns, the same tune, developed.")
    end = ("End: left open on a held, unresolved note, because the story ends on a question." if paper["open"] else "End: the theme resolves under the last line and comes to rest on a finished note.") if k == n - 1 else "End on a quiet held note from which the next part can grow."
    return "\n".join(x for x in (
        "Instrumental only: film score for one part of an animated story film for grown-ups of 18 to 34. There is no singing, no choir, no humming voice, no spoken words, no lyrics and no sound effects. Do not imitate any artist or song.",
        f"The story is {kind}.", f"The one feeling the theme must leave behind: {paper['theme']}." if paper["theme"] else "", f"Instruments: {', '.join(paper['instruments'])}.", f"Pace: {paper['pace']}.", theme,
        "The first five seconds: already inside the action, never a slow fade in." + (f" {paper['opening'].capitalize()}." if paper["opening"] else "") if k == 0 else "",
        f"Length: {_mm(secs)}.", "In this order:", *events, "All of it is colour under a narrator's voice: leave room for speech, no loud peaks." if late else "Only this one great moment; the rest is colour under a narrator's voice: leave room for speech, no other loud peaks.", end) if x)


COMEDY = re.compile(r"\b(comedy|comic|playful|mischief|irony)\b")
TOYS = re.compile(r"pizzicato|accordion|marimba|ukulele|kazoo|toy|xylophone|whistl")


def _no_comedy(paper):
    """The paper without comedy music (PLAY_MUSIC_ON FALSE): a funny stretch is quiet and warm, and the instruments of a cartoon are not ordered."""
    left = [x for x in paper["instruments"] if not TOYS.search(x)]
    return dict(paper, theme="" if COMEDY.search(paper.get("theme") or "") else paper.get("theme"), stretches=[[f[0], f[1], "quiet and warm", "sparse", "slow"] if COMEDY.search(str(f[2])) else f for f in paper["stretches"]],
                opening=COMEDY.sub("", paper.get("opening") or "").strip(), instruments=(left + [x for x in ("felt piano", "warm strings", "clarinet", "cello") if x not in left])[:max(4, len(left))] if len(left) < len(paper["instruments"]) else left)


def orders(script, clock, total, n=None, paper=None):
    """The film's music orders, one a great moment: {"a", "b" (film seconds it covers), "secs" (ordered), "at" (its moment), "moments", "spans" [(from, to, how full) as shares of the piece], "words"}."""
    from whatifs import tellkind as TK
    total = float(total); paper = paper or code_paper(script, clock, total); n = max(1, min(n or pieces_n(total), len(paper["moments"])))
    mine = sorted(sorted(paper["moments"], key=lambda x: x["keep"])[:n], key=lambda x: x["at"]); bounds = _seams(mine, paper["stretches"], _times(clock), total)
    kind = KIND_WORDS.get(TK.of(script.get("paper")), "a drama"); out = []
    from whatifs import score as SC
    if SC.grown(script): kind = kind.replace(", a comedy", ""); paper = _no_comedy(paper)
    for k, (a, b) in enumerate(zip(bounds, bounds[1:])):
        m = mine[k]; secs = min(SONG_MOST_S, b - a + SPARE_S)
        spans = [((max(x, a) - a) / (b - a), (min(y, b) - a) / (b - a), full) for x, y, _f, full, _s in paper["stretches"] if min(y, b) - max(x, a) > 3]
        inside = m["at"] - a < secs      # a great moment after the piece's end is no moment of it, for lay either
        out.append({"a": a, "b": b, "secs": secs, "at": m["at"] if inside else None, "moments": [(m["at"], m["quiet"])] if inside else [], "spans": spans, "words": _words(paper, kind, k, len(mine), a, b, m, secs)})
    return out


# ------------------------------------------------------------------ the one listening
def _load(path, sr=None):
    """(mono, rate) of an audio file; by ffmpeg where soundfile cannot read it."""
    import soundfile as sf
    try: x, r = sf.read(path, dtype="float32")
    except Exception:
        with tempfile.TemporaryDirectory() as d:
            wav = os.path.join(d, "x.wav")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vn", "-ac", "1", "-ar", "48000", wav], check=True, timeout=600); x, r = sf.read(wav, dtype="float32")
    x = x.mean(1) if x.ndim > 1 else x
    if sr and r != sr and len(x):
        x = np.interp(np.linspace(0, len(x) - 1, int(len(x) * sr / r)), np.arange(len(x)), x).astype(np.float32); r = sr
    return x, r


def _rms(x): return float(np.sqrt(np.mean(np.square(x, dtype=np.float64)))) if len(x) else 0.0


def voiced(words):
    """Are these words a voice in the music? [(t0, t1, word)] of the speech reader; what it makes up over music alone does not count."""
    real = [w for w in words or [] if not re.search(r"[\[\]()]", str(w[2])) and (t := re.sub(r"[^a-z']", "", str(w[2]).lower())) and t not in MADE_UP]
    return len(real) >= VOICE_WORDS


def listen(path, want_s, reader=None, spans=(), noted=()):
    """What is wrong with a piece ("" = nothing): too loud, a voice in it, or cut off. The ear is the free speech reader that hears every finished film (voiceheard); no model is paid."""
    from whatifs import voiceheard as VH
    x, sr = _load(path); dur = len(x) / sr if sr else 0.0; level = _rms(x); db = 20 * math.log10(level + 1e-9)
    if dur < SHORT_SHARE * want_s: return f"cut off: {dur:.0f} s of {want_s:.0f} s"
    if db < SILENT_DB: return "cut off: silent"
    if "loud" not in noted and (db > LOUD_DB or float(np.mean(np.abs(x) >= 0.999)) > CLIPPED): return "too loud"
    if "end" not in noted and _rms(x[-int(0.15 * sr):]) > END_SHARE * level: return "cut off: it stops at full level"
    if "flat" not in noted and len({f for *_x, f in spans}) > 1:      # the paper asked for changes: measured on the ordered stretches (laid on the piece's own length)
        heard_db = [20 * math.log10(_rms(x[int(a * len(x)):int(b * len(x))]) + 1e-9) for a, b, _f in spans if int(b * len(x)) > int(a * len(x))]
        if heard_db and max(heard_db) - min(heard_db) < FLAT_DB: return "flat: its loudness hardly moves"
    heard = reader(path) if reader else (None if FAKE or not VH.on() else VH._whisper_words(path))
    return "a voice in it" if voiced(heard) else ""


PETTY = {"too loud": "loud", "cut off: it stops at full level": "end", "flat: its loudness hardly moves": "flat"}      # K83: no piece is bought again for these


def _filtered(path, af):
    """The piece through one ffmpeg filter, in its own place. True = done."""
    out = path + ".mended.mp3"
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vn", "-af", af, "-b:a", "192k", out], check=True, timeout=600, capture_output=True); os.replace(out, path); return True
    except Exception as e:
        log(f"its music could not be mended by code ({type(e).__name__}): it plays as it came", "WARN"); return False


def mended(path, want_s, reader=None, spans=()):
    """(what is still wrong that only a new piece mends, "" = nothing; what was mended or noted for nothing). A level too high is turned down, a stop at full level is faded out, a flat piece is a note."""
    noted, did = [], []
    while True:
        fault = listen(path, want_s, reader, spans, noted)
        if fault not in PETTY: return fault, did
        noted.append(PETTY[fault]); did.append(fault)
        if PETTY[fault] == "flat": continue
        x, sr = _load(path)
        if PETTY[fault] == "loud": _filtered(path, f"volume={min(0.0, LOUD_DB - 3 - 20 * math.log10(_rms(x) + 1e-9), -3.0):.1f}dB")
        else: _filtered(path, f"afade=t=out:st={max(0.0, len(x) / sr - 2.0):.2f}:d=2")


# ------------------------------------------------------------------ cut so that the rise meets the moment
def _rise(x, sr, target):
    """The second of the piece's great moment, wherever the maker put it: the quiet before (2 s), then the loudest rise (the next 3 s); of equals the one nearest `target`. None = no clear rise."""
    hop = sr // 10; e = np.array([float(np.mean(np.square(x[i:i + hop], dtype=np.float64))) for i in range(0, len(x) - hop + 1, hop)])
    total = np.concatenate([[0.0], np.cumsum(e)]); t = np.arange(20, len(e) - 30 + 1)
    if not len(t): return None
    after = (total[t + 30] - total[t]) / 30; gain = np.log((after + 1e-8) / ((total[t] - total[t - 20]) / 20 + 1e-8)); score = gain + np.log((after + 1e-8) / (float(np.median(e)) + 1e-8))
    k = int(np.lexsort((np.abs(t - target * 10), -np.round(score, 2)))[0])
    return int(t[k]) / 10.0 if float(gain[k]) > math.log(2.0) else None


RISE_DB = ((-6.0, 0.0), (-1.0, -4.0), (-0.05, -4.0), (0.15, 3.0), (6.0, 3.0), (12.0, 0.0))      # seconds from the great moment, and how much louder the music is there
def lifted(y, sr, target):
    """A piece that does not rise by itself at the great moment rises there by its level: it goes back before it and stands up on it."""
    if len(y) < sr: return y
    t = np.arange(len(y)) / sr - target; return (y * 10 ** (np.interp(t, *zip(*RISE_DB)) / 20)).astype(np.float32)


def _cross(a, b, k):
    """b after a, the last k samples of a crossing over into the first k of b."""
    k = max(0, min(k, len(a), len(b)))
    if not k: return np.concatenate([a, b])
    u = np.linspace(0, np.pi / 2, k, dtype=np.float32)
    return np.concatenate([a[:-k], a[-k:] * np.cos(u) + b[:k] * np.sin(u), b[k:]])


OPEN_S, CLOSE_S, AIR_HZ, FLOOR_HZ, AIR_MOST_DB, AIR_AIM_DB = 5.0, 8.0, 400.0, 120.0, 5.0, -3.0
def even(x, sr):
    """Every piece as clear as the next one on a phone: what lies over AIR_HZ is lifted towards AIR_AIM_DB of the whole, by AIR_MOST_DB at most, and as much is taken off below FLOOR_HZ."""
    if len(x) < sr // 10: return x
    X = np.fft.rfft(np.asarray(x, np.float64)); f = np.maximum(np.fft.rfftfreq(len(x), 1 / sr), 1.0); p = np.abs(X) ** 2; whole = p.sum()
    if whole <= 1e-12: return x
    g = min(AIR_MOST_DB, max(0.0, AIR_AIM_DB - 10 * math.log10(p[f > AIR_HZ].sum() / whole + 1e-12)))
    return x if g < .1 else np.fft.irfft(X * 10 ** (g * np.interp(np.log(f), np.log([90, 150, 320, 480]), [-1, 0, 0, 1]) / 20), len(x)).astype(np.float32)


def _sounding(x):
    """The piece without the silence behind its last note."""
    loud = np.flatnonzero(np.abs(x) > .003 * (np.abs(x).max() + 1e-12)); return x[:loud[-1] + 1] if len(loud) else x


def cut_to(x, sr, rise, target, n, opens=False, ends=False):
    """`n` samples of the piece in which its second `rise` falls on second `target`: its head is left out, or its quiet run-up is played again before it; a short end is played again. opens = it opens the film: its first
    OPEN_S are always heard whole, what is left out lies behind them. ends = it closes the film: it crosses over into its own ordered end, which comes to rest as the film does."""
    if opens and rise - target > .05 and target > OPEN_S + 2 * JOIN_S and (rise - OPEN_S) * sr < len(x):
        a = int((OPEN_S + JOIN_S) * sr); return _cross(x[:a], cut_to(x, sr, rise, target - OPEN_S, n - int(OPEN_S * sr), ends=ends), int(JOIN_S * sr))[:n]
    if ends:
        x = _sounding(x); close = min(CLOSE_S, n / sr - target - 3.0); y = cut_to(x, sr, rise, target, n)
        if close < 3.0 or len(x) < (close + JOIN_S) * sr: return y
        k = int(JOIN_S * sr); e = int(close * sr); return _cross(y[:n - e + k], x[-e:], k)
    k = int(JOIN_S * sr); shift = int(round((rise - target) * sr))
    if shift >= 0: y = x[shift:]
    else:
        run = x[:max(int(1.0 * sr), int((rise - 2.0) * sr))]; head = run      # never what comes after the rise
        while len(head) < k - shift: head = _cross(head, run, min(k, len(run) // 2))
        y = _cross(head[:k - shift], x, k)
    while len(y) < n and len(x): y = _cross(y, x[-min(len(x), n - len(y) + k):], min(k, len(y) // 2, len(x) // 2))
    return np.pad(y[:n], (0, max(0, n - len(y))))


def lay(pieces, total, sr):
    """The whole film's music from its kept pieces [{"path", "a", "b", "at"}]: each cut to its moment, at the bed's level, crossing over at the borders."""
    from whatifs.shortab import BED_RMS
    n = int(total * sr); out = np.zeros(n, dtype=np.float32)
    for i, P in enumerate(pieces):
        x, _r = _load(P["path"], sr); x = even(x, sr) if _new() else x; x = x * (BED_RMS / (_rms(x) + 1e-9))
        i0 = max(0, int((P["a"] - (JOIN_S / 2 if i else 0)) * sr)); i1 = n if i == len(pieces) - 1 else min(n, int((P["b"] + JOIN_S / 2) * sr))
        at = P.get("at"); target = (at - i0 / sr) if at is not None else 0.0
        if at is not None and not 0.0 <= target < len(x) / sr: at, target = None, 0.0      # a moment outside the piece (a piece kept before this rule): played from its start, no run-up looped
        found = _rise(x, sr, target) if at is not None else 0.0; rise = target if found is None else found
        y = np.array(cut_to(x, sr, rise, target, i1 - i0, _new() and not i, _new() and i == len(pieces) - 1), dtype=np.float32); y = lifted(y, sr, target) if found is None and S("LAST_MENDS_ON", bool) else y; k = min(int(JOIN_S * sr), len(y))
        u = np.linspace(0, np.pi / 2, k, dtype=np.float32)
        if i: y[:k] *= np.sin(u)
        if i < len(pieces) - 1: y[-k:] *= np.cos(u)
        out[i0:i1] += y[:i1 - i0]
    return out


def stand_in(path, seed):
    """Offline (WI_FAKE): a soft tone that rises and ends, so a rehearsal mixes a film with made music at no cost."""
    import soundfile as sf
    sr = 8000; secs = 150.0; t = np.arange(int(secs * sr)) / sr; f = 196 + int(hashlib.md5(str(seed).encode()).hexdigest()[:4], 16) % 200
    x = np.sin(2 * np.pi * f * t) * np.where(t < 40, 0.03, 0.2) * np.clip((secs - t) / 4.0, 0.0, 1.0)
    with open(path, "wb") as h: sf.write(h, x.astype(np.float32), sr, format="WAV", subtype="PCM_16")
    return path


# ------------------------------------------------------------------ bought once, kept with the film
def _heard_before(sha, fid):
    return any(r.get("kind") == SEEN and r.get("id") == sha and r.get("short_id") != fid for r in store().rows("Stories"))


def _reference(path, wd):
    """The first piece's opening as the next one's reference: (bytes, mime), or None."""
    out = os.path.join(wd, "music_ref.mp3")
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-t", str(REF_S), "-vn", "-b:a", "128k", out], check=True, timeout=300)
        with open(out, "rb") as f: return f.read(), "audio/mpeg"
    except Exception as e:
        log(f"the reference of a film's theme was not cut ({scrub(e)[:80]}): the next piece is ordered by its words alone", "WARN"); return None


LATER, WAITS_MOST = "later", 2      # a job with too few minutes left leaves the piece to the next one: no failure; a film waits for it so many times at most
def _covered(pieces, slots, n):
    """The film's `n` stretches from the pieces there are: a stretch whose own piece failed is played by its nearest neighbour's, begun anew and laid on that stretch's own moment."""
    own = {x.get("k", i): x for i, x in enumerate(pieces)}
    if len(own) >= n: return [own[k] for k in sorted(own)]
    return [own[k] if k in own else dict(own[min(own, key=lambda q: (abs(q - k), q))], k=k, **{x: slots[k][x] for x in ("a", "b", "at")}) for k in range(n)]


REST_FILMS, SAME_TOOLS = 3, 2      # a piece rests for so many films before it may play again; it shares so many instruments with the film it goes to
def _felt(paper, a, b, at):
    """What a piece of music was asked for: (the words of the feeling it carries longest, how full, how fast, the words of the feeling its great moment lies in)."""
    parts = [(min(y, b) - max(x, a), f, full, speed, at is not None and x <= at < y) for x, y, f, full, speed in paper.get("stretches") or [] if min(y, b) > max(x, a)]
    if not parts: return None
    most = lambda i: max({q[i] for q in parts}, key=lambda v: (sum(q[0] for q in parts if q[i] == v), str(v))); words = lambda t: {w for w in str(t).split() if w in FEELINGS}
    return words(most(1)), most(2), most(3), words(next((q[1] for q in parts if q[4]), ""))


def _great(paper, a, b): return any(m.get("great") and a <= m["at"] < b for m in paper.get("moments") or [])


def _borrow(p, k, order, wd):
    """1 Jan 2027: a middle piece of this film out of an EARLIER film of ours instead of a new one; True = it is laid in. Only where a viewer of both films would not notice: never the opening, never the piece of the greatest
    moment, of neither film; the same kind of story, the same feelings asked for in the whole and at the moment, as full and as fast, instruments in common; long enough. Never in two films in a row, never a piece of the last
    REST_FILMS films (one that was given up counts for nothing: nobody heard it), no piece a third time. Any fault = the piece is made new, as before."""
    from whatifs import comicfilm as CF, setfilm as SF
    kept = p["music"]; fid = str(p["id"]); mine = kept.get("paper") or {}; want = _felt(mine, order["a"], order["b"], order["at"])
    if not S("MUSIC_AGAIN_ON", bool) or not k or not want or not want[0] or order["at"] is None or _great(mine, order["a"], order["b"]): return False
    try:
        began = lambda d, r: str(d.get("begun") or r.get("ts") or "")
        films = sorted(((began(d, r), str(d.get("id")), d["music"]) for r, d in CF.papers() if CF._alive(r) and isinstance(d.get("music"), dict) and d["music"].get("pieces") and str(d.get("id")) != fid), key=lambda x: x[:2])
        if not films or any("from" in x for x in films[-1][2]["pieces"]): return False
        twice = {x["sha"] for m in [kept] + [m for _t, _f, m in films] for x in m["pieces"] if "from" in x}
        for _t, other, m in reversed(films[:-REST_FILMS]):
            paper = m.get("paper") or {}
            if not kept.get("kind") or m.get("kind") != kept["kind"] or len(set(paper.get("instruments") or []) & set(mine.get("instruments") or [])) < SAME_TOOLS: continue
            for x in m["pieces"]:
                if not x.get("k") or "from" in x or x["sha"] in twice or x.get("at") is None or _great(paper, x["a"], x["b"]): continue
                had = _felt(paper, x["a"], x["b"], x["at"])
                if not had or not had[0] & want[0] or had[1:3] != want[1:3] or not (had[3] & want[3] or had[3] == want[3]): continue
                if x["b"] - x["a"] < SHORT_SHARE * (order["b"] - order["a"]): continue
                with tempfile.TemporaryDirectory() as d:
                    SF._back({"id": other}, d, "music"); src = os.path.join(d, x["file"])
                    with open(src, "rb") as f: data = f.read()
                if hashlib.sha256(data).hexdigest() != x["sha"]: continue
                name = f"music_{k + 1}.mp3"
                with open(os.path.join(wd, name), "wb") as f: f.write(data)
                kept["pieces"].append({"k": k, "file": name, "a": order["a"], "b": order["b"], "at": order["at"], "sha": x["sha"], "from": other}); CF._keep(p)
                log(f"comic film {fid}: piece {k + 1} of its music is one of ours from an earlier film, asked for with the same feeling: nothing is bought", "INFO", fid); return True
    except Exception as e: log(f"comic film {fid}: no earlier piece of ours could be laid ({type(e).__name__}: {scrub(e)[:80]}): a new one is made", "WARN", fid)
    return False


def _buy(p, k, order, wd, ref, reader):
    """Piece k (0-based) of the film: bought, heard, and once again where it is bad. The file's name, or "" = none that can be laid."""
    from whatifs import comicfilm as CF, firsttry as FT, governor as G, sellers as SL, setfilm as SF, shorts2 as SH
    fid = p["id"]; kept = p["music"]; path = os.path.join(wd, f"music_{k + 1}.mp3"); one = price_usd(); want = order["secs"]
    bought = kept.setdefault("bought", {}); row = f"musicbought{k + 1}"      # a paid piece nobody has judged yet: its file, in his Drive, on the paper
    if kept["asked"].get(str(k), 0) and os.path.isfile(path) and str(k) not in (kept.get("heard") or {}): bought.setdefault(str(k), os.path.basename(path))      # Job 125 (7): paid by a job that was killed before it was written down: heard first, never deleted
    while str(k) in bought or kept["asked"].get(str(k), 0) < TRIES:
        if str(k) in bought:
            if not os.path.isfile(path):
                try: SF._back(p, wd, row)
                except Exception as e: kept["faults"].append(f"its paid piece did not come down ({type(e).__name__})"); return ""      # nothing is bought again: the next job fetches it
            if os.path.isfile(path):
                if made := _judged(p, k, order, path, reader): return made
                continue
            bought.pop(str(k))      # it is in no Drive and on no disk
            continue
        inr = one * S("USD_INR", float) * (kept["n"] - k); left = SH.time_left_min()
        if kept["usd"] + one > float(S("FILM_MUSIC_MAX_USD") or 0) + 1e-9: kept["faults"].append("the most its music may cost is reached"); return ""
        if left is not None and left < NEED_MIN: kept["faults"].append("no time left in this job"); return LATER
        if not CF._fits(p, inr + _looks_most_inr(p), "pictures") or not G.extras_allowed(inr, kind="film", ref=fid)[0]: kept["faults"].append("no room for it under the film's stop or the month"); return ""
        kept["asked"][str(k)] = kept["asked"].get(str(k), 0) + 1; kept["usd"] = round(kept["usd"] + one, 4); CF._keep(p)      # written down before the money goes: a killed job does not ask for ever
        words = order["words"] + (f"\n{said}" if (said := FT.taught("music")) else "")      # what came back before, this film's own first try with it
        try: SL.buy(KIND, words, fid, path, refs=[ref] if ref else ())
        except SL.Declined as e:
            if SL.booked_inr() is None: kept["usd"] = round(kept["usd"] - one, 4)      # blocked requests are not billed (Google's page)
            ref = None; kept["faults"].append(f"declined: {scrub(e)[:80]}"); continue
        if not os.path.isfile(path): continue
        bought[str(k)] = os.path.basename(path)
        try: SF._store(p, row, wd, [bought[str(k)]])
        except Exception as e: log(f"comic film {fid}: piece {k + 1} of its music was not kept in Drive ({type(e).__name__}): it is heard from this job's disk", "WARN", fid)
        CF._keep(p)      # before anybody listens
    return ""


def _judged(p, k, order, path, reader):
    """The paid piece of number k heard once: laid (its file) or refused (""). A listener that breaks says nothing against the piece and buys no other."""
    from whatifs import comicfilm as CF, firsttry as FT
    fid = p["id"]; kept = p["music"]
    try: fault, did = mended(path, order["secs"], reader, order.get("spans") or ())
    except Exception as e: fault, did = "", [f"nobody could listen to it ({type(e).__name__}: {scrub(e)[:60]})"]
    kept["bought"].pop(str(k), None)
    if not fault:
        with open(path, "rb") as f: sha = hashlib.sha256(f.read()).hexdigest()
        if _heard_before(sha, fid): did.append("heard before: it is another film's piece")      # K83: a note, never a second piece
        if did: log(f"comic film {fid}: piece {k + 1} of its music, kept: {', '.join(did)}", "INFO", fid)
        store().append("Stories", [{"ts": iso(), "kind": SEEN, "id": sha, "short_id": fid}])
        kept["pieces"].append({"k": k, "file": os.path.basename(path), "a": order["a"], "b": order["b"], "at": order["at"], "sha": sha}); return path
    FT.learn("music", fault, fid, "second" if kept["asked"].get(str(k), 0) < TRIES else "fallback"); kept["faults"].append(fault); kept.setdefault("heard", {})[str(k)] = fault; log(f"comic film {fid}: piece {k + 1} of its music: {fault}", "WARN", fid)
    CF._keep(p)
    return ""


def ready(p, script, v, wd, reader=None):
    """Before the film's mix: its own music ordered (once), kept with the film and laid for the mix (LAID). The kept pieces, or None = the library as before. Raises nothing but Waits (LATER)."""
    fid = str(p.get("id") or ""); LAID.pop(fid, None); from whatifs import comicfilm as CF
    try:
        from whatifs import score as SC, setfilm as SF, tellkind as TK, worse as WS
        total = float(v["seconds"]); kept = p.get("music")
        if kept is None:
            if not on(total) or not planned(total): return None
            kept = p["music"] = {"n": planned(total), "pieces": [], "asked": {}, "usd": 0.0, "faults": [], "kind": TK.of(script.get("paper")) or ""}; CF._keep(p)
        elif not S("FILM_MUSIC_MADE_ON", bool) or (kept.get("off") and not kept["pieces"]): return None      # a film whose good pieces an older rule laid aside gets them back
        have = lambda x: os.path.isfile(os.path.join(wd, x["file"]))
        if not all(map(have, kept["pieces"])) and "music" in SF._rows(p): SF._back(p, wd, "music")
        if not all(map(have, kept["pieces"])): raise RuntimeError("a kept piece of its music is gone")
        slots = []; own = {x.get("k", i) for i, x in enumerate(kept["pieces"])}
        if len(own) < kept["n"]:
            slots = kept.get("slots") or []; ref = None
            if len(slots) != kept["n"] or any(k not in own and (kept["asked"].get(str(k), 0) < TRIES or str(k) in kept.get("bought", {})) for k in range(kept["n"])):
                got = orders(script, v["clock"], total, kept["n"], compose(p, script, v["clock"], total)); kept["n"] = len(got); slots = kept["slots"] = [{x: o[x] for x in ("a", "b", "at")} for o in got]
                for k in range(kept["n"]):
                    if k in own: continue
                    if k and ref is None and kept["pieces"]: ref = _reference(os.path.join(wd, kept["pieces"][0]["file"]), wd)
                    made = None if str(k) in kept.get("bought", {}) else _borrow(p, k, got[k], wd)
                    made = made or _buy(p, k, got[k], wd, ref, reader)
                    if made == LATER:
                        if kept.get("waits", 0) >= WAITS_MOST: break
                        kept["waits"] = kept.get("waits", 0) + 1; CF._keep(p); raise CF.Waits("its music is made by the next job: this one has too few minutes left")
                    if made: own.add(k); SF._store(p, "music", wd, [x["file"] for x in kept["pieces"]]); CF._keep(p)
                    elif not kept["pieces"]: break      # the first one failed twice and nothing is paid that could be kept: the library, no more money
                if len(own) < kept["n"]:
                    WS.note(p, "library_music") if not own else None; kept["off"] = not own; CF._keep(p)
                    log(f"comic film {fid}: {kept['n'] - len(own)} of the {kept['n']} pieces of its music were not made ({(kept['faults'] or ['?'])[-1]}): " + ("the library serves as before" if not own else "their neighbours play there"), "WARN", fid)
            if not own: return None
        LAID[fid] = lay([dict(x, path=os.path.join(wd, x["file"])) for x in _covered(kept["pieces"], slots, kept["n"])], total, _rate())
        return kept["pieces"]
    except CF.Waits: raise
    except Exception as e:
        log(f"comic film {fid}: its own music is not laid ({type(e).__name__}: {scrub(e)[:120]}): the library serves as before", "WARN", fid); return None


def _rate():
    from whatifs import storysound as SS
    return SS._SR


def track(fid, n):
    """The made music of film `fid` if it is as long as `n` samples (storysound's rate), else None."""
    y = LAID.get(str(fid or ""))
    return y if y is not None and abs(len(y) - n) <= _rate() // 10 else None
