"""MUSIC MADE FOR THIS FILM: two or three instrumental pieces ordered from the film's own told story, each heard once by our own ear and cut so that its rise meets the film's moment; the library where that fails. See docs/CURRENT/SYSTEM.md."""
# Google's Lyria 4 through the Gemini API (pages "Pricing" and "Generate and edit music with Lyria", read 31 Dec 2026): $0.10 a request, about 45 s to 5 min, 48 kHz stereo MP3, "instrumental only" asked in the words.
# Its terms (Gemini API Additional Terms, effective 23 March 2026): Google claims no ownership of what is generated, forbids no commercial use, and may make similar music for others; every file carries a SynthID mark.
# The order holds the story's kind, moods and seconds and not one of its words. NO FILM WAITS FOR MUSIC: nothing here raises into a film.
from __future__ import annotations
import hashlib, math, os, re, subprocess, tempfile

import numpy as np

from whatifs.core import FAKE, S, iso, log, scrub, store

KIND = "music_made"              # the sellers' kind (samplekinds)
FIT_S = 285.0                    # one piece covers at most so much of a film: the maker gives 300 s, the rest is room to cut it onto its moment
SPARE_S, SONG_MOST_S = 12.0, 300.0
SHIFT_MOST_S = 30.0              # the rise is looked for so far from where it was ordered
JOIN_S, REF_S = 2.0, 30          # two pieces cross over in so long; so much of the first one is the next one's reference (Google: a style window of about 30 s)
TRIES = 2                        # a bad piece is made once again, then the library
NEED_MIN = 12                    # no piece is begun with fewer minutes left of the job
LOUD_DB, CLIPPED, SILENT_DB, END_SHARE, SHORT_SHARE, VOICE_WORDS = -9.0, 0.001, -45.0, 0.5, 0.8, 4
SEEN = "music_piece"             # row kind on tab Stories: the film a piece was made for; it is never laid in another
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


def pieces_n(total): return min(3, max(2, math.ceil(float(total) / FIT_S)))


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


def left_inr(p):
    """What this film's music would still cost at today's price, nothing once it is ordered. It is kept free by no gate: it is bought last, out of what the stop has left, so it never takes a scene's
    room; only the stronger scene director gives way for it (flowplan.carries)."""
    from whatifs import comicfilm as CF
    total = float(p.get("seconds") or CF.ORDER_S[1])
    if p.get("music") is not None or not on(total): return 0.0
    return planned(total) * price_usd() * S("USD_INR", float)


# ------------------------------------------------------------------ the order: the story's kind, moods and seconds, never its words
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


def _bounds(total, n, parts, moments):
    """Where one piece gives way to the next: at a border of the score's parts near an even share, never beside a great moment."""
    out = [0.0]
    for k in range(1, n):
        want = total * k / n
        clear = lambda c: all(abs(c - h) > 12 for h, _q in moments)
        fits = lambda c: c - out[-1] <= FIT_S and total - c <= FIT_S * (n - k)
        near = [a for a, *_x in parts if abs(a - want) <= 40 and clear(a) and fits(a)]
        cut = min(near, key=lambda a: abs(a - want)) if near else next((want + d for d in (0, -14, 14, -26, 26) if clear(want + d) and fits(want + d)), want)
        out.append(round(float(cut), 2))
    return out + [round(float(total), 2)]


def orders(script, clock, total, n=None):
    """The film's music orders, one a piece: {"a", "b" (film seconds it covers), "secs" (ordered), "at" (its strongest moment or None), "moments", "words"}."""
    from whatifs import score as SC, tellkind as TK
    total = float(total); n = n or pieces_n(total); plan = SC.plan(script, clock, total); moments = strongest(script, clock); bounds = _bounds(total, n, plan["parts"], moments)
    thirds = []
    for k in range(3):
        a, b = total * k / 3, total * (k + 1) / 3
        thirds.append((a, b, MOOD_WORDS[SC._raw(SC._weights(a, b, plan["rows_spans"], plan["line_spans"])[0])]))
    kind = KIND_WORDS.get(TK.of(script.get("paper")), "a drama")
    out = []
    for k, (a, b) in enumerate(zip(bounds, bounds[1:])):
        secs = min(SONG_MOST_S, b - a + SPARE_S); mine = [(h, q) for h, q in moments if a <= h < b]
        theme = ("One clear main theme that a viewer could hum: state it in the first 20 seconds and keep coming back to it." if k == 0 else
                 "The main theme of the attached recording returns, the same tune; " + ("at the end of this piece it comes back changed, slower, wider and resolved: this is the end of the film." if k == n - 1 else "let it grow."))
        moods = " ".join(f"[{_mm(max(x, a) - a)} - {_mm(min(y, b) - a)}] {mood}." for x, y, mood in thirds if min(y, b) - max(x, a) > 3)
        hits = " ".join(f"At {_mm(h - a)}: after {q:.0f} s of near silence the music rises at once" + (" to the fullest statement of the theme, the greatest moment of the whole film." if moments and h == moments[0][0] else " and hits.")
                        for h, q in sorted(mine))
        words = "\n".join(x for x in (
            "Instrumental only: film score for one part of an animated story film for grown-ups of 18 to 34. There is no singing, no choir, no humming voice, no spoken words, no lyrics and no sound effects. Do not imitate any artist or song.",
            f"The story is {kind}.", theme, f"Length: {_mm(secs)}.", "Mood: " + moods, hits,
            "It plays under a narrator's voice: leave room for speech, no loud peaks anywhere else, and end on a finished last note, not cut off.") if x)
        first = next((h for h, _q in moments if a <= h < b), None)
        out.append({"a": a, "b": b, "secs": secs, "at": first, "moments": sorted(mine), "words": words})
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


def listen(path, want_s, reader=None):
    """What is wrong with a piece ("" = nothing): too loud, a voice in it, or cut off. The ear is the free speech reader that hears every finished film (voiceheard); no model is paid."""
    from whatifs import voiceheard as VH
    x, sr = _load(path); dur = len(x) / sr if sr else 0.0; level = _rms(x); db = 20 * math.log10(level + 1e-9)
    if dur < SHORT_SHARE * want_s: return f"cut off: {dur:.0f} s of {want_s:.0f} s"
    if db < SILENT_DB: return "cut off: silent"
    if db > LOUD_DB or float(np.mean(np.abs(x) >= 0.999)) > CLIPPED: return "too loud"
    if _rms(x[-int(0.15 * sr):]) > END_SHARE * level: return "cut off: it stops at full level"
    heard = reader(path) if reader else (None if FAKE or not VH.on() else VH._whisper_words(path))
    return "a voice in it" if voiced(heard) else ""


# ------------------------------------------------------------------ cut so that the rise meets the moment
def rise_s(x, sr, target, window=SHIFT_MOST_S, span=3.0):
    """The second near `target` at which the music rises most (the loudness of the next 3 s over that of the last 3 s); no clear rise = `target`."""
    hop = sr // 10; e = np.array([float(np.mean(np.square(x[i:i + hop], dtype=np.float64))) for i in range(0, len(x) - hop + 1, hop)]); k = int(span * 10)
    total = np.concatenate([[0.0], np.cumsum(e)]); lo, hi = max(k, int((target - window) * 10)), min(len(e) - k, int((target + window) * 10))
    if hi < lo: return target
    t = np.arange(lo, hi + 1); gain = np.log((total[t + k] - total[t] + 1e-8) / (total[t] - total[t - k] + 1e-8))
    best = int(t[np.lexsort((np.abs(t - target * 10), -np.round(gain, 3)))[0]])
    return best / 10.0 if float(gain[best - lo]) > math.log(2.0) else target


def _cross(a, b, k):
    """b after a, the last k samples of a crossing over into the first k of b."""
    k = max(0, min(k, len(a), len(b)))
    if not k: return np.concatenate([a, b])
    u = np.linspace(0, np.pi / 2, k, dtype=np.float32)
    return np.concatenate([a[:-k], a[-k:] * np.cos(u) + b[:k] * np.sin(u), b[k:]])


def cut_to(x, sr, rise, target, n):
    """`n` samples of the piece in which its second `rise` falls on second `target`: its head is left out, or its quiet run-up is played again before it; a short end is played again."""
    k = int(JOIN_S * sr); shift = int(round((rise - target) * sr))
    if shift >= 0: y = x[shift:]
    else:
        run = x[:max(int(4 * sr), int((rise - 2.0) * sr))]; head = run
        while len(head) < k - shift: head = _cross(head, run, min(k, len(run) // 2))
        y = _cross(head[:k - shift], x, k)
    while len(y) < n and len(x): y = _cross(y, x[-min(len(x), n - len(y) + k):], min(k, len(y) // 2, len(x) // 2))
    return np.pad(y[:n], (0, max(0, n - len(y))))


def lay(pieces, total, sr):
    """The whole film's music from its kept pieces [{"path", "a", "b", "at"}]: each cut to its moment, at the bed's level, crossing over at the borders."""
    from whatifs.shortab import BED_RMS
    n = int(total * sr); out = np.zeros(n, dtype=np.float32)
    for i, P in enumerate(pieces):
        x, _r = _load(P["path"], sr); x = x * (BED_RMS / (_rms(x) + 1e-9))
        i0 = max(0, int((P["a"] - (JOIN_S / 2 if i else 0)) * sr)); i1 = n if i == len(pieces) - 1 else min(n, int((P["b"] + JOIN_S / 2) * sr))
        at = P.get("at"); target = (at - i0 / sr) if at is not None else 0.0
        rise = rise_s(x, sr, target) if at is not None else 0.0
        y = np.array(cut_to(x, sr, rise, target, i1 - i0), dtype=np.float32); k = min(int(JOIN_S * sr), len(y))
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


def _buy(p, k, order, wd, ref, reader):
    """Piece k (0-based) of the film: bought, heard, and once again where it is bad. The file's name, or "" = none that can be laid."""
    from whatifs import comicfilm as CF, governor as G, sellers as SL, shorts2 as SH
    fid = p["id"]; kept = p["music"]; path = os.path.join(wd, f"music_{k + 1}.mp3"); one = price_usd(); want = order["secs"]
    while kept["asked"].get(str(k), 0) < TRIES:
        inr = one * S("USD_INR", float) * (kept["n"] - k); left = SH.time_left_min()
        if kept["usd"] + one > float(S("FILM_MUSIC_MAX_USD") or 0) + 1e-9: kept["faults"].append("the most its music may cost is reached"); return ""
        if left is not None and left < NEED_MIN: kept["faults"].append("no time left in this job"); return ""
        if not CF._fits(p, inr, "pictures") or not G.extras_allowed(inr, kind="film", ref=fid)[0]: kept["faults"].append("no room for it under the film's stop or the month"); return ""
        kept["asked"][str(k)] = kept["asked"].get(str(k), 0) + 1; kept["usd"] = round(kept["usd"] + one, 4); CF._keep(p)      # written down before the money goes: a killed job does not ask for ever
        if os.path.exists(path): os.remove(path)
        try: SL.buy(KIND, order["words"], fid, path, refs=[ref] if ref else ())
        except SL.Declined as e:
            if SL.booked_inr() is None: kept["usd"] = round(kept["usd"] - one, 4)      # blocked requests are not billed (Google's page)
            ref = None; kept["faults"].append(f"declined: {scrub(e)[:80]}"); continue
        fault = listen(path, want, reader)
        if not fault:
            with open(path, "rb") as f: sha = hashlib.sha256(f.read()).hexdigest()
            if _heard_before(sha, fid): fault = "heard before: it is another film's piece"
        if not fault:
            store().append("Stories", [{"ts": iso(), "kind": SEEN, "id": sha, "short_id": fid}])
            kept["pieces"].append({"file": os.path.basename(path), "a": order["a"], "b": order["b"], "at": order["at"], "sha": sha}); return path
        kept["faults"].append(fault); log(f"comic film {fid}: piece {k + 1} of its music: {fault}", "WARN", fid)
    return ""


def ready(p, script, v, wd, reader=None):
    """Before the film's mix: its own music ordered (once), kept with the film and laid for the mix (LAID). The kept pieces, or None = the library as before. Never raises, never makes a film wait."""
    fid = str(p.get("id") or ""); LAID.pop(fid, None)
    try:
        from whatifs import comicfilm as CF, score as SC, setfilm as SF
        total = float(v["seconds"]); kept = p.get("music")
        if kept is None:
            if not on(total) or not planned(total): return None
            kept = p["music"] = {"n": planned(total), "pieces": [], "asked": {}, "usd": 0.0, "faults": []}; CF._keep(p)
        elif not S("FILM_MUSIC_MADE_ON", bool) or kept.get("off"): return None
        have = lambda x: os.path.isfile(os.path.join(wd, x["file"]))
        if not all(map(have, kept["pieces"])) and "music" in SF._rows(p): SF._back(p, wd, "music")
        if not all(map(have, kept["pieces"])): raise RuntimeError("a kept piece of its music is gone")
        if len(kept["pieces"]) < kept["n"]:
            got = orders(script, v["clock"], total, kept["n"]); ref = None
            for k in range(len(kept["pieces"]), kept["n"]):
                if k and ref is None: ref = _reference(os.path.join(wd, kept["pieces"][0]["file"]), wd)
                if not _buy(p, k, got[k], wd, ref, reader):
                    kept["off"] = True; CF._keep(p)
                    log(f"comic film {fid}: its own music was not made ({(kept['faults'] or ['?'])[-1]}): the library serves as before", "WARN", fid); return None
                SF._store(p, "music", wd, [x["file"] for x in kept["pieces"]]); CF._keep(p)
        LAID[fid] = lay([dict(x, path=os.path.join(wd, x["file"])) for x in kept["pieces"]], total, _rate())
        return kept["pieces"]
    except Exception as e:
        log(f"comic film {fid}: its own music is not laid ({type(e).__name__}: {scrub(e)[:120]}): the library serves as before", "WARN", fid); return None


def _rate():
    from whatifs import storysound as SS
    return SS._SR


def track(fid, n):
    """The made music of film `fid` if it is as long as `n` samples (storysound's rate), else None."""
    y = LAID.get(str(fid or ""))
    return y if y is not None and abs(len(y) - n) <= _rate() // 10 else None
