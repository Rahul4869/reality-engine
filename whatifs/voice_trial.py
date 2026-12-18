"""The one voice trial: the same lines of a Short three ways (directed, on the Pro voice model, a second voice), one tap each; his silence keeps the first. See docs/CURRENT/SYSTEM.md."""
# JOB 4B F4, K12 V5. Fired once (VOICE_TRIAL_AT, stamped before anything is paid) by the Short job, behind VOICE_TRIAL_ON, only after a Short was
# really made and never in a pause. 1 = the new directed voice on today's model (what the Shorts use; his silence keeps it); 2 = the same on Google's
# Pro voice model (his tap sets SHORT_VOICE_PRO_ON); 3 = a second voice (VOICE_TRIAL_VOICES), directed (his tap writes SHORT_GUIDE_VOICE).
from whatifs.core import S, FAKE, WORK, iso, log, scrub, set_setting, store, now_utc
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
    from whatifs import eleven as EL
    if EL.picked(): return blind(short=short)                    # tools V2: ElevenLabs on fal is in use - the blind card (its own stamp) instead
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

def listen(fid):
    """TOOLS PART B W8: the link of a sample he taps and hears - Drive's own page of the file, never a raw download address."""
    return f"https://drive.google.com/file/d/{fid}/view"

def _say(lines, fmt, voice, style, model, wd, name, engine="gemini"):
    """One sample: the Short's own voice road (narrate: every line directed, one take, levelled whole, the clarity chain). (wav, paid seconds, model).
    tools V2: engine = the engine the sample must be voiced by (eleven.forcing chooses it around the call)."""
    import os, json
    from whatifs import shortvoice as SV, formats as FMT
    from whatifs.voice import narrate, Blend
    b = Blend("guide", {"af_heart": 1.0}, gvoice=voice, gstyle=style)
    vo = narrate("\n".join(f"[{FMT.SHORT_VOICE}] {l}" for l in lines), b, os.path.join(wd, name), style="conversational", seed=f"voice_trial|{name}",
                 speaker_blends={FMT.SHORT_VOICE: b}, unit_hook=SV.lines_hook(lines, fmt), take=True, model=model)
    with open(vo.timeline_path, encoding="utf-8") as f: tl = json.load(f)
    if tl.get("engine") != engine: raise RuntimeError(f"sample {name} was not voiced by {'Gemini' if engine == 'gemini' else engine} ({str(tl.get('engine_note') or '')[:100]})")
    st = tl.get("tts_stats") or {}
    if engine == "eleven": return vo.wav_path, float(st.get("characters") or 0), st.get("model")      # ElevenLabs is paid by the character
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
        return listen(PUB.drive_upload(m, os.path.basename(m), public=True)[0])
    ways = [(one, None, "voice_trial_1")] + ([(one, pro, "voice_trial_2")] if pro else []) + [(other, None, "voice_trial_3")]
    links, inr, secs, models, made = [], 0.0, 0.0, [], []
    for (gv, gs), mid, name in ways:
        try:
            w, s, used = _say(lines, fmt, gv, gs, mid, wd, name); secs += s; inr += TG.est_inr(s, used)
            if mid and used != mid: pro = None; continue         # the Pro model answered 'not found' while it was made: that sample is not offered
            links.append(up(w)); models.append(used or TG.tts_model()); made.append(((gv, gs), mid, name))
        except Exception as e:                                   # JOINB J8 (TV-f): a sample that cannot be made is left out; the card offers the others
            if name == "voice_trial_1": raise                    # the first is what his Shorts use now: without it there is nothing to compare
            log(f"voice trial: sample {name[-1]} was not made ({scrub(e)[:140]}) - the card offers the others", "WARN")
            if mid: pro = None
    ways = made
    if len(ways) < 2: raise RuntimeError("only one sample of the voice trial could be made")
    inr = round(inr, 2); sec1, rs1, rs2 = per_short(fmt); more = round(rs2 - rs1, 2)
    kinds = ["keep" if n == "voice_trial_1" else ("pro" if m else "other") for _v, m, n in ways]      # TOOLS PART B W8: one sample a line, its link, its price, its button's number
    say = {"keep": f"the new voice: every line said for its moment, one flowing take; what your Shorts use now, about Rs {rs1:.2f} a Short.",
           "pro": f"the same on Google's Pro voice model, a preview: about Rs {more:.2f} more a Short (Rs {rs2:.2f}); your tap switches it on.",
           "other": f"{other[0]}, a second voice, directed: about Rs {rs1:.2f} a Short."}
    pay = {"keep": "VOICETRIAL KEEP", "pro": "VOICETRIAL PRO", "other": f"VOICETRIAL {other[0]}"}
    text = "\n".join([f"Your Shorts' voice, the same lines {'three' if len(kinds) == 3 else 'two'} ways: tap a link to hear it, then the button of its number."]
                     + [f"Use {k}: {links[k - 1]} - {say[x]}" for k, x in enumerate(kinds, 1)] + [f"Making these cost about Rs {inr:.2f}."])
    buttons = [(f"Use {k}", pay[x]) for k, x in enumerate(kinds, 1)]
    NT.send("voice_trial", text, buttons, tier="now", default="the new voice 1 stays", expires_h=S("VOICE_WAIT_HOURS", float), dedupe_key="voice_trial|" + iso())
    log(f"voice trial sent: {one[0]} (today's model{', ' + str(pro) if pro else ''}), {other[0]}; {secs:.1f} s of speech, about Rs {inr:.2f}")
    return {"voices": [w[0][0] for w in ways], "models": models, "seconds": secs, "inr": inr, "links": links, "per_short": {"seconds": sec1, "today": rs1, "pro": rs2}}

# ------------------------------------------------------------------ tools V2 (AMENDMENT 1 e): the BLIND card while ElevenLabs on fal is in use
def month_inr(engine, model=None):
    """Rupees a month of the voice on `engine` ('eleven' with model 'v4' | 'turbo'; 'gemini' with model None | the Pro id) for the month's plan:
    the long videos of this spending mode and SHORTS_PER_MONTH Shorts, at the cost model's length of each (re-takes included)."""
    from whatifs import eleven as EL, governor as G, formats as FMT, tts_gemini as TG
    sh = FMT.short_shares(); tot = sum(sh.values()) or 1
    secs = [(S("RUNTIME_MAX_SEC", float), G.max_long_videos())] + [((sum(FMT.short_len(f)) / 2.0), S("SHORTS_PER_MONTH", int) * w / tot) for f, w in sh.items()]
    def one(s, short):
        if engine == "eleven": return EL.voice_inr(s, EL.model_id(model))
        return TG.est_inr(s, model if short else None)                  # Google's Pro model voices the Shorts only (K12 V4)
    return round(sum(one(s, k > 0) * n for k, (s, n) in enumerate(secs)) * (1 + max(0, S("TTS_RETAKES", int))), 0)

def try_inr(sec=None):
    """UPDATE2 D3: one paid try of the blind card - takes 1 and 2 at Eleven v4's price (Turbo's is lower), take 3 on Google's Pro model. `sec` = the
    lines' spoken seconds (None = a Short of the current format's middle length: costguard's line)."""
    from whatifs import eleven as EL, tts_gemini as TG, formats as FMT
    if sec is None: sec = sum(FMT.short_len(FMT.short_current())) / 2.0
    return round(2 * EL.voice_inr(sec, EL.model_id("v4")) + TG.est_inr(sec, "pro-tts"), 2)

def tries(now=None):
    """UPDATE2 D3: the blind card's paid tries this month (ELEVEN_TRIAL_TRIES '<YYYY-MM> <n>'; another month's stamp or an unreadable one = 0)."""
    t = str(S("ELEVEN_TRIAL_TRIES") or "").split()
    return int(t[1]) if len(t) == 2 and t[0] == (now or now_utc()).strftime("%Y-%m") and t[1].isdigit() else 0

def blind(short=None):
    """ONE blind card, once (ELEVEN_TRIAL_AT, stamped once the card was really sent - DUET 20 (12)): the same lines with the same direction three ways - 1 Eleven v4,
    2 Eleven v4 Turbo (its page lists the tags and the timestamps; else Eleven v4 in a second voice), 3 Google's newest voice, directed - and
    "Use 1" / "Use 2" / "Use 3" with no brand. His silence keeps 1 (the shipped pick). DUET 20 (12): through the money door as the K12 card (trial):
    the three takes priced and asked of governor.extras_allowed before anything is paid; nothing while the Shorts' new voice yields this month."""
    if not S("VOICE_TRIAL_ON", bool) or str(S("ELEVEN_TRIAL_AT") or "").strip(): return {}
    from whatifs.manage import paused
    if paused(): return {}
    if short is not None and not ((short or {}).get("ok") and str((short or {}).get("made") or "").strip()): return {}
    row = _newest()
    if row is None: return {}
    from whatifs import governor as G, tts_gemini as TG, eleven as EL
    if not G.tool_on("voice_short"): log("the blind voice card waits: the Shorts' new voice yields this month (nothing paid for it)", "INFO"); return {}
    sec = len(" ".join(_lines(row)).split()) / max(1.0, S("WPM_ESTIMATE", float)) * 60.0
    est = try_inr(sec)                                                  # takes 1 and 2 at Eleven v4's price (Turbo's is lower), take 3 on Google's Pro model
    n, most = tries(), max(0, S("ELEVEN_TRIAL_TRIES_MAX", int))
    if n >= most: log(f"the blind voice card waits for next month: its {n} paid tries of this month were made (ELEVEN_TRIAL_TRIES_MAX {most})", "INFO"); return {}
    ok, why = G.extras_allowed(est)
    if not ok: log(f"the blind voice card waits: the month's money refused it (Rs {est:.2f}; {why})", "WARN"); return {}
    set_setting("ELEVEN_TRIAL_TRIES", f"{now_utc().strftime('%Y-%m')} {n + 1}")      # UPDATE2 D3: the try is counted BEFORE anything is paid
    try: out = _blind(row)
    except Exception as e:
        log(f"the blind voice card was not made ({scrub(e)[:160]}): it is tried again after a later Short", "WARN"); return {}
    if out: set_setting("ELEVEN_TRIAL_AT", iso())
    return out

def _blind(row):
    import os, subprocess
    from whatifs import eleven as EL, tts_gemini as TG, publish as PUB, formats as FMT
    fmt = str(row.get("format") or "").strip(); lines = _lines(row)
    v1 = str((S("ELEVEN_VOICE_A") if fmt in ("A", "C", "D") else S("ELEVEN_VOICE_B")) or "").strip() or EL.DEFAULT_VOICE
    if EL.turbo_ok(): two = ("eleven", "turbo", v1, "ELEVEN turbo")
    else:
        v2 = str((S("ELEVEN_VOICE_B") if fmt in ("A", "C", "D") else S("ELEVEN_VOICE_A")) or "").strip() or EL.DEFAULT_VOICE
        two = ("eleven", "v4", v2, f"ELEVEN v4 {v2} {'A' if fmt in ('A', 'C') else 'B'}")
    gv, gs = todays_voice(fmt)
    if not gv: raise RuntimeError("no Google voice for the guide of a Short")
    pro = TG.find_pro()
    ways = [("eleven", "v4", v1, "ELEVEN v4"), two, ("gemini", pro, gv, "GOOGLE PRO" if pro else "GOOGLE")]
    wd = os.path.join(WORK, "voice_trial"); os.makedirs(wd, exist_ok=True)
    def up(w):
        m = w[:-4] + ".mp3"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w, "-b:a", "160k", m], check=True, timeout=120)
        return listen(PUB.drive_upload(m, os.path.basename(m), public=True)[0])
    links, inr, made = [], 0.0, []
    with FMT.short_using(fmt if fmt in FMT.SHORTS else FMT.short_current()):
        for k, (eng, mdl, voice, _ans) in enumerate(ways, 1):
            name = f"voice_blind_{k}"
            try:
                if eng == "eleven":
                    with EL.forcing("eleven", mdl, voice): w, n, used = _say(lines, fmt, gv, gs, None, wd, name, engine="eleven")
                    inr += n / 1000.0 * EL.usd_1k(used or EL.model_id(mdl)) * S("USD_INR", float)
                else:
                    with EL.forcing("google"): w, s, used = _say(lines, fmt, gv, gs, pro, wd, name)
                    inr += TG.est_inr(s, used)
                    if mdl and not used: ways[k - 1] = ("gemini", None, voice, "GOOGLE")      # T20 (job 26, F45): the Pro model failed and today's spoke - offered as what he hears
                links.append(up(w)); made.append(ways[k - 1])
            except Exception as e:                               # JOINB J8 (TV-f): a take that cannot be made is left out; the card offers the others
                if k == 1: raise                                 # take 1 is the shipped pick his silence keeps
                log(f"blind voice card: take {k} was not made ({scrub(e)[:140]}) - the card offers the others", "WARN")
    ways = made
    if len(ways) < 2: raise RuntimeError("only one take of the blind voice card could be made")
    month = [month_inr(eng, mdl) for eng, mdl, _v, _a in ways]      # T20 (job 26): each take's own model (a Google take's is the Pro id, or None when today's spoke)      # TOOLS PART B W8: the price on each line (a month of his videos' voice)
    text = "\n".join([f"Your videos' voice: the same lines said the same way {'three times' if len(ways) == 3 else 'twice'} - tap a link to hear it, then the button of the one you like best."]
                      + [f"Use {k}: {links[k - 1]} - about Rs {month[k - 1]:,.0f} a month." for k in range(1, len(ways) + 1)] + [f"Making these cost about Rs {inr:.2f}."])
    buttons = [(f"Use {k}", f"VOICETRIAL {ways[k - 1][3]}") for k in range(1, len(ways) + 1)]
    if not NT.send("voice_trial", text, buttons, tier="now", default="voice 1 stays", expires_h=S("VOICE_WAIT_HOURS", float), dedupe_key="voice_blind|" + iso()):
        raise RuntimeError("the card was not sent")                  # DUET 20 (12): no card, no stamp
    log(f"blind voice card sent: 1 Eleven v4 {v1}, 2 {two[3]}, 3 Google {gv}{' (Pro)' if pro else ''}; about Rs {inr:.2f}")
    return {"ways": [w[3] for w in ways], "links": links, "inr": round(inr, 2)}

def _blind_answer(what):
    """His tap on the blind card: the pick, then ONE line - which it was and its cost a month."""
    from whatifs import eleven as EL
    w = what.split()
    if w[0] == "ELEVEN":
        mdl = "turbo" if len(w) > 1 and w[1].lower() == "turbo" else "v4"
        set_setting("VOICE_ENGINE_PICK", "eleven"); set_setting("ELEVEN_MODEL", mdl)
        if len(w) > 3 and w[2] in EL.DOC_VOICES + (EL.DEFAULT_VOICE,):      # take 2 in a second voice: the Shorts of the card's format speak in it
            set_setting("ELEVEN_VOICE_A" if w[3] == "A" else "ELEVEN_VOICE_B", w[2])
        name = "ElevenLabs Eleven v4 Turbo" if mdl == "turbo" else "ElevenLabs Eleven v4" + (f" (voice {w[2]})" if len(w) > 2 else "")
        return f"done: that was {name}. Your videos' voice costs about Rs {month_inr('eleven', mdl):,.0f} a month."
    pro = w[-1] == "PRO"
    set_setting("VOICE_ENGINE_PICK", "google"); set_setting("SHORT_VOICE_PRO_ON", "TRUE" if pro else "FALSE")
    rs = month_inr("gemini", "pro-tts" if pro else None)
    return f"done: that was Google's {'Pro ' if pro else ''}voice. Your videos' voice costs about Rs {rs:,.0f} a month."

def _answer(row, choice):
    p = str(choice).split(None, 1)
    if len(p) < 2 or p[0].upper() != "VOICETRIAL": return "recorded"
    if p[1].split()[0].upper() in ("ELEVEN", "GOOGLE"): return _blind_answer(p[1].strip())      # tools V2: the blind card's three answers
    if p[1].strip().upper() == "KEEP": return "kept: your Shorts keep the new voice 1"
    if p[1].strip().upper() == "PRO":
        set_setting("SHORT_VOICE_PRO_ON", "TRUE"); return "done: your next Shorts speak on Google's Pro voice model"
    pick = next((v for v in _table() if v[0] == p[1].strip()), None)
    if not pick: return "that voice is not one of the trial's"
    set_setting("SHORT_GUIDE_VOICE", f"{pick[0]}|{pick[1]}")
    return f"done: your next Shorts speak in voice {pick[0]}"

def register():
    NT.register("voice_trial", on_answer=_answer)
    from whatifs import eleven as EL; EL.register()                # tools V5: the budget card's answer (registered with the voice card's)
