"""JOB 4B F4: the one voice trial - the same lines of a Short in three voices, one tap each; his pick goes to SHORT_GUIDE_VOICE, his silence keeps today's voice. See docs/CURRENT/SYSTEM.md."""
# Today's guide voice first, then two other prebuilt voices of the same model (VOICE_TRIAL_VOICES); fired once (VOICE_TRIAL_AT) by the Short job,
# behind VOICE_TRIAL_ON; the Short's narration reads the pick through voice.short_pick.
from whatifs.core import S, FAKE, WORK, iso, log, scrub, set_setting, store
from whatifs import notify as NT

TRIAL_LINES = ("In ten seconds, the floor under you starts to tilt.", "You grab the table, and the glass slides past your hand.",
               "Then the whole room goes quiet.")      # used only when no Short is on record yet

def _table():
    """[(voice, style)] of the cell VOICE_TRIAL_VOICES ('Voice|style;Voice|style;...')."""
    out = []
    for part in str(S("VOICE_TRIAL_VOICES") or "").split(";"):
        gv, _, gs = part.partition("|")
        if gv.strip(): out.append((gv.strip(), gs.strip()))
    return out

def todays_voice():
    """(voice, style) the guide of a Short speaks in today: his pick (SHORT_GUIDE_VOICE), else the guide's own voice as shorts2.voice finds it."""
    v = str(S("SHORT_GUIDE_VOICE") or "").strip()
    if v:
        gv, _, gs = v.partition("|"); return gv.strip(), gs.strip()
    from whatifs import episode as EPI, formats as FMT
    with FMT.using("F1"):
        d = (EPI.speaker_blends() or {}).get(FMT.SHORT_VOICE) or EPI.blend()
    return (getattr(d, "gvoice", "") or ("Gacrux" if FAKE else "")), str(getattr(d, "gstyle", "") or "")

def _lines():
    """Two or three lines of the newest Short on record (a public one first), else TRIAL_LINES."""
    rows = [r for r in store().rows("Specials") if r.get("kind") == "short" and str(r.get("script") or "").strip()]
    rows.sort(key=lambda r: (bool(str(r.get("yt_id") or "").strip()), str(r.get("made") or r.get("ts") or "")))
    ls = [l.strip() for l in str(rows[-1]["script"]).splitlines() if l.strip()][:3] if rows else []
    return ls if len(ls) >= 2 else list(TRIAL_LINES)

def trial(now=None):
    """ONE card, once: three samples of the same lines and one tap each. Returns {voices, seconds, inr, links}; {} when off, done before, or failed."""
    if not S("VOICE_TRIAL_ON", bool) or str(S("VOICE_TRIAL_AT") or "").strip(): return {}
    from whatifs.manage import paused                            # K7 (MEND list): never in a pause ...
    if paused(): return {}
    from whatifs import governor as G, tts_gemini as TG          # ... and through the money door: three takes of the lines, at the price cells, before anything is stamped or paid
    est = round(3 * TG.est_inr(len(" ".join(_lines()).split()) / max(1.0, S("WPM_ESTIMATE", float)) * 60.0), 2)
    ok, why = G.extras_allowed(est)
    if not ok: log(f"voice trial waits: the month's money refused it (Rs {est:.2f}; {why})", "WARN"); return {}
    set_setting("VOICE_TRIAL_AT", iso())                         # a one-time move: stamped before any paid call, so a failure never repeats its cost
    try: return _trial()
    except Exception as e:
        log(f"voice trial not made ({scrub(e)[:160]}): clear the cell VOICE_TRIAL_AT to try it once more", "WARN"); return {}

def _trial():
    import os, subprocess
    import numpy as np, soundfile as sf
    from whatifs import tts_gemini as TG, publish as PUB
    today = todays_voice()
    if not today[0]: raise RuntimeError("no voice for the guide of a Short")
    vs = [today] + [v for v in _table() if v[0] != today[0]][:2]
    if len(vs) < 3: raise RuntimeError("VOICE_TRIAL_VOICES holds fewer than two other voices")
    text = " ".join(_lines()); wd = os.path.join(WORK, "voice_trial"); os.makedirs(wd, exist_ok=True)
    def up(a, name):
        w = os.path.join(wd, name + ".wav"); sf.write(w, a, TG.SR); m = w[:-4] + ".mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w, "-b:a", "160k", m], check=True, timeout=120)
        return PUB.drive_upload(m, os.path.basename(m), public=True)[1]
    auds, secs, links = [], 0.0, []
    for k, (gv, gs) in enumerate(vs, 1):                         # the same lines, one request a voice, the Short's own style direction for each
        a, s = TG.synth([("DIRECTOR", text, gs)], {"DIRECTOR": gv}, None)
        auds.append(np.asarray(a, np.float32)); secs += float(s); links.append(up(auds[-1], f"voice_trial_{k}"))
    gap = np.zeros(int(0.8 * TG.SR), np.float32)
    every = up(np.concatenate([x for a in auds for x in (a, gap)][:-1]), "voice_trial_all")
    inr = round(TG.est_inr(secs), 2)
    NT.send("voice_trial", f"Three voices for your Shorts, the same lines: {every} - tap the one you like. 1 is today's voice; 2 and 3 are new. "
            f"One at a time: 1 {links[0]} 2 {links[1]} 3 {links[2]} (making them cost about Rs {inr:.2f}).",
            [("Use voice 1", "VOICETRIAL KEEP")] + [(f"Use voice {k}", f"VOICETRIAL {v[0]}") for k, v in enumerate(vs[1:], 2)],
            tier="now", default="today's voice stays", expires_h=S("VOICE_WAIT_HOURS", float), dedupe_key="voice_trial|" + iso())
    log(f"voice trial sent: {', '.join(v[0] for v in vs)}; {secs:.1f} s of speech, about Rs {inr:.2f}")
    return {"voices": [v[0] for v in vs], "seconds": secs, "inr": inr, "links": links + [every]}

def _answer(row, choice):
    p = str(choice).split(None, 1)
    if len(p) < 2 or p[0].upper() != "VOICETRIAL": return "recorded"
    if p[1].strip().upper() == "KEEP": return "kept: your Shorts keep today's voice"
    pick = next((v for v in _table() if v[0] == p[1].strip()), None)
    if not pick: return "that voice is not one of the trial's"
    set_setting("SHORT_GUIDE_VOICE", f"{pick[0]}|{pick[1]}")
    return f"done: your next Shorts speak in voice {pick[0]}"

def register():
    NT.register("voice_trial", on_answer=_answer)
