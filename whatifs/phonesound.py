"""The film on a phone speaker: a great blow that a phone would not play gets a body it can play, deep voices are lifted where a phone hears, and the narrator stays the same man. See docs/CURRENT/SYSTEM.md."""
# Job 103 (1 Jan 2027). Everything here works on sound the film already has or our own licensed recordings (storysound.library); nothing is bought, no voice is changed but a deep line's middle.
from __future__ import annotations
import os
import numpy as np

from whatifs.core import S, iso, log, scrub

PHONE_HZ = 350.0                   # a phone speaker plays almost nothing under this
BODY_HZ = (200.0, 1500.0)          # where a blow's body is laid: a phone plays it
WIN_S, NEAR_S = 0.2, (0.3, 0.6)    # the loudest 0.2 s of a hit, looked for so long before and after its second
WORD_CLEAR_S = 0.05                # a body never stands this near a spoken word
BODY_AIM_DB = 6.0                  # what a body aims at: the hit loses no more than this on a phone
DEEP_GAP_DB, DEEP_LIFT_MOST_DB, DEEP_HZ = 6.0, 5.0, (1000.0, 3000.0)      # a line this far under the narrator on a phone is lifted in its middle, at most so much
SAME_PITCH_ST, SAME_SPREAD, SAME_PACE, SAME_LOUD_DB, SAME_FIRST = 2.0, 0.4, 0.15, 3.0, 3      # a clear step of the narrator: semitones, share, share, dB; against the middle of the first so many films


def on(cell):
    try: return bool(S(cell, bool))
    except Exception: return False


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
    """Job 103 part A, on a FINISHED sound file (written back in place): each great hit [{"t", "name"}] that loses more than PHONE_BLOW_DB on a phone gets a body (BODY_HZ, our own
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
            sf.write(path, y.astype(np.float32), sr)
    except Exception as e: log(f"phone blows: not done ({type(e).__name__}: {scrub(e)[:120]})", "WARN")
    return out


def _at(sr, u): return int(float(u["start"]) * sr), int(float(u["end"]) * sr)


def _is_nar(who, narrator=""):
    """Job 105: empty and NARRATOR, whatever the case and blanks, are the narrator (and the name the caller gives, if any)."""
    w = str(who or "").strip().upper(); return w in ("", "NARRATOR") or (bool(str(narrator or "").strip()) and w == str(narrator).strip().upper())


def _spoken(u): return float(u.get("end") or 0) > float(u.get("start") or 0) and any(str(w.get("w") or "").strip() for w in u.get("words") or [])      # a silent line of the clock (no word) is nobody's line


def deep_lines(path, units, narrator=""):
    """Job 103 part C, on the voice alone (written back in place): each spoken line not the narrator's, measured with everything under PHONE_HZ taken away beside the narrator's nearest
    line, more than DEEP_GAP_DB under it: its middle (DEEP_HZ) lifted until the gap is DEEP_GAP_DB or less, at most DEEP_LIFT_MOST_DB, the line's whole level kept within 1 dB.
    Returns [{"line", "who", "gap_db", "lift_db", "after_gap_db"}]. Never raises."""
    import soundfile as sf
    out = []
    try:
        y, sr = sf.read(path, dtype="float64", always_2d=True); mono = y.mean(1); us = [u for u in units or [] if _spoken(u)]
        nar = [u for u in us if _is_nar(u.get("who"), narrator)]; changed = False
        for u in us:
            if _is_nar(u.get("who"), narrator) or not nar: continue
            near = min(nar, key=lambda v: abs(float(v["start"]) - float(u["start"]))); i, j = _at(sr, u); a, b = _at(sr, near)
            if j <= i or b <= a: continue
            mine, his = _db(band(mono[i:j], sr, PHONE_HZ)), _db(band(mono[a:b], sr, PHONE_HZ)); gap = float(round(his - mine, 1)); row = {"line": u.get("line"), "who": u.get("who"), "gap_db": gap, "lift_db": 0.0, "after_gap_db": gap}
            out.append(row)
            if gap <= DEEP_GAP_DB: continue
            seg = y[i:j]; whole = _db(seg.mean(1)); best = None
            for lift in np.arange(0.5, DEEP_LIFT_MOST_DB + 1e-9, 0.5):
                z = np.stack([seg[:, c] + (10 ** (lift / 20) - 1) * band(seg[:, c], sr, *DEEP_HZ) for c in range(seg.shape[1])], 1)
                z *= 10 ** ((whole - _db(z.mean(1))) / 20)      # its whole level kept
                g2 = his - _db(band(z.mean(1), sr, PHONE_HZ)); best = (lift, z, g2)
                if g2 <= DEEP_GAP_DB: break
            lift, z, g2 = best; y[i:j] = z; changed = True; row.update(lift_db=round(float(lift), 1), after_gap_db=round(float(g2), 1))
        if changed: sf.write(path, y.astype(np.float32), sr)
    except Exception as e: log(f"deep voices: not done ({type(e).__name__}: {scrub(e)[:120]})", "WARN")
    return out


def _f0(x, sr):
    """The pitch (Hz) of one voiced frame by autocorrelation, None = no voice in it."""
    x = x - x.mean()
    if float(np.sqrt(np.mean(x * x))) < 1e-3: return None
    c = np.correlate(x, x, "full")[len(x) - 1:]; lo, hi = int(sr / 400), int(sr / 70)
    if hi >= len(c): return None
    k = lo + int(np.argmax(c[lo:hi])); return sr / k if c[k] > 0.3 * c[0] else None


def voice_measure(path, units, narrator=""):
    """Job 103 part B: the narrator alone, before music: {"pitch_st" (middle pitch, semitones over 55 Hz), "spread_st", "wpm" (words a minute without pauses), "loud_db"}; None = no narrator spoke."""
    import soundfile as sf
    x, sr = sf.read(path, dtype="float64", always_2d=True); x = x.mean(1); us = [u for u in units or [] if _is_nar(u.get("who"), narrator) and _spoken(u)]
    if not us: return None
    f0s, parts, words, spoken = [], [], 0, 0.0
    for u in us:
        i, j = _at(sr, u); seg = x[i:j]; parts.append(seg); fr = int(0.04 * sr)
        f0s += [f for k in range(0, len(seg) - fr, fr) if (f := _f0(seg[k:k + fr], sr))]
        ws = [w for w in u.get("words") or [] if str(w.get("w") or "").strip()]; words += len(ws); spoken += sum(max(0.0, float(w["e"]) - float(w["s"])) for w in ws)
    if not f0s: return None
    st = 12 * np.log2(np.asarray(f0s) / 55.0)
    return {"pitch_st": round(float(np.median(st)), 2), "spread_st": round(float(np.percentile(st, 75) - np.percentile(st, 25)), 2), "wpm": round(60.0 * words / spoken, 1) if spoken else 0.0, "loud_db": round(_db(np.concatenate(parts)), 1)}


def steps(m, base):
    """What changed clearly in m against the middle of `base` (SAME_FIRST measures): [plain words]; two of four make a card."""
    if not m or len(base) < SAME_FIRST: return []
    mid = {k: float(np.median([b[k] for b in base])) for k in ("pitch_st", "spread_st", "wpm", "loud_db")}; out = []
    if abs(m["pitch_st"] - mid["pitch_st"]) > SAME_PITCH_ST: out.append(f"the voice is {abs(m['pitch_st'] - mid['pitch_st']):.1f} half tones {'higher' if m['pitch_st'] > mid['pitch_st'] else 'lower'}")
    if mid["spread_st"] > 0 and abs(m["spread_st"] - mid["spread_st"]) / mid["spread_st"] > SAME_SPREAD: out.append("its pitch moves " + ("more" if m["spread_st"] > mid["spread_st"] else "less"))
    if mid["wpm"] > 0 and abs(m["wpm"] - mid["wpm"]) / mid["wpm"] > SAME_PACE: out.append(f"it speaks {'faster' if m['wpm'] > mid['wpm'] else 'slower'} ({m['wpm']:.0f} words a minute, before {mid['wpm']:.0f})")
    if abs(m["loud_db"] - mid["loud_db"]) > SAME_LOUD_DB: out.append(f"it is {abs(m['loud_db'] - mid['loud_db']):.1f} dB {'louder' if m['loud_db'] > mid['loud_db'] else 'quieter'}")
    return out


def same_man(fid, title, m, earlier, now=None):
    """Job 103 part B: keep the measure, and against the middle of the first SAME_FIRST films whose voice stands, a clear step in two of four = ONE plain card naming the film; never a stop, never a purchase. Returns what changed ([] = nothing to say)."""
    got = steps(m, earlier[:SAME_FIRST])
    if len(got) < 2: return []
    from whatifs import notify as NT
    try: NT.send("slot_skipped", f"The narrator of the film '{title}' does not sound like the same man as in our first films: {'; '.join(got)}. Nothing is stopped. If the voice maker changed, the next films may sound like this one too.",
                 episode=fid, dedupe_key=f"voice_same|{fid}")
    except Exception as e: log(f"the voice card was not sent: {scrub(e)[:120]}", "WARN", fid)
    return got
