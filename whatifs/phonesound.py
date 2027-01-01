"""THE GREAT BLOW ON A PHONE: a great blow that a phone speaker would not play gets a body it can play. See docs/CURRENT/SYSTEM.md."""
# Only sound the film already has or our own licensed recordings (storysound); nothing is bought. The new mix (SOUND_NEW_ON) has its own drum body and its own check: this stands aside for it.
from __future__ import annotations
import numpy as np

from whatifs.core import S, log, scrub

PHONE_HZ = 350.0                   # a phone speaker plays almost nothing under this
BODY_HZ = (200.0, 1500.0)          # where a blow's body is laid: a phone plays it
WIN_S, NEAR_S = 0.2, (0.3, 0.6)    # the loudest 0.2 s of a hit, looked for so long before and after its second
WORD_CLEAR_S = 0.05                # a body never stands this near a spoken word
BODY_AIM_DB = 6.0                  # what a body aims at: the hit loses no more than this on a phone


def on(): return S("PHONE_BLOW_ON", bool)


def _db(x): return 20 * np.log10(float(np.sqrt(np.mean(np.square(x)))) + 1e-12) if len(x) else -240.0


def band(x, sr, lo=0.0, hi=None):
    """x with only lo..hi Hz left (an FFT cut with 20 Hz soft edges)."""
    if not len(x): return x
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1.0 / sr); g = np.ones(len(f))
    if lo > 0: g *= np.clip((f - lo + 20.0) / 40.0, 0.0, 1.0)
    if hi is not None: g *= np.clip((hi + 20.0 - f) / 40.0, 0.0, 1.0)
    return np.fft.irfft(X * g, len(x))


def loudest(x, sr, t):
    """(start, end) samples of the loudest WIN_S of x near second t."""
    a, b = max(0, int((t - NEAR_S[0]) * sr)), min(len(x), int((t + NEAR_S[1]) * sr)); w = int(WIN_S * sr)
    if b - a <= w: return a, min(len(x), a + w)
    e = np.convolve(np.square(x[a:b]), np.ones(w), "valid"); i = a + int(np.argmax(e)); return i, i + w


def phone_loss(x, sr, t):
    """(the hit's loudest WIN_S in dB, the same with everything under PHONE_HZ taken away, how much a phone loses)."""
    i, j = loudest(x, sr, t); seg = x[i:j]; whole = _db(seg); hp = _db(band(seg, sr, PHONE_HZ)); return float(round(whole, 1)), float(round(hp, 1)), float(round(whole - hp, 1))


def _over_word(t, words, sr=None):
    a, b = t - NEAR_S[0] - WORD_CLEAR_S, t + NEAR_S[1] + WORD_CLEAR_S
    return any(str(w.get("w") or "").strip() and float(w["t0"]) < b and float(w["t1"]) > a for w in words or [])


def body_of(name, n, sr):
    """A body for a blow: its own recording (or our thud), only BODY_HZ, n samples, peak 1; None = no recording of ours is there."""
    from whatifs import storysound as SS, stagesound as SO
    x = None
    for nm in (SO._eff_name(str(name or "")), "thud"):
        if nm and (x := SS._rec(nm)) is not None: break
    if x is None: return None
    if SS._SR != sr: x = np.interp(np.arange(int(len(x) * sr / SS._SR)) * SS._SR / sr, np.arange(len(x)), x)
    x = band(np.resize(x, n) if len(x) < n else x[:n], sr, *BODY_HZ); pk = float(np.max(np.abs(x), initial=0.0))
    return x / pk if pk > 0 else None


def blows(path, hits, words, limit_db=None):
    """ on a FINISHED sound file (written back in place): each great hit [{"t", "name"}] that loses more than PHONE_BLOW_DB on a phone gets a body (BODY_HZ, our own
    recording, once, never near a spoken word); measured again, the better of the two stays. Returns its rows [{"t", "name", "whole_db", "phone_db", "loss_db", "body", "after_loss_db", "why"}]. Never raises."""
    import soundfile as sf
    out = []
    try:
        y, sr = sf.read(path, dtype="float64", always_2d=True); mono = y.mean(1); limit = float(S("PHONE_BLOW_DB", float) if limit_db is None else limit_db); changed = False
        for h in sorted(hits or [], key=lambda h: float(h["t"])):
            t = float(h["t"]); whole, hp, loss = phone_loss(mono, sr, t); row = {"t": round(t, 2), "name": str(h.get("name") or ""), "whole_db": whole, "phone_db": hp, "loss_db": loss, "body": False, "after_loss_db": loss, "why": ""}
            out.append(row)
            if loss <= limit: row["why"] = "a phone plays it"; continue
            if _over_word(t, words): row["why"] = "a word stands there: no body"; continue
            i, j = loudest(mono, sr, t); a = max(0, int((t - 0.01) * sr)); n = min(len(mono) - a, int(0.6 * sr)); b = body_of(h.get("name"), n, sr) if n > 0 else None
            if b is None: row["why"] = "no recording of ours for a body"; continue
            seg = mono[i:j]; want = 10 ** ((_db(seg) - BODY_AIM_DB) / 20); have = 10 ** (_db(band(seg, sr, PHONE_HZ)) / 20)
            k0, k1 = max(0, i - a), max(0, min(n, j - a)); bw = band(b[k0:k1], sr, PHONE_HZ) if k1 > k0 else b
            g = float(np.sqrt(max(0.0, want ** 2 - have ** 2))) / max(10 ** (_db(bw) / 20), 1e-9)
            env = np.exp(-np.arange(n) / (0.18 * sr)); add = b * env * g; trial = mono.copy(); trial[a:a + n] += add
            _w, _h, after = phone_loss(trial, sr, t)
            if after < loss: y[a:a + n] += add[:, None]; mono = trial; row.update(body=True, after_loss_db=after, why="a body laid"); changed = True
            else: row["why"] = "the body made it no better: the first mix stays"
        if changed:
            pk = float(np.max(np.abs(y))); y = y * (0.999 / pk) if pk > 0.999 else y
            sf.write(path, y.astype(np.float32), sr, subtype=sf.info(path).subtype)
    except Exception as e: log(f"phone blows: not done ({type(e).__name__}: {scrub(e)[:120]})", "WARN")
    return out
