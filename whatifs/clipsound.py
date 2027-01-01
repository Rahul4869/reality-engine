"""Real sound for each moving clip: a video-to-audio model on fal makes the sound of what the clip shows, laid under the voice (CLIP_SOUND_ON). See docs/CURRENT/SYSTEM.md."""
# TOOLS S1 (Fable desk e60af892, 11 Dec 2026; his item 629): every moving clip the pipeline buys from fal (a Short's clips, a long video's
# clips) is heard by the model of cell FAL_CLIP_SOUND_MODEL (fal-ai/mmaudio-v2; its fal page read 11 Dec 2026: video_url, prompt, negative_prompt,
# seed 0-65535 (the model's own refusal, 15 Dec 2026), num_steps 4-50 (25), duration 1-30 s (8), cfg_strength 0-20 (4.5); it returns {"video": {"url", "content_type", "file_name",
# "file_size"}} - the clip with its sound on it; USD 0.001 a second; commercial use permitted). The sound track is taken with ffmpeg, kept by the
# clip's own hash (never bought twice) and laid UNDER the voice: CLIP_SOUND_UNDER_DB under its speaking level, CLIP_SOUND_DUCK_DB lower under
# every spoken word, in place of the code-made place texture for the seconds it lasts (the rise, the hit, the music, the accents stay). Any
# failure, time-out or silent reply: that clip keeps today's code-made sound; the video is never failed or held for it. Off = today's sound.
# The TV join (12 Dec 2026): a request billed but not kept (a time-out, a reply without a sound) is marked `csnd_<hash>.paid` and never asked
# again; a video none of whose clips got a sound is told once a month (eleven.missed). NOT COVERED, said: a long video's opening that re-uses
# the Short's footage keeps the code-made sound there (prefetch and long_pieces skip shots marked "short"; the Short itself has them).
from __future__ import annotations
import base64, concurrent.futures as cf, hashlib, math, os, shutil, subprocess
import numpy as np
from whatifs.core import S, log, cost, scrub, FAKE, WORK
from whatifs import truecolour as TC      # job 117 lesson 7: every encoder says its colours are BT.709

MAX_S = 30.0                 # the model's longest request (its fal page: "1-30 seconds"); a longer clip goes in parts
MIN_S = 1.0                  # ... and its shortest
STEPS = 25                   # num_steps: the page's default (4 to 50)
CFG = 4.5                    # cfg_strength: the page's default (0 to 20)
SIDE = 480                   # the clip is sent this many pixels high (the model looks at small frames; a smaller upload, the same sound)
NO_TALK = "No speech, no voices, no music."
NEG = "speech, voice, voices, talking, narration, dialogue, singing, music, melody, song"
SILENT_RMS = 1e-3            # a reply quieter than this (about -60 dBFS) is no sound: the clip keeps the code-made one
FADE_IN_S, FADE_OUT_S = 0.15, 0.10      # each clip sound comes in and goes out softly (no click on a scene change; the accent stays on top)
XFADE_S = 0.30               # the code-made place texture hands over to a clip sound (and back) over this long
PEAK_OVER_DB = 12.0          # a clip sound's peak stays within this many dB above its own level (a slam never jumps over the voice)
BED_MIN_S = 1.0              # a Short of a scenes format (A, B, C) keeps at least this many seconds of pause outside the clip sounds, where check short_bed measures its music (SOUND S2: under it, its stems)
SR = 48000


def on():
    from whatifs import governor as G
    return S("CLIP_SOUND_ON", bool) and G.tool_on("clip_sound")      # hook (the tools join part B, h2): the code-made sound while the month's plan has the clips' own sound yield


def model():
    return str(S("FAL_CLIP_SOUND_MODEL") or "").strip()


def prompt(seen):
    """What the model is asked for: what the shot shows (the script's own description of it) and no speech, no voices, no music."""
    w = " ".join(str(seen or "").split())[:300].rstrip(" .")
    return (f"The natural sound of this scene: {w}. " if w else "The natural sound of this scene. ") + NO_TALK


def args(url, text, sec, seed):
    """The request body, field by field as the model's fal page names them. QC MEND 15 Dec: the seed SENT is the clip's seed folded into 0-65535
    (the one place both requests pass through - by the clip's fal address and by upload); the clip's key and its kept sound are unchanged."""
    return {"video_url": url, "prompt": prompt(text), "negative_prompt": NEG, "seed": int(seed) % 65536, "num_steps": STEPS,      # QC MEND 15 Dec: the model refused every seed over 65535
            "duration": round(min(MAX_S, max(MIN_S, float(sec))), 2), "cfg_strength": CFG}


def usd(sec):
    """What one request of `sec` seconds costs: whole seconds (an estimate may only err upward) at PRICE_CLIP_SOUND_USD_S."""
    return S("PRICE_CLIP_SOUND_USD_S", float) * max(1, int(math.ceil(float(sec) - 1e-6)))


def parts(sec):
    """[(start, seconds)] - a clip in requests the model takes (at most MAX_S each; the last at least MIN_S, borrowed from the one before)."""
    sec = float(sec)
    if sec <= MAX_S: return [(0.0, sec)]
    n = int(math.ceil(sec / MAX_S - 1e-9)); at = [round(k * sec / n, 3) for k in range(n)] + [sec]
    return [(at[k], round(at[k + 1] - at[k], 3)) for k in range(n)]      # the parts meet exactly and add up to the clip


def key(clip):
    """The clip's own hash (its bytes) and the model: a resumed or re-run film finds the sound it paid for."""
    h = hashlib.sha256(model().encode())
    with open(clip, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()[:24]


def _cache_dir():
    d = os.path.join(WORK, "_clip_sound"); os.makedirs(d, exist_ok=True); return d


def _name(k): return f"csnd_{k}.flac"


def _paid_name(k): return f"csnd_{k}.paid"


def _found(clip, k):
    for d in (os.path.dirname(os.path.abspath(clip)), _cache_dir()):
        p = os.path.join(d, _name(k))
        if os.path.isfile(p) and os.path.getsize(p) > 0: return p
    return None


def _paid_before(clip, k):
    """The TV join (Duet job 10 S-1, job 11): a request of this clip was billed and gave no sound we kept (a time-out booked unsettled, a reply with no
    sound track) - it is never bought again: the clip keeps the code-made sound (a film's render, a resume: the mark sits beside the clip)."""
    return any(os.path.isfile(os.path.join(d, _paid_name(k))) for d in (os.path.dirname(os.path.abspath(clip)), _cache_dir()))


def _mark_paid(clip, k, why):
    for d in (os.path.dirname(os.path.abspath(clip)), _cache_dir()):
        try:
            with open(os.path.join(d, _paid_name(k)), "w", encoding="utf-8", newline="\n") as f: f.write(str(why)[:200] + "\n")
        except OSError: pass


def _probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True, timeout=120)
    try: return float(r.stdout.strip())
    except ValueError: return 0.0


def loud(path):
    """Does a kept sound really sound (RMS over SILENT_RMS)?"""
    import soundfile as sf
    try: x, _ = sf.read(path, dtype="float64")
    except Exception: return False
    return bool(len(x)) and float(np.sqrt(np.mean(np.square(x)))) > SILENT_RMS


SEED_MAX = 65535             # QC MEND 15 Dec: the model's own limit of a request's seed (its refusal of 15 Dec 2026: "less than or equal to 65535")


def _fake_refusal(body):
    """QC MEND 15 Dec: THE OFFLINE STAND-IN REFUSES AS THE MODEL DOES - a request whose seed is not a whole number in 0-SEED_MAX raises what
    media.fal_run raises on the model's answer 422 (fal result 422, its own words), before any row is written (fal bills no refused request). None = taken."""
    s = body.get("seed")
    if isinstance(s, int) and not isinstance(s, bool) and 0 <= s <= SEED_MAX: return None
    kind, msg = (("less_than_equal", f"Input should be less than or equal to {SEED_MAX}") if isinstance(s, int) and s > SEED_MAX else
                 ("greater_than_equal", "Input should be greater than or equal to 0") if isinstance(s, int) else ("int_type", "Input should be a valid integer"))
    raise RuntimeError(f'fal result 422: {{"detail":[{{"type":"{kind}","loc":["body","seed"],"msg":"{msg}","input":{s!r}}}]}}')


def _fake_reply(part, a, sec, text, seed, path):
    """THE OFFLINE REPLY, shaped as the page documents it: the clip's picture with a sound track on it (the place's texture its words suggest and a
    few soft events), and {"video": {"url", "content_type", "file_name", "file_size"}}. Nothing is bought."""
    import soundfile as sf
    from whatifs import sound as SD
    n = max(2, int(float(sec) * SR)); rng = np.random.default_rng(int(seed) % (2 ** 32)); kind = SD.guess(text) or ("wind", "rumble", "rain", "crackle")[int(seed) % 4]
    x = SD.texture(kind, n / SR + 0.5, f"{seed}|clip", SR)[int(0.3 * SR):int(0.3 * SR) + n].mean(1)
    x = np.pad(x, (0, max(0, n - len(x))))[:n]; x = x / (np.abs(x).max() + 1e-9) * 0.3
    for at in rng.uniform(0.2, max(0.3, float(sec) - 0.3), 2):
        m = int(0.25 * SR); u = np.arange(m) / SR; i0 = int(at * SR); e = min(n, i0 + m)
        x[i0:e] += (0.25 * rng.standard_normal(m) * np.exp(-u * 30))[:e - i0]
    wav = path + ".src.wav"; sf.write(wav, np.stack([x, x], 1).astype(np.float32), SR)
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{float(sec):.3f}", "-i", part, "-i", wav, "-map", "0:v:0", "-map", "1:a:0",
                        "-c:v", "libx264", *TC.TAGS, "-preset", "ultrafast", "-crf", "30", "-vf", TC.lead(part) + "," + f"scale=-2:{SIDE}", "-c:a", "aac", "-shortest", path], check=True, timeout=300)
    finally:
        if os.path.exists(wav): os.remove(wav)
    return {"video": {"url": path, "content_type": "application/octet-stream", "file_name": "mmaudio_input.mp4", "file_size": os.path.getsize(path)}}


class Billed(RuntimeError):
    """A request fal billed (its Cost_Log row is written) that gave no sound to keep: the clip is marked, never bought again (_mark_paid)."""


def _by_url(clip, a, sec, text, seed, ep):
    """THIRD PR T9 (TV-e): one request on the clip's own fal address (media.keep_url) when the part is the whole clip - the model fetches it, nothing
    is uploaded. None = no address, a part of a longer clip, or fal refused it before taking the job (the clip is then uploaded as before); a job
    fal took and may bill raises Billed, as the upload's does."""
    from whatifs import media as MD
    u = MD.kept_url(clip)
    if not u or a > 0.01 or float(sec) > MAX_S or abs(float(sec) - _probe(clip)) > 0.05: return None
    try: out = MD.fal_buy(usd(sec), model(), args(u, text, sec, seed), timeout=max(30, S("CLIP_SOUND_WAIT_S", int)))
    except MD.FalUnsettled as e:
        cost("clip_sound", "fal", int(math.ceil(float(sec) - 1e-6)), usd(sec), ep, basis="unsettled"); raise Billed(f"unsettled: {scrub(e)[:120]}") from e
    except Exception as e:
        log(f"the clip sound of {os.path.basename(str(clip))} by its fal address was refused ({scrub(e)[:100]}): the clip is uploaded", "WARN", ep); return None
    cost("clip_sound", "fal", int(math.ceil(float(sec) - 1e-6)), usd(sec), ep)      # logged before the download (it is billed)
    return out


def _buy(clip, a, sec, text, seed, ep, tmp):
    """One request (one part of a clip): the money door, the call, its Cost_Log row before the download, the reply's sound track as a wav. A failure
    after the row is written raises Billed (DUET 20 (1): the download, the decode, a time-out included)."""
    from whatifs import media as MD
    reply = os.path.join(tmp, f"reply_{a:.0f}.mp4"); rowed = False
    try:
        if FAKE:
            _fake_refusal(args(clip, text, sec, seed))                    # QC MEND 15 Dec: the request as it would be SENT - refused as the model refuses it, before its row
            cost("clip_sound", "fal", int(math.ceil(float(sec) - 1e-6)), 0.0, ep); rowed = True      # offline: the seconds that WOULD be paid, without a rupee
            out = _fake_reply(clip, a, sec, text, seed, reply + ".fake.mp4")
        else:
            from whatifs.governor import fal_allowed
            if not fal_allowed(): raise RuntimeError("fal credit exhausted")
            out = _by_url(clip, a, sec, text, seed, ep); rowed = out is not None      # THIRD PR T9 (TV-e): the clip's own fal address first - nothing uploaded; a reply = its row is written
        if not FAKE and out is None:
            small = os.path.join(tmp, f"part_{a:.0f}.mp4")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{a:.3f}", "-t", f"{float(sec):.3f}", "-i", clip, "-vf", TC.lead(clip) + "," + f"scale=-2:{SIDE}", "-an", "-c:v", "libx264", *TC.TAGS,
                            "-preset", "veryfast", "-crf", "23", small], check=True, timeout=300)
            with open(small, "rb") as f: url = "data:video/mp4;base64," + base64.b64encode(f.read()).decode("ascii")      # a file we hold, as the client hands one (media.restyle)
            try: out = MD.fal_buy(usd(sec), model(), args(url, text, sec, seed), timeout=max(30, S("CLIP_SOUND_WAIT_S", int)))
            except MD.FalUnsettled as e:                                  # fal took the job and may bill it: its row, marked unsettled, then the clip keeps the code-made sound
                cost("clip_sound", "fal", int(math.ceil(float(sec) - 1e-6)), usd(sec), ep, basis="unsettled"); raise Billed(f"unsettled: {scrub(e)[:120]}") from e
            cost("clip_sound", "fal", int(math.ceil(float(sec) - 1e-6)), usd(sec), ep); rowed = True      # logged before the download (it is billed)
        url = ((out or {}).get("video") or {}).get("url")
        if not url: raise Billed(f"no video in the reply: {str(out)[:160]}")
        if FAKE: shutil.copyfile(url, reply)
        else: MD._paid_dl(url, reply)
        wav = os.path.join(tmp, f"part_{a:.0f}.wav")
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", reply, "-vn", "-map", "0:a:0", "-ac", "2", "-ar", str(SR), "-t", f"{float(sec):.3f}", wav],
                           capture_output=True, text=True, timeout=300)
        if r.returncode or not os.path.isfile(wav): raise Billed("the reply carries no sound track: " + (r.stderr or "")[-160:])
        return wav
    except Billed: raise
    except Exception as e:                                                # DUET 20 (1): its row is written - paid: never bought again
        if rowed: raise Billed(f"failed after its row was written: {type(e).__name__}: {scrub(e)[:120]}") from e
        raise


def sound_of(clip, seen, ep):
    """THE SOUND OF ONE CLIP: the path of its kept sound (FLAC, 48 kHz, beside the clip and in the work cache) or None - switched off, no clip, a
    failure, a time-out or a silent reply (the clip keeps the code-made sound). A kept sound is never bought again. Never raises."""
    import soundfile as sf
    if not on() or not clip or not os.path.isfile(clip): return None
    tmp = None; paid = False
    try:
        k = key(clip); hit = _found(clip, k)
        if hit: return hit if loud(hit) else None
        if _paid_before(clip, k): return None                         # billed once without a sound: never bought again (S-1)
        if not model(): return None
        sec = _probe(clip)
        if sec < 0.5: return None
        tmp = os.path.join(_cache_dir(), f"tmp_{k}"); os.makedirs(tmp, exist_ok=True); seed = int(k[:7], 16); got = []
        for a, ln in parts(sec):
            w = _buy(clip, a, ln, seen, seed, ep, tmp); paid = True              # DUET 20 (1): a part bought - whatever fails from here on, the clip is paid
            x, _ = sf.read(w, dtype="float32")
            x = x if x.ndim > 1 else np.stack([x, x], 1); n = int(round(ln * SR)); got.append(np.pad(x[:n], ((0, max(0, n - len(x))), (0, 0))))
        snd = np.concatenate(got); dst = os.path.join(os.path.dirname(os.path.abspath(clip)), _name(k))
        sf.write(dst, snd, SR, format="FLAC", subtype="PCM_16")
        try: shutil.copyfile(dst, os.path.join(_cache_dir(), _name(k)))
        except OSError: pass
        if not loud(dst):
            log(f"the clip sound of {os.path.basename(clip)} came back silent: the clip keeps the code-made sound", "WARN", ep); return None
        return dst
    except Exception as e:
        if isinstance(e, Billed) or paid: _mark_paid(clip, k, e)
        log(f"no clip sound for {os.path.basename(str(clip))} ({scrub(e)[:140]}): the clip keeps the code-made sound", "WARN", ep); return None
    finally:
        if tmp: shutil.rmtree(tmp, ignore_errors=True)


def sounds(want, ep):
    """{clip: sound path or None} for [(clip, what it shows)], up to four requests at once (each bounded by CLIP_SOUND_WAIT_S). Never raises."""
    want = [(c, t) for c, t in want if c]
    if not on() or not want: return {}
    with cf.ThreadPoolExecutor(max_workers=min(4, len(want))) as ex:
        got = list(ex.map(lambda w: sound_of(w[0], w[1], ep), want))
    return {c: g for (c, _), g in zip(want, got)}


# ------------------------------------------------------------------ the layer: placed, levelled against the voice, ducked under every word
def _mono(path, sr):
    import soundfile as sf
    x, r = sf.read(path, dtype="float64")
    if x.ndim > 1: x = x.mean(1)
    if r != sr and len(x): x = np.interp(np.linspace(0, len(x) - 1, int(len(x) * sr / r)), np.arange(len(x)), x)
    return x


def speaking(v):
    """The voice's speaking level (RMS where it is louder than 2% of its peak: the same measure shortab.mix sets the bed by)."""
    v = np.asarray(v, np.float64)
    if not len(v): return 0.1
    loud_ = np.abs(v) > 0.02 * (np.max(np.abs(v)) + 1e-9)
    return float(np.sqrt(np.mean(v[loud_] ** 2))) if loud_.any() else 0.1


def duck(v, n, sr):
    """The gain under the voice: 1 in a pause, CLIP_SOUND_DUCK_DB lower under every spoken word (the voice's own envelope, about 0.12 s smooth)."""
    v = np.pad(np.abs(np.asarray(v, np.float64)), (0, max(0, n - len(v))))[:n]; blk = max(1, sr // 100); m = n // blk + 1
    lo = np.pad(v, (0, m * blk - n)).reshape(m, blk).mean(1); s = 12.0; k = np.exp(-0.5 * (np.arange(-36, 37) / s) ** 2); lo = np.convolve(lo, k / k.sum(), "same")
    env = np.interp(np.arange(n), (np.arange(m) + 0.5) * blk, lo)
    act = env[env > 0.02 * (env.max() + 1e-9)]
    ref = float(np.median(act)) if len(act) else float(env.max())
    return 1.0 - (1.0 - 10 ** (-S("CLIP_SOUND_DUCK_DB", float) / 20.0)) * np.clip(env / (ref * 0.15 + 1e-9), 0.0, 1.0)


def keep(n, sr, pieces):
    """The code-made place texture's gain: 0 under a clip sound, 1 elsewhere, handed over in XFADE_S at each edge."""
    k = np.ones(n); x = max(1, int(XFADE_S * sr))
    for _p, a, ln in pieces or []:
        i0, i1 = max(0, int(float(a) * sr)), min(n, int((float(a) + float(ln)) * sr))
        if i1 <= i0: continue
        j = np.arange(i1 - i0); edge = np.minimum(j, i1 - i0 - 1 - j)          # samples to the nearer edge of the clip sound
        k[i0:i1] = np.minimum(k[i0:i1], np.clip(1.0 - edge / x, 0.0, 1.0))
    return k


def layer(n, sr, pieces, v=None, gain=None):
    """THE CLIP SOUNDS AS ONE TRACK of n samples (mono): each sound at its start for its seconds, faded in and out, its level CLIP_SOUND_UNDER_DB
    under the voice's speaking level (its peak within PEAK_OVER_DB of that), ducked under every spoken word. `v` = the voice as it sits in the mix;
    `gain` = a hush of the moment (shortab.hush), or None."""
    out = np.zeros(n); sp = speaking(v) if v is not None else 0.1
    target = sp * 10 ** (-S("CLIP_SOUND_UNDER_DB", float) / 20.0); cap = target * 10 ** (PEAK_OVER_DB / 20.0)
    for p, a, ln in pieces or []:
        try: x = _mono(p, sr)
        except Exception as e: log(f"a clip sound could not be read ({scrub(e)[:80]}): the code-made sound plays there", "WARN"); continue
        i0 = int(float(a) * sr); m = min(len(x), int(float(ln) * sr), n - i0)
        if m <= 0: continue
        x = x[:m]; rms = float(np.sqrt(np.mean(x ** 2)))
        if rms <= SILENT_RMS: continue
        g = min(target / rms, cap / (float(np.max(np.abs(x))) + 1e-12)); j = np.arange(m)
        env = np.minimum(1.0, np.minimum(j / max(1, FADE_IN_S * sr), (m - 1 - j) / max(1, FADE_OUT_S * sr)))
        out[i0:i0 + m] += x * g * env
    if v is not None: out *= duck(v, n, sr)
    if gain is not None: out *= np.asarray(gain, np.float64)[:n]
    return out.astype(np.float32)


# ------------------------------------------------------------------ where the sounds go: a Short, a long video
def _missed(ep):
    """The TV join (TOOLS-S desk list a; Duet job 11 T-4): a whole video got none of its clips' own sounds - one plain line a month (eleven.missed)."""
    try:
        from whatifs import eleven as EL
        EL.missed("clip_sound", ep)
    except Exception as e: log(f"the clip sound's note was not written: {scrub(e)[:100]}", "WARN", ep)


def _stretch(src, slow, dst):
    """The sound of a clip the Short plays `slow` times slower than it was made, stretched to match (ffmpeg atempo: the pitch kept)."""
    t = max(0.5, 1.0 / float(slow))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", f"atempo={t:.4f}", "-ac", "2", "-ar", str(SR), dst], check=True, timeout=300)
    return dst


def short_pieces(shots, clips, pl, units, wd, ep):
    """THE CLIP SOUNDS OF A SHORT (shorts2.make, after its clips exist): [(sound, start, seconds)] - one for each paid clip (never a still moved by
    code, never the loop) whose sound came back, placed where its shot plays and stretched as its picture is slowed. A Short whose camera is scenes
    (A, B, C) records them in its plan's sounds (`skip`: check short_bed measures the music outside them, as outside the rise and the hits) and keeps
    at least BED_MIN_S of pause outside them: the clip sounds that would leave less are not laid (those clips keep the code-made sound) - unless its
    plan names its mix's stems (SOUND S2: check short_bed then reads the bed on them, and every clip sound is laid). SOUND S3: one request a clip -
    a later view of a clip's scene lays that clip's sound from its own place in the scene (_from), nothing bought again. [] = none."""
    if not on(): return []
    from whatifs import shorts2 as SH
    paid = [(s, c) for s, c in zip(shots or [], clips or []) if s.get("src") != "loop" and s.get("type") != "still" and c and os.path.isfile(c)]
    own = {int(s["i"]): c for s, c in paid if s.get("src") != "same"}      # SOUND S3: ONE paid sound a clip - a later view (src "same", UPDATE 1 U17) is a new file of the same clip, never a new request
    got = sounds([(c, s.get("picture") or s.get("said") or "") for s, c in paid if s.get("src") != "same"], ep)
    if paid and not any(got.values()): _missed(ep)
    out, whole = [], {}
    for s, c in paid:
        k0 = int(s["of"]) if s.get("src") == "same" else int(s["i"]); a, ln, slow = float(s["start"]), float(s["end"]) - float(s["start"]), SH.slow_of(s)
        if k0 not in whole:                                     # the clip's sound, stretched once as its picture is slowed
            whole[k0] = got.get(own.get(k0))
            if whole[k0] and slow > 1.01:
                try: whole[k0] = _stretch(whole[k0], slow, os.path.join(wd, f"csnd_{k0}.wav"))
                except Exception as e: log(f"the clip sound of shot {k0} was not stretched ({scrub(e)[:80]}): the clip keeps the code-made sound", "WARN", ep); whole[k0] = None
        p = whole[k0]
        if p and s.get("src") == "same": p = _from(p, a - float(shots[k0]["start"]), ln, os.path.join(wd, f"csnd_{s['i']}.wav"))      # SOUND S3: from its own place in the scene
        if p: out.append((p, round(a, 3), round(ln, 3)))
    if out and (pl or {}).get("scenes"):
        if not (pl or {}).get("stems"): out = _room_for_the_bed(out, pl, units, ep)      # SOUND S2: a Short whose plan names its mix's stems lays every clip sound (short_bed reads the bed on them)
        if out:
            sd = dict(pl.get("sounds") or {}); sd["skip"] = list(sd.get("skip") or []) + [[round(a, 2), round(a + ln, 2)] for _p, a, ln in out]
            sd["clips"] = [[round(a, 2), round(a + ln, 2)] for _p, a, ln in out]; pl["sounds"] = sd
    return out


def _from(src, at, ln, dst):
    """SOUND S3: a later view's sound - its clip's own sound (bought once) from second `at` of its scene for `ln` seconds, written to `dst`; None
    when the sound has less than 0.1 s left there."""
    import soundfile as sf
    x, r = sf.read(src, dtype="float32"); i0 = max(0, int(round(float(at) * r))); x = x[i0:i0 + max(1, int(round(float(ln) * r)))]
    if len(x) < int(0.1 * r): return None
    sf.write(dst, x, r, subtype="FLOAT"); return dst


def _bed_s(pl, units, extra):
    """The seconds of pause where check short_bed measures the music of a Short (shortab.bed_spans) with these clip sounds added to the plan's skip."""
    from whatifs import shortab as AB
    sd = dict((pl or {}).get("sounds") or {}); sd["skip"] = list(sd.get("skip") or []) + [[a, a + ln] for _p, a, ln in extra]
    return sum(b - a for a, b in AB.bed_spans(units, dict(pl, sounds=sd)))


def _room_for_the_bed(pieces, pl, units, ep):
    """Keep BED_MIN_S of measurable pause for the music: while the clip sounds leave less, the one that covers the most of it is not laid."""
    keep_ = list(pieces)
    while keep_ and _bed_s(pl, units, keep_) < BED_MIN_S - 1e-9:
        base = _bed_s(pl, units, keep_)
        drop = max(range(len(keep_)), key=lambda i: _bed_s(pl, units, keep_[:i] + keep_[i + 1:]) - base)
        log(f"the clip sound at {keep_[drop][1]:g} s is not laid: the music needs {BED_MIN_S:g} s of pause to be measured (check short_bed)", "INFO", ep); keep_.pop(drop)
    return keep_


def _seen(shot, unit):
    """What a long video's shot shows: its picture's description, else its line."""
    return str((shot or {}).get("prompt") or (shot or {}).get("picture") or (unit or {}).get("text") or "")


def prefetch(shots, units, files, ep):
    """A LONG VIDEO, the moment its clips exist (after the asset step, before its checkpoint): the sound of every clip it bought (a hero or a living
    clip; never the Short's footage, never free footage), kept beside the clip so the checkpoint carries it. Never raises."""
    try:
        if not on(): return {}
        want = [(c, _seen(shots[i], units[i] if i < len(units) else {})) for i, c in sorted((files or {}).get("clips", {}).items())
                if i < len(shots) and shots[i].get("type") in ("kling", "living") and not shots[i].get("short")]
        return sounds(want, ep)
    except Exception as e:
        log(f"clip sounds not fetched ({scrub(e)[:120]}): the render asks again", "WARN", ep); return {}


def long_pieces(job):
    """THE CLIP SOUNDS OF A LONG VIDEO as its render placed the clips (job.segmeta: a segment that really played a clip): [(sound, start, seconds)],
    each as long as its clip plays there (its own speed; a longer segment plays code-made sound after it). None = none (the mix is today's)."""
    try:
        if not on(): return None
        from whatifs import render as RN
        fps = RN.fps(); files = job.files or {}; want, at = [], []
        for m in job.segmeta or []:
            i = m.get("i"); s = job.shots[i] if isinstance(i, int) and i < len(job.shots) else {}
            c = (files.get("clips") or {}).get(i)
            if not m.get("clip") or s.get("type") not in ("kling", "living") or s.get("short") or not c: continue
            want.append((c, _seen(s, job.units[i] if i < len(job.units) else {}))); at.append((c, m["f0"] / fps, m["nf"] / fps))
        got = sounds(want, job.ep); out = []
        for c, a, ln in at:
            p = got.get(c)
            if p: out.append((p, round(a, 3), round(min(ln, _probe(p) or ln), 3)))
        if want and not out: _missed(job.ep)
        return out or None
    except Exception as e:
        log(f"clip sounds not laid ({scrub(e)[:120]}): the film keeps the code-made sound", "WARN", getattr(job, "ep", None)); return None
