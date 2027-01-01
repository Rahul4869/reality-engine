"""The same narrator in every film: his voice is measured as soon as it is made, before a picture is paid, beside the films before it. See docs/CURRENT/SYSTEM.md."""
# Job 103 part B (1 Jan 2027), taken over by hand and moved to the voice step: a narrator who sounds like another man is known before the pictures, and the ear that hears the voice anyway (voiceear) is told what was measured. Free, no model, never a stop.
from __future__ import annotations
import os
import numpy as np

from whatifs.core import S, log, now_utc, scrub

# a clear step of the narrator: half tones, share, share, dB; against the middle of the first so many films; two of the four = another man.
# Checked on our own takes of 31 Dec and 1 Jan: two whole voices lay 1.1 half tones, 8 %, 11 % and 0.1 dB apart, five parts of one film at most 0.6, 4 %, 6 % and 0.2 dB from its whole. One passage alone may lie 3.7 half tones off: only whole films are compared.
PITCH_ST, SPREAD, PACE, LOUD_DB, FIRST, LEAST_S = 2.0, 0.4, 0.15, 3.0, 3, 20.0
HZ = 12000      # enough for a pitch, and a voice of 17 minutes is measured in seconds


def on(): return S("VOICE_SAME_ON", bool)


def _db(x): return 20 * np.log10(float(np.sqrt(np.mean(np.square(x)))) + 1e-12) if len(x) else -240.0


def _f0(x, sr):
    """The pitch (Hz) of one voiced moment, None = no voice in it."""
    x = x - x.mean()
    if float(np.sqrt(np.mean(x * x))) < 1e-3: return None
    c = np.correlate(x, x, "full")[len(x) - 1:]; lo, hi = int(sr / 400), int(sr / 70)
    if hi >= len(c): return None
    k = lo + int(np.argmax(c[lo:hi])); return sr / k if c[k] > 0.3 * c[0] else None


def measure(path, units, narrator=""):
    """The narrator alone, before music: {"pitch_st" (middle pitch, half tones over 55 Hz), "spread_st", "wpm" (words a minute without pauses), "loud_db"}; None = he speaks less than LEAST_S."""
    import soundfile as sf
    x, sr = sf.read(path, dtype="float32", always_2d=True); x = x.mean(1); by = max(1, sr // HZ); f0s, parts, words, spoken = [], [], 0, 0.0
    for u in units or []:
        ws = [w for w in u.get("words") or [] if str(w.get("w") or "").strip()]
        if (w_ if (w_ := str(u.get("who") or "").strip()).upper() != "NARRATOR" else "") != narrator or not ws: continue      # empty and NARRATOR are the narrator
        seg = x[int(float(u["start"]) * sr):int(float(u["end"]) * sr)].astype(np.float64); parts.append(seg); words += len(ws); spoken += sum(max(0.0, float(w["e"]) - float(w["s"])) for w in ws)
        low = seg[:len(seg) // by * by].reshape(-1, by).mean(1); r = sr / by; fr = int(0.04 * r); f0s += [f for k in range(0, len(low) - fr, fr) if (f := _f0(low[k:k + fr], r))]
    if not f0s or spoken < LEAST_S: return None
    st = 12 * np.log2(np.asarray(f0s) / 55.0)
    return {"pitch_st": round(float(np.median(st)), 2), "spread_st": round(float(np.percentile(st, 75) - np.percentile(st, 25)), 2), "wpm": round(60.0 * words / spoken, 1), "loud_db": round(float(_db(np.concatenate(parts))), 1)}


def steps(m, base):
    """What is clearly other in m than in the middle of the first FIRST films: [plain words]; one alone is the film's own manner, two = another man."""
    if not m or len(base) < FIRST: return []
    mid = {k: float(np.median([b[k] for b in base[:FIRST]])) for k in ("pitch_st", "spread_st", "wpm", "loud_db")}; d = {k: m[k] - mid[k] for k in mid}; out = []
    if abs(d["pitch_st"]) > PITCH_ST: out.append(f"his voice is {abs(d['pitch_st']):.1f} half tones {'higher' if d['pitch_st'] > 0 else 'lower'}")
    if abs(d["spread_st"]) > SPREAD * max(mid["spread_st"], 1e-6): out.append("his pitch moves " + ("more" if d["spread_st"] > 0 else "less"))
    if abs(d["wpm"]) > PACE * max(mid["wpm"], 1e-6): out.append(f"he speaks {'faster' if d['wpm'] > 0 else 'slower'}")
    if abs(d["loud_db"]) > LOUD_DB: out.append(f"he is {abs(d['loud_db']):.1f} dB {'louder' if d['loud_db'] > 0 else 'quieter'}")
    return out if len(out) > 1 else []


def _voice(p):
    """Whose voice tells this film: a story told by its own teller (comicfilm.narrator) is never another man than the usual one, it is another person."""
    from whatifs import eleven as EL
    return str(p.get("narrator") or EL.short_voice() or EL.DEFAULT_VOICE)


def keep(p, units, wd):
    """The measure of a film's whole voice on its paper, once (voice_measure); where it is another man than in the first films, what is other (voice_steps) and ONE plain card a month. Compared only with films the same voice told. Never raises, never stops, buys nothing."""
    from whatifs import comicfilm as CF, notify as NT
    if p.get("voice_measure"): return
    try:
        m = measure(os.path.join(wd, "voice.wav"), units)
        if not m: return
        p["voice_measure"] = m; earlier = [d["voice_measure"] for _r, d in CF.papers() if d.get("id") != p.get("id") and isinstance(d.get("voice_measure"), dict) and _voice(d) == _voice(p)]
        if got := steps(m, earlier):
            p["voice_steps"] = got; log(f"comic film {p['id']}: its narrator does not sound like the one of our first films: {'; '.join(got)}", "WARN", p["id"])
            NT.send("slot_skipped", f"The narrator of the film '{str(p.get('title') or p['id'])[:80]}' does not sound like the same man as in our first films: {'; '.join(got)}. Nothing is stopped; the film goes on.", episode=p["id"], dedupe_key=f"voice_same|{now_utc():%Y-%m}")
    except Exception as e: log(f"comic film {p.get('id')}: its narrator was not measured ({type(e).__name__}: {scrub(e)[:100]})", "WARN", p.get("id"))


def hint(p):
    """What the ear is told of it, in the one hearing it has anyway; "" = nothing was measured to be other."""
    return f"\n\nMeasured beside our earlier films, this narrator differs: {'; '.join(p['voice_steps'])}. Name a passage for it only where he really sounds flat, like a machine or wrong for its words." if p.get("voice_steps") else ""
