"""The one voice trial: the same lines of a Short three ways (directed, on the Pro voice model, a second voice), one tap each; his silence keeps the first. See docs/CURRENT/SYSTEM.md."""
# JOB 4B F4, K12 V5. Fired once (VOICE_TRIAL_AT, stamped before anything is paid) by the Short job, behind VOICE_TRIAL_ON, only after a Short was
# really made and never in a pause. 1 = the new directed voice on today's model (what the Shorts use; his silence keeps it); 2 = the same on Google's
# Pro voice model (his tap sets SHORT_VOICE_PRO_ON); 3 = a second voice (VOICE_TRIAL_VOICES), directed (his tap writes SHORT_GUIDE_VOICE).
from whatifs.core import S, FAKE, WORK, iso, log, scrub, set_setting, store
from whatifs import notify as NT

TRIAL_LINES = ("In ten seconds, the floor under you starts to tilt.", "You grab the table, and the glass slides past your hand.",
               "Then the whole room goes quiet.")      # used only when no Short is on record yet
TRIAL_MAX_LINES = 5                                      # the first four lines and the last one: the hook, the climb and the line that hangs

def _table():
    """[(voice, style)] of the cell VOICE_TRIAL_VOICES ('Voice|style;Voice|style;...')."""
    out = []
    for part in str(S("VOICE_TRIAL_VOICES") or "").split(";"):
        gv, _, gs = part.partition("|")
        if gv.strip(): out.append((gv.strip(), gs.strip()))
    return out

def todays_voice(fmt=""):
    """(voice, style) the guide of a Short speaks in: his pick (SHORT_GUIDE_VOICE), else the format's voice (K12 V3 cells), else the guide's own voice."""
    v = str(S("SHORT_GUIDE_VOICE") or "").strip()
    if v:
        gv, _, gs = v.partition("|"); return gv.strip(), gs.strip()
    from whatifs import shortvoice as SV
    fv, fs = SV.guide(fmt)
    if fv: return fv, fs
    from whatifs import episode as EPI, formats as FMT
    with FMT.using("F1"):
        d = (EPI.speaker_blends() or {}).get(FMT.SHORT_VOICE) or EPI.blend()
    return (getattr(d, "gvoice", "") or ("Gacrux" if FAKE else "")), str(getattr(d, "gstyle", "") or "")

def _newest():
    """The newest Short on record that was really MADE (its file finished), a public one first; None when there is none."""
    from whatifs import shorts2 as SH2
    rows = [r for r in store().rows("Specials") if r.get("kind") == "short" and SH2._made(r) and str(r.get("made") or "").strip()]
    rows.sort(key=lambda r: (bool(str(r.get("yt_id") or "").strip()), str(r.get("made") or r.get("ts") or "")))
    return rows[-1] if rows else None

def _lines(row=None):
    """Up to TRIAL_MAX_LINES lines of that Short (its first four and its last), else TRIAL_LINES."""
    ls = [l.strip() for l in str((row or {}).get("script") or "").splitlines() if l.strip()]
    if len(ls) > TRIAL_MAX_LINES: ls = ls[:TRIAL_MAX_LINES - 1] + ls[-1:]
    return ls if len(ls) >= 2 else list(TRIAL_LINES)

def per_short(fmt=""):
    """(seconds, Rs today's model, Rs Pro voice model) of one Short's voice of this format (the middle of its band), from the price cells."""
    from whatifs import formats as FMT, tts_gemini as TG
    try: lo, hi = FMT.short_len(fmt) if fmt in FMT.SHORTS else (S("SHORT_MIN_S", float), S("SHORT_MAX_S_A", float))
    except Exception: lo, hi = 30.0, 45.0
    sec = (float(lo) + float(hi)) / 2
    return sec, round(TG.est_inr(sec), 2), round(TG.est_inr(sec, "pro-tts"), 2)

def trial(now=None, short=None):
    """ONE card, once: three samples of the same lines and one tap each. short = the Short job's record (cli): the card is made only when that job
    really made a Short. Returns {voices, models, seconds, inr, links}; {} when off, done before, in a pause, no Short made, or failed."""
    if not S("VOICE_TRIAL_ON", bool) or str(S("VOICE_TRIAL_AT") or "").strip(): return {}
    from whatifs.manage import paused                            # K7 (MEND list): never in a pause ...
    if paused(): return {}
    if short is not None and not ((short or {}).get("ok") and str((short or {}).get("made") or "").strip()): return {}      # K12 V5: only after a Short was really made
    row = _newest()
    if row is None: return {}
    from whatifs import governor as G, tts_gemini as TG          # ... and through the money door: the three takes of that Short's lines (the 2nd on the Pro voice model), at the price cells, before anything is stamped or paid
    sec = len(" ".join(_lines(row)).split()) / max(1.0, S("WPM_ESTIMATE", float)) * 60.0
    est = round(2 * TG.est_inr(sec) + TG.est_inr(sec, "pro-tts"), 2)
    ok, why = G.extras_allowed(est)
    if not ok: log(f"voice trial waits: the month's money refused it (Rs {est:.2f}; {why})", "WARN"); return {}
    set_setting("VOICE_TRIAL_AT", iso())                         # a one-time move: stamped before any paid call, so a failure never repeats its cost
    try: return _trial(row)
    except Exception as e:
        log(f"voice trial not made ({scrub(e)[:160]}): clear the cell VOICE_TRIAL_AT to try it once more", "WARN"); return {}

def _say(lines, fmt, voice, style, model, wd, name):
    """One sample: the Short's own voice road (narrate: every line directed, one take, levelled whole, the clarity chain). (wav, paid seconds, model)."""
    import os, json
    from whatifs import shortvoice as SV, formats as FMT
    from whatifs.voice import narrate, Blend
    b = Blend("guide", {"af_heart": 1.0}, gvoice=voice, gstyle=style)
    vo = narrate("\n".join(f"[{FMT.SHORT_VOICE}] {l}" for l in lines), b, os.path.join(wd, name), style="conversational", seed=f"voice_trial|{name}",
                 speaker_blends={FMT.SHORT_VOICE: b}, unit_hook=SV.lines_hook(lines, fmt), take=True, model=model)
    with open(vo.timeline_path, encoding="utf-8") as f: tl = json.load(f)
    if tl.get("engine") != "gemini": raise RuntimeError(f"sample {name} was not voiced by Gemini ({str(tl.get('engine_note') or '')[:100]})")
    st = tl.get("tts_stats") or {}
    return vo.wav_path, float(st.get("seconds") or 0.0), (None if str(st.get("model") or "").startswith("fallback:") else model)

def _trial(row):
    import os, subprocess
    from whatifs import tts_gemini as TG, publish as PUB
    fmt = str(row.get("format") or "").strip(); lines = _lines(row)
    one = todays_voice(fmt)
    if not one[0]: raise RuntimeError("no voice for the guide of a Short")
    other = next((v for v in _table() if v[0] != one[0]), None)
    if other is None: raise RuntimeError("VOICE_TRIAL_VOICES holds no second voice")
    pro = TG.find_pro()
    wd = os.path.join(WORK, "voice_trial"); os.makedirs(wd, exist_ok=True)
    def up(w):
        m = w[:-4] + ".mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w, "-b:a", "160k", m], check=True, timeout=120)
        return PUB.drive_upload(m, os.path.basename(m), public=True)[1]
    ways = [(one, None, "voice_trial_1")] + ([(one, pro, "voice_trial_2")] if pro else []) + [(other, None, "voice_trial_3")]
    links, inr, secs, models, made = [], 0.0, 0.0, [], []
    for (gv, gs), mid, name in ways:
        w, s, used = _say(lines, fmt, gv, gs, mid, wd, name); secs += s; inr += TG.est_inr(s, used)
        if mid and used != mid: pro = None; continue             # the Pro model answered 'not found' while it was made: that sample is not offered
        links.append(up(w)); models.append(used or TG.tts_model()); made.append(((gv, gs), mid, name))
    ways = made
    inr = round(inr, 2); sec1, rs1, rs2 = per_short(fmt); more = round(rs2 - rs1, 2)
    tail = f"3 {other[0]}, a second voice, directed - about Rs {rs1:.2f} a Short."
    if pro:
        text = (f"Your Shorts' new voice, the same lines three ways. 1 {links[0]} the new voice: every line said for its moment, one flowing take - what your "
                f"Shorts use now (about Rs {rs1:.2f} a Short). 2 {links[1]} the same on Google's Pro voice model, a preview - about Rs {more:.2f} more a Short "
                f"(Rs {rs2:.2f}); your tap switches it on. " + tail.replace("3 ", f"3 {links[2]} ", 1) + f" Making these cost about Rs {inr:.2f}.")
        buttons = [("Use 1", "VOICETRIAL KEEP"), ("Use 2", "VOICETRIAL PRO"), ("Use 3", f"VOICETRIAL {other[0]}")]
    else:                                                        # the Pro voice model is not in Google's list today: two ways only
        text = (f"Your Shorts' new voice, the same lines two ways. 1 {links[0]} the new voice: every line said for its moment, one flowing take - what your "
                f"Shorts use now (about Rs {rs1:.2f} a Short). " + tail.replace("3 ", f"3 {links[1]} ", 1) + f" Making these cost about Rs {inr:.2f}.")
        buttons = [("Use 1", "VOICETRIAL KEEP"), ("Use 3", f"VOICETRIAL {other[0]}")]
    NT.send("voice_trial", text, buttons, tier="now", default="the new voice 1 stays", expires_h=S("VOICE_WAIT_HOURS", float), dedupe_key="voice_trial|" + iso())
    log(f"voice trial sent: {one[0]} (today's model{', ' + str(pro) if pro else ''}), {other[0]}; {secs:.1f} s of speech, about Rs {inr:.2f}")
    return {"voices": [w[0][0] for w in ways], "models": models, "seconds": secs, "inr": inr, "links": links, "per_short": {"seconds": sec1, "today": rs1, "pro": rs2}}

def _answer(row, choice):
    p = str(choice).split(None, 1)
    if len(p) < 2 or p[0].upper() != "VOICETRIAL": return "recorded"
    if p[1].strip().upper() == "KEEP": return "kept: your Shorts keep the new voice 1"
    if p[1].strip().upper() == "PRO":
        set_setting("SHORT_VOICE_PRO_ON", "TRUE"); return "done: your next Shorts speak on Google's Pro voice model"
    pick = next((v for v in _table() if v[0] == p[1].strip()), None)
    if not pick: return "that voice is not one of the trial's"
    set_setting("SHORT_GUIDE_VOICE", f"{pick[0]}|{pick[1]}")
    return f"done: your next Shorts speak in voice {pick[0]}"

def register():
    NT.register("voice_trial", on_answer=_answer)
