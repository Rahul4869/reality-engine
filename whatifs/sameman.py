"""The narrator stays the same man: each finished film's narrator is measured and, against the first three films, a clear step sends one plain card a month. See docs/CURRENT/SYSTEM.md."""
# Job 103 part B (1 Jan 2027). Measures the narration the film already has; nothing is bought, nothing is changed, nothing is stopped.
from __future__ import annotations
import numpy as np

from whatifs.core import S, log, now_utc, scrub

SAME_PITCH_ST, SAME_SPREAD, SAME_PACE, SAME_LOUD_DB, SAME_FIRST = 2.0, 0.4, 0.15, 3.0, 3      # a clear step of the narrator: semitones, share, share, dB; against the middle of the first so many films


def on(cell):
    try: return bool(S(cell, bool))
    except Exception: return False


def _db(x): return 20 * np.log10(float(np.sqrt(np.mean(np.square(x)))) + 1e-12) if len(x) else -240.0


def _at(sr, u): return int(float(u["start"]) * sr), int(float(u["end"]) * sr)


def _is_nar(who, narrator=""):
    """Job 105: empty and NARRATOR, whatever the case and blanks, are the narrator (and the name the caller gives, if any)."""
    w = str(who or "").strip().upper(); return w in ("", "NARRATOR") or (bool(str(narrator or "").strip()) and w == str(narrator).strip().upper())


def _spoken(u): return float(u.get("end") or 0) > float(u.get("start") or 0) and any(str(w.get("w") or "").strip() for w in u.get("words") or [])      # a silent line of the clock (no word) is nobody's line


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
    """Job 103 part B: keep the measure, and against the middle of the first SAME_FIRST films whose voice stands, a clear step in two of four = ONE plain card a month (a voice that changed for good is not told at every film) naming the film; never a stop, never a purchase. Returns what changed ([] = nothing to say)."""
    got = steps(m, earlier[:SAME_FIRST])
    if len(got) < 2: return []
    from whatifs import notify as NT
    try: NT.send("slot_skipped", f"The narrator of the film '{title}' does not sound like the same man as in our first films: {'; '.join(got)}. Nothing is stopped. If the voice maker changed, the next films may sound like this one too.",
                 episode=fid, dedupe_key=f"voice_same|{(now or now_utc()):%Y-%m}")
    except Exception as e: log(f"the voice card was not sent: {scrub(e)[:120]}", "WARN", fid)
    return got
