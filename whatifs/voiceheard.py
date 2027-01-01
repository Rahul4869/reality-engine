"""Every word heard in the finished film: while anybody speaks everything else together stands at least VOICE_OVER_DB under the voice in the voice band, and the finished file is listened to against the script. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import difflib, math, os, re, subprocess, tempfile
import numpy as np
from whatifs.core import FAKE, S, log, scrub

BAND = (300.0, 4000.0)                # the band the distance is measured in (a phone plays the voice there)
WIN_S, HOP_S = 0.4, 0.1               # the measuring windows
ATTACK_S, RELEASE_S = 0.08, 0.3       # reached this long before the word, let go in this long after it
HIT_S = 0.15                          # a hit this near a word is lowered under it
MARGIN_DB = 0.4                       # the guard aims a hair over, so rounding or coding cannot take it under
LOCAL_S = 0.6                         # local=True: so long a struck sound is held down by itself (31 Dec 2026)
DIP_CAP_DB = 4.0                      # a hit dip goes at most this far past the line's own ducking (see gain_for)
LISTEN_MIN = 92.0                     # of 100 script words, at least this many must be heard
LISTEN_DOWN_DB = 4.0                  # a failed listen: the bed under those lines goes this much lower, once
MODEL = "small.en"                    # the free speech reader on the machine (gt/hear.py's own), CPU
_MODEL = None
_NUMBER = set("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand million billion first second third fourth fifth sixth seventh eighth ninth tenth".split())
_STARTERS = set("the a an it he she they we you i what who when where why how is are was were do does did can could will would this that there here and but so then now in on at for with from to of as by my your his her our their its".split())


def on():
    """Is the finished file listened to (cell MIX_LISTEN_ON)?"""
    try: return bool(S("MIX_LISTEN_ON", bool))
    except Exception: return True


def need_db():
    """How far under the voice everything else stands while anybody speaks (cell VOICE_OVER_DB; 0 = off)."""
    try: return float(S("VOICE_OVER_DB", float))
    except Exception: return 14.0


def spans_of(source):
    """[(a, b, text, line)] as dicts {"a", "b", "text", "line"} from a clock, a timeline, units or plain spans."""
    if source is None: return []
    if isinstance(source, dict) and "words" in source and "lines" in source:
        words, out = source.get("words") or [], []
        for k, ln in enumerate(source.get("lines") or []):
            try: a, b = int(ln["first"]), int(ln["last"])
            except Exception: continue
            if not (0 <= a <= b < len(words)): continue
            ws = [str(words[j].get("w") or "") for j in range(a, b + 1) if str(words[j].get("w") or "").strip()]
            if ws: out.append({"a": float(words[a]["t0"]), "b": float(words[b]["t1"]), "text": " ".join(ws), "line": ln.get("line", k)})
        return sorted(out, key=lambda s: s["a"])
    if isinstance(source, dict) and "units" in source: source = source["units"]
    if isinstance(source, dict): source = [source]
    if not isinstance(source, (list, tuple)): return []
    out = []
    for i, it in enumerate(source):
        try:
            if isinstance(it, dict):
                if "a" in it and "b" in it and "words" not in it:
                    a, b, text = float(it["a"]), float(it["b"]), str(it.get("text") or "")
                elif it.get("words"):
                    ws = [w for w in it["words"] if str(w.get("w") or w.get("word") or "").strip()]
                    if not ws: continue
                    a = float(ws[0].get("s", ws[0].get("t0", it.get("start", 0)))); b = float(ws[-1].get("e", ws[-1].get("t1", it.get("end", a))))
                    text = str(it.get("text") or it.get("say") or " ".join(str(w.get("w") or w.get("word") or "") for w in ws))
                elif "t0" in it:
                    a, b, text = float(it["t0"]), float(it.get("t1", it["t0"])), str(it.get("w") or it.get("word") or "")
                else:
                    a = float(it.get("start", 0)); b = float(it.get("end", a)); text = str(it.get("text") or it.get("say") or "")
                line = it.get("line", i)
            else:
                a, b = float(it[0]), float(it[1]); text = str(it[2]) if len(it) > 2 and isinstance(it[2], str) else ""
                line = it[3] if len(it) > 3 else i
        except Exception: continue
        if b > a: out.append({"a": float(a), "b": float(b), "text": text, "line": line})
    return sorted(out, key=lambda s: s["a"])


def _mono(x):
    x = np.asarray(x, dtype=np.float64)
    return x.mean(1) if x.ndim > 1 else x.ravel()


def _band_rms(seg, sr):
    seg = np.asarray(seg, dtype=np.float64).ravel(); n = len(seg)
    if n < 16 or sr <= 0: return float(np.sqrt(np.mean(seg ** 2))) if n else 0.0
    w = np.hanning(n); X = np.fft.rfft(seg * w); f = np.fft.rfftfreq(n, 1 / sr)
    band = (f >= BAND[0]) & (f <= BAND[1])
    return float(np.sqrt(max(0.0, 2.0 * float(np.sum(np.abs(X[band]) ** 2)) / max(1.0, n * float(np.sum(w ** 2))))))


def _broad_rms(seg):
    seg = np.asarray(seg, dtype=np.float64).ravel()
    return float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0


def _levels(vseg, oseg, sr):
    """(voice dB, other dB) in the band; a voice with (almost) nothing in the band is measured whole."""
    vb, ob = _band_rms(vseg, sr), _band_rms(oseg, sr); vw = _broad_rms(vseg)
    if vw > 0 and vb < 0.03 * vw: vb, ob = vw, _broad_rms(oseg)
    return 20 * math.log10(vb + 1e-12), 20 * math.log10(ob + 1e-12)


def _dist_db(vseg, oseg, sr):
    a, b = _levels(vseg, oseg, sr); return a - b


def _windows(a, b, win, hop):
    if b <= a: return []
    if b - a <= win: return [(a, b)]
    out = [(round(float(s), 6), round(float(s) + win, 6)) for s in np.arange(a, b - win + 1e-9, hop)]
    if out and out[-1][1] < b - 1e-9: out.append((round(b - win, 6), round(b, 6)))
    return out


def _seg(x, sr, a, b):
    return x[max(0, int(round(a * sr))):max(0, int(round(b * sr)))]


def _active_windows(v, sr, s):
    """0.4 s windows inside span s where speech is actually present (within 12 dB of the span's 75th-percentile window level); falls back to all windows when the whole span is quiet."""
    ws = _windows(s["a"], s["b"], WIN_S, HOP_S)
    if len(ws) <= 1:
        return ws
    lvs = [_levels(_seg(v, sr, a, b), _seg(v, sr, a, b), sr)[0] for a, b in ws]
    ref = float(np.percentile(lvs, 75))
    active = [w for w, lv in zip(ws, lvs) if lv >= ref - 12.0]
    return active or ws


def measure(voice, other, sr, spans):
    """The lowest distance (voice over everything else, dB) over 0.4 s windows inside the spoken spans, and where."""
    sp = spans_of(spans); v, o = _mono(voice), _mono(other); n = min(len(v), len(o))
    if not sp or n == 0 or sr <= 0: return {"db": 120.0, "at": float(sp[0]["a"]) if sp else 0.0, "line": sp[0]["line"] if sp else None}
    v, o = v[:n], o[:n]; worst, at, line = math.inf, sp[0]["a"], sp[0]["line"]
    for s in sp:
        for a, b in _active_windows(v, sr, s):
            d = _dist_db(_seg(v, sr, a, b), _seg(o, sr, a, b), sr)
            if d < worst: worst, at, line = d, a, s["line"]
    return {"db": round(float(min(120.0, worst)), 1), "at": round(float(at), 2), "line": line}


def _extra_for(span, idx, extra):
    if isinstance(extra, dict): return float(extra.get(span.get("line"), extra.get(idx, 0.0)) or 0.0)
    try: return float(extra or 0.0)
    except Exception: return 0.0


def _apply(gain_db, sr, points):
    ts = [p[0] for p in points]; i0, i1 = max(0, int(round(min(ts) * sr))), min(len(gain_db), int(round(max(ts) * sr)) + 1)
    if i1 <= i0: return
    t = np.arange(i0, i1) / float(sr)
    gain_db[i0:i1] = np.minimum(gain_db[i0:i1], np.interp(t, ts, [p[1] for p in points]))


def gain_for(voice, other, sr, spans, extra_db=0.0, hits=None, keep=None, local=False, alone=()):
    """The gain (one per sample of `other`) that puts everything else at least VOICE_OVER_DB under the voice while anybody speaks:
    reached ATTACK_S before the word, held through the whole line (no pumping between its words), let go RELEASE_S after it, back at
    its level in a pause; a loud hit on a word (or one within HIT_S of it) is lowered where it stands. keep = the seconds of the scene
    changes: the accent of one that falls in a pause is left at its level (the ramp down to the next line, or up from the last, does
    not reach into it: nobody speaks there). local = a struck sound is lowered where it stands and the rest of its line only by what
    the rest needs (one blow on a soft syllable took the music of its whole line 8 dB down). Returns (gain, before-measure)."""
    sp = spans_of(spans); o = _mono(other); n = len(o); before = measure(voice, o, sr, sp)
    g = np.ones(n); need = need_db()
    if not sp or need <= 0 or n == 0 or sr <= 0: return g, before
    v = np.pad(_mono(voice), (0, max(0, n - len(_mono(voice)))))[:n]
    gain_db = np.zeros(n)
    for idx, s in enumerate(sp):
        target = need + _extra_for(s, idx, extra_db)
        span_need = 0.0
        v_span = _levels(_seg(v, sr, s["a"], s["b"]), _seg(v, sr, s["a"], s["b"]), sr)[0]; own = []
        for a, b in _active_windows(v, sr, s):
            if local and any(a < float(t) + LOCAL_S and b > float(t) - 0.02 for t in hits or []):
                need_w = target - _dist_db(_seg(v, sr, a, b), _seg(o, sr, a, b), sr)
                if need_w > 0: own.append((a, b, need_w))
                continue
            span_need = max(span_need, target - _dist_db(_seg(v, sr, a, b), _seg(o, sr, a, b), sr))
        dips = []
        for a, b in _windows(s["a"], s["b"], 0.1, 0.05):
            v10, o10 = _levels(_seg(v, sr, a, b), _seg(o, sr, a, b), sr)
            ref = max(v10, v_span - 6.0)      # a hit at a word's edge is lowered against the line's own level, not against a breath between words
            if v10 >= v_span - 12.0 and o10 > ref - target: dips.append((a, b, o10 - (ref - target)))
        for t in hits or []:
            try: t = float(t)
            except Exception: continue
            if not (s["a"] - HIT_S <= t <= s["b"] + HIT_S): continue
            a, b = max(s["a"], t - 0.02), min(s["b"] + HIT_S, t + 0.13)
            _v, o10 = _levels(_seg(v, sr, s["a"], s["b"]), _seg(o, sr, a, b), sr)
            if o10 > v_span - target: dips.append((a, b, o10 - (v_span - target)))
        span_db = -min(60.0, span_need + MARGIN_DB) if span_need > 0 else 0.0
        if span_need > 0:
            _apply(gain_db, sr, [(s["a"] - ATTACK_S - 0.12, 0.0), (s["a"] - ATTACK_S, span_db), (s["b"], span_db), (s["b"] + RELEASE_S, 0.0)])
        for a, b, dip in own: _apply(gain_db, sr, [(a - 0.06, 0.0), (a, -dip - MARGIN_DB), (b, -dip - MARGIN_DB), (b + 0.12, 0.0)])
        for a, b, dip in dips:
            db = max(span_db - DIP_CAP_DB, -min(60.0, float(dip) + MARGIN_DB))      # a hit on a word is lowered toward the line's ducked level, at most this much further: an accent on a scene change still stands above its bed
            _apply(gain_db, sr, [(a - 0.06, 0.0), (a, db), (b, db), (b + 0.08, 0.0)])
    if keep:
        said = np.zeros(n, dtype=bool)
        for s in sp: said[max(0, int(s["a"] * sr)):max(0, int(s["b"] * sr))] = True
        open_ = np.zeros(n)
        for c in keep:
            i, j = max(0, int((float(c) - 0.04) * sr)), min(n, int((float(c) + 0.12) * sr))
            if j > i: open_[i:j] = 1.0
        open_[said] = 0.0; k = max(1, int(0.02 * sr))
        soft = np.minimum(np.convolve(open_, np.ones(k) / k, mode="same"), 1.0); soft[open_ > 0] = 1.0; soft[said] = 0.0      # 10 ms in and out, never into a word
        gain_db = gain_db * (1.0 - soft)
    for a, b in alone:      # K43d: in the silence a great blow is heard in nobody speaks: nothing is held down there, up to the reach for the next word
        i, j = max(0, int(a * sr)), min(n, int((b - ATTACK_S) * sr))
        quiet = np.ones(max(0, j - i), bool)
        for s in sp: quiet[max(0, int(s["a"] * sr) - i):max(0, int(s["b"] * sr) - i)] = False
        gain_db[i:j][quiet] = 0.0
    return 10 ** (gain_db / 20.0), before


def duck(voice, other, sr, spans, extra_db=0.0, hits=None):
    """Everything else in `other` ducked under the voice (see gain_for). Returns (ducked other, measure after)."""
    o = np.asarray(other, dtype=np.float64); mono = _mono(o)
    g, _before = gain_for(voice, mono, sr, spans, extra_db, hits)
    ducked = o * (g[:, None] if o.ndim > 1 else g)
    return ducked, measure(voice, _mono(ducked), sr, spans)


def spans_from_voice(x, sr, gap=0.35):
    """Spoken spans heard in a voice alone (10 ms steps, pauses up to `gap` held through): for mixes whose clock is a voice file."""
    x = _mono(x); frame = max(1, int(round(sr * 0.01))); m = len(x) // frame
    if m < 3: return []
    r = np.sqrt(np.mean(x[:m * frame].reshape(m, frame) ** 2, axis=1))
    srt = np.sort(r)[::-1]; k = max(1, int(math.ceil(m / 4))); ref = float(np.sqrt(np.mean(srt[:k] ** 2))) if k else 0.0
    if ref <= 1e-12: return []
    on = r > ref * 10 ** (-30 / 20); out, i = [], 0
    while i < m:
        if not on[i]: i += 1; continue
        j = i
        while j < m and on[j]: j += 1
        a, b = i * frame / sr, j * frame / sr
        if out and a - out[-1]["b"] <= gap: out[-1]["b"] = round(b, 3)
        else: out.append({"a": round(a, 3), "b": round(b, 3), "text": "", "line": len(out)})
        i = j
    return [s for s in out if s["b"] - s["a"] >= 0.08]


def voice_spans(voices):
    """The spoken spans of [(voice path, start)] laid on one clock (a mix whose voices arrive as files)."""
    import soundfile as sf
    out = []
    for p, at in voices or []:
        try: x, r = sf.read(p, dtype="float64")
        except Exception: continue
        for s in spans_from_voice(_mono(x), r):
            out.append({"a": round(s["a"] + float(at), 3), "b": round(s["b"] + float(at), 3), "text": s["text"], "line": len(out)})
    return out


def _voice_array(voice, sr):
    if isinstance(voice, tuple) and len(voice) == 2:
        x, r = _mono(voice[0]), float(voice[1])
    else:
        import soundfile as sf
        x, r = sf.read(voice, dtype="float64"); x, r = _mono(x), float(r)
    if r and abs(r - sr) > 0.5 and len(x): x = np.interp(np.linspace(0, len(x) - 1, int(round(len(x) * sr / r))), np.arange(len(x)), x)
    return x


def _voice_gain(media, voice, spans, sr):
    """The voice's gain in the mix, read off the spoken spans themselves (0 = the voice is not in it)."""
    n = min(len(media), len(voice)); num = den = 0.0
    for s in spans:
        i, j = max(0, int(s["a"] * sr)), min(n, int(s["b"] * sr))
        if j > i: num += float(np.dot(media[i:j], voice[i:j])); den += float(np.dot(voice[i:j], voice[i:j]))
    return num / den if den > 1e-12 else 0.0


def duck_file(path, voice, spans, extra_db=0.0, hits=None, local=False, alone=()):
    """A finished mix file (wav) with everything but the voice ducked under the voice in place; the file is untouched when it already stands under. Returns the measure after, or None when the voice cannot be found in it."""
    import soundfile as sf
    info = sf.info(path); x, sr = sf.read(path, dtype="float64", always_2d=True)
    va = _voice_array(voice, sr); v = np.pad(va, (0, max(0, len(x) - len(va))))[:len(x)]
    sp = spans_of(spans); a = _voice_gain(_mono(x), v, sp, sr)
    if a <= 0: return None
    other = x - (a * v)[:, None]
    g, _before = gain_for(a * v, _mono(other), sr, sp, extra_db, hits, local=local, alone=alone)
    if len(g) and float(g.min()) > 0.994: return measure(a * v, _mono(other), sr, sp)
    sf.write(path, ((a * v)[:, None] + other * g[:, None]).astype(np.float32), sr, subtype=info.subtype)
    return measure(a * v, _mono(other * g[:, None]), sr, sp)


def duck_media(path, voice, spans=None, extra_db=0.0, hits=None):
    """duck_file for a film file: its sound is taken out, ducked, and laid back under its own picture."""
    if spans is None:
        import soundfile as sf
        try: vx, vr = sf.read(voice, dtype="float64"); spans = spans_from_voice(_mono(vx), vr)
        except Exception: spans = []
    fd, tmp = tempfile.mkstemp(suffix=".wav"); os.close(fd)
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "2", "-ar", "48000", tmp], check=True, timeout=600)
        got = duck_file(tmp, voice, spans, extra_db, hits)
        if got is None: return None
        out = path + ".duck.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-i", tmp, "-map", "0:v?", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", out], check=True, timeout=600)
        os.replace(out, path); return got
    finally:
        if os.path.exists(tmp): os.remove(tmp)


def _norm(w):
    return "".join(re.findall(r"[a-z0-9']+", str(w or "").lower()))


def _forgiven(raw):
    """A script word the reader need not get right: a number, or a name (a capital the sentence does not explain)."""
    n = _norm(raw)
    if not n: return True
    if any(c.isdigit() for c in n) or n in _NUMBER: return True
    return bool(str(raw)[:1].isupper() and len(n) > 1 and n not in _STARTERS)


def score_words(spans, heard):
    """Script words heard, line by line: heard = [(start, end, word)] the reader made of the finished file."""
    sp = spans_of(spans); got = [[] for _ in sp]
    for h in heard or []:
        try:
            if isinstance(h, dict): a, b, w = float(h.get("s", h.get("start", 0))), float(h.get("e", h.get("end", 0))), str(h.get("w") or h.get("word") or "")
            else: a, b, w = float(h[0]), float(h[1]), str(h[2])
        except Exception: continue
        if not _norm(w) or not sp: continue
        mid = (a + b) / 2
        k = min(range(len(sp)), key=lambda i: 0.0 if sp[i]["a"] <= mid <= sp[i]["b"] else min(abs(mid - sp[i]["a"]), abs(mid - sp[i]["b"])))
        got[k].append(_norm(w))
    total_h = total_w = 0; lost, lines = [], []
    for k, s in enumerate(sp):
        script = [_norm(w) for w in str(s.get("text") or "").split() if _norm(w) and not _forgiven(w)]
        n = sum(b.size for b in difflib.SequenceMatcher(None, script, got[k]).get_matching_blocks())
        total_h += n; total_w += len(script); lines.append({"line": s["line"], "heard": n, "written": len(script)})
        if script and n == 0: lost.append(s["line"])
    return {"heard": total_h, "written": total_w, "lost": lost, "lines": lines}


def _whisper_words(path):
    """The words a small free reader on this machine hears in the file, or None when there is none here."""
    global _MODEL
    try: from faster_whisper import WhisperModel
    except Exception as e:
        if getattr(e, "name", "") != "faster_whisper": log(f"the speech reader is here and does not start ({type(e).__name__}: {scrub(e)[:120]}): no film is listened to until its libraries fit again", "WARN")      # a machine without one is no fault
        return None
    try:
        if _MODEL is None: _MODEL = WhisperModel(MODEL, device="cpu", compute_type="int8")
        segs, _info = _MODEL.transcribe(str(path), word_timestamps=True)
        return [(float(w.start), float(w.end), str(w.word).strip()) for s in segs for w in (s.words or [])]
    except Exception as e:
        log(f"the speech reader could not hear {os.path.basename(str(path))} ({scrub(e)[:120]}): the measured distance is the check", "WARN"); return None


def _load_audio(path):
    """(mono sound, rate) of a wav or a film file."""
    if str(path).lower().endswith((".wav", ".flac", ".ogg", ".aiff", ".aif")):
        import soundfile as sf
        x, r = sf.read(path, dtype="float64"); return _mono(x), float(r)
    fd, tmp = tempfile.mkstemp(suffix=".wav"); os.close(fd)
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "48000", tmp], check=True, timeout=900)
        import soundfile as sf
        x, r = sf.read(tmp, dtype="float64"); return _mono(x), float(r)
    finally:
        if os.path.exists(tmp): os.remove(tmp)


def heard_line(chk):
    """The one line for the film's record: words heard of words written, the lowest distance and where."""
    if not chk: return ""
    lis, meas = chk.get("listen"), chk.get("measure") or {}
    db, at = float(meas.get("db", 120.0)), float(meas.get("at", 0.0))
    if lis: core = f"heard {lis['heard']} of {lis['written']} words"
    elif not on(): core = "listening switched off, words not counted"
    else: core = "not listened to (no reader on this machine), words not counted"
    out = f"{core}; voice {db:.1f} dB over everything else at {at:.1f} s"
    if lis and chk.get("bad_lines"): out += f"; line {', '.join(str(x) for x in chk['bad_lines'])} not heard"
    if lis is None and on() and chk.get("fail"): out += f" (under the {need_db():g} dB check)"
    return out


def check_file(media, voice, spans, reader=None):
    """The finished file itself, held against the script: the words a reader hears in it (when one is here) and the measured distance
    over everything else. reader=None = the machine's own reader (in fake mode none is listening, as at every measured check); a
    reader given here is used as given, and None back from it means no reader. Returns None when the file or the spans cannot be read."""
    sp = spans_of(spans)
    if not sp: return None
    try:
        audio, sr = _load_audio(media); v = _voice_array(voice, sr)
    except Exception: return None
    n = min(len(audio), len(v)); audio, v = audio[:n], v[:n]
    if not len(audio): return None
    a = _voice_gain(audio, v, sp, sr)
    if a > 0: meas = measure(a * v, audio - a * v, sr, sp)
    else: meas = {"db": -120.0, "at": float(sp[0]["a"]), "line": sp[0]["line"]}
    explicit = callable(reader); lis = None
    if on():
        words = None
        try: words = reader(media) if explicit else (None if FAKE else _whisper_words(media))
        except Exception: words = None
        if words is not None: lis = score_words(sp, words)
    lost = list(lis["lost"]) if lis else []
    if lis and lis["written"] and 100.0 * lis["heard"] < LISTEN_MIN * lis["written"]:
        for ln in sorted((x for x in lis["lines"] if x["heard"] < x["written"]), key=lambda x: (x["heard"] / max(1, x["written"]))):
            if ln["line"] not in lost: lost.append(ln["line"])
    measure_counts = on() and (explicit or not FAKE)
    measure_bad = bool(measure_counts and lis is None and meas["db"] < need_db())
    bad_lines = list(lost)
    if measure_bad and meas.get("line") is not None and meas["line"] not in bad_lines: bad_lines.append(meas["line"])
    fail = bool(lis and (lis["written"] and 100.0 * lis["heard"] < LISTEN_MIN * lis["written"] or lost)) or measure_bad
    text = next((str(s.get("text") or "") for s in sp if s["line"] in bad_lines), "")
    bad_text = f"{len(bad_lines)} of its lines are drowned, not heard: '{text[:60]}'" if bad_lines else ""
    out = {"listen": lis, "measure": meas, "db": meas["db"], "at": meas["at"], "lost": lost, "bad_lines": bad_lines, "bad_text": bad_text, "fail": fail}
    out["line"] = heard_line(out)
    return out
