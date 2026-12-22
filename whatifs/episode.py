"""One full episode in resumable stages: plan (writing, voice, shots), assets (paid pictures and clips) and the final render with its checks and packaging. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os, hashlib, json, re, time, datetime as dt, concurrent.futures as cf
from PIL import Image
from whatifs.core import S, log, store, iso, JOB, WORK, FAKE, SMALL, flush_log, now_utc, set_setting, scrub, env, month_spend, refresh_spend, take_degraded, note_degraded
from whatifs import room as ROOM, media as M, render as RN, art as ART, qc as QC, publish as PUB, hooks as HOOKS, cutmap as CUTMAP, tableread as TR
from whatifs import reactions as RX, checkpoint as CK, fixes as FIX, preflight as PF
from whatifs.voice import narrate, Blend, NarrationResult
from whatifs.sampler import draw as DRAW
from whatifs.governor import plan_for_episode, fal_allowed, episodes_left_this_month
from whatifs import governor as G
from whatifs import growth as GR
from whatifs.org import runner as ORG, wraps as WR, canon as CANON          # v12: every step below that names a department runs under the department contract
from whatifs.org import salvo as SAL          # v12 V4b (step 3a): the launch flagship - who it is, and the salvo role of the episode in the making
from whatifs import format_engine as FE, cta as CTA, formats as FMT
from whatifs import sound as SD, turnmap as TM
from whatifs import flat2d as FL, flatfilm as FF      # C7: a long video drawn in the flat 2D look (cell LONG_LOOK; a film carries its mark in its draw)
from whatifs import notify as NT          # v12 B-OWNER: every mail to him goes through notify.mail (one road: e-mail is the copy, both screens carry it)

BLENDS = {        # v8.9 clarity: two voices at most, one dominant, only Kokoro's best-graded voices (am_onyx, graded D, and bm_george removed: they made the mix dense)
    "A": {"am_michael": 0.70, "am_fenrir": 0.30},
    "B": {"am_fenrir": 0.65, "am_michael": 0.35},
    "C": {"af_heart": 0.80, "af_bella": 0.20},
    "D": {"af_bella": 0.75, "af_heart": 0.25},
}
MERGED_UNITS = set()          # v11.1: units folded into the previous shot by the last render (the visual_change check mirrors it)

def speaker_blends(guest=None, cast=None):
    """The two recurring roles get their own voice recipes (Settings DIRECTOR_VOICE / SKEPTIC_VOICE). Always two DIFFERENT recipes. None in classic mode.
    v8.9: with GUEST_ROTATION_ON the Curious One is this episode's guest (data.GUESTS, chosen in the draw and saved with the plan, so a retry
    use the same voice). v8.10: with the Cast tab in use (CAST_ON) each role also carries its Gemini voice and style direction; the Kokoro recipes stay as
    the automatic fallback (guest fallback by the cast member's gender, always different from the Director's)."""
    if FE.mode() == "classic": return None
    from whatifs.data import GUESTS
    d = (S("DIRECTOR_VOICE") or "B").strip().upper()[:1]; k = (S("SKEPTIC_VOICE") or "C").strip().upper()[:1]
    if d not in BLENDS: d = "B"
    if k not in BLENDS or k == d: k = next(x for x in "CDBA" if x != d)
    sk = Blend("skeptic", BLENDS[k])
    if guest in GUESTS and S("GUEST_ROTATION_ON", bool): sk = Blend("guest_" + guest, GUESTS[guest][1])
    out = {"DIRECTOR": Blend("director", BLENDS[d]), "SKEPTIC": sk}
    if cast and S("CAST_ON", bool):
        from whatifs import cast as CAST
        cv = CAST.voices(cast)
        if cv:
            fb = {"female": {"af_heart": 0.8, "af_bella": 0.2}, "male": {"am_puck": 0.85, "am_michael": 0.15}}.get(cv["SKEPTIC"][2]) or sk.parts
            if fb == out["DIRECTOR"].parts: fb = BLENDS[k]
            out = {"DIRECTOR": Blend("director_" + str(cast.get("expert")), BLENDS[d], gvoice=cv["DIRECTOR"][0], gstyle=cv["DIRECTOR"][1]),
                   "SKEPTIC": Blend("guest_" + str(cast.get("guest")), fb, gvoice=cv["SKEPTIC"][0], gstyle=cv["SKEPTIC"][1])}
    from whatifs import show as SHOW
    from whatifs import v91 as V91
    if SHOW.leads_on() and V91.on("DESIGNED_VOICES_ON"):                  # v9.2: Vale and Grimm in their DESIGNED voices (closest prebuilt if unusable)
      with V91.guard("DESIGNED_VOICES_ON"):                         # fail-safe: a failure keeps the v9.1 voices, never blocks the video
        from whatifs.voiceq import voice_for
        for c_ in SHOW.characters():
            sp_ = c_.get("speaker")
            if sp_ in ("DIRECTOR", "SKEPTIC") and sp_ in out and str(c_.get("gvoice") or "").strip():
                v_, how_ = voice_for(sp_, c_["gvoice"], {b.gvoice for k, b in out.items() if k != sp_ and b.gvoice})
                if v_: out[sp_].gvoice = v_; out[sp_].gstyle = str(c_.get("gstyle") or ""); log(f"{c_.get('name')}: voice {v_} ({how_})")
    if SHOW.on():                                                   # v9: Nana Rosa and the Archivist get their own voices
        out.update(SHOW.extra_blends({b.gvoice for b in out.values() if b.gvoice}))
    return out

def blend():
    v = (S("VOICE") or "A").strip().upper()
    if "+" in v:  # e.g. "A+C" = 50/50 mix of two recipes
        parts = {}
        for k in v.split("+"):
            for n, wgt in BLENDS.get(k.strip(), BLENDS["A"]).items(): parts[n] = parts.get(n, 0) + wgt / 2
        return Blend("custom", parts)
    return Blend(v, BLENDS.get(v, BLENDS["A"]))

def est_cost_inr(d):
    """v12 V2d: the estimate of THIS episode - the lines of the one cost model (costguard.lines) at its own tier. A video about a promoted Short
    is its own kind (one scene and one start picture fewer; its hook lab a ceiling, run only when the Short's hook has no question and no 'you'); the table read is counted only where it runs."""
    from whatifs import costguard as CG, opening as OPEN, scenes as SCN
    kind = ("ladder" if OPEN.source(d)[0] == "short" else "long") if d.get("ladder") else G.long_kind()
    i = d.get("episode_id", "")                                  # v12 V4c (P-E): a named video's drawn line follows its arm; a draft has no id and keeps the expected value
    return CG.total(CG.lines(kind, flat=True if FL.is_flat(d) else None, kling=d["kling"], stills=d["stills"], living=d["living"], living_s=d.get("living_s"), table_read=TR.active_arm(d.get("episode_id", ""))[0] == "on",
                             drawn=(SCN.arm(i) if i else None)))

def chapters(timeline, beats_at, first="Intro"):
    ch = [("0:00", str(first)[:40])]      # C1a: the first scene's name
    for i, (t, name) in enumerate(beats_at):
        if t < 10 or t - _sec(ch[-1][0]) < 45: continue
        ch.append((f"{int(t//60)}:{int(t%60):02d}", name[:40]))
    return ch if len(ch) >= 3 else ch[:1]
def _sec(s): m, x = s.split(":"); return int(m) * 60 + int(x)


# =====================================================================================================================================
# v8.2: stages, resume, the render job (what the QC fixes act on), hold and one-click fix
# =====================================================================================================================================
def _apply_tier(d, plan):
    """The budget tier is applied BEFORE anything is written, so the room plans inside it instead of being trimmed afterwards."""
    lo = S("RUNTIME_MIN_SEC", int) + 15
    d["runtime_sec"] = int(max(lo, min(d["runtime_sec"], plan.get("runtime_cap", d["runtime_sec"]))))
    d["words"] = int(d["runtime_sec"] / 60 * S("WPM_ESTIMATE", float))
    d["stills"] = min(d["stills"], plan.get("stills", d["stills"]))
    d["budget"] = {k: plan.get(k) for k in ("tier", "reason")}

def _preflight_mail(why):
    day = now_utc().strftime("%Y-%m-%d")
    if S("PREFLIGHT_MAIL_DAY") != day:
        set_setting("PREFLIGHT_MAIL_DAY", day)
        NT.mail("pipeline_stop", "Production paused: a health check failed", dedupe_key=f"pipeline_stop|preflight|{day}", html=f"<p>Nothing was spent. A free pre-flight check found: {why}.</p><p>It is checked again every half hour and production starts by itself once it is green. "
                  "If it says a key is missing, add it under Settings > Secrets and variables > Actions on GitHub.</p>")

def _resumable(slot_iso):
    """A failed attempt for this slot that left a checkpoint: a retry resumes from it (the AI writing and the paid pictures are not paid for twice).
    LONG L2 (B2): when none is for this slot, the try adopts the failed row whose slot has passed (adopted())."""
    for e in reversed(store().rows("Episodes")):
        if e.get("slot_et") == slot_iso and e.get("status") in ("FAILED", RESUMING) and not e.get("yt_id") and CK.has(e) and CK.counted(e) < 2: return e      # LONG L5: a clean stop is resumed the same way; JOB 19 (2): a try an outside service failed is not counted
    return adopted()

MOVED = "moved=1"        # LONG L2 (B2): the notes mark of a row adopted by a later slot - it is adopted once, never moved again
def _moved(row): return MOVED in str((row or {}).get("notes") or "")

def _adoptable(eps=None, now=None):
    """LONG L2 (B2): the NEWEST failed try whose slot has passed, when its checkpoint can still be used: no yt_id (AF-L2: an uploaded row is never
    made twice), a checkpoint, fewer than two attempts, never moved before, not a film of the launch pair (SALVO_FLAGSHIP / SALVO_PART2 keep their
    own road), and no film made after it. None otherwise. Reads only; checkpoint cleaning keeps this row's checkpoint."""
    from whatifs.core import parse_iso
    rows = store().rows("Episodes") if eps is None else eps; now = now or now_utc()
    pair = {str(S(c) or "").strip() for c in ("SALVO_FLAGSHIP", "SALVO_PART2")} - {""}
    for e in reversed(rows):
        if e.get("status") in ("DROPPED", "SKIPPED", "KILLED"): continue
        t = parse_iso(str(e.get("slot_et") or ""))
        if e.get("status") not in ("FAILED", RESUMING) or e.get("yt_id") or not t or t > now: return None       # a film made (or in the making) after it: the try is not the next one (LONG L5: a clean stop is a failed try here)
        if not CK.has(e): continue
        return e if (CK.counted(e) < 2 and not _moved(e) and e.get("episode_id") not in pair) else None      # JOB 19 (2): outside failures not counted
    return None

def adopted(eps=None):
    """LONG L2 (B2): the failed row the next try adopts (its checkpoint resumed in the new slot: nothing bought twice), or None. Never while the next
    long video is the launch pair's (flagship_due / owed): the pair's rule is unchanged."""
    try:
        e = _adoptable(eps)
        return e if e and not (SAL.flagship_due() or SAL.owed(eps)) else None
    except Exception as x:
        log(f"the failed try could not be read for a resume ({type(x).__name__}: {scrub(x)[:100]}) - a new episode is made", "WARN"); return None

STOP = "stop"                  # LONG L5: what a clip the clock did not start returns
RESUMING = "RESUMING"          # LONG L5 (G2): a try the job clock stopped cleanly - not FAILED, its try not used; the next tick resumes it from its checkpoint
CLOCK = {"stops": 0}           # the clean stops the episode in the making had before this job (its notes' "stops=N")

SCRIPT_TEXT_ONLY = ("retention", "format_kept", "viewer_inside", "format_ending", "joke_density", "send_and_awe", "cold_open", "time_ladder", "exhibits",
                    "grimm_prototype", "verdict_line")      # T10 (job 26): the script gate's checks that read the script's words alone (read one by one); the rest need the
                                                            # voice, the shots, the package, the records or a judge


def free_script(script, d, room, ep, when):
    """T10 (job 26, rulings 4 and 8; F19, F20): the script gate's text-only checks on `script` (never written to the ledger) - before the first paid step
    after the room, right before the voice and before every narration of an extended script. A fail raises premise.SkipSlot: the row is SKIPPED with the
    reason in its notes (a lost place, made up), nothing paid for the voice."""
    from whatifs import contract as CON, premise as PR
    probes = [p for fid, stg, p, _w in CON.FEATURES if stg == "script" and fid in SCRIPT_TEXT_ONLY]
    r = dict(room or {}); r["script"] = dict((room or {}).get("script") or {}, script=script)
    g = CON.run("script", {"d": d, "room": r, "ep": ep}, ep, write=False, only=probes)
    if not g["ok"]:
        raise PR.SkipSlot(f"a free check of the script failed {when}; nothing was paid for its voice: " + "; ".join(f"{f}: {str(e)[:120]}" for f, e in g["failed"][:4]))


def _est_s(voiced):
    """T10: the narration's length from its words at WPM_ESTIMATE (the tags in brackets are not spoken)."""
    return len(re.sub(r"\[[^\]]*\]", " ", str(voiced or "")).split()) / max(1.0, S("WPM_ESTIMATE", float)) * 60


class Resume(Exception):
    """LONG L5 (G2): a stage cannot finish in the job's time left: the try stops cleanly before it (produce saves nothing new to buy twice)."""

def _stops(row):
    m = re.search(r"stops=(\d+)", str((row or {}).get("notes") or "")); return int(m.group(1)) if m else 0

def time_left_min():
    """LONG L5 (G2): minutes this produce job still has for its stages - PRODUCE_JOB_MIN from the job's start (PRODUCE_T0, written by the first step of
    pipeline.yml's produce job). None where no job clock is set (another workflow, a laptop, a test): nothing is stopped there."""
    t0 = env("PRODUCE_T0")
    try: return S("PRODUCE_JOB_MIN", float) - (time.time() - float(t0)) / 60 if t0 else None
    except ValueError: return None

def stage_min(stage):
    """LONG L5: the bound of one stage in minutes, from PRODUCE_STAGE_MIN ("assets=20,clip=30,finish=120"); 0 when it names none."""
    for part in str(S("PRODUCE_STAGE_MIN") or "").split(","):
        k, _, v = part.partition("=")
        if k.strip() == stage:
            try: return float(v)
            except ValueError: return 0.0
    return 0.0

def fits(stage):
    """LONG L5 (G2): does the stage fit in the job's time left? A try stopped twice already (stops=2) is never stopped again (no loop of resumes)."""
    left = time_left_min()
    return left is None or CLOCK["stops"] >= 2 or left >= stage_min(stage)

def _stage_plan(ep, out, eps_left, slot_iso, vstate=None):
    """Steps 1-3 of an episode. Returns a JSON-able state dict (this is what the 'plan' checkpoint stores). JOINB J5 (TV-a): `vstate` = the saved
    state of the checkpoint stage "voice" (saved the moment the narration is final): a resume takes the draw, the room's script and the narration
    as saved - nothing before them is written, voiced or paid again - and the plan goes on from there."""
    st = store(); eps_left = eps_left or episodes_left_this_month()
    if vstate:                                               # JOINB J5 (TV-a): a resume after the narration
        d, plan, room, hook_rec, opn, mk, mk_no = (vstate[k] for k in ("d", "plan", "room", "hook_rec", "opening", "maker", "maker_no"))
        FMT.use(d.get("format") or ""); SAL.use(d)
        from whatifs import maker as MAKER, opening as OPEN      # what the rest of the plan stage uses of the part not made again
        script = room["script"]["script"]; clean, beat_marks, beats = _strip_beats(script)
        beat_names = [TM.chapter_name(b, i) for i, b in enumerate(room["bible"].get("beats", []))]
        vo = _vo_of(vstate, out); tl = json.load(open(vo.timeline_path)); units = tl["units"]
        log(f"resuming from the saved 'voice' checkpoint: the script and its narration ({vo.duration:.1f}s) are not paid for again", "INFO", ep)
    else:
        d = DRAW(ep, "collective"); d["slot"] = slot_iso
        try:                                                     # v11 (K163): the monthly Deep Trial
            from whatifs import deeptrial as DT; DT.maybe(d, ep, slot_iso)
        except Exception as x: log(f"Deep Trial check skipped: {scrub(x)}", "WARN", ep)
        SAL.mark(d, ep)                                          # v12 V4b (step 3a): THE DRAW, BEFORE THE FORMAT - the launch flagship is marked before an approved draft or the format is taken
        mp = G.moving_plan(None, d.get("runtime_sec"), mine=True, ep=ep)       # v12 V4c (P-E): its OWN estimate (the drawn line follows its arm) | v12 V2d-b: the moving seconds this video gets - the floor, plus what the month's split leaves free, up to the target
        if mp["on"]: d["living_s"] = mp["living_s"]
        plan = plan_for_episode(est_cost_inr(d), eps_left, living_s=d.get("living_s"), floor_s=mp.get("living_floor_s"))
        if plan.get("hold"): raise RuntimeError(plan["reason"] + " - nothing was spent; the slot is skipped (budget gate)")
        d["kling"], d["living"] = plan["kling"], plan["living"]; _apply_tier(d, plan)
        if mp["on"]:
            d["living_s"] = plan["living_s"]
            d["moving"] = {"floor_pct": mp["floor_pct"], "target_pct": mp["target_pct"], "own_s": mp["own_s"], "living_s": plan["living_s"], "living_floor_s": mp["living_floor_s"],
                           "bought_pct": round(100.0 * (mp["own_s"] + plan["living_s"]) / max(1.0, mp["runtime_s"]), 1), "free_inr": mp["free_inr"]}
        from whatifs import preview as PV
        took = PV.take_approved(ep) if not fix_mode() and not d.get("salvo") else None          # v8.10: an approved Script Preview is used as written (not paid for twice) - v12 V4b: never for a salvo draw (the pair is written inside production; a stray draft keeps its status)
        if took:
            sd, room = took
            for k in ("strategies", "rhythm_plan", "playbook", "cast", "guest", "promise", "next_tease", "owners_cut", "family", "ptype", "research_brief", "retention_check", "table_read", "hook_sec", "format", "ladder", "room_v2", "doctor_learned"):
                if k in sd: d[k] = sd[k]
            d["from_preview"] = True; d["preview_room_ts"] = sd.get("_t_last")      # v10.2: when the approved draft was written
        log(f"draw: {json.dumps(d)} | spend plan: {plan['reason']}")
        if not took and "format" not in d: d["format"] = FMT.pick(ep, d)      # v12 V2b (issue 77): the format is known when D4 loads its playbook (run_room finds it in the draw and picks nothing)
        with FMT.using(d.get("format") or ""):
            SAL.use(d)                                           # v12 V4b (step 3a): the salvo role is kept beside the format
            room = ORG.work("D4", "write", ep, (lambda b: took[1]) if took else (lambda b: ROOM.run_room(d, ep)), measure=WR.m_room, topic=str(d.get("ptype") or ""),
                            adopt=(took[1] or {}).get("org_session") if took else None, legacy=(took[1] or {}).get("_legacy_draft") if took else None)      # v12: an approved Script Preview is adopted as written - with its D4 draft run's proof (B6a); an owner-approved draft from before B6a is recorded as such
        FMT.use(d.get("format") or ""); SAL.use(d); FL.dress(d, plan, ep)              # C7: the film takes its look once, with its format | v12 V2a: everything after the room (voice, package, shots) is made in the episode's format
        if ORG.on(): CANON.record(ep, room, ORG.last_session("D4", "write", ep))          # v12 B6a: D4's continuity takeaway - the case record (canon once it is on air)
        free_script(room["script"]["script"], d, room, ep, "after the room, before any repair, the doctor or the hook lab")      # T10 (job 26): a fail pays nothing more
        from whatifs.org import repairs as RP                   # ROLES B1 (item 636): what went INTO the video is judged BEFORE the voice is paid and repairs itself once
        room = RP.before_voice(ep, d, room, took, lambda: ORG.work("D4", "write", ep, lambda b: ROOM.run_room(d, ep), measure=WR.m_room, topic=str(d.get("ptype") or "")))
        from whatifs import ladder as LAD                       # v12 V2c-b: where this video's topic comes from - its promoted Short, else the override on record ('' = neither: check topic_ladder holds it)
        d["ladder"] = str(room["spine"].get("ladder") or (d.get("ladder") if took else "") or LAD.claim() or "")
        d["ptype"] = room["spine"].get("ptype", d["ptype"])
        if room["spine"].get("family"): d["strategies"]["family"] = room["spine"]["family"]; d["family"] = room["spine"]["family"]
        st.update("Episodes", "episode_id", ep, {"premise": room["spine"]["premise"], "ptype": d["ptype"], "presentation_format": room["spine"].get("presentation_format", "classic"),
                                                  "status": "VOICING", "draw_json": d, "updated": iso()})
        _mark_premise(room["spine"]["premise"], ep)
        script = room["script"]["script"]
        if not took:                                            # v12 V4c step 4: the script doctor - BEFORE the hook lab, the fact gates and every later gate; an adopted draft was read at its writing (the Doctor row)
            from whatifs import doctor as DOC
            script = DOC.run(script, ep)
        from whatifs import opening as OPEN                     # v12 V2c-b2b: the footage of the Short this video is about - its pictures open the video and its hook is the first line
        from whatifs.org import repairs as RP                   # v12 B7 step 2: an archive that could not be read is fetched once more (free), ONE try an episode
        opn = RP.refetch(ep, d, out, OPEN.fetch(d, out))
        script, hook_rec = HOOKS.run_hooks(script, room["spine"], ep, out, proven=OPEN.proven(opn))
        room["script"]["script"] = script
        beat_names = [TM.chapter_name(b, i) for i, b in enumerate(room["bible"].get("beats", []))]
        clean, beat_marks, beats = _strip_beats(script)
        from whatifs import maker as MAKER                      # v12 V1c (D7): his own last words for this topic - taken once, on record; into the VOICE, never into the script
        mk = MAKER.take(d, ep, clean) if MAKER.on() and (d.get("salvo") or {}).get("role") != "flagship" else None          # v12 V4b (step 3b, R15): a flagship carries no maker's line (it would be heard after its cliff); his line waits, unused
        mk_no = MAKER.refusal(d) if MAKER.on() and not mk else None      # v12 B9 (MISS B 195): the reason a line of his was not taken travels with the plan
        voiced, vbeats = MAKER.attach(clean, beats, mk)
        hook = RX.ensure_units if FE.mode() != "classic" else None
        vkw = dict(style=d["strategies"]["voice"] or "slow_burn", seed=ep, speaker_blends=speaker_blends(d.get("guest"), d.get("cast")), unit_hook=hook)
        floor = 20 if SMALL else S("RUNTIME_MIN_SEC", int) + 3
        for attempt in range(2):                                # T10 (job 26, F20): the floor estimated from the words first - an extension comes before the first voice
            est = _est_s(voiced)
            if est >= floor: break
            add_words = int((floor - est) / 60 * S("WPM_ESTIMATE", float) * 1.25) + 40
            log(f"the script reads about {est:.0f}s, under {floor}s - asking the writer for ~{add_words} more words before any voice", "WARN", ep)
            longer = ROOM.extend(room, script, add_words, ep)
            if not longer: break
            script = longer; clean, beat_marks, beats = _strip_beats(script); voiced, vbeats = MAKER.attach(clean, beats, mk)
        free_script(script, d, room, ep, "right before its voice")      # T10 (F19): the line voiced is the line checked
        vo = ORG.work("D7", "voice", ep, lambda b: narrate(voiced, blend(), os.path.join(out, "voice"), line_beats=vbeats, **vkw), measure=WR.m_voice)      # v12 V2b: every unit knows its beat
        for attempt in range(2):
            if vo.duration >= floor: break
            short = floor - vo.duration; add_words = int(short / 60 * S("WPM_ESTIMATE", float) * 1.25) + 40
            log(f"narration {vo.duration:.0f}s is under {floor}s - asking the writer for ~{add_words} more words (free step)", "WARN")
            longer = ROOM.extend(room, script, add_words, ep)
            if longer: script = longer; clean, beat_marks, beats = _strip_beats(script); voiced, vbeats = MAKER.attach(clean, beats, mk)
            free_script(script, d, room, ep, "before the narration of its extended script")      # T10 (F20): every extended script is checked before its own voice
            vo = ORG.work("D7", "voice", ep, lambda b: narrate(voiced, blend(), os.path.join(out, "voice"), line_beats=vbeats, **vkw), measure=WR.m_voice)      # v12 B6b (open issue 14): the longer script is narrated inside Sound's own run
        if vo.duration < floor:
            raise RuntimeError(f"narration {vo.duration:.0f}s still under {floor}s - not spending on visuals; will retry")
        room["script"]["script"] = script
        tl = json.load(open(vo.timeline_path)); units = tl["units"]
        if tl.get("voice_fallback") and not S("VOICE_FALLBACK_OK", bool):
            raise RuntimeError(f"character voice {tl['voice_fallback']} could not load - stopping before any picture money is spent (a third narrator voice is never used); will retry")
        CK.save(out, ep, "voice", {"voice_stage.json": {"ep": ep, "slot": slot_iso, "d": d, "plan": plan, "room": room, "hook_rec": hook_rec, "opening": opn, "maker": mk, "maker_no": mk_no,
                                                       "vo": {"wav": os.path.basename(vo.wav_path), "timeline": os.path.basename(vo.timeline_path), "duration": vo.duration, "voiceprint": vo.voiceprint, "style": vo.style}}})      # JOINB J5 (TV-a): the narration is banked the moment it is final
    if hook_rec: HOOKS.verify_in_narration(hook_rec, units); _save_hook_final(hook_rec, out)
    SAL.seal(d, clean, room, ep)                            # v12 V4b (step 3b, R15 review 9): the flagship's cliff and sequel record - the narration is final; written to draw_json below
    log(f"narration {vo.duration:.1f}s, {len(units)} units, voice {vo.voiceprint}" + (f", character voice fallback for {tl['voice_fallback']}" if tl.get("voice_fallback") else ""))
    beats_at = [(units[i]["start"], beat_names[k] if k < len(beat_names) else f"Part {k+1}") for k, i in enumerate(beat_marks) if i < len(units)]
    chs = chapters(tl, beats_at, first=beat_names[0] if beat_names else "Intro")
    if FL.is_flat(d): chs = FL.plain_chapters(chs)          # LONG_RULING 2.4: no chapter of a flat film asks a question
    d["duration_sec"] = round(vo.duration, 1); d["beat_map"] = [[round(float(t), 1), str(n)[:40]] for t, n in beats_at][:24]      # v8.7: retention dips are mapped to beats
    d["turn_at"] = TM.heard(units, vo.duration, room["bible"])      # C1a: where the person's turn begins in the finished voice - kept and said, never a hold
    pkg = tidy_pkg(ORG.work("D5", "package", ep, lambda b: ROOM.package(room, chs, d, ep, opening=opn), measure=WR.m_pkg, topic=str(room["spine"].get("premise") or "")))          # v8.6: title + thumbnail are decided BEFORE the shots (the opening must pay off the click)
    from whatifs import story as STORY                      # v12 V1c (one story, D5): both thumbnails are the picture the film opens on, by construction (a video under an override keeps its own)
    pkg = STORY.align(pkg, d, opn)
    from whatifs.org import psyche as PSY                   # v12 V4b step 7a (memo 3.7 (a)): ONE tag call once the script, the package and the hook exist - BEFORE the script gate (check psyche_tags)
    if PSY.on(): d["drives"] = PSY.tag(ep, PSY.long_items(room["spine"].get("premise", ""), (pkg.get("titles") or [room["spine"].get("headline") or ""])[0], pkg.get("thumb_text", ""), PSY.first_line(clean), script))
    su = units[:len(units) - MAKER.k(mk)]                   # v12 V1c: the Director and the continuity judge are never handed his line (the script's units alone)
    shots = ORG.work("D6", "plan", ep, lambda b: ROOM.plan_shots(room, su, d, plan, ep), measure=WR.m_shots, topic=str(room["spine"].get("premise") or ""))
    sync = ROOM.continuity({"script": clean[:20000], "shots": shots[:80], "spine": room["spine"]}, ep)
    if not sync.get("ok", True) and sync.get("problems"):
        log(f"continuity problems: {sync['problems'][:5]} - re-planning shots once", "WARN", public=f"continuity problems ({len(sync['problems'])}) - re-planning shots once (details kept private)")
        room["bible"]["look"] = room["bible"].get("look", "") + " | fix: " + "; ".join(p.get("fix", "") for p in sync["problems"][:5])
        shots = ROOM.plan_shots(room, su, d, plan, ep)
    if not pkg.get("one_story"): shots = ROOM.promise_shot(shots, units, pkg)            # v8.6: the first opening Kling clip shows the thumbnail's scene - v12 V1c: never in one story (the film OPENS on it: the footage)
    shots = OPEN.mark(shots, units, opn)                    # v12 V2c-b2b: the Short's picture track is laid under the first sentences (pure code)
    shots = MAKER.mark(shots, units, mk)                    # v12 V1c: under his words, the film's last picture - one still a unit of his, marked `maker` (it buys nothing)
    if S("SOUND_DESIGN_ON", bool): shots = SD.plan_sounds(shots, units, SD.density_of(d["strategies"].get("sound")))      # v8.7: close textures under the shots that show them
    from whatifs.org import learning as LRN11; d["line_map"] = LRN11.line_map(units, shots); LRN11.fit_line_map(d)      # v12 B8 step 11 (miss 311): each line's seconds, picture and sound - the teacher loop ties the watching curve to them
    if not pkg.get("thumb_prompt") and (d.get("promise") or {}).get("thumb_scene"): pkg["thumb_prompt"] = d["promise"]["thumb_scene"]
    from whatifs import voice as VO_
    st.update("Episodes", "episode_id", ep, {"draw_json": d, "voice": VO_.record(tl), "updated": iso()})          # v8.7: promise, rhythm plan, retention check, beat map, playbook flags; JOINB J4 (TV-c): the engine that spoke
    S0 = {"ep": ep, "slot": slot_iso, "d": d, "plan": plan, "room": room, "hook_rec": hook_rec, "shots": shots, "pkg": pkg, "chs": chs, "opening": opn,
          "vo": {"wav": os.path.basename(vo.wav_path), "timeline": os.path.basename(vo.timeline_path), "duration": vo.duration, "voiceprint": vo.voiceprint, "style": vo.style}}
    S0["maker"] = mk                           # v12 V1c: his line as taken (None = none) - the key is always there (check makers_line: a plan without it was made before the line existed)
    S0["maker_no"] = mk_no
    S0["probe"] = _probe(S0, ep, units)        # v12 V1b (D13): the promise line-up, saved with the plan so that a resume never pays it twice
    return S0

def _probe(S_, ep, units):
    """v12 V1b (the layman test, D13): do the first 30 seconds say what the video is about? Two cheap readers, a planted opening, a verdict by code."""
    from whatifs.org import layman as LAY
    title, words = LAY.promise_words(S_.get("pkg") or {}, S_.get("d") or {})
    premise = str(((S_.get("room") or {}).get("spine") or {}).get("premise") or "")      # THIRD PR T6 (C-g): no decoy that is this episode's own premise
    return ORG.work("D13", "probe", ep, lambda b: LAY.probe_run(b, title, units, S_["room"]["script"]["script"], ep, words, premise))

def fix_mode(): return False      # the plan stage never runs in a one-click fix (the fix always restores a checkpoint)

def consume_tease(S_):
    """v8.9.1: clear NEXT_PREMISE once the episode that used it has a saved plan. Only if the cell still holds THAT premise (a newer tease is never wiped).
    Before v8.9.1 it was cleared the moment the scout ran, so any failure while planning lost the promise made at the end of the last video."""
    tp = str(((S_ or {}).get("room") or {}).get("spine", {}).get("teased_premise") or "").strip()
    if not tp: return False
    try: cur = json.loads(S("NEXT_PREMISE") or "{}").get("premise", "")
    except Exception: cur = ""
    if str(cur).strip().lower() != tp.lower(): return False
    set_setting("NEXT_PREMISE", ""); return True

def _vo_of(S_, out):
    v = S_["vo"]; return NarrationResult(os.path.join(out, v["wav"]), os.path.join(out, v["timeline"]), v["duration"], v["voiceprint"], v["style"])

def _assets_state(files):
    b = os.path.basename
    return {"img": {str(i): b(p) for i, p in files["img"].items()}, "clips": {str(i): b(p) for i, p in files["clips"].items()}, "anchors": files["anchors"],
            "urls": {str(i): u for i, u in (files.get("urls") or {}).items() if u}, "opening": files.get("opening") or {}, "stock": {str(i): r for i, r in (files.get("stock") or {}).items()}, **({"flat": files["flat"]} if files.get("flat") else {})}      # v8.9.1: picture URLs survive a resume (no paid re-make just to get a URL)

def _load_assets(out):
    """Pictures and clips restored from a checkpoint (paths re-based to this machine)."""
    p = os.path.join(out, "assets.json")
    if not os.path.exists(p): return None
    a = json.load(open(p))
    return {"img": {int(i): os.path.join(out, n) for i, n in a["img"].items() if os.path.exists(os.path.join(out, n))},
            "clips": {int(i): os.path.join(out, n) for i, n in a["clips"].items() if os.path.exists(os.path.join(out, n))}, "anchors": a.get("anchors", []),
            "urls": {int(i): u for i, u in (a.get("urls") or {}).items() if u}, "opening": a.get("opening") or {}, "stock": {int(i): r for i, r in (a.get("stock") or {}).items()}, **({"flat": a["flat"]} if a.get("flat") else {})}

def anchor_shots(shots, budget, max_run=None, opening=(), firsts=()):
    """Which shots get a NEW picture. Kling and living clips always do; then the Director's hero shots (consequences, new places, peaks); then the rest of the
    budget spread evenly. Finally a repetition guard: if more than FREE_SHOT_MAX_RUN consecutive shots would share one picture, a fresh picture is added in the middle
    of the run (a still costs under Rs 1, so a few extra beat any visible repetition). Every other shot re-uses the nearest earlier picture with its own crop and grade.
    v12 V2b: `firsts` (every act's first still, the camera path) are served from the budget right after the opening and added WHATEVER THE BUDGET SAYS."""
    max_run = max_run or S("FREE_SHOT_MAX_RUN", int)
    own = [i for i, s in enumerate(shots) if s["type"] in ("living", "kling")]
    stills = [i for i, s in enumerate(shots) if s["type"] == "still" and not s.get("maker")]      # v12 V1c: his line is never given a picture of its own
    left = max(0, budget - len([i for i in own if not shots[i].get("short")])); a = set(own)      # v12 V2c-b2b: a shot of the Short's footage is paid already - it takes nothing from this video's picture budget
    if opening and S("OPENING_FRESH_ON", bool):               # v8.5: every opening shot gets its own picture (fast, fresh cuts while viewers decide); taken from the same budget
        op = [i for i in stills if i in set(opening)][:left]; a |= set(op); left -= len(op)
    new_ = [i for i in firsts if i not in a]; a |= set(firsts); left = max(0, left - len(new_))      # v12 V2b: an act's first picture is a guarantee (the third, beside the two below)
    heroes = [i for i in stills if shots[i].get("hero") and i not in a][:left]; a |= set(heroes); left -= len(heroes)
    rest = [i for i in stills if i not in a]
    if rest and left > 0:
        step = len(rest) / min(left, len(rest)); a |= {rest[int(k * step)] for k in range(min(left, len(rest)))}
    first = next((i for i, s in enumerate(shots) if s["type"] in ("still", "graphic")), None)
    if first is not None and not (a & set(range(0, first + 1))): a.add(first)
    foot = [i for i in own if shots[i].get("short")]             # v12 V2c-b2b: the first still after the Short's footage is a picture of the video's own, whatever the budget says -
    if foot: a |= {i for i in [next((j for j in range(max(foot) + 1, len(shots)) if shots[j]["type"] == "still"), None)] if i is not None}      # a still never re-uses a frame of the footage
    extra = 0
    while extra < 12:                                           # repetition guard
        run_start = None; worst = (0, 0, 0)
        for i, s in enumerate(shots):
            if i in a or s["type"] in ("stock", "graphic") or s.get("maker"): run_start = None; continue      # v12 V1c: his lines are ONE held picture by design
            if run_start is None: run_start = i
            n = i - run_start + 1
            if n > worst[0]: worst = (n, run_start, i)
        if worst[0] <= max_run: break
        a.add((worst[1] + worst[2]) // 2 if shots[(worst[1] + worst[2]) // 2]["type"] == "still" else worst[1]); extra += 1
    return sorted(a)

def anchors_for(shots, units, d, plan, opening=None):
    """v12 V2b: THE ONE HELPER that says which shots get a new picture - the asset step and the script gate (check camera_path) both call it. Its
    arguments are exactly what the asset step computed its anchors from: the budget d['stills'] + plan['living'] + plan['kling'], the opening's
    lines (ROOM.opening_units of the units when None), and every act's first still (`path.first`)."""
    budget = int((d or {}).get("stills") or 0) + int((plan or {}).get("living") or 0) + int((plan or {}).get("kling") or 0)
    op = sorted(set(ROOM.opening_units(units))) if opening is None else sorted(opening)
    firsts = [i for i, s in enumerate(shots) if (s.get("path") or {}).get("first") and s.get("type") == "still"]
    return anchor_shots(shots, budget, opening=op, firsts=firsts)

def _assets(shots, units, out, ep, budget=56, have=None, footage=None):
    """Pictures only for anchor shots, then clips. Each failed asset is retried (a Kling clip KLING_RETRY_MAX times); what still fails is reported in files['missing'] /
    files['delivered'] and judged by final QC. have = assets restored from a checkpoint: only what is missing is made (and paid for)."""
    opening = set(ROOM.opening_units(units)); anchors = anchors_for(shots, units, {"stills": budget}, {}, sorted(opening))
    img_paths = dict((have or {}).get("img", {})); clips = dict((have or {}).get("clips", {})); img_urls = {i: u for i, u in ((have or {}).get("urls") or {}).items() if i in img_paths}
    from whatifs import opening as OPEN                         # v12 V2c-b2b: the opening shots are cut from the Short's footage FIRST (free). A shot that cannot be cut raises here,
    oc = OPEN.cut(shots, units, out, footage, have)             # before any picture is paid - otherwise the lines below would buy a new clip for it
    img_paths.update(oc.get("img") or {}); clips.update(oc.get("clips") or {})
    def get_img(i):
        s = shots[i]; p = os.path.join(out, f"img{i:03d}.jpg"); last = None
        for attempt in range(2):
            try:
                if s.get("anim"):                                # v10.2: a staged, reference-locked start frame for an animated scene
                    from whatifs import anim as ANIM
                    path, how = ANIM.start_frame(s, p, ep, out); s["anim"]["frame"] = how; return i, path, None
                path, url = M.still(s.get("prompt") or units[i]["text"], p, ep, seed=f"{ep}{i}{attempt}"); return i, path, url
            except M.FalUnsettled as e:                          # JOB 19 (4): fal took the job and may bill it - asked again, never bought anew
                got = M.settled(e)
                if got: return i, got[0], got[1]
                log(f"image {i}: fal took the job but its picture could not be read - not bought again ({e})", "WARN"); return i, None, None
            except Exception as e: last = e; time.sleep(2)
        log(f"image {i} failed twice: {last}", "WARN"); return i, None, None
    todo = [i for i in sorted(set(anchors) | {k for k, s in enumerate(shots) if s.get("anim")}) if i not in img_paths]      # v8.9.1: a restored picture without its URL is animated from the file itself (media.animate), never paid for again
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for i, p, u in ex.map(get_img, todo):
            if p: img_paths[i] = p; img_urls[i] = u
    def get_clip(i):
        s = shots[i]; p = os.path.join(out, f"clip{i:03d}.mp4"); tries = 1 + (S("KLING_RETRY_MAX", int) if s["type"] == "kling" else 1)
        if s["type"] in ("living", "kling") and not fits("clip"): return i, STOP      # LONG L5 (G2): a paid clip is not started when it cannot come back in the job's time
        for attempt in range(tries):
            try:
                if s["type"] == "stock": return i, M.stock(s.get("search", "space"), p, ep, need_s=(float(units[i + 1]["start"]) - float(units[i]["start"])) if i + 1 < len(units) else None)
                if s["type"] in ("living", "kling") and i in img_paths:
                    mp = __import__("whatifs.anim", fromlist=["x"]).clip_request(s, units[i]["text"]) if s.get("anim") else motion_prompt(s, units[i]["text"], i in opening)      # v12 V1c: one function says what a scene's clip is asked with
                    return i, M.animate(img_urls.get(i), img_paths[i], mp, p, ep, hero=s["type"] == "kling", seconds=s.get("buy") if s["type"] == "living" else None)      # v12 V2d-b: a living clip is bought as long as its line
                return i, None
            except M.FalUnsettled as e:                          # JOB 19 (4): fal took the clip and may bill it - asked again, never bought anew
                got = M.settled(e)
                if got: return i, got
                log(f"clip {i}: fal took the job but its clip could not be read - not bought again ({e}) -> still", "WARN"); return i, None
            except Exception as e: log(f"clip {i} failed ({s['type']}, try {attempt + 1}/{tries}): {e}", "WARN"); time.sleep(3)
        log(f"clip {i} gave up ({s['type']}) -> still", "WARN"); return i, None
    need_clip = [i for i, s in enumerate(shots) if s["type"] in ("stock", "living", "kling") and i not in clips]
    from whatifs import stock as STK                            # v12 V2d-b: where every clip of real footage came from (its record is written beside the file when it is fetched)
    got, kept = {}, {"n": None}; stop_ = False
    def keep_():                                                # LONG L3 (B3): what is bought is saved as it arrives - a job cut after a clip never buys it again
        cl = {**clips, **got}; n = len(img_paths) + len(cl)
        st_ = {i: STK.record_of(c) for i, c in cl.items() if i < len(shots) and shots[i]["type"] == "stock"}
        if CK.save(out, ep, "assets", {"assets.json": _assets_state({"img": img_paths, "clips": cl, "anchors": anchors, "urls": img_urls, "opening": oc.get("opening") or {}, "stock": st_})}): kept["n"] = n
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(get_clip, i) for i in need_clip]
        if any(i in img_paths for i in todo): keep_()           # the pictures just bought, saved while the clips are made
        for f_ in cf.as_completed(futs):
            i, c = f_.result()
            if c is STOP: stop_ = True; continue
            if c:
                got[i] = c
                if shots[i]["type"] in ("living", "kling"): keep_()      # a paid clip, saved the moment it returns
    for i in need_clip:                                         # the clips in the order they were asked (as before)
        if got.get(i): clips[i] = got[i]
    if stop_: raise Resume(f"a paid clip needs up to {stage_min('clip'):.0f} min and the job has {time_left_min():.0f} min left - {len(got)} clip(s) of this job are saved")      # LONG L5
    delivered = {"kling": sum(1 for i, s in enumerate(shots) if s["type"] == "kling" and i in clips), "living": sum(1 for i, s in enumerate(shots) if s["type"] == "living" and i in clips)}
    stock = {i: STK.record_of(c) for i, c in clips.items() if i < len(shots) and shots[i]["type"] == "stock"}
    return {"img": img_paths, "clips": clips, "anchors": anchors, "missing": [i for i in anchors if i not in img_paths], "delivered": delivered, "urls": img_urls, "opening": oc.get("opening") or {}, "stock": stock,
            "saved": kept["n"]}

class Job:
    """The finishing stage's working state: what the render needs and what the QC fixes act on."""
    def __init__(self, **kw): self.__dict__.update(kw); self.segmeta = []; self.events = []; self.mixpath = None; self.video = None; self.master = None; self.fixn = 0
    # ---- full render from the assets and the narration clock
    def render_all(self):
        self.segmeta = []; self.master = _render(self); return self.master
    def own(self): return set(self.files["img"]) | set(self.files["clips"])
    def qc_ctx(self):
        return {"master": self.master, "duration": self.vo.duration, "fps": self.fps, "wav": self.vo.wav_path, "srt": self.srt, "timeline": self.tl, "units": self.units,
                "shots": self.shots, "own": self.own(), "delivered": self.files.get("delivered", {}), "kling_min": 0 if FL.is_flat(getattr(self, "d", None)) else S("KLING_MIN_CLIPS", int),
                "missing_images": [i for i in self.files.get("anchors", []) if i not in self.files["img"]], "episode": self.ep,
                "show_plan": (getattr(self, "d", None) or {}).get("show_plan") if getattr(self, "show_overlay", None) is not None else None,
                "teacups": getattr(getattr(self, "show_overlay", None), "cups", None), "atmosphere": getattr(self, "atmosphere", None)}
    # ---- fixes
    def remix(self, lufs):
        mix = RN.score(self.vo.duration, self.ep, self.events, self.vo.wav_path, design=getattr(self, "design", None), **({"clips": self.clip_sounds} if getattr(self, "clip_sounds", None) else {})); aud = RN.write_mix(mix, os.path.join(self.out, "mix.wav"), lufs=lufs)      # TOOLS S1: a remix keeps the clips' own sounds
        self.master = RN.mux(self.video, aud, os.path.join(self.out, "master.mp4")); return self.master
    def rebuild_captions(self): RN.srt(self.tl, self.srt); return self.srt
    def rebuild_video(self):
        self.video = RN.concat([m["path"] for m in self.segmeta], os.path.join(self.out, "video.mp4"))
        aud = os.path.join(self.out, "mix.wav")
        self.master = RN.mux(self.video, aud, os.path.join(self.out, "master.mp4")); return self.master
    @RN.fixed
    def rerender_times(self, times, only=None):
        """Re-render only the segments around the given seconds (a black or frozen stretch) with a different crop and grade, then re-stitch.
        v12 DRAWN: only = a set of (i, k) - exactly those states (the drawn scenes' audit); None = every state near the seconds, as before."""
        if FL.is_flat(getattr(self, "d", None)): FF.again(self, times); return self.rebuild_video()      # C7: a drawn picture is drawn again as itself, never another picture in its place
        self.fixn += 1; fps = self.fps; hit = [m for m in self.segmeta if any(m["f0"] / fps - 1.0 <= t <= (m["f0"] + m["nf"]) / fps + 1.0 for t in times)
                                               and (only is None or (m["i"], m["k"]) in only)]
        RN.set_overlay(self.overlay)
        RN.set_fix(1.5 if "particles" in (getattr(self, "look_fix", None) or ()) else 1.0)      # a re-drawn segment has its film's own particle density (RULINGS_U2c 3)
        for m in hit:
            img = m.get("img") or next((p for _, p in sorted(self.files["img"].items())), None); RN.set_cursor(m["f0"])
            from whatifs import path as PATH
            mark_ = (self.shots[m["i"]].get("path") or {}) if m.get("act") is not None and m["i"] < len(self.shots) else {}      # v12 V2b: a state of a camera-path act is re-drawn in ITS ACT'S direction, from the pool.
            sg_ = mark_.get("sign") if mark_.get("sign") in (-1, 1) else m.get("sign")                                         # The direction is the shot's own mark: a state that fell back or played a clip was recorded with 0
            pk_ = {"sign": sg_, "pool": PATH.MOVES} if m.get("act") is not None and sg_ in (-1, 1) else {}                      # (DESIGN QUESTION 21, settled by the finishing pass)
            try:
                if img: RN.parallax_segment(img, m["path"], m["nf"], seed=f"{self.ep}fix{self.fixn}{m['i']}", detail=True, focus="center", look=RN.LOOKS[self.fixn % len(RN.LOOKS)], **pk_); m["move"] = RN._LAST["move"] or ""; m["sign"] = pk_.get("sign", 0)
                else: RN.graphic_segment({"label": "", "from": 0, "to": 0}, None, m["path"], m["nf"]); m["move"] = ""; m["sign"] = 0
                m["clip"] = False; m["fallback"] = False; m["drawn"] = False                # v12 DRAWN: a re-drawn state is never a drawn scene | v12 V2d-b: whatever played here before, it is a still picture now (the moving-share record follows); V2b: the record says the move AND the direction it was re-drawn with (check camera_shown reads it after the repair)
            except Exception as e:
                log(f"segment {m['i']} re-render failed: {e} -> plain fallback", "WARN"); RN.graphic_segment({"label": "", "from": 0, "to": 0}, img, m["path"], m["nf"]); m["move"] = ""; m["sign"] = 0; m["fallback"] = True; m["drawn"] = False
        RN.set_overlay(None); return self.rebuild_video()
    def repair_assets(self, codes, idx, cap_inr):
        """Paid repair, capped in rupees: re-make missing pictures, failed Kling clips and the pictures a vision check flagged; then one free re-render."""
        if FL.is_flat(getattr(self, "d", None)):                     # C7: a drawn film buys no repair: what the judge named shows the line's own words (free)
            if FF.mend(self, idx): self.mended = getattr(self, "mended", 0) + 1; self.render_all()
            return 0.0
        base = month_spend(); done = False; f = self.files; shots, units = self.shots, self.units
        from whatifs import anim as ANIM
        def spent(): return month_spend() - base
        def anchor_of(i):
            return i if i in f["img"] else next((j for j in range(i, -1, -1) if j in f["img"]), i)
        def scene_picture(i):                                    # v12 V1c (the audit of V2b, F1 (d)): a scene's picture is re-made on BOTH roads as the first purchase made it -
            path, how = ANIM.start_frame(shots[i], os.path.join(self.out, f"img{i:03d}.jpg"), self.ep, self.out, seed=f"anim|{self.ep}|{(shots[i].get('anim') or {}).get('slot')}|fix{self.fixn}"); f["img"][i] = path; shots[i]["anim"]["frame"] = how
            self._urls = getattr(self, "_urls", None) or dict(f.get("urls") or {}); self._urls[i] = None      # its own file is animated: `how` is a word, never an address
        targets = set(f.get("missing", [])) | {i for i in f["anchors"] if i not in f["img"]}
        if codes & {"vision_mismatch", "vision_artifact"}: targets |= {anchor_of(i) for i in idx or []}
        foot = {i for i, s in enumerate(shots) if s.get("short")}; targets -= foot      # v12 V2c-b2b: a shot of the Short's footage is never re-made from another picture
        if "reuse_run" in codes:
            run = [i for i, s in enumerate(shots) if s["type"] == "still" and i not in self.own() and not s.get("maker")]      # v12 V1c: never a picture "accurate to" his line
            if run: targets.add(run[len(run) // 2])
        kept = {i for i in targets if i < len(shots) and shots[i]["type"] == "kling" and i in f["clips"] and i in f["img"]} - {anchor_of(i) for i in (idx or []) if i not in f["img"]}; targets -= kept      # v12 B7b (issue 207): a picture under a clip that exists is bought only with that clip, once
        for i in sorted(targets):
            if spent() >= cap_inr: break
            try:
                if shots[i].get("anim"): scene_picture(i); done = True                # v12 V1c: road 1 - a scene's own request (picture_request), never a still of its words
                else:
                    p = os.path.join(self.out, f"img{i:03d}.jpg"); txt = units[i]["text"][:140]
                    path, url = M.still(f"{shots[i].get('prompt') or txt}. Clear, sharp, no text in the picture, accurate to this line: {txt}", p, self.ep, seed=f"{self.ep}fixed{self.fixn}{i}")
                    f["img"][i] = path; self._urls = getattr(self, "_urls", {}); self._urls[i] = url; done = True
                if i not in f["anchors"]: f["anchors"].append(i)
            except Exception as e: log(f"repair of picture {i} failed: {e}", "WARN")
        redo = {i for i in (idx or []) if "vision_artifact" in codes and i < len(shots) and shots[i]["type"] == "kling" and i in f["clips"] and i not in foot}      # v8.3: a Kling clip the picture judge flagged is re-made (the old one is kept if the re-make fails)
        if "kling_short" in codes or redo:
            for i, s in enumerate(shots):
                if s["type"] != "kling" or (i in f["clips"] and i not in redo) or spent() >= cap_inr - 26: continue
                try:
                    self._urls = getattr(self, "_urls", None) or dict(f.get("urls") or {})
                    if i not in f["img"] or i in redo:          # v8.9.1: a picture that exists is animated as it is (its URL or the file), never re-bought just for a URL
                        if s.get("anim"): scene_picture(i)       # v12 V1c: road 2 - the same helper as road 1
                        else: path, url = M.still(shots[i].get("prompt") or units[i]["text"], os.path.join(self.out, f"img{i:03d}.jpg"), self.ep, seed=f"{self.ep}kfix{self.fixn}{i}"); f["img"][i] = path; self._urls = getattr(self, "_urls", {}); self._urls[i] = url
                    newp = M.animate(self._urls.get(i), f["img"][i], ANIM.clip_request(s, units[i]["text"]) if s.get("anim") else (s.get("motion") or "") + ". " + (s.get("prompt") or ""),
                                     os.path.join(self.out, f"clip{i:03d}" + (f"_r{self.fixn}" if i in redo else "") + ".mp4"), self.ep, hero=True)      # v12 V1c: the first purchase's clip request (anim.clip_request)
                    f["clips"][i] = newp; done = True
                except Exception as e: log(f"repair of Kling clip {i} failed: {e}", "WARN")
        f["missing"] = [i for i in f["anchors"] if i not in f["img"]]
        f["delivered"] = {"kling": sum(1 for i, s in enumerate(shots) if s["type"] == "kling" and i in f["clips"]), "living": sum(1 for i, s in enumerate(shots) if s["type"] == "living" and i in f["clips"])}
        if done: self.fixn += 1; self.render_all()
        return max(0.0, spent())

def _restyle_piece(ep, out, i, k, spk_, u_, t0, nf, path, ovl, fxk, f0, wav):
    """v12 DRAWN-b (3.5, F-10): the restyle arm at a reaction cutaway piece the code drew (`path` holds it). The source is rendered AGAIN with nothing
    over it (a restyle garbles text), restyled once a video, and the restyled piece - its overlay put back - is rendered to path + ".rst.mp4" and put
    on `path` only after that render returned. A failure anywhere leaves the code-made piece as it is: the video is never held for a restyle."""
    from whatifs import living as LV
    fps = RN.fps(); tmp = path + ".rst.mp4"
    try:
        src_ = os.path.join(out, f"cut{i:03d}_{k}.mp4")
        if not os.path.exists(os.path.join(out, f"rst{i:03d}_{k}.mp4")): RN.set_overlay(None); LV.render(spk_, u_.get("text", ""), u_.get("words"), t0, src_, nf, ep, seed=f"{ep}{i}", wav=wav, record=False)
        if LV.restyle(src_, spk_, ep, i, k, nf / fps):
            RN.set_overlay(RN.with_fx(ovl, fxk, nf, f"{ep}{i}{k}", f0)); RN.set_cursor(f0); RN.clip_segment(os.path.join(out, f"rst{i:03d}_{k}.mp4"), tmp, nf)
            os.replace(tmp, path); LV.USED[-1]["restyled"] = True
    except Exception as e:
        log(f"restyle of cutaway {i}.{k} not used: {scrub(e)[:100]} -> the code-made cutaway", "WARN", ep)
        if os.path.exists(tmp): os.remove(tmp)
    finally: RN.set_overlay(RN.with_fx(ovl, fxk, nf, f"{ep}{i}{k}", f0)); RN.set_cursor(f0)

def _join(job, segs):
    """The film from its finished pictures: joined on the narration's clock, its sound events, its bed and mix. One tail for both looks (C7: a drawn film's pictures come from flatfilm.draw)."""
    files, shots, units, vo, out, ep = job.files, job.shots, job.units, job.vo, job.out, job.ep; total = vo.duration
    RN.set_overlay(None)
    job.video = RN.concat(segs, os.path.join(out, "video.mp4"))
    events = []
    for i, s in enumerate(shots):
        if s["type"] == "kling" and not (s.get("short") and i): events.append(("boom", units[i]["start"])); events.append(("riser", units[i]["start"]))      # v12 V2c-b2b: the footage opening gets ONE hit, at second 0
        elif units[i]["tag"] == "reveal": events.append(("whoosh", max(0, units[i]["start"] - 0.3)))
    if job.rx and S("REACTION_FX_ON", bool): events += RX.sfx_events(job.rx)
    if S("SOUND_IMMERSIVE_ON", bool):                                  # v8.10: sound events locked to the POV camera events (same clock, same frame)
        from whatifs import immersion as IM
        events += IM.camera_sound_events(shots, units)
    job.events = events; files["events"] = events
    job.design = SD.design(shots, units, total, getattr(job, "rhythm", None), seed=ep) if S("SOUND_DESIGN_ON", bool) else None
    if job.design is not None and S("SOUND_IMMERSIVE_ON", bool): job.design.update(SD.immersive(shots, units, total, seed=ep))
    from whatifs import clipsound as CS
    job.clip_sounds = CS.long_pieces(job) if CS.on() else None      # TOOLS S1: each clip's own sound where the render played it (None = today's mix)
    mix = RN.score(total, ep, events, vo.wav_path, design=job.design, **({"clips": job.clip_sounds} if job.clip_sounds else {}))
    aud = RN.write_mix(mix, os.path.join(out, "mix.wav"))
    return RN.mux(job.video, aud, os.path.join(out, "master.mp4"))

@RN.fixed
def _render(job):
    """Segment boundaries = narration unit starts (the narration is the master clock). Long units are split into 2-3 shots (wide + detail) to keep a cut every
    ~5-7 s. v8.2: re-used pictures get their own crop (Director 'focus') and colour grade; the speaker tag and reaction effects are blended in by code; every
    segment is recorded in job.segmeta so a fix can re-render just a few of them."""
    if FL.is_flat(getattr(job, "d", None)): return _join(job, FF.draw(job))      # C7: every picture of a drawn film is drawn by the kit
    files, shots, units, vo, out, ep = job.files, job.shots, job.units, job.vo, job.out, job.ep
    lf_ = set(getattr(job, "look_fix", None) or ())                # v12 DRAWN-b (L3): the levers of the look's free fix for THIS render (empty = as first made)
    total = vo.duration; fps = RN.fps(); bounds = [0.0] + [u["start"] for u in units[1:]] + [total]
    segs = []; prev_img = None; reuse = 0
    parts = []; job.chips = []                                       # v12 V2b: the name chips the renderer really drew [(start, end, speaker)] - check living_characters reads them
    if S("SPEAKER_TAG_ON", bool) and FE.mode() != "classic" and not (S("CHIP_DRAWN_ONLY_ON", bool) and not FMT.chips()):      # v12 V2b: no chip at all where the format names nobody (F1, F3)
        try:
            from whatifs.overlay import SpeakerTag, COLOURS as _COL
            from whatifs import living as _LV
            drawn_ = {spk for spk in _COL if _LV.has_art(spk)} if S("CHIP_DRAWN_ONLY_ON", bool) else None      # ... and a name only for a character who is drawn
            from whatifs import maker as MAKER                  # v12 V1c: no name chip over the lead-in and his line - the overlays are built from the script's own units
            ww, wh = RN.work_size(); tag = SpeakerTag(MAKER.script_units(shots, units), ww, wh, fps, drawn=drawn_); parts.append(tag if tag.active() else None)
            if tag.active(): job.chips = list(tag.spans)
        except Exception as e: log(f"speaker tag skipped: {e}", "WARN")
    if S("CTA_ON", bool) and S("CTA_CHIP_ON", bool):
        try:
            from whatifs.overlay import CtaChip
            from whatifs import maker as MAKER                  # v12 V1c: and no ask chip over them
            ww, wh = RN.work_size(); chip = CtaChip(MAKER.script_units(shots, units), ww, wh, fps)
            if chip.active(): parts.append(chip)
        except Exception as e: log(f"like/subscribe/share chip skipped: {e}", "WARN")
    if job.rx and S("REACTION_FX_ON", bool):
        try: ww, wh = RN.work_size(); parts.insert(0, RX.ReactionFX(job.rx, ww, wh, fps))        # reaction effects first, so the speaker tag is never zoomed
        except Exception as e: log(f"reaction effects skipped: {e}", "WARN")
    plan = (getattr(job, "d", None) or {}).get("show_plan") or {}
    from whatifs import show as SHOW
    if SHOW.on() and plan:                                          # v9: found footage, HUD, meter, exhibit pins, teacup, letterbox (code only)
        try:
            from whatifs import showfx as SFX
            ww, wh = RN.work_size()
            imp = [float(units[i]["start"]) for i, s in enumerate(shots) if s.get("impact") and i < len(units)]
            hero = [(float(units[i]["start"]), float(units[i]["end"])) for i, s in enumerate(shots) if s.get("impact") and i < len(units)]
            pics = {}
            if S("CHARACTER_THEATER_ON", bool):                      # v9: only LOCKED (owner-approved) neutral portraits; none = the speaker chip alone
                try:
                    from whatifs import sheets as SH, show as SHOW_
                    import cv2 as _cv2, tempfile as _tf
                    spk = {c["id"]: c.get("speaker") for c in SHOW_.characters()}
                    for (cid, ex), f in SH.locked_portraits().items():
                        if cid == "SET" and str(S("THEATER_STYLE") or "portrait").strip().lower() == "courtroom" and f.startswith("drive:"):      # v9.1
                            p_ = os.path.join(_tf.mkdtemp(), "set.jpg"); PUB.drive_download(f[6:], p_); pics["SET"] = _cv2.imread(p_)
                        if ex == "neutral" and cid in spk and f.startswith("drive:"):
                            p_ = os.path.join(_tf.mkdtemp(), "p.jpg"); PUB.drive_download(f[6:], p_); pics[spk[cid]] = _cv2.imread(p_)
                except Exception as e: log(f"character theatre skipped: {e}", "WARN", ep)
            so = SFX.ShowOverlay(units, plan, ww, wh, fps, seed=ep, hero_spans=hero, impacts=imp, portraits=pics)
            if so.active(): parts.insert(0, so); job.show_overlay = so
        except Exception as e: log(f"show devices skipped: {e}", "WARN", ep)
    if "light" in lf_:                                              # v12 DRAWN-b (L3): the light lever - the Atmosphere pack one level up, inside its own caps; said, never claimed
        lv_ = int((plan or {}).get("intensity") or 1); fx_lv_ = str(S("ATMOSPHERE_LEVEL") or "auto").strip().lower()
        log(f"the look's free fix: light - the Atmosphere pack at plan intensity {min(3, lv_ + 1)} for this render" + (" (already at its top: nothing gained)" if lv_ >= 3 else "")
            + (f" - the fixed ATMOSPHERE_LEVEL {fx_lv_} still wins" if fx_lv_ in ("0", "1", "2", "3") else ""), episode=ep)
    atm = atmosphere_layer(ep, units, shots, dict(plan or {}, intensity=min(3, int((plan or {}).get("intensity") or 1) + 1)) if "light" in lf_ else (plan if plan else {}), fps, getattr(job, "show_overlay", None))      # v9.1 (None when off / safe mode / failed)
    if atm is not None: parts.insert(0, atm); job.atmosphere = atm
    job.overlay = RX.Stack(parts) if any(parts) else None
    strong = set(ROOM.opening_units(units)) | set(RX.peak_units(units)); dyn = str(S("CAMERA_MOTION") or "dynamic").strip().lower() != "gentle"      # v8.9
    RN._LAST["move"] = None
    RN.set_fix(1.5 if "particles" in lf_ else 1.0)                  # v12 DRAWN-b (L3): the particles lever - a livelier place (1.5 times the density) for this render only
    from whatifs import v91 as _V91
    micro_ = _V91.on("MICRO_CUTS_ON", ep)                                      # v9.3: computed once per render
    MERGED_UNITS.clear()                                                         # v11.1: a still line under UNIT_MERGE_SEC (own picture or not) continues the previous shot (no sub-second picture flash = no overload)
    from whatifs import motion as MOT, stock as STK                              # v12 V2d-b: A PAID CLIP IS SHOWN WHOLE - a clip longer than its line runs on into
    ladder_ = MOT.on(); clip_s_ = {}; job.absent = 0; job.drawn = {}             # the stills that follow, and no micro-cut ever shows its start picture in its place
    from whatifs import living as LV0; LV0.USED.clear()          # v12 DRAWN-b (L3, R16 change 26): the living cutaways of THIS render - contract.p_living counts the published film's
    from whatifs import scenes as SCN                                            # v12 DRAWN (C10): the render imports the drawn scenes itself (job.drawn: each scene's proof and L)
    MOT.merge(bounds, shots, MERGED_UNITS, keep=MOT.MOVING if ladder_ else ("kling",))      # ... and a line that carries a paid clip is never merged away (red 1: its clip began late and lost its end)
    if ladder_:
        for i, s in enumerate(shots[:len(units)]):
            if i in files["clips"] and s.get("type") in MOT.MOVING and not s.get("short"):
                try: clip_s_[i] = RN.probe_dur(files["clips"][i])
                except Exception: pass
        MOT.carry(bounds, shots, clip_s_, MERGED_UNITS)
    from whatifs import path as PATH
    path_ = PATH.on(); prev_i = None                                             # v12 V2b: which line's picture each state shows (the camera path's record)
    for i, u in enumerate(units):
        s = shots[i]; a, b = bounds[i], bounds[i + 1]; dur = b - a
        n_total = int(round(b * fps)) - int(round(a * fps))
        own = files["img"].get(i)
        if n_total <= 0:
            if own and path_: prev_img = own; prev_i = i                         # v12 V2b: A MERGED FIRST LINE STILL HANDS ITS PICTURE ON (no sub-second flash, and no picture of the act before after it)
            continue
        img = own or prev_img; src_ = i if own else prev_i
        reuse = 0 if own else reuse + 1
        if own: prev_img = own; prev_i = i
        pm_ = s.get("path") if path_ else None
        from whatifs.shotplan import pieces_for as _pieces_for
        opening_ = a < S("OPENING_WINDOW_SEC", float) or "framing" in lf_      # v12 DRAWN-b (L3): the framing lever - every still line is cut as often as the opening's
        sc_ = s.get("scene") if (s["type"] == "graphic" and SCN.on()) else None; dr_ = None      # v12 DRAWN: drawn or its still is decided on THE layout of the render, before the line is cut
        if sc_:
            try: dr_ = SCN.proof(sc_, units, i, dur, fps)
            except Exception as e:
                log(f"drawn scene {i} not proved: {e} -> its still", "WARN"); dr_ = {"ok": False, "why": (str(e) or type(e).__name__)[:120]}
            job.drawn[i] = dr_
        pieces = 1 if (s.get("short") and i in files["clips"]) else _pieces_for(dur, "still" if (sc_ and not dr_["ok"] and img) else s["type"], opening_, ep)      # v12 DRAWN: a refused scene's line is cut as a still is - with no picture it is the card (C10), cut as a graphic (open issue 249) | v12 V2c-b2b: a clip cut from the Short's footage plays whole | v9.3: micro-cuts (MICRO_CUTS_ON); OFF = the v9.2 rule (1 / 2 / 3 pieces)
        cut = [int(n_total * k / pieces) for k in range(pieces + 1)]
        cd = 0.0
        if i in files["clips"] and s["type"] in ("kling", "living"):
            try: cd = RN.probe_dur(files["clips"][i])
            except Exception: cd = 0.0
        if clip_s_.get(i, 0) > 0:                                        # v12 V2d-b: one rule - the clip whole as ONE picture state, then what is left of the line as stills
            cut = MOT.cuts(n_total, clip_s_[i], fps, lambda sec: (_pieces_for(sec, "still", opening_, ep) if micro_ else (1 if sec < 7.5 else 2))); pieces = len(cut) - 1
        elif cd > 0 and dur > cd * 1.25 and s["type"] != "graphic":       # v8.3: a clip plays at its own speed; the rest of a longer line is a camera move on the same picture (no frame-doubling judder)
            n0 = min(n_total - 1, max(1, int(round(cd * fps)))); rest = n_total - n0; extra = 1 if (rest / fps) < 7.5 else 2
            extra = max(extra, _pieces_for(rest / fps, "still", opening_, ep)) if micro_ else extra      # v9.3: the still tail after a clip is micro-cut too
            cut = [0, n0] + [n0 + int(rest * j / extra) for j in range(1, extra + 1)]; pieces = len(cut) - 1
        for k in range(pieces):
            nf = cut[k + 1] - cut[k]; p = os.path.join(out, f"seg{i:03d}_{k}.mp4"); f0 = int(round(a * fps)) + cut[k]
            RN.set_overlay(job.overlay); RN.set_cursor(f0)
            fxk = s.get("pov_fx") if (k == 0 and not (dr_ and dr_["ok"])) else None                  # v12 DRAWN: a proved scene takes no camera effect | v8.10: the POV camera effect (every shot type), locked to the sound event at this unit's start
            mv_ = {"m": "", "s": 0}                                             # v12 V2b: the move a still state was really drawn with ("" for a clip, a graphic, a cutaway)
            def draw(path, ovl):
                RN.set_overlay(RN.with_fx(ovl, fxk, nf, f"{ep}{i}{k}", f0)); RN.set_cursor(f0)
                if k == 0 and i in files["clips"] and s["type"] == "stock" and STK.on(): RN.clip_segment(files["clips"][i], path, nf, stock=True)      # v12 V2d-b: real footage is CHANGED (cropped in, slowed) and never looped
                elif k == 0 and i in files["clips"]: RN.clip_segment(files["clips"][i], path, nf, loop=s["type"] == "stock", push=(0.07 if i in strong else 0.035) if (s["type"] == "living" and dyn and not ladder_) else 0.0)
                elif s["type"] == "graphic" and dr_ and dr_["ok"]:          # v12 DRAWN: the proved scene, nothing over it (no overlay, no effect): the film's frames ARE the proof's
                    try: RN.set_overlay(None); RN.drawn_segment(dr_["L"], img, path, nf, cut[k], n_total)
                    except Exception as e:
                        dr_["ok"] = False; dr_["why"] = "the render failed: " + str(e)[:80]; log(f"drawn scene {i}.{k}: {e} -> its still", "WARN")
                        RN.set_overlay(ovl); RN.set_cursor(f0)
                        if not img: RN.graphic_segment(s.get("graphic") or {}, None, path, nf)          # C10: without a picture the card keeps its numbers, never the "0"
                        else:
                            RN.parallax_segment(img, path, nf, seed=f"{ep}{i}{k}d", detail=True, look=RN.LOOKS[(reuse + 1) % len(RN.LOOKS)], **({"sign": pm_["sign"], "pool": PATH.MOVES} if pm_ else {}))
                            mv_["m"] = RN._LAST["move"] or ""; mv_["s"] = pm_["sign"] if pm_ else 0
                elif s["type"] == "graphic" and (not sc_ or not img): RN.graphic_segment(s.get("graphic") or {}, img, path, nf)      # v11.1: every piece re-animates (v12 DRAWN: a refused scene with a picture is its still below)
                elif s["type"] == "reaction":                    # v9.2: the code-made reaction cutaway (no image bought)
                    from whatifs import shotplan as SP, living as LV
                    spk_ = s.get("speaker") or units[i].get("speaker"); u_ = units[i] if i < len(units) else {}
                    done_ = LV.render(spk_, u_.get("text", ""), u_.get("words"), float(u_.get("start", 0) or 0) + cut[k] / fps, path, nf, ep, seed=f"{ep}{i}", wav=vo.wav_path) \
                        if S("LIVING_CHARACTERS_ON", bool) else None             # v11.1 (K167): the approved character, blinking / breathing / talking
                    if done_ and LV.restyle_arm(ep, i, k): _restyle_piece(ep, out, i, k, spk_, u_, float(u_.get("start", 0) or 0) + cut[k] / fps, nf, path, ovl, fxk, f0, vo.wav_path)      # v12 DRAWN-b (3.5): the restyle arm - built and off (RESTYLE_ON is his switch)
                    if not done_:                                # v12 V2d-b: DRAWN OR ABSENT - no approved art, no character: the picture before continues (no shape is ever drawn)
                        job.absent += 1
                        if img: RN.parallax_segment(img, path, nf, seed=f"{ep}{i}{k}", detail=True, look=RN.LOOKS[(reuse + 1) % len(RN.LOOKS)], world=_world_of_unit(u_),
                                                    **({"sign": pm_["sign"], "pool": PATH.MOVES} if pm_ else {}))      # v12 V2b: the picture that continues is a still of its act - the act's direction, the path's pool
                        else: RN.graphic_segment({"label": "", "from": 0, "to": 0}, None, path, nf)
                elif img:
                    RN.parallax_segment(img, path, nf, seed=f"{ep}{i}{k}", detail=((k + reuse) % 2 == 1), focus=s.get("focus"), look=None if own else RN.LOOKS[reuse % len(RN.LOOKS)], energy="high" if ((i in strong or "framing" in lf_) and k == 0) else "calm",
                                       move=s.get("camera") if k == 0 else None,      # v8.9: the Director's suggested move (validated in render.pick_move)
                                       world=_world_of_unit(units[i] if i < len(units) else {}),   # v11 (K161b): the particle look follows the scene
                                       **({"sign": pm_["sign"], "pool": PATH.MOVES} if pm_ else {}))      # v12 V2b: the camera path - one direction of travel, never backwards or rolled
                    mv_["m"] = RN._LAST["move"] or ""; mv_["s"] = pm_["sign"] if pm_ else 0
                else: RN.graphic_segment({"label": "", "from": 0, "to": 0}, None, path, nf)
            drawn_ = True
            try: draw(p, job.overlay)
            except Exception as e:
                log(f"segment {i}.{k} failed: {e} -> fallback", "WARN"); drawn_ = False
                RN.set_overlay(job.overlay); RN.set_cursor(f0); RN.graphic_segment({"label": "", "from": 0, "to": 0}, img, p, nf)
            segs.append(p); job.segmeta.append({"path": p, "i": i, "k": k, "f0": f0, "nf": nf, "img": img, "type": s["type"], "short": bool(s.get("short")),
                                                "clip": bool(drawn_ and k == 0 and i in files["clips"]),      # v12 V2d-b: what this segment really shows - the checks read the render, never the plan
                                                "act": (pm_ or {}).get("act"), "src": src_, "move": mv_["m"] if drawn_ else "", "sign": mv_["s"] if drawn_ else 0, "fallback": not drawn_,      # v12 V2b: the camera path's record
                                                "drawn": bool(drawn_ and dr_ and dr_["ok"])})      # v12 DRAWN: what was really drawn (the audit and drawn_shown read this, never the plan)
    return _join(job, segs)



# =====================================================================================================================================
# v8.9: living-still motion prompts and the pre-spend plan check
# =====================================================================================================================================
def motion_prompt(shot, line="", opening=False):
    """The prompt sent to the image-to-video model. Kling clips: unchanged (motion + prompt). Living stills: the same count and model, but the motion is
    atmospheric and alive (fog, embers, ripples, dust in god rays, chosen from what the shot shows) and stronger inside the opening window."""
    base = (shot.get("motion") or "") + ". " + (shot.get("prompt") or "")
    if shot.get("type") != "living": return base
    from whatifs.data import ATMOS, ATMOS_DEFAULT, LIVING_MOTION
    txt = (str(line) + " " + str(shot.get("prompt") or "")).lower()
    atm = next((a for rx, a in ATMOS if re.search(rx, txt)), ATMOS_DEFAULT)
    return f"{LIVING_MOTION['opening' if opening else 'calm']}, {atm}. {shot.get('prompt') or line}"

def plan_check(S_, units):
    """v8.9 preventive check, FREE, right before the first paid picture. Repairs what it safely can (missing prompts, the style lock, Kling / living counts
    above the plan, a missing title) and logs it; stops ONLY for what cannot be repaired (no shots, or narration under the floor), so no money is ever
    spent on a plan that would fail final QC anyway. The counts are never raised (budget rules unchanged)."""
    shots = [dict(x) for x in S_.get("shots") or []]; plan = S_.get("plan") or {}; fixes = []
    if not shots: raise RuntimeError("plan check: the shot list is empty - nothing spent; will retry")
    floor = 20 if SMALL else S("RUNTIME_MIN_SEC", int) + 3
    if float((S_.get("vo") or {}).get("duration") or 0) < floor: raise RuntimeError("plan check: narration under the floor - nothing spent; will retry")
    if len(shots) != len(units): fixes.append(f"{len(shots)} shots for {len(units)} lines (extra dropped, missing lines get a still)")
    if FL.is_flat(S_.get("d")) and len(shots) < len(units): shots += FL.normalise([], units)[len(shots):]      # C7: a missing line of a drawn film gets a drawn picture
    shots = (shots + [{"type": "still", "prompt": u["text"], "unit": i} for i, u in enumerate(units)][len(shots):])[:len(units)]
    lock = str(S("STYLE_LOCK") or "").strip()
    for i, x in enumerate(shots):
        if x.get("type") in ("still", "living", "kling"):
            if not str(x.get("prompt") or "").strip(): x["prompt"] = units[i]["text"]; fixes.append(f"shot {i} had no prompt")
            if lock and lock not in x["prompt"]: x["prompt"] = x["prompt"].rstrip(". ") + ". " + lock
    for typ in ("kling", "living"):
        idx = [i for i, x in enumerate(shots) if x.get("type") == typ and not x.get("short")]; cap = int(plan.get(typ) or 0)      # v12 V2c-b2b: the Short's footage is no paid scene of this plan
        for i in idx[cap:]: shots[i]["type"] = "still"; fixes.append(f"{typ} on shot {i} above the plan -> still")
    pkg = S_.get("pkg") or {}
    if not [t for t in pkg.get("titles") or [] if str(t).strip()]:
        t = ((S_.get("d") or {}).get("promise") or {}).get("title") or ((S_.get("room") or {}).get("spine") or {}).get("headline")
        if t: pkg["titles"] = [t]; S_["pkg"] = pkg; fixes.append("no title from the Packager -> the promise title")
    if fixes: log(f"plan check: {len(fixes)} repair(s) before any money: {'; '.join(fixes[:6])}", "WARN")
    S_["shots"] = shots; S_["plan_check"] = {"repairs": len(fixes)}
    return S_

_TAKEN = ("PLANNING", "VOICING", "VISUALS", "UPLOADED", "SCHEDULED", "LIVE1", "LIVE", "HELD", "HOLD_QC", "STUCK_PRIVATE", "SKIPPED",
          "AWAITING_APPROVAL", "HELD_BY_OWNER", "HELD (no film verdict)")      # the last = publicdoor.NO_VERDICT: a made film off its clock owns its slot; v10.2: a video waiting for the owner's review still owns its slot      # v8.10: a skipped slot is not retried
def _slot_taken(st, slot_iso):
    """v8.3: one episode per slot. Two ticks close together (or a manual 'Run workflow') used to make two videos for the same slot and pay twice."""
    return next((e for e in st.rows("Episodes") if e.get("slot_et") == slot_iso and (e.get("status") in _TAKEN or (e.get("status") == "FAILED" and e.get("yt_id")))), None)      # AF-L2 (audit ruling 1b step 5): a FAILED row WITH a yt_id was uploaded - it owns its slot

def _cleanup_work(out):
    """v8.3: delete the big intermediate files (segments, joined video) once an episode is finished or held. Master, art and checkpoints stay."""
    try:
        for f in os.listdir(out):
            if re.match(r"(seg\d+_\d+|video)\.(mp4|txt)$", f) or f.endswith((".raw.wav", ".mp4.txt")):
                try: os.remove(os.path.join(out, f))
                except OSError: pass
    except OSError: pass

def produce(slot_iso, episode_id=None, eps_left=None, fix=False):
    st = store()
    if not fix and episode_id is None:
        t = _slot_taken(st, slot_iso)
        if t:
            log(f"slot {slot_iso} already has {t['episode_id']} ({t.get('status')}) - not producing a second video for it (nothing spent)", "WARN")
            return {"ok": False, "skipped": "slot_taken", "episode": t["episode_id"]}
    from whatifs import publicdoor as DOOR_S
    ok_j, why_j = DOOR_S.may_start("long")                                     # T12 of job 26: THE question before any paid start
    if not ok_j: return {"ok": False, "skipped": "judge_void", "why": why_j}
    why_f = FL.ready() if FL.on() and not fix else ""                          # C7: the drawing kit is tried BEFORE a row is written or a rupee spent - a film is never made in the old look in silence
    if why_f:
        log(f"the flat 2D look cannot be drawn on this machine: {why_f} - no long video is started (nothing spent)", "ERROR"); _preflight_mail(why_f); return {"ok": False, "skipped": "flat_kit", "why": why_f}
    try:                                                                       # v9.3.1 (L1): ₹0 upload check before the first paid call
        from whatifs import launch as LA
        if LA.due_check(): LA.upload_check()
        if LA.lock_state() == "on" and not fix:
            log("upload lock is on: not starting (nothing spent)", "WARN"); return {"ok": False, "skipped": "upload_lock"}
    except Exception as e: log(f"upload check skipped: {e}", "WARN")
    pf_ok = False                                                              # PK1 (F4): True only when a health check RAN and passed
    if not fix and S("OWNER_VERDICT_ON", bool) and not str(S("OWNER_VERDICT_SINCE") or "").strip():      # v12 B10 (issue 212): the first tick comes first
        from whatifs.org import verdicts as OV10
        try: OV10.sync()
        except Exception as e: log(f"the first tick's step could not run: {e}", "WARN")
        if OV10.since() is None:
            try: NT.send("watch_blind", "No video was made: the pipeline's first regular check has not finished its first step, so nothing is made and nothing is spent. The check runs again by itself on its schedule.", tier="week", dedupe_key=f"watch_blind|first_tick|{now_utc().date()}")      # RULING_B10D B11: he is told once a day, never only a WARN
            except Exception as e2: log(f"first-tick blind card skipped: {e2}", "WARN")
            log("the first tick has not run yet: not producing (nothing spent)", "WARN"); return {"ok": False, "skipped": "first_tick"}
    if not fix and S("PREFLIGHT_ON", bool):
        ok, why = PF.check()
        if not ok:
            log(f"pre-flight failed: {why} - not starting (nothing spent)", "ERROR"); _preflight_mail(why)
            return {"ok": False, "skipped": "preflight", "why": why}
        pf_ok = True
    prev = None
    if fix: prev = next((e for e in st.rows("Episodes") if e["episode_id"] == episode_id), None)
    elif episode_id is None: prev = _resumable(slot_iso)
    if not fix:                                                                # v12 V2c-b: every topic starts as a Short - asked BEFORE the first paid call
        from whatifs import ladder as LAD
        if not LAD.used_by(episode_id or (prev or {}).get("episode_id")):        # a retry keeps the topic its first attempt took
            ok_l, why_l, _lrow = LAD.gate(salvo=True)          # v12 V4b (step 3a): production answers the gate's salvo branch
            if not ok_l:
                log(f"no long video is started: {why_l} (nothing spent; your override is one tap on the message)", "WARN"); LAD.refuse(slot_iso, why_l)
                return {"ok": False, "skipped": "ladder", "why": why_l}
    ep = episode_id or (prev["episode_id"] if prev else "EP" + now_utc().strftime("%Y%m%d%H%M"))
    if not episode_id and not prev and any(e["episode_id"] == ep for e in st.rows("Episodes")):          # code review 1 of B7 finding 13 (RULINGS_U3d 5): one new episode per minute; the id format is unchanged
        log(f"episode {ep} was started in this same minute - a second one is not started (nothing spent; the next tick starts it)", "WARN")
        return {"ok": False, "skipped": "same_minute", "why": f"episode {ep} exists"}
    JOB["episode"] = ep; out = os.path.join(WORK, ep); os.makedirs(out, exist_ok=True)
    CLOCK["stops"] = _stops(prev) if prev else 0                                # LONG L5: the clean stops this episode had before this job
    try: refresh_spend()           # v8.3: spend made by other jobs since this one started counts before any new paid step
    except Exception as e: log(f"spend refresh skipped: {scrub(e)}", "WARN")
    if prev and not fix and prev.get("slot_et") != slot_iso:                  # LONG L2 (B2): adopted by a later slot - the slot keeps its own two tries; the row is marked moved (once)
        log(f"the failed try of {prev.get('slot_et')} is resumed for this slot from its checkpoint: nothing it bought is bought again", "INFO", ep)
        st.update("Episodes", "episode_id", ep, {"status": "PLANNING", "slot_et": slot_iso, "notes": CK.set_attempts(f"{prev.get('notes') or ''} | {MOVED}".strip(" |"), 1), "updated": iso()})
    elif prev: st.update("Episodes", "episode_id", ep, {"status": "PLANNING", "slot_et": slot_iso, "notes": CK.set_attempts(prev.get("notes"), CK.attempts(prev) + 1), "updated": iso()})
    else: st.append("Episodes", [{"episode_id": ep, "slot_et": slot_iso, "status": "PLANNING", "notes": "attempts=1", "updated": iso()}])
    if pf_ok:                                                                  # PK1 (F4): only a check that RAN and passed, and a row that was written
        try:
            if NT.cleared("pipeline_stop|preflight|", "the health check is green and production started") > 0: set_setting("PREFLIGHT_MAIL_DAY", "")      # PK1 (F1): a new failure today is told again
        except Exception as e: log(f"the health-check alarm was not closed: {scrub(e)[:100]}", "WARN")
    try:
        stage = CK.restore(ep, out) if prev else None
        if fix and stage in (None, "voice"): raise RuntimeError("no saved checkpoint for this held video (checkpoints are kept in your Drive; they may have been deleted)")
        vstate = None
        if stage == "voice":                                   # JOINB J5 (TV-a): only the narration was banked - the plan is made from it (a fresh plan from here on)
            try: vstate = json.load(open(os.path.join(out, "voice_stage.json")))
            except (OSError, ValueError) as e: log(f"the saved narration could not be read ({type(e).__name__}) - the plan is made afresh", "WARN", ep)
            stage = None
        if stage:
            S_ = json.load(open(os.path.join(out, "plan.json")))
            log(f"resuming from the saved '{stage}' checkpoint: the AI writing is not paid for again" + (" and neither are the saved pictures and clips" if stage != "plan" else ""))
            if not fal_allowed(): raise RuntimeError("image credit is empty or the monthly cap is reached - nothing more will be spent; will retry next hour")
        else:
            if not fal_allowed(): raise RuntimeError("image credit is empty - top up fal.ai (reminder email sent); will retry next hour")
            if S("CONTRACT_ON", bool) and S("RESEARCH_ON", bool) and not vstate:   # v10.2: research is mandatory; the room only READS the brief (v9.2), so production makes sure one exists
                try:
                    from whatifs import research as RS_
                    RS_.room_research(ep, allow_run=True)
                except Exception as e: log(f"research before the room failed: {scrub(e)[:120]} (the contract will report it)", "WARN", ep)
            S_ = _stage_plan(ep, out, eps_left, slot_iso, vstate=vstate); CK.save(out, ep, "plan", {"plan.json": S_})
            set_setting("OWNER_BRIEF_ACTIVE", "")                  # v10.3: the owner brief was used by this episode's room
            consume_tease(S_)              # v8.9.1: the teased premise is used up only now that the plan (which made it) is safely saved
            from whatifs import ladder as LAD; LAD.use(S_["d"].get("ladder"), ep)      # v12 V2c-b: and so is the promoted Short's topic (or the override)
            SAL.took(ep, S_["d"])                                 # v12 V4b (step 4, 3.4): the cell of the role the draw carries (SALVO_FLAGSHIP / SALVO_PART2) holds this episode's id
        d, plan, shots = S_["d"], S_["plan"], S_["shots"]
        FMT.use(d.get("format") or ""); SAL.use(d)          # v12 V2a: a resumed plan is finished in the format it was written in ('' = written before formats)
        vo = _vo_of(S_, out); tl = json.load(open(vo.timeline_path)); units = tl["units"]
        if FL.is_flat(d) and FL.ready(): raise RuntimeError(f"this film is planned in the flat 2D look and it cannot be drawn on this machine ({FL.ready()}) - no picture is bought; will retry")
        S_ = plan_check(S_, units); shots = S_["shots"]          # v8.9: the last free check before any picture money is spent
        from whatifs import opening as OPEN                     # v12 V2c-b2b: the Short's footage is fetched again where this job runs (free) and the marks are rebuilt from the rule
        from whatifs.org import repairs as RP                   # v12 B7 step 2: ... once more only if the plan stage has not tried it in vain
        S_["opening"] = RP.refetch(ep, d, out, OPEN.fetch(d, out)); S_["shots"] = shots = OPEN.mark(shots, units, S_["opening"])
        from whatifs import stock as STK                        # v12 V2d-b: real footage under its rules (never first, never two in a row, a short anchor, a tenth of the film at most) - by code, before any money
        S_["shots"] = shots = STK.shape(shots, units, vo.duration)
        from whatifs.org import audience as AUD                 # v12 V1 (D13): the viewer's seat - free repairs BEFORE the Animation Director places its scenes
        shots = ORG.work("D13", "seat", ep, lambda b: AUD.shape(S_["shots"], units, S_.get("pkg") or {}), measure=AUD.m_shape); S_["shots"] = shots
        from whatifs.org import inside as INS                   # v12 V2b (D13): SHOW, THEN TELL - every beat opens on a picture (a graphic or real footage that opens one becomes a still)
        S_["shots"] = shots = INS.open_acts(shots, units)
        from whatifs import path as PATH                        # v12 V2b (D6): THE MARKS COME FIRST - every shot of an act knows its act, place and direction before the scenes and the living seconds are placed
        if not FL.is_flat(d): S_["shots"], S_["path"] = PATH.mark(shots, units, vo.duration, (S_.get("room") or {}).get("bible") or {}, ep); shots = S_["shots"]
        from whatifs import scenes as SCN                       # v12 DRAWN (D6): the explaining moments of a video in the drawn arm get a scene of the house kit (data; one writer's call a video)
        if SCN.on() and not FL.is_flat(d):                       # C7: every picture of a flat film is drawn already
            new_ = "drawn" not in d
            S_["shots"] = shots = ORG.work("D6", "drawn", ep, lambda b: SCN.place(shots, units, ep, d, vo.duration, stage in (None, "plan")), measure=SCN.m_place)
            if new_ and stage in (None, "plan") and os.path.exists(os.path.join(out, "plan.json")):      # the writer's reply survives a resume: the SAME "plan" checkpoint again, with d["drawn"] (C6: none without checkpoints)
                try:
                    P_ = json.load(open(os.path.join(out, "plan.json"))); P_["d"]["drawn"] = d["drawn"]; CK.save(out, ep, "plan", {"plan.json": P_})
                except (OSError, ValueError, KeyError) as e: log(f"drawn: the plan could not be saved again ({type(e).__name__}) - a resume asks the writer once more", "WARN", ep)
        if S_.get("probe") is None: S_["probe"] = _probe(S_, ep, units)          # v12 V1b: a plan saved before the layman test carries no line-up yet
        from whatifs import anim as ANIM                        # v10.2 (K152): exactly ANIM_SHOTS animated scenes, at the retention cliffs
        ANIM.apply(shots, units, plan); S_["shots"] = shots
        if not any(s_.get("promise") for s_ in shots) and not (S_.get("pkg") or {}).get("one_story"):      # v11.1 fix: the Animation Director re-places the scenes and can drop the promise (v12 V1c: one story draws the opening once)
            shots = ROOM.promise_shot(shots, units, S_.get("pkg") or {}); S_["shots"] = shots       # flag (v8.6) - re-aim the opening scene again
        from whatifs import motion as MOT                       # v12 V2d-b: the living seconds are placed by code on the lines that can show a whole clip (the last step before the gate)
        if MOT.on(): S_["shots"] = shots = MOT.place(shots, units, vo.duration, plan); S_["plan"] = plan
        S_["shots"] = shots = PATH.lay(shots)                   # v12 V2b: ... and THE WORDS LAST - the act's place sentence in front of every picture's prompt (no type changes)
        from whatifs import contract as CON                     # v10.2 (K151): every script-stage promise checked BEFORE any picture is paid for
        g = ORG.work("D8", "script_gate", ep, lambda b: CON.run("script", {"d": d, "room": S_["room"], "hook_rec": S_.get("hook_rec"), "ep": ep, "shots": shots, "units": units, "pkg": S_.get("pkg") or {}, "probe": S_.get("probe"), "opening": S_.get("opening"),
                                                                           "plan": plan, "total": vo.duration}, ep),
                     measure=WR.m_gate, lesson=WR.gate_lessons, emit=WR.gate_memos(ep, "script"), settle=WR.gate_settle(ep, "script"))
        rs_ = _script_reasons(S_, ep, vo if g["ok"] else None, out, stage)      # LONG L1 (B1): beside the gate's own failed rows, the LIST of reasons its one rewrite acts on before any picture is paid; REVIEW1 B4: the ear only for a script the gate passed
        if rs_: g = dict(g, ok=False, failed=list(g["failed"]) + [(f_, w_) for f_, w_, _h in rs_], held=(list(g["failed"]) if not g["ok"] else []) + [(f_, w_) for f_, w_, h_ in rs_ if h_])
        if not g["ok"]:
            from whatifs.org import salvo as SAL_                # RUL-MU2fix 21: a pair video keeps the salvo's own clock and counted tries
            if not fix and stage not in ("assets", "hold") and not SAL_.hold_card(d) and RP.rewrite(ep, slot_iso, g["failed"], _ep_cost(ep)):      # v12 B7 step 4: the viewer's seat held it - written once more, once a slot, before any card
                return {"ok": False, "skipped": "rewrite", "why": "the script gate held the script: the slot is written once more", "episode": ep, "problems": ["contract:" + f for f, _ in g["failed"]]}
            if rs_:                                              # LONG L1: not written once more - the hold names only what holds; a reason the final gate would pass goes on (the room's fail-forward)
                g = dict(g, failed=g["held"])
                if not g["failed"]: log("the script gate's reasons asked for a revision and the slot could not be written once more - it goes on: " + "; ".join(w_ for _f, w_, _h in rs_)[:300], "WARN", ep)
        if not g["ok"] and g["failed"]:
            st.update("Episodes", "episode_id", ep, {"status": "HOLD_QC", "notes": CK.set_attempts("contract hold (script): " + ", ".join(f for f, _ in g["failed"]), 1), "updated": iso()})
            from whatifs.org import salvo as SAL_                # v12 V4b step 6a (0b), R23 (3)/R24: a pair video's card says its clock; every other card is the base's
            _hc = SAL_.hold_card(d)
            if _hc: CON.owner_card(ep, "script", g["failed"], _hc[0], default=_hc[1], expires_h=_hc[2])
            else: extra_, rw_ = RP.card(ep, g["failed"], S_.get("opening")); CON.owner_card(ep, "script", g["failed"], extra_, rewrite=rw_)      # v12 B7 step 2: the base card (No picture money was spent.) and its Rewrite button, said by one function
            return {"ok": False, "held": True, "episode": ep, "problems": ["contract:" + f for f, _ in g["failed"]]}
        if not fits("assets"): raise Resume(f"the pictures need up to {stage_min('assets'):.0f} min and the job has {time_left_min():.0f} min left")      # LONG L5 (G2): before the picture money
        st.update("Episodes", "episode_id", ep, {"status": "VISUALS", "updated": iso()})
        # ---- assets (only what is missing is made on a resume)
        have = _load_assets(out) if stage in ("assets", "hold") else None
        try: refresh_spend()
        except Exception: pass
        files = ORG.work("D6", "assets", ep, lambda b: FF.assets(shots, units, out, ep, have=have, save=lambda f_: CK.save(out, ep, "assets", {"assets.json": _assets_state(f_)})) if FL.is_flat(d) else _assets(shots, units, out, ep, budget=d["stills"] + plan["living"] + plan["kling"], have=have, footage=S_.get("opening")),
                         measure=lambda f_: dict(WR.m_assets(f_), **OPEN.m_cut(f_)))
        from whatifs import clipsound as CS; CS.prefetch(shots, units, files, ep)      # TOOLS S1: each bought clip's own sound, kept beside it before the checkpoint (never raises; off = nothing)
        need_img = files["anchors"]; S_["shots"] = shots; miss = [i for i in need_img if i not in files["img"]]
        log(f"images: {len(files['img'])} for {len(shots)} shots (budget {d['stills'] + plan['living'] + plan['kling']}, Kling delivered {files['delivered']['kling']}/{plan['kling']})")
        if need_img and len(miss) / len(need_img) > 0.15:
            CK.save(out, ep, "assets", {"assets.json": _assets_state(files)})        # keep what was made: the retry only makes the rest
            raise RuntimeError(f"{len(miss)} of {len(need_img)} images failed - not publishing a weak video; will retry (the pictures that worked are saved)")
        first_miss = [i for i in miss if (shots[i].get("path") or {}).get("first")]            # v12 V2b: an act never opens on another act's picture
        if first_miss:
            CK.save(out, ep, "assets", {"assets.json": _assets_state(files)})        # keep what was made: the retry only makes the rest
            raise RuntimeError(f"act {shots[first_miss[0]]['path']['act']}'s first picture could not be made - not rendering a film that opens an act on another act's picture; will retry (the pictures that worked are saved)")
        if (stage not in ("assets", "hold") or (have and len(files["img"]) + len(files["clips"]) > len(have["img"]) + len(have["clips"]))) and files.get("saved") != len(files["img"]) + len(files["clips"]):
            CK.save(out, ep, "assets", {"assets.json": _assets_state(files)})      # LONG L3: not again when the step saved it all as it arrived
        if not fits("finish"): raise Resume(f"the render to the upload needs up to {stage_min('finish'):.0f} min and the job has {time_left_min():.0f} min left")      # LONG L5 (G2): every picture and clip is saved above
        res = _finish(st, ep, out, S_, files, vo, tl, units, fix, slot_iso, stage)
        _cleanup_work(out)
        return res
    except Resume as e:                                         # LONG L5 (G2): a clean stop - RESUMING (not FAILED), its try not used; the next tick resumes it from its checkpoint
        cur_ = next((r for r in st.rows("Episodes") if r["episode_id"] == ep), {})
        st.update("Episodes", "episode_id", ep, {"status": RESUMING, "notes": CK.set_attempts(f"stopped by the job clock: {scrub(e)[:200]} | stops={_stops(cur_) + 1}" + (f" | {MOVED}" if _moved(cur_) else ""),
                                                                                         max(0, CK.attempts(cur_) - 1)), "updated": iso()})
        log(f"the job clock stopped this try cleanly: {e}; it is resumed at the next tick from its checkpoint (nothing is bought again)", "WARN", ep)
        return {"ok": False, "skipped": "resume", "why": str(e), "episode": ep}
    except Exception as e:
        from whatifs import premise as PR, craft as CR
        if isinstance(e, (PR.SkipSlot, CR.BelowBar)):           # v8.10: below the quality bar = a skipped slot + an email, never a crash (no Repair Bot, no retry)
            return PR.skip_slot(str(e), ep, slot_iso)
        cur_ = next((r for r in st.rows("Episodes") if r["episode_id"] == ep), {})          # LONG L2: a moved row keeps its mark (it is never moved twice)
        from whatifs.steward import outside_cause                 # JOB 19 (2): a try an OUTSIDE service failed is marked (outside=N): it does not use up the slot's two tries
        n_out = CK.outside(dict(cur_, status="FAILED")) + (1 if outside_cause(str(e)) else 0)
        log(f"episode failed: {e}", "ERROR"); st.update("Episodes", "episode_id", ep, {"status": "FAILED", "notes": CK.set_attempts(CK.set_outside(str(e)[:360] + (f" | {MOVED}" if _moved(cur_) else ""), n_out), CK.attempts(cur_)), "updated": iso()})
        try:                                                    # AF-L2 (audit ruling 1b step 4): a row that holds a yt_id was uploaded - kept private, he is told once, its slot is owned (never made again)
            up_ = next((r for r in st.rows("Episodes") if r["episode_id"] == ep and r.get("yt_id")), None)
            if up_: _kept_private(st, ep, up_["yt_id"], up_.get("title") or ep, f"it failed after the upload ({scrub(e)[:120]})")
        except Exception as x: log(f"{ep}: uploaded-row check failed: {scrub(x)[:120]}", "WARN", ep)
        raise
    finally: FMT.use(""); SAL.use(None); flush_log()

def _script_reasons(S_, ep, vo=None, out=None, stage=None):
    """LONG L1 (B1) + the join (K14b): the LIST of reasons beside the script gate's own failed rows - the room critic's verdict, then the stranger's
    ear on the film's opening."""
    return _critic_reasons(S_, ep) + _ear_reasons(S_, ep, vo, out, stage)

def _stranger_look(master, premise, title, ep):
    """REVIEW1 B4 (review 1 area 2 no. 6): the stranger's look at a long video's opening (stranger.look, kind long), its verdict kept by the master's
    SHA-256 on the Episodes row (assets["_stranger"]: a name with "_" is no release file): a _finish of the SAME master (a resume, a retry) reads it
    and pays nothing; a changed master, or a look that could not look, is asked again. Never raises (stranger.look never does)."""
    from whatifs import stranger as STRG, release as REL
    try: sha = REL.sha(master)
    except OSError: sha = ""
    try: c = CK._assets_of(next((r for r in store().rows("Episodes") if r.get("episode_id") == ep), {})).get("_stranger")
    except Exception: c = None
    if sha and isinstance(c, dict) and c.get("sha") == sha and isinstance(c.get("res"), dict) and c["res"].get("status") in ("pass", "fail"):
        log(f"{ep}: the stranger already looked at this very film ({c['res']['status']}) - its verdict is read, nothing is paid again", "INFO", ep)
        return dict(c["res"], answer=None)
    res = STRG.look(master, premise, title, ep, os.path.dirname(str(master)) or ".", "long")
    if sha and res.get("status") in ("pass", "fail"):
        try:
            st = store(); row = next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), None)
            if row is not None: st.update("Episodes", "episode_id", ep, {"assets": dict(CK._assets_of(row), _stranger={"sha": sha, "res": {k: res.get(k) for k in ("status", "why", "line")}})})
        except Exception as e: log(f"{ep}: the stranger's verdict was not kept for a retry ({scrub(e)[:120]}) - a retry asks again", "WARN", ep)
    return res

_EAR_HEARD = set()
def _ear_reasons(S_, ep, vo, out, stage):
    """The join (K14b): the stranger's ear (whatifs.stranger, the judge that hears a Short's take) HEARS the OPENING of the film's voice take BEFORE any
    picture is paid - once a film, on a fresh plan (a resumed film was heard on its first try: nothing is paid twice). A miss is one more reason of the
    list (check film_ear, holds False): the gate's one rewrite sends the script back; when the slot cannot be written once more the film goes on - never
    a held or failed film, the same rule as a Short. A pass, or an ear that could not hear, adds nothing. Its cost is the cost model's line
    stranger_ear. Never raises."""
    if vo is None or stage is not None or ep in _EAR_HEARD: return []
    try:
        from whatifs import stranger as STRG
        _EAR_HEARD.add(ep)
        d = (S_ or {}).get("d") or {}; room = (S_ or {}).get("room") or {}; spine = (room.get("spine") or {}) if isinstance(room, dict) else {}
        title = (d.get("promise") or {}).get("title") or spine.get("headline") or ""
        from whatifs import release as REL                  # JOINB J5 (TV-a): the ear's verdict is kept by the take's SHA-256 on the Episodes row (assets["_ear"]):
        try: sha = REL.sha(vo.wav_path)                      # a resume that hears the SAME take (the "voice" checkpoint) reads it and pays nothing
        except OSError: sha = ""
        row = next((r for r in store().rows("Episodes") if r.get("episode_id") == ep), None)
        c = CK._assets_of(row).get("_ear") if row is not None else None
        if sha and isinstance(c, dict) and c.get("sha") == sha and isinstance(c.get("res"), dict) and c["res"].get("status") in ("pass", "fail"):
            log(f"{ep}: the stranger's ear already heard this very take ({c['res']['status']}) - its verdict is read, nothing is paid again", "INFO", ep); res = c["res"]
        else:
            res = STRG.hear_long(vo.wav_path, spine.get("premise") or d.get("premise") or "", title, ep, out or os.path.dirname(str(vo.wav_path)) or ".")
            if sha and row is not None and res.get("status") in ("pass", "fail"):
                store().update("Episodes", "episode_id", ep, {"assets": dict(CK._assets_of(row), _ear={"sha": sha, "res": {k: res.get(k) for k in ("status", "why", "line")}})})
        S_["ear"] = {"status": res.get("status"), "why": res.get("why"), "answer": res.get("answer")}
        return [(STRG.KEY_EAR_LONG, str(res.get("line") or res.get("why") or "")[:400], False)] if res.get("status") == "fail" else []
    except Exception as e:
        log(f"the stranger's ear on the opening was not asked ({type(e).__name__}: {scrub(e)[:120]}) - the making goes on", "WARN", ep); return []

def _critic_reasons(S_, ep):
    """LONG L1 (B1): the reasons beside the script gate's own failed rows that its one rewrite acts on BEFORE any picture is paid - a LIST of
    (check, why, holds); the room's critic verdict today (room.run_room returns it as room["critic"]; the plan checkpoint keeps it). holds = the final
    gate would hold the film for it (check self_review reads the same stored verdict, contract.critique): when the slot cannot be written once more
    it is held HERE, before the money; a reason the final gate would pass goes on, as the room's own fail-forward. Never raises (no reason then)."""
    try:
        from whatifs import contract as CON
        room = (S_ or {}).get("room") or {}
        v = room.get("critic") if isinstance(room, dict) else None
        if not S("CONTRACT_ON", bool) or not isinstance(v, dict) or str(v.get("verdict") or "") != "REVISE": return []
        cr = CON.critique({"room": room}, ep)
        held = CON.run("final", {"d": (S_ or {}).get("d") or {}, "room": room, "critique": cr}, ep, write=False, only=(CON.p_critique,))["failed"]
        return [("self_review", f"the room's critic asked for a revision (mean {v.get('mean')}): " + "; ".join(f"{k} {cr[k]:g}" for k in CON.CRIT_KEYS if isinstance(cr.get(k), float)), bool(held))]
    except Exception as e:
        log(f"the script gate's reasons could not be read ({type(e).__name__}: {scrub(e)[:120]}) - none is added", "WARN", ep); return []

def _look_lever_acts(x, ep):
    """Can this lever of the look's free fix change THIS film? light: the Atmosphere pack is on and its level follows the plan (a fixed ATMOSPHERE_LEVEL
    wins in atmosphere.level_for); particles: PARTICLES_ON; framing: always (the first piece of every still line then moves at high energy)."""
    from whatifs import v91 as V91
    if x == "light": return bool(V91.on("ATMOSPHERE_ON", ep)) and str(S("ATMOSPHERE_LEVEL") or "auto").strip().lower() not in ("0", "1", "2", "3")
    return S("PARTICLES_ON", bool) if x == "particles" else x == "framing"

def atmosphere_layer(ep, units, shots, plan, fps, show_overlay=None):
    """v9.1 Atmosphere Pack as the FIRST overlay of the stack (HUD / pins / meter / chips are drawn on top). None when ATMOSPHERE_ON is off, in safe mode,
    or when building it fails (then it is off for this episode only and the render goes on exactly as v9)."""
    from whatifs import v91 as V91
    if not V91.on("ATMOSPHERE_ON", ep): return None
    atm = None
    with V91.guard("ATMOSPHERE_ON", ep):
        from whatifs import atmosphere as AT, showfx as SFX2
        ww, wh = RN.work_size()
        beats = [float(units[i]["start"]) for i, s in enumerate(shots) if i < len(units) and (s.get("impact") or str(units[i].get("tag")) in ("reveal",))]
        hud = [(float(h["t"]), float(h["t"]) + 6.0) for h in ((plan or {}).get("hud_spec") or []) if isinstance(h, dict)]
        hud += [(t_, t_ + 4.0) for t_, k_, _ in SFX2.events(units) if k_ == "exhibit"]
        atm = AT.Atmosphere(units, shots, plan or {}, ww, wh, fps, seed=ep, recon=getattr(show_overlay, "recon", []), beats=beats, hud_spans=hud)
    return atm

def _world_of_unit(u):
    """v11 (K161b): which world a line plays in (the speaker's world: lab / office / court / case), for the particle look."""
    from whatifs import sound as SD
    try: return SD._world_of(u) or None
    except Exception: return None

def reaction_events(units, shots):
    """The reaction moments whose effect the renderer draws (a punch-in zoom, a comic burst with a pop-up word, their sounds). v12 V2c-b2b: never on a
    shot of the Short's footage - the opening shows the pictures real viewers stayed for as they were; the reaction LINE is still spoken."""
    ev = RX.find_events(units) if (FE.mode() != "classic" and S("REACTION_FX_ON", bool)) else []
    return [e for e in ev if not (0 <= int(e.get("i", -1)) < len(shots or []) and shots[int(e["i"])].get("short"))]

def _held_words(d, title, slot_iso):
    """v12 V4b step 6a (memo 996; R23 (1), R1-60): the row of a launch pair video says true words - it has no time on YouTube, so never "Goes live"."""
    from whatifs.contract import _ist                          # FACE2 T4: his clock is India time - never a UTC stamp
    if ((d or {}).get("salvo") or {}).get("role") == "part2":
        return f"{title} is uploaded and private. It goes public early if Part 1 breaks out, else at {_ist(slot_iso)}, after its own review card."
    return f"{title} is uploaded and private. It goes public at {_ist(slot_iso)} once its Part 2 is ready and its review card is approved - by you or by your silence."


def _main_thumb(pkg, room, out, ep, fix, again=False):
    """The main thumbnail (A) of a long video: reused on a one-click fix; a weak one is first redrawn from the same key art (free, twice) and only
    then made once more from new key art (paid). LIST D (D9b): that new picture is checked like the first, and its result is what `thumb_ok` carries
    (before, okt stayed False: a good new picture still held the film "the thumbnail failed the phone-size check"). Returns (thumb, okt, have_art).
    LIST D (D3): again = a retry of a film an earlier pass finished (_finish_kept): its kept thumbnail is reused and checked again (free), nothing bought;
    have_art (thumb_ok without a check: his one-click fix) stays the fix's alone."""
    have_art = (fix or again) and os.path.exists(os.path.join(out, "thumb.jpg"))
    if have_art: thumb = os.path.join(out, "thumb.jpg"); thumb_master = thumb; phone = ART.phone_check(Image.open(thumb))
    else: thumb, thumb_master, phone = ART.thumbnail(pkg.get("thumb_prompt", room["spine"]["premise"]), pkg.get("thumb_text", ""), out, ep)
    okt, tinfo = QC.check_thumb(thumb, phone)
    for boost in (1, 2):
        if okt or have_art: break
        log(f"thumbnail weak {tinfo}: redrawing the same key art with stronger contrast (free, try {boost})", "WARN")
        thumb, thumb_master, phone = ART.recompose(out, pkg.get("thumb_text", ""), boost); okt, tinfo = QC.check_thumb(thumb, phone)
    if not okt and not have_art:
        log(f"thumbnail still weak {tinfo}, making new key art once", "WARN")
        thumb, thumb_master, phone = ART.thumbnail(pkg.get("thumb_prompt", "") + ", higher contrast, brighter subject", pkg.get("thumb_text", ""), out, ep, seed=ep + "b")
        okt, tinfo = QC.check_thumb(thumb, phone)      # LIST D (D9b): the new key art is checked like the first
        if not okt: log(f"the new key art is weak too {tinfo}: the film is held for its main thumbnail", "WARN")
    return thumb, okt, bool(have_art and fix)


def _finish_kept(st, ep):
    """LIST D (D3; job 8 B1): what an earlier pass of _finish over this film bought and kept on its Episodes row (assets["_finish"]; a name with "_" is no
    release file, and the row's assets are replaced when the film is scheduled): "thumbs" {"A": Drive id, "B": Drive id or ""} and "qc" {"sha": the
    master's SHA-256, "chk": its final QC before any fix}. {} when there is none. Never raises."""
    try: return dict(CK._assets_of(next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), {})).get("_finish") or {})
    except Exception as e: log(f"{ep}: an earlier finish's record was not read ({scrub(e)[:120]}) - what it kept is made again", "WARN", ep); return {}

def _finish_keep(st, ep, **part):
    """LIST D (D3): adds `part` to the film's assets["_finish"]. Never raises: a record not written only costs a retry what it would have saved."""
    try:
        row = next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), None)
        if row is None: return
        a = CK._assets_of(row); st.update("Episodes", "episode_id", ep, {"assets": dict(a, _finish=dict(a.get("_finish") or {}, **part))})
    except Exception as e: log(f"{ep}: what this finish bought was not kept for a retry ({scrub(e)[:120]}) - a retry would buy it again", "WARN", ep)

def _qc_keepable(chk):
    """DUET 20 (11): may this final check stand for a retry over the same master? Not when the picture judge did not look - unreachable
    (problem vision_unavailable), or its info says "no frames" / "unavailable" (qc.vision_check, QC_VISION_REQUIRED FALSE): a retry asks it again."""
    if not isinstance(chk, dict) or any(isinstance(p, dict) and p.get("code") == "vision_unavailable" for p in chk.get("problems") or []): return False
    info = chk.get("info"); said = info.get("vision") if isinstance(info, dict) else ""      # an info that is no dict says nothing of the judge (kept as before)
    return str(said or "") not in ("no frames", "unavailable")

def _finish_file(fin, out, name, key):
    """LIST D (D3): the thumbnail an earlier pass kept (Drive id fin["thumbs"][key]) as out/name - the file there, else fetched from Drive; "" when none."""
    fid = str((fin.get("thumbs") or {}).get(key) or ""); p = os.path.join(out, name)
    if not fid: return ""
    if os.path.exists(p): return p
    try: PUB.drive_download(fid, p); return p if os.path.exists(p) else ""
    except Exception as e: log(f"the kept thumbnail {name} could not be fetched ({scrub(e)[:100]}) - it is made again", "WARN"); return ""


def _finish(st, ep, out, S_, files, vo, tl, units, fix, slot_iso, stage):
    d, room, shots, pkg, chs, hook_rec = S_["d"], S_["room"], S_["shots"], tidy_pkg(S_["pkg"]), S_["chs"], S_["hook_rec"]
    rx = reaction_events(units, shots)
    job = Job(ep=ep, out=out, files=files, shots=shots, units=units, vo=vo, tl=tl, rx=rx, fps=RN.fps(), srt=os.path.join(out, "captions.srt"), overlay=None, rhythm=d.get("rhythm_plan") or {}, d=d)
    from whatifs.org import look as LOOK                          # v12 DRAWN-b (L3): the look bar of the long video (D13) - a later pass renders ONCE, under the levers its stored verdict was given to
    if LOOK.on(): job.look_fix = {x for x in LOOK.logged_fix(ep) if x != "grade"}
    t_r0 = time.time(); master = ORG.work("D6", "render", ep, lambda b: job.render_all(), measure=WR.m_render); RN.srt(tl, job.srt)
    lk_ = None; flat_ = {"flat": True} if FL.is_flat(d) else {}      # C7: a drawn film is only ever compared with drawn reference sheets (cell LOOK_REFS_FLAT)
                                                                 # v12 DRAWN-b (L3): looked at BEFORE QC - a fix re-renders the film, and every measure after this reads the file that is published
    if LOOK.on():
        lk_ = LOOK.plain(ORG.work("D13", "look", ep, lambda b: LOOK.run(b, ep, master, out, "long", **flat_), measure=LOOK.m_run))
        if lk_.get("status") == "fail" and not lk_.get("fix"):
            fx_ = [x for x in LOOK.fix_of(lk_) if x != "grade" and _look_lever_acts(x, ep) and not FL.is_flat(d)]      # a lever that cannot act is not counted as a fix; none left = the second look confirms ("none")
            prev_, made_ = set(getattr(job, "look_fix", None) or ()), False          # RULINGS_U2k 3 + RULINGS_U3d 8: the levers the first film was made under; did the fix render make the film?
            try:
                if fx_:
                    job.look_fix = set(fx_); master = ORG.work("D6", "look_fix", ep, lambda b: job.render_all(), measure=WR.m_render); made_ = True; RN.srt(tl, job.srt)
                lk_ = LOOK.plain(ORG.work("D13", "look", ep, lambda b: LOOK.run(b, ep, master, out, "long", fixed=",".join(fx_) or "none", **flat_), measure=LOOK.m_run))
            except Exception as e:
                if made_: lk_ = {"status": "void", "why": f"its free fix ({', '.join(fx_)}) was rendered and is the film; the second look could not run ({type(e).__name__}), so nothing is held"}
                log(f"the look fix of {ep} failed ({scrub(e)[:100]}) - " + (("the first film is rendered again under its own levers" if fx_ else "the film stays as rendered") if not made_ else "the fixed film stands, not looked at again"), "WARN", ep)
                if not made_ and fx_: job.look_fix = prev_; master = job.render_all(); log(f"the first film of {ep} was rendered again under its own levers ({', '.join(sorted(prev_)) or 'none'}); this render has no D6 Sessions row of its own", "WARN", ep)          # RULINGS_U3d 8 (U2k 3 (a)): a failed fix render has written over the first film's files (TYPED_DRAWN-b 16) - the first film is made again, so the film published is the one its record names
    atm_ = getattr(job, "atmosphere", None)                      # v9.1: render minutes per episode + the atmosphere's share and any automatic degrade
    try: st.update("Episodes", "episode_id", ep, {"render_min": round((time.time() - t_r0) / 60, 2), "atmos_json": json.dumps({"overhead_pct": round(atm_.overhead_pct(), 1),
                   "dropped": atm_.dropped, "pulses": len({p for p, _ in atm_.pulse_log})}) if atm_ else ""})
    except Exception as e: log(f"render minutes not logged: {e}", "WARN", ep)
    # ---- packaging art: reuse on a one-click fix; a weak thumbnail is first redrawn from the same key art (free) and only then re-made (paid)
    fin = {} if fix else _finish_kept(st, ep)            # LIST D (D3; job 8 B1): a retry of a film finished once reads what that pass bought - nothing is paid again
    pk_ = hashlib.sha256(json.dumps([pkg.get(k) for k in ("thumb_prompt", "thumb_text", "thumb_prompt_b", "thumb_text_b")], default=str).encode()).hexdigest()[:16]
    if (fin.get("thumbs") or {}).get("key") != pk_: fin = dict(fin, thumbs={})      # D3: thumbnails kept for ANOTHER package (words, pictures) are never this film's
    thumb, okt, have_art = _main_thumb(pkg, room, out, ep, fix, again=bool(_finish_file(fin, out, "thumb.jpg", "A")))
    if "B" in (fin.get("thumbs") or {}): thumb_b = _finish_file(fin, out, "thumb_b.jpg", "B")      # D3: the runner-up as that pass left it ("" = none was made)
    else: thumb_b = _thumb_b(pkg, room, out, ep, fix)    # v8.5 packaging rescue: a runner-up thumbnail with a DIFFERENT idea, used only if the video lags
    kept_ids = dict(fin.get("thumbs") or {})
    if not fix and not kept_ids:                          # D3: both thumbnails kept in Drive at once (the packaging step below reuses these files)
        try: kept_ids = {k_: (PUB.drive_upload(p_, f"{ep}_thumb_{k_}.jpg")[0] if p_ else "") for k_, p_ in (("A", thumb), ("B", thumb_b))}; _finish_keep(st, ep, thumbs=dict(kept_ids, key=pk_))
        except Exception as e: kept_ids = {}; log(f"{ep}: the thumbnails were not kept for a retry ({scrub(e)[:120]}) - a retry would buy them again", "WARN", ep)
    # ---- final QC of the long video: full check, free fixes, small capped paid fixes; anything left = HOLD (never uploaded)
    from whatifs import release as REL_
    try: msha = "" if fix else REL_.sha(job.master)        # D3: the final QC of THIS very file is read from the record (its picture judge is a paid call)
    except Exception: msha = ""
    q_ = fin.get("qc") or {}
    if msha and q_.get("sha") == msha and isinstance(q_.get("chk"), dict) and _qc_keepable(q_["chk"]):      # DUET 20 (11): a record whose picture judge did not look is asked again
        chk = q_["chk"]; notes = []; log(f"{ep}: the final QC of this very film is on record ({'PASS' if chk.get('ok') else 'problems'}) - read, its picture judge not paid again", "INFO", ep)
    else:
        chk = QC.full_check(job.qc_ctx()); notes = []
        for wait in (90, 240):          # v8.3: if the ONLY problem is that the independent picture judge was unreachable, give it time to come back before holding
            if chk["ok"] or not all(p["code"] == "vision_unavailable" for p in chk["problems"]): break
            log(f"picture judge unreachable - waiting {wait}s and asking again", "WARN"); time.sleep(wait); chk = QC.full_check(job.qc_ctx())
        if msha and _qc_keepable(chk):                   # D3: an unreachable judge is never kept as its answer; DUET 20 (11): nor a check it did not look at
            try: js = json.loads(json.dumps(chk, default=str))
            except Exception: js = None
            if js is not None and len(json.dumps(js)) <= 20000: _finish_keep(st, ep, qc={"sha": msha, "chk": js})
    log(f"QC long video: {'PASS' if chk['ok'] else 'problems: ' + '; '.join(p['code'] for p in chk['problems'])} | {chk['info']}")
    if not chk["ok"]:
        cap = S("FIX_MAX_PAID_INR", float) if fix else S("AUTO_FIX_PAID_INR", float)
        chk, notes, spent = FIX.auto_fix(job, chk, cap, lambda: QC.full_check(job.qc_ctx()))
        master = job.master; log(f"QC after fixes: {'PASS' if chk['ok'] else 'still failing: ' + '; '.join(p['code'] for p in chk['problems'])} (fixes: {', '.join(notes) or 'none'}; paid Rs {spent:.0f})")
    if not chk["ok"] and S("HOLD_ON_QC_FAIL", bool):
        held = _hold(st, ep, out, chk, notes, fix)              # FINISHED BY FABLE (CA3-1, R1-104): the hold first - its state and its e-mail never wait on the card
        if S("TWO_SCREENS_ON", bool):                           # FINISHED BY FABLE (CA2-1, R1-89 (2)): the QC hold opens the gate's own card on both screens; the e-mail is its copy (item 149)
            try:
                from whatifs import contract as CONQ            # CONQ, not CON: `_finish` imports contract as CON further down - a local name used above its own import is unbound (CA-1's family)
                CONQ.owner_card(ep, "quality", [(p.get("code", "check"), p.get("detail", "")) for p in chk.get("problems") or []], "Nothing was uploaded.")
            except Exception as e: log(f"the quality hold's card was not opened (the e-mail went): {scrub(e)[:120]}", "WARN", ep)
        return held
    if not chk["ok"]: log("QC failed but HOLD_ON_QC_FAIL is FALSE - uploading anyway (not recommended)", "ERROR")
    from whatifs import scenes as SCN                           # v12 DRAWN: the finished file is measured; a scene that cannot be read there becomes its still BEFORE the gate
    try: bad_ = SCN.audit(master, job) if SCN.on() else []
    except Exception as e:                                       # 256 (a): an error inside the audit never holds a video - every drawn scene is shown as its still
        bad_ = SCN.audit_failed(job, e)
        log(f"drawn: the audit of the finished file failed ({type(e).__name__}) -> every drawn scene is its still", "WARN", ep)
    if bad_:
        job.rerender_times([t for t, _ in bad_], only={k for _, k in bad_}); master = job.master
        log(f"drawn: {len(bad_)} scene state(s) could not be read on the finished file -> their still", "WARN", ep)
    RX.record(ep, rx, (d.get("strategies") or {}).get("banter", ""), total_sec=vo.duration)
    holds = [(m_["f0"] / job.fps, (m_["f0"] + m_["nf"]) / job.fps) for m_ in getattr(job, "segmeta", [])                 # v9.3: every still picture state as rendered
             if m_.get("nf") and m_.get("i") is not None and m_["i"] < len(shots) and shots[m_["i"]].get("type") == "still" and m_["i"] not in (files.get("clips") or {})]
    cut_map, _ = CUTMAP.run_cutmap(out, vo.wav_path, tl, master, RN.fps(), files.get("events", []), ep, master_duration=RN.probe_dur(master), holds=holds)
    srt = job.srt
    title = (pkg.get("titles") or [room["spine"].get("headline") or room["spine"].get("title_candidates", ["What If?"])[0]])[0]
    nxt = None
    if S("NEXT_LINK_ON", bool):                           # v8.7: send viewers on to the best related earlier video (sessions + returning viewers)
        try: nxt = GR.related_episode(st.rows("Episodes"), st.rows("Analytics"), d.get("family") or "", ep)
        except Exception as e: log(f"next-video link skipped: {scrub(e)}", "WARN")
    from whatifs import stock as STK, motion as MOT                # v12 V2d-b: what the render really showed - the moving stretches, every picture state, the real footage
    sm_ = [m_ for m_ in getattr(job, "segmeta", []) if m_.get("nf")]; t_ = lambda m_: (round(m_["f0"] / job.fps, 3), round((m_["f0"] + m_["nf"]) / job.fps, 3))
    own_ = [i for i, c_ in (files.get("clips") or {}).items() if i < len(shots) and shots[i].get("type") in MOT.MOVING and not shots[i].get("short")]
    cs_ = {i: RN.probe_dur(files["clips"][i]) for i in own_}                  # red 1: each stretch carries the seconds of ITS clip - a clip counts towards what was paid up to its own length
    moving_ = [t_(m_) + ("footage" if m_.get("short") else "scene" if m_.get("type") == "kling" else "living", cs_.get(m_["i"])) for m_ in sm_ if m_.get("clip") and m_.get("type") in MOT.MOVING]
    stock_ = [t_(m_) + (m_["i"],) for m_ in sm_ if m_.get("clip") and m_.get("type") == "stock"]
    mk_ = S_.get("maker") or None                                  # v12 V1c (D7): his line as taken in the plan stage (None = none)
    desc = _description(pkg.get("description", ""), chs, room, ep, nxt, credits=STK.credits([(files.get("stock") or {}).get(x[2]) for x in stock_]), maker=(mk_ or {}).get("line") or "")
    if fix: slot_iso = _fix_slot(slot_iso)
    from whatifs import contract as CON                         # v10.2 (K151): every finished-video promise checked; a failure is HELD, never uploaded
    clips = list((files.get("clips") or {}).values()) if isinstance(files.get("clips"), dict) else list(files.get("clips") or [])
    cctx = {"d": d, "room": room, "ep": ep, "title": title, "master": master, "timeline": tl, "clips": [c if isinstance(c, str) else (c or {}).get("path") for c in clips],
            "holds": holds, "qc_info": chk.get("info") or {}, "thumb": thumb, "thumb_b": thumb_b, "thumb_ok": okt, "pkg": pkg, "chapters": chs,
            "shots": S_.get("shots"), "units": units, "opening": files.get("opening"),
            "moving": moving_, "moving_paid_s": sum(cs_.values()), "scenes": [files["clips"][i] for i in own_ if shots[i].get("type") == "kling"],
            "states": [t_(m_) + (m_.get("type"), bool(m_.get("clip")), bool(m_.get("short"))) for m_ in sm_] if MOT.on() or FL.is_flat(d) else None, **({"flat": FF.record(job)} if FL.is_flat(d) else {}),
            "stock": {"spans": stock_, "records": files.get("stock") or {}, "description": desc}, "absent": getattr(job, "absent", 0),          # v11: the promise check reads the shot plan; v12 V2c-b2b: and check opening_shown the opening's record
            "chips": list(getattr(job, "chips", None) or []),                                                                            # v12 V2b: the name chips the render drew
            "path_states": [{"t0": t_(m_)[0], "t1": t_(m_)[1], "i": m_["i"], "type": m_.get("type"), "act": m_.get("act"), "src": m_.get("src"), "move": m_.get("move", ""),
                             "sign": m_.get("sign", 0), "fallback": bool(m_.get("fallback")), "clip": bool(m_.get("clip"))} for m_ in sm_]}   # v12 V2b: the camera path as the render recorded it (a key of its own: ctx['states'] stays as it is) | J 177 (a): and whether its clip really played
    jd_ = getattr(job, "drawn", {}) or {}                       # v12 DRAWN (check drawn_shown): the plan's record, each proof (without its L), THE L of each scene and the states really drawn
    cctx["drawn"] = {"plan": (d.get("drawn") or {}), "proof": {i: {k: v for k, v in r.items() if k != "L"} for i, r in jd_.items()}, "L": {i: r.get("L") for i, r in jd_.items()},
                     "states": [t_(m_) + (m_["i"], m_["k"]) for m_ in sm_ if m_.get("drawn")]}
    from whatifs import maker as MAKER                          # v12 V1c (check makers_line): the description that is SENT, his line, its record, and what the render showed under it
    cctx["description"] = PUB.clean_meta(title, desc, [])[1]
    if "maker" in S_: cctx["maker"] = mk_
    from whatifs.org import verdicts as VER_
    cctx["maker_used"] = str((VER_._row(mk_["ref"]) or {}).get("line_used") or "") if mk_ else ""
    no_ = S_.get("maker_no") if not mk_ else None
    if no_: MAKER.retell(no_)      # v12 B9: the gate's one repair - a notice that was not written at take is written now (same key: never twice)
    cctx["maker_no"] = no_; cctx["maker_told"] = str((VER_._row(no_["ref"]) or {}).get("told") or "") if no_ else ""
    k_ = MAKER.k(mk_); cctx["maker_states"] = [(m_["i"], m_.get("type"), m_.get("src")) for m_ in sm_ if k_ and m_["i"] >= len(units) - k_]
    cctx["look"] = lk_                                           # v12 DRAWN-b (L3, R16 change 16): BEFORE the measured checks - pre["failed"] then holds look_bar, so no jury is paid for a film the look holds
    from whatifs.org import appetite as APP_                     # v12 V4b step 6a (memo 3.6): THE PLAN, BEFORE THE FINAL GATE - written once; check appetite_plan reads it
    try: APP_.plan(ep, d, now_utc())
    except Exception as e: log(f"appetite plan not written: {scrub(e)} - check appetite_plan holds the film", "WARN", ep)
    pre = CON.run("final", dict(cctx, critique={"hook": 10, "clarity": 10, "humour": 10, "visual_variety": 10, "audio": 10, "accuracy": 10}), ep, write=False)   # measured checks first (not logged)
    cctx["ledger_rows"] = pre["rows"]; cctx["critique"] = CON.critique(cctx, ep)
    from whatifs.org import floor as FLOOR, verdicts as VER     # v12 V1c (D13): the judged floor - only a film every measured check passed is paid a jury; his approved films are its references
    if FLOOR.on() and not pre["failed"] and not CON.run("final", cctx, ep, write=False, only=(CON.p_critique, CON.p_breakout_bar))["failed"]: cctx["floor"] = FLOOR.plain(ORG.work("D13", "floor", ep, lambda b: FLOOR.run(b, ep, master, out, VER.references(ep), VER.downs(ep)), measure=FLOOR.m_run))
    from whatifs import stranger as STRG                        # K11b (MEND list): the stranger sees ONLY the first LONG_STRANGER_S s of the finished film - one call, and only for a film every measured check passed
    if not pre["failed"] and not CON.run("final", cctx, ep, write=False, only=(CON.p_critique, CON.p_breakout_bar))["failed"]: cctx["stranger"] = _stranger_look(master, room["spine"].get("premise", ""), title, ep)      # REVIEW1 B4: the floor's condition - never paid for a film the self-review or the Breakout bar holds
    g = ORG.work("D8", "final_gate", ep, lambda b: CON.run("final", cctx, ep), measure=WR.m_gate, lesson=WR.gate_lessons, emit=WR.gate_memos(ep, "final"), settle=WR.gate_settle(ep, "final"))
    if CON.floor_waived(cctx.get("floor"), g.get("rows")): cctx["floor"] = dict(cctx["floor"], waived=True)      # RUL-U1p2: only HIS waiver of THIS refusal ("Publish anyway") silences the report - never a waiver of another check, an integrity or a crash FAIL
    try:                                                         # v11 (K158): the Breakout Score - ranks and alerts, never holds by itself
        from whatifs import breakout as BRK
        d["breakout"] = BRK.score(d, g.get("rows"), room, cctx.get("critique")); BRK.record(ep, "long", d["breakout"])
        b = d["breakout"]
        if b.get("score") is not None:
            log(f"Breakout Score {b['score']} ({b['grade']}; weakest: {b.get('weakest')}; no evidence for: {', '.join(b.get('missing') or []) or 'none'})", episode=ep)
    except Exception as e: log(f"breakout score skipped: {scrub(e)}", "WARN", ep)
    if [f for f, _ in g["failed"] if f != STRG.KEY_LONG]:      # K11b: the stranger's miss never holds the upload and never starts a repair (the review road below); every other failure holds as before
        if [f for f, _ in g["failed"] if f != STRG.KEY_LONG] == ["viewer_floor"]:        # v12 V1c: held by the floor alone - its own card (watch the minute; publish anyway or drop it), ONE message, no mail
            FLOOR.hold_card(ep, title, cctx.get("floor"))
            return _hold(st, ep, out, {"problems": [{"code": "contract:" + f, "detail": str(ev)} for f, ev in g["failed"]]}, notes, fix, mail=False)
        if [f for f, _ in g["failed"] if f != STRG.KEY_LONG] == ["look_bar"]:            # v12 DRAWN-b (L3): held by the look alone - its own card (publish anyway or drop it), ONE message, no mail
            LOOK.hold_card(ep, title, cctx.get("look"))
            return _hold(st, ep, out, {"problems": [{"code": "contract:" + f, "detail": str(ev)} for f, ev in g["failed"]]}, notes, fix, mail=False)
        held = _hold(st, ep, out, {"problems": [{"code": "contract:" + f, "detail": str(ev)} for f, ev in g["failed"]]}, notes, fix)   # AFB F2 (the B-OWNER audit): the hold first, as CA3-1's quality hold - a `hold_sweep` in the gap never closes the card of a video still read VISUALS
        CON.owner_card(ep, "final", g["failed"], "Nothing was uploaded.")
        return held
    _pair = bool(SAL.on() and isinstance(d, dict) and d.get("salvo"))      # v12 V4b step 6a (memo 996, R19): a pair video is uploaded PRIVATE WITH NO TIME - YouTube holds no clock for it until contract.approve gives it one
    try:                                                                          # v12 B8 (RULINGS_U2m 2): the line map names what was SHOWN - a clip that gave up is a still
        from whatifs.org import learning as LRN11
        if (S_.get("d") or {}).get("line_map"): st.update("Episodes", "episode_id", ep, {"draw_json": LRN11.fit_line_map(LRN11.shown(S_["d"], S_.get("shots"), files.get("clips")))})
    except Exception as x:
        log(f"line map not corrected for delivered clips: {str(x)[:160]} - the map is left out", "WARN")      # RUL-MU2fix 22: no map is better than a map of pictures nobody saw
        try: st.update("Episodes", "episode_id", ep, {"draw_json": dict(S_.get("d") or {}, line_map=[])})
        except Exception as y: log(f"line map not cleared: {str(y)[:160]}", "WARN")
    try: rev = bool(_pair or CON.review_needed("long", plus=1) or CON._channel_lock())      # AF-L2 (audit ruling 1b step 1 + rider M1): the review is decided BEFORE the upload and fails closed; a video finished during a pause or a lock goes up private too
    except Exception as e: rev = True; log(f"review need not read - the video goes up private and waits for his review: {scrub(e)[:160]}", "WARN", ep)
    _sg = STRG.long_card(cctx)                                   # K11b: a miss or a call that could not look - private, no clock, his review card; his silence cannot post it (clear_to_post)
    if _sg: rev = True
    if FL.is_flat(d):                                            # LONG_RULING 2.4: the code half on this very file, on record before the upload - a miss is held here and never sent to him
        from whatifs import longdoor as LD, release as REL2_
        half_, faults_ = LD.code_half(chk.get("problems"), g["rows"])
        if not half_:
            held = _hold(st, ep, out, {"problems": [{"code": "contract:" + LD.HALF, "detail": f"{c_}: {w_}"[:200]} for c_, w_ in faults_]}, notes, fix); CON.owner_card(ep, "final", faults_, "Nothing was uploaded.")
            return held
        LD.record_half(ep, REL2_.sha(master)); rev = True
    from whatifs import publicdoor as DOOR, release as REL_
    _door_ok, _door_why = DOOR.may_go_public(ep, "R5", master, "long")    # T11 of job 26 (R5): no clock without the film judge's pass for this cut; refused -> private, no clock
    if not _door_ok:
        rev = True; log(f"{ep}: held at the public door ({_door_why}) - it goes up private, with no clock", "WARN", ep)
    _ssha = PUB.spoken_sha(" ".join(str(u.get("text") or "") for u in MAKER.script_units(shots, units)))      # PATCH1 B4 (M7-cut): the same words the upload line below hashes
    vid = PUB.orphan(_ssha)                                      # PATCH1 B4: an upload of this script that went through and no row holds - adopted, never uploaded again (a read error raises: nothing is uploaded)
    if vid:
        log(f"{ep}: the upload ledger holds {vid} for this script and no row holds it - adopted, not uploaded again", "WARN", ep)
        rev = True                                               # its real state on YouTube was never read by this run: the review road (private, no clock; his Approve gives it the clock)
        try:
            if PUB.yt_set_privacy(vid, "private") is False: log(f"{ep}: YouTube did not accept private for the adopted {vid} - the review gate asks again", "WARN", ep)
        except Exception as x: log(f"{ep}: the adopted {vid} could not be set private: {scrub(x)[:160]}", "WARN", ep)
    _adopted = bool(vid)
    if not vid:
        vid = ORG.work("D9", "publish", ep, lambda b: PUB.yt_upload(master, title, desc, pkg.get("tags", []), publish_at=(None if rev else slot_iso), privacy=("private" if rev else None), ai_label=S("AI_LABEL_DEFAULT", bool), script_sha=PUB.spoken_sha(" ".join(str(u.get("text") or "") for u in MAKER.script_units(shots, units)))), measure=WR.m_upload)      # v12 V4b step 2: the long script's spoken words (his maker's line is the voice's, not the script's)
    try: DOOR.record_adopted(ep, vid) if _adopted else DOOR.record_sent(ep, REL_.sha(master), vid)      # T11 of job 26: the cut that went up, whatever its privacy (K2: an adopted one's from the ledger, never today's master)
    except Exception as x: log(f"{ep}: the door's sent row was not written: {scrub(x)[:120]}", "WARN", ep)
    _row = False                                                 # PATCH1 B4 (E4): the no-row alarm below is only for a row that was NOT written (a later raise is produce's kept-private alarm)
    try:                                                         # AF-L2 (audit ruling 1b step 3): the private-on-failure guard starts at the row's write, not after the canon
        st.update("Episodes", "episode_id", ep, {"title": title, "yt_id": vid, "slot_et": slot_iso, "status": "UPLOADED", "uploaded_at": iso(), "updated": iso()})   # recorded at once: no double upload | v12 B-OWNER (step 10b): uploaded_at's ONE writer, beside the id
        _row = True
        try: APP_.uploaded(ep, vid)                              # v12 V4b step 6a: the plan row's yt_id, outside its JSON
        except Exception as e: log(f"appetite plan: yt_id not recorded: {scrub(e)}", "WARN", ep)
        if vid and ORG.on(): CANON.on_air(ep, vid)                # v12 B6a: the platform confirmed the upload - this case is now the show's canon
    except Exception:
        off = False
        try: off = PUB.yt_set_privacy(vid, "private") is not False      # uploaded but not recorded: keep it private so it never publishes on its own (PATCH1 B4 / E4: its answer is read)
        except Exception as x: log(f"could not make {vid} private: {x}", "WARN")
        if not _row:
            try:                                                 # PATCH1 B4 (E4): never only a WARN - ONE alarm (pipeline_stop: its mail and push go even when the Sheet cannot be written)
                again = (" It will not be uploaded again: the upload ledger knows it." if S("ANTI_MYTH_ON", bool) else
                         " The upload ledger is off (ANTI_MYTH_ON is FALSE): a retry of this slot can upload it a second time.")
                NT.send("pipeline_stop", f"{title or ep} was uploaded as {vid} but its row could not be written. " + ("It is private on YouTube now." if off else
                        "YouTube did NOT accept the change to private - it can go public on its slot: set it to Private in YouTube Studio.") + again,
                        tier="now", urgent=True, episode=ep, dedupe_key=f"norow|{ep}")
            except Exception as x: log(f"{ep}: the alarm for {vid} (uploaded, no row) was not sent: {scrub(x)[:160]}", "ERROR", ep)
        raise
    try:                                                         # v11 (K155): the brain's features + a logged forecast for this video
        from whatifs import brain as BRN, scenes as SCN
        hk = (hook_rec or {}).get("archetype") or (pkg.get("hook_shape") if isinstance(pkg, dict) else "") or "unknown"
        BRN.tag(ep, "long", title=title, premise=room["spine"].get("premise", ""), hook=hk, sec=vo.duration, lead=((d.get("show_plan") or {}).get("lead") or ""),
                drives=d.get("drives") or None, origin="owner_idea" if d.get("owner_brief") else "ai", yt_id=vid, arm={"playbook": d.get("playbook") or {}, "format": d.get("format") or ""} | SCN.feature(d, {m_["i"] for m_ in getattr(job, "segmeta", []) if m_.get("drawn")}))      # v12: the video's experiment arms are in its features (the Execution Engine verifies an arm there); V2b: its format is an arm (DESIGN QUESTION 17)
        BRN.forecast(ep, "long", hook=hk)
    except Exception as e: log(f"brain tag skipped: {scrub(e)}", "WARN", ep)
    try:
        PUB.yt_thumbnail(vid, thumb); PUB.yt_captions(vid, srt); PUB.yt_playlist(vid, _playlist(d.get("family") or d["ptype"]))
        from whatifs import dash as _DS; _DS.put_thumb(ep, thumb)      # finish-7dec 19: the chosen thumbnail on his Recent row (one KV write; never raises)
        rel = {"title": title, "pinned": pkg.get("pinned_comment", "") + (f"\n\nWatch next: {nxt['title']} {nxt['url']}" if nxt else ""),
               "title_b": _title_b(pkg, title), "thumb_b": os.path.basename(thumb_b) if thumb_b else ""}
        json.dump(rel, open(os.path.join(out, "release.json"), "w"))
        from whatifs import show as SHOW
        if SHOW.on() and S("AUDIO_DROPS_ON", bool):               # v9: the clip-bait audio drop (Instagram original audio; filed, never posted by itself)
            try:
                from whatifs import showfx as SFX
                dp = SFX.audio_drop(master, units, out, ep)
                if dp:
                    PUB.drive_upload(dp, os.path.basename(dp)); log(f"audio drop filed: {os.path.basename(dp)}", episode=ep)
            except Exception as e: log(f"audio drop skipped: {e}", "WARN", ep)
        if SHOW.leads_on() and S("PROVENANCE_ON", bool):          # v9: provenance record (every format: v12 V2a) for policy appeals (no personal data)
            try:
                from whatifs import craft as _CR
                prov = {"episode_id": ep, "made": iso(), "show_plan": d.get("show_plan"), "premise_source": (room.get("spine") or {}).get("premise_source") if isinstance(room, dict) else "",
                        "bible_hash": hashlib.sha256(json.dumps(room.get("bible") if isinstance(room, dict) else {}, sort_keys=True, default=str).encode()).hexdigest()[:16],
                        "owner_decisions": [r for r in store().rows("Packaging_Tests") if r.get("episode_id") == ep and r.get("picked_by") == "owner"],
                        "sheet_approvals": [r.get("approved_at") for r in store().rows("Character_Sheets") if r.get("status") == "LOCKED"][:30],
                        "craft_notebook": (_CR.notebook() or "")[:3000], "ai_label": True}
                pp = os.path.join(out, f"{ep}_provenance.json"); json.dump(prov, open(pp, "w"), default=str, indent=1); PUB.drive_upload(pp, os.path.basename(pp))
            except Exception as e: log(f"provenance record skipped: {e}", "WARN", ep)
        if SHOW.leads_on():                                      # v9: 3 packaging pairs (owner pick + rotation) + the Experiments row - in EVERY format (v12 V2a); the Season row and the Case Files slides are the trial's
            try:
                from whatifs import packaging as PK, community as CM
                vs = PK.variants(dict(pkg, title=title, title_b=rel["title_b"]), room.get("spine") if isinstance(room, dict) else {}, episode=ep)
                thumbs = {"A": thumb}
                if thumb_b: thumbs["B"] = thumb_b
                for k_, p_ in list(thumbs.items()):
                    try: thumbs[k_] = "drive:" + (kept_ids.get(k_) or PUB.drive_upload(p_, f"{ep}_thumb_{k_}.jpg")[0])      # D3: the files kept at the finish, never a second copy
                    except Exception: thumbs[k_] = ""
                PK.record(ep, vid, vs, thumbs)
                if len(vs) > 1 and S("PKG_ROTATE_ON", bool): st.update("Episodes", "episode_id", ep, {"pkg_check": "v9 rotation test"})      # the v8.5 rescue stands aside
                sp_ = room.get("spine", {}) if isinstance(room, dict) else {}
                if SHOW.on(): CM.season_row(ep, d.get("show_plan") or {})
                CM.experiment_row(ep, dict(d, hook_shape=pkg.get("hook_shape", "")), sp_, "A", slot_iso)
            except Exception as e: log(f"packaging / season rows skipped: {e}", "WARN", ep)
            try:                                                   # v10.1 (K149): Instagram 'Case Files' slides, posted when the long video goes live
                from whatifs import carousel as CAR
                if SHOW.on(): CAR.prepare(ep, d.get("show_plan") or {}, title)
            except Exception as e: log(f"carousel prepare skipped: {e}", "WARN", ep)
        assets = _persist(out, ep); assets.update(_archive(out, ep, master, srt)); assets.update(_review_files(out, ep))
        cur = next((r for r in st.rows("Episodes") if r["episode_id"] == ep), {}); old = CK._assets_of(cur)
        deg = take_degraded() if S("DEGRADED_NOTE_ON", bool) else []
        st.update("Episodes", "episode_id", ep, {"title": title, "yt_id": vid, "status": "SCHEDULED", "release_tag": ep, "assets": dict({k: v for k, v in old.items() if k.startswith("_ckpt")}, **assets), "updated": iso(),
                                               "teacup_json": json.dumps(getattr(getattr(job, "show_overlay", None), "cups", None) or []),
                                               "shots_json": json.dumps([{"t": round(float(units[i]["start"]), 1), "type": s_.get("type")} for i, s_ in enumerate(shots) if i < len(units)])[:20000] if isinstance(shots, list) else "",
                                               "cost_inr": round(_ep_cost(ep), 1), "notes": CK.set_attempts(("degraded: " + "; ".join(deg))[:300] if deg else "", CK.attempts(cur))})
    except Exception as e:
        try: PUB.yt_set_privacy(vid, "private")          # uploaded but not finished: keep it private so a half-packaged video never publishes on its own
        except Exception as x: log(f"could not make {vid} private: {x}", "WARN")
        raise
    CK.clear(ep)
    from whatifs.models import write_ai_summary
    write_ai_summary(ep)                                          # v8.11: measured vs estimated AI spend for this video (Cost_Log + Cache_Stats)
    from whatifs import costguard as CG
    try:                                                          # v12 V2d: what this video really paid for pictures and clips against the lines of its estimate (one summary row in Cost_Log)
        from whatifs import opening as _OP
        _kind = ("ladder" if _OP.source(d)[0] == "short" else "long") if d.get("ladder") else "long"
        CG.reconcile(ep, CG.lines(_kind, flat=FL.is_flat(d), kling=d.get("kling"), stills=d.get("stills"), living=d.get("living"), living_s=d.get("living_s")), _kind)
    except Exception as e: log(f"cost lines not reconciled: {scrub(e)[:120]}", "WARN", ep)
    CG.ladder_mail(ep)                                            # v9: one email if the AI-side overrun ladder was used
    try:
        k = CG.kids_check(vid, ep)                                # v9: YouTube's own made-for-kids value (email at once if TRUE)
        if k is not None: st.update("Episodes", "episode_id", ep, {"kids_check": f"{iso()} {k}"})
    except Exception as e: log(f"made-for-kids check skipped: {e}", "WARN", ep)
    try:                                                          # AF-L2 (audit ruling 1b step 3): bookkeeping never fails a finished, uploaded video
        if d.get("cast"):                                         # v8.10: the Cast tab's last_used column (the draw itself reads the episode history)
            from whatifs import cast as CAST
            CAST.mark_used(d["cast"])
        nt = d.get("next_tease") or {}
        if nt.get("premise") and S("NEXT_TEASE_ON", bool):      # v8.9: only a video that is really going out sets the promise the next episode keeps
            set_setting("NEXT_PREMISE", json.dumps(dict({k: nt.get(k, "") for k in ("premise", "headline", "family", "ptype")}, set_at=iso()), ensure_ascii=False)[:600])
        log(f"SCHEDULED {vid} for {slot_iso}: {title}", public=f"SCHEDULED {vid} for {slot_iso}")
        if not S("PILOT_DONE", bool): set_setting("PILOT_DONE", "TRUE"); log("pilot episode made")
    except Exception as e: log(f"bookkeeping after the upload not written (the video is kept, the review gate is still asked): {scrub(e)[:160]}", "WARN", ep)
    try:
        if _pair: NT.mail("scheduled", "Video uploaded and held", f"<p>{_held_words(d, title, slot_iso)}</p><p>{_review_note(hook_rec, cut_map)}</p>", level="info", episode=ep, dedupe_key=f"scheduled|{ep}")      # v12 V4b step 6a (memo 996, R23 (1)): no time on YouTube - never "Goes live"; the kind, the key and the review note do not move
        elif rev: NT.mail("scheduled", "Video uploaded and held", f"<p>{title}<br>Uploaded private with no publish time: it waits for your review. Its slot is {CON._ist(slot_iso)}.</p><p>{_review_note(hook_rec, cut_map)}</p>", level="info", episode=ep, dedupe_key=f"scheduled|{ep}")      # AF-L2: a reviewed video holds no time on YouTube - never "Goes live"
        elif S("TWO_SCREENS_ON", bool): NT.mail("scheduled", "Video scheduled", f"<p>{title}<br>Goes live {CON._ist(slot_iso)}. To stop it, tap Take it down.</p>"      # FACE2 T4: India time; the answer
                 f"<p>{_review_note(hook_rec, cut_map)}</p>", level="info", buttons=[("Take it down", f"UNPOST {ep}")], episode=ep, dedupe_key=f"scheduled|{ep}")      # button that exists (contract.unpost), never "type KILL"
        else: NT.mail("scheduled", "Video scheduled", f"<p>{title}<br>Goes live {NT.his_time(slot_iso)}. To stop it, type KILL in the Episodes tab, kill column.</p>"      # TWO_SCREENS_ON FALSE: e-mail only, no button - the call of before, word for word
                 f"<p>{_review_note(hook_rec, cut_map)}</p>", level="info", episode=ep, dedupe_key=f"scheduled|{ep}")
    except Exception as e:                                       # FINISHED BY FABLE (CA2-2, R1-90 (1)): the message never raises past the review gate below (R22 (10)'s form)
        if not S("TWO_SCREENS_ON", bool): raise                  # the older path: as today
        log(f"the 'scheduled' message was not sent - the review gate is still asked: {scrub(e)[:120]}", "WARN", ep)
    try:                                                         # v10.2: the first CREATIVE_REVIEW_FIRST_N videos stay private until the owner taps Approve
        cr = cctx.get("critique") or {}
        summ_ = (f"'{title}'. Self-review: " + ", ".join(f"{k} {cr.get(k)}" for k in CON.CRIT_KEYS if k in cr) +
                 f". {cr.get('notes', '')} Checks: {sum(1 for r in g['rows'] if r['status'] != 'FAIL')}/{len(g['rows'])} pass.")
        if rev:                                                   # AF-L2 (audit ruling 1b step 2): the answer read before the upload, never a second read | v12 V4b step 6a (memo 995): EVERY PAIR VIDEO TAKES THE REVIEW ROAD, whatever CREATIVE_REVIEW_FIRST_N says
            if FL.is_flat(d): CON.await_approval(ep, vid, slot_iso, _sg, kind=LD.CARD)      # LONG_RULING 2.3: his card in plain words, beside a hit; his silence holds it
            else: CON.await_approval(ep, vid, slot_iso, _sg + FLOOR.report_line(cctx.get("floor")) + summ_,
                               **({"default": CON.STRANGER_DROP, "expires_h": S("CREATIVE_REVIEW_WAIT_H", float)} if _sg else {}))      # K11b: no line on it promises his silence posts it; REVIEW1 B2 (i): on his silence it is dropped, never private for ever
        elif FLOOR.report_line(cctx.get("floor")):                # audit F10, the report state: a film the unmeasured jury refused goes to his eye with the clock, as a void does
            CON.await_approval(ep, vid, slot_iso, FLOOR.report_line(cctx.get("floor")) + summ_, kind="floor_eye", default="goes public by itself", expires_h=FLOOR.eye_hours(slot_iso))
        elif FLOOR.on() and (cctx.get("floor") or {}).get("status") not in ("pass", "fail"):      # v12 V1c: the floor could not judge it - his eye, with a clock (silence = it goes public)
            CON.await_approval(ep, vid, slot_iso, "The first-time-viewer check could not judge this one (" + str((cctx.get("floor") or {}).get("why") or "not judged") + "). " + summ_,
                               kind="floor_eye", default="goes public by itself", expires_h=FLOOR.eye_hours(slot_iso))
    except Exception as e:                                       # AF-L2 (audit ruling 1b step 2): the gate fails CLOSED - private, AWAITING_APPROVAL, his alarm; never only a WARN
        log(f"review gate failed - the video is kept private for his review: {scrub(e)}", "WARN", ep)
        _kept_private(st, ep, vid, title, f"its review card could not be sent ({scrub(e)[:120]})", status="AWAITING_APPROVAL")
    return {"ok": True, "episode": ep, "yt": vid, "master": master, "thumb": thumb, "title": title, "qc_fixes": notes}

def _kept_private(st, ep, vid, title, why, status=None):
    """AF-L2 (audit ruling 1b steps 2 and 4): an uploaded long video something failed after - YouTube is asked to make it private, the row's status is
    written when one is given, and he gets ONE alarm (contract_hold, as contract.py's unscheduled alarm) with Approve / Keep it private. Never raises."""
    try: off = PUB.yt_set_privacy(vid, "private") is not False
    except Exception as x: off = False; log(f"could not make {vid} private: {scrub(x)[:120]}", "WARN", ep)
    if status:
        try: st.update("Episodes", "episode_id", ep, {"status": status, "updated": iso()})
        except Exception as x: log(f"{ep}: status {status} not written: {scrub(x)[:120]}", "WARN", ep)
    try:
        head = (f"{title or ep} is uploaded and kept private, not made again: {why}." if off else
                f"{title or ep} is uploaded and YouTube did NOT accept the change to private - it can go public on its slot: {why}. Set it to Private in YouTube Studio.")
        NT.send("contract_hold", head + f" Watch it: https://studio.youtube.com/video/{vid}/edit", [("Approve", f"APPROVE {ep}"), ("Keep it private", f"HOLDREVIEW {ep}")],
                tier="now", urgent=True, episode=ep, dedupe_key=f"kept_private|{ep}")
    except Exception as x: log(f"{ep}: the kept-private alarm was not sent: {scrub(x)[:120]}", "WARN", ep)

def tidy_pkg(pkg):
    """v8.6: code-checked packaging (idempotent, also applied to plans saved by older versions): titles re-ordered so a clean one (30-60 characters,
    not shouting, not repeating the thumbnail words) comes first and a clean runner-up second; thumbnail texts cut to THUMB_MAX_WORDS words."""
    pkg = dict(pkg or {})
    for k in ("thumb_text", "thumb_text_b"):
        if pkg.get(k): pkg[k] = GR.thumb_words(pkg[k])
    titles = [t for t in (pkg.get("titles") or []) if str(t or "").strip()]
    if titles:
        best, runner = GR.choose_titles(titles, pkg.get("thumb_text", ""))
        rest = [t for t in titles if str(t).strip().lower() not in (best.lower(), runner.lower())]
        pkg["titles"] = [best] + ([runner] if runner else []) + rest
    return pkg

def _title_b(pkg, title):
    """v8.5: the Packager's runner-up title (its list is best-first), if it differs from the one used."""
    for t in (pkg.get("titles") or [])[1:]:
        t = str(t or "").strip()
        if t and t.lower() != str(title).strip().lower(): return t
    return ""

def _thumb_b(pkg, room, out, ep, fix):
    """v8.5: the B thumbnail (one premium image, about Rs 8). It must be a DIFFERENT idea, not a re-roll (v12 V1c: in one story it is another look at the SAME scene - story.align); any failure just means no rescue for this video."""
    if not S("PKG_RESCUE_ON", bool): return ""
    p = os.path.join(out, "thumb_b.jpg")
    if fix and os.path.exists(p): return p
    prompt, text = str(pkg.get("thumb_prompt_b") or "").strip(), str(pkg.get("thumb_text_b") or "").strip()
    if not prompt: return ""
    try:
        import shutil
        b_dir = os.path.join(out, "_b"); txt = text or pkg.get("thumb_text", "")
        up_b, _, phone = ART.thumbnail(prompt, txt, b_dir, ep, side="right", seed=ep + "B")      # v12 V2d: the same picture (its seed), booked to THIS video
        ok, info = QC.check_thumb(up_b, phone)
        if not ok:                                   # v8.6: the B thumbnail passes the same phone-size check as the main one (free redraws), or is not used
            for boost in (1, 2):
                up_b, _, phone = ART.recompose(b_dir, txt, boost, side="right"); ok, info = QC.check_thumb(up_b, phone)
                if ok: break
        if not ok:                                   # JOIN5: as the main thumbnail (produce): new B key art ONCE, booked to this video (media.still's image_premium row), never a loop
            log(f"B thumbnail still weak {info}, making new key art once", "WARN")
            up_b, _, phone = ART.thumbnail(prompt + ", higher contrast, brighter subject", txt, b_dir, ep, side="right", seed=ep + "Bb"); ok, info = QC.check_thumb(up_b, phone)
            for boost in (1, 2):                     # JOIN5: the same two free redraws, now of the RE-MADE picture (ART.thumbnail rewrote b_dir/thumb_raw.jpg, which recompose redraws)
                if ok: break
                up_b, _, phone = ART.recompose(b_dir, txt, boost, side="right"); ok, info = QC.check_thumb(up_b, phone)
        if not ok: log(f"B thumbnail failed the phone-size check {info} - no rescue package for this video", "WARN"); return ""
        shutil.copyfile(up_b, p); return p          # the upload-sized copy (YouTube's 2 MB thumbnail limit)
    except Exception as e: log(f"B thumbnail skipped: {e}", "WARN"); return ""

def _fix_link(ep):
    from urllib.parse import quote
    repo = env("GH_REPO")
    if not repo: return ""
    return f"https://github.com/{repo}/issues/new?title={quote('FIX ' + ep)}&body={quote('Click Submit new issue. A robot fixes the held video and schedules it.')}"

def _hold(st, ep, out, chk, notes, fix, mail=True):
    """Final QC still failing: nothing is uploaded. The re-render bundle is saved to Drive, you get ONE email with a fix link, and with no act of yours it closes by itself after its slot.
    v12 V1c: mail=False (a film held by the judged floor alone: its own card is the one message - a 'one click to fix' would be false there)."""
    CK.save(out, ep, "hold")
    probs = "; ".join(f"{p['code']}: {p['detail']}" for p in chk["problems"])[:380]
    st.update("Episodes", "episode_id", ep, {"status": "HOLD_QC", "notes": CK.set_attempts("QC hold: " + probs, 1), "updated": iso()})
    if not mail: return {"ok": False, "held": True, "episode": ep, "problems": [p["code"] for p in chk["problems"]]}
    link = _fix_link(ep)
    items = "".join(f"<li><b>{p['code']}</b>: {p['detail']}</li>" for p in chk["problems"]) + "".join(f"<li>{NT.plain_notes('degraded: ' + x)}</li>" for x in take_degraded())      # the join: plain words
    act = (f"<p><a href='{link}'>Click here, then press the green <b>Submit new issue</b> button</a>. A robot repairs the video "
           "(re-makes failed pictures within a Rs " + str(int(S('FIX_MAX_PAID_INR', float))) + " limit), checks it again, and schedules it only if it passes.</p>") if link else \
          "<p>Open GitHub, Actions, 'Fix held video', and run it with this episode id.</p>"
    NT.mail("contract_hold", "Video held: the final check failed (one click to fix)" if not fix else "Fix attempt failed: video still held", screens=False, html=
              f"<p>Episode <b>{ep}</b> was NOT uploaded.</p><ul>{items}</ul><p>Already tried automatically: {', '.join(notes) or 'nothing applied'}.</p>{act}"
              "<p>To drop this video instead, tap Drop it on its card. " + ("New videos wait while this video is held." if S("HOLD_BLOCK_AFTER", int) == 1
              else "New videos go ahead meanwhile.") + " If you do nothing, it is closed by itself after its time has passed: not posted, and its place is made again.</p>")      # the join (FACE2 T4): a button, never a typed KILL; T19 (job 26, F59): the true words (manage.py:659)
    return {"ok": False, "held": True, "episode": ep, "problems": [p["code"] for p in chk["problems"]]}

def _fix_slot(slot_iso):
    """Keep the original slot if it is still ahead; else the next free slot."""
    from whatifs.core import parse_iso
    from whatifs import manage as MG
    t = parse_iso(slot_iso)
    if t and t > now_utc() + dt.timedelta(minutes=50): return slot_iso
    taken = {e.get("slot_et") for e in store().rows("Episodes") if e.get("status") in ("SCHEDULED", "LIVE1", "LIVE", "HELD")}
    return next((s.strftime("%Y-%m-%dT%H:%M:%SZ") for s in MG.next_slots(12, now_utc() + dt.timedelta(minutes=50)) if s.strftime("%Y-%m-%dT%H:%M:%SZ") not in taken), slot_iso)

def fix_held(ep):
    """The one-click fix (GitHub issue 'FIX <episode>'): restore the held video's bundle, repair, re-check, upload only if it now passes."""
    st = store(); row = next((e for e in st.rows("Episodes") if e["episode_id"] == ep), None)
    if not row or row.get("status") != "HOLD_QC": raise RuntimeError(f"{ep} is not a held video (status: {row.get('status') if row else 'unknown'})")
    return produce(row.get("slot_et"), episode_id=ep, fix=True)

def _save_hook_final(rec, out):
    try: json.dump(rec, open(os.path.join(out, "hooks.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    except Exception as e: log(f"could not update hooks.json: {scrub(e)}", "WARN")

def _review_note(hook_rec, cut_map):
    """One plain sentence for the owner: what to look at before the slot. Counts only; no hook text or topic in the email log."""
    bits = []
    if hook_rec and hook_rec.get("candidates"):
        n = len(hook_rec['candidates']); bits.append(f"Its opening line was picked from {n} scored openings." if hook_rec.get("status") == "applied" else f"Its opening line is the one first written ({n} other openings were scored).")      # REVIEW1 A8: never a tab name or a status word
    if cut_map:
        s = cut_map["summary"]; bits.append(f"Cut map ({cut_map['method']}{', estimate' if cut_map.get('estimate') else ''}): {s['trim_suggested']} suggested trim(s), {s['review_only']} review-only, in the Cut_Map tab. Nothing was cut automatically.")
    return " ".join(bits) or "No hook or cut-map report was produced for this episode."

def _review_files(out, ep):
    """Private Drive copies of the per-episode review reports (hooks, cut map). Keys start with '_' so the release step does not download them."""
    if FAKE or not S("REVIEW_TO_DRIVE", bool): return {}
    ids = {}
    for f in ("hooks.json", "cutmap.json", "cutmap.md", "table_read.json"):
        p = os.path.join(out, f)
        if os.path.exists(p):
            try: ids["_review_" + f] = PUB.drive_upload(p, f"{ep}_{f}", public=False)[0]
            except Exception as e: log(f"review upload failed for {f}: {e}", "WARN")
    return ids

def _strip_beats(script):
    """(clean, marks, beats): the script without its '##' headings (never spoken), where each heading stood (counted in lines, for the chapters) and - v12
    V2b - the beat of every line of `clean` (inside.line_beats: the one convention for the whole batch), which the voice hands to every unit."""
    lines, marks = [], []
    for raw in script.splitlines():
        if raw.strip().startswith("##"):
            marks.append(len([l for l in lines if l.strip() and not l.strip().startswith("[pause")])); continue
        lines.append(raw)
    clean = "\n".join(lines)
    from whatifs.org import inside as INS
    clean_, beats = INS.line_beats(script)
    return clean, marks, beats

def _description(desc, chs, room, ep="", nxt=None, credits="", maker=""):
    chapters = "\n".join(f"{t} {n}" for t, n in chs) if len(chs) >= 3 else ""
    if "Chapters" in desc: body = desc.replace("Chapters", "Chapters\n" + chapters if chapters else "")
    else: body = desc + (("\n\nChapters\n" + chapters) if chapters else "")      # v8.3: chapters are added even if the packager forgot the word 'Chapters'
    if nxt:                                                  # v8.7: right after the hook paragraph, where it is seen without 'more'
        parts = body.split("\n\n", 1); body = parts[0] + f"\n\nWatch next: {nxt['title']} {nxt['url']}" + ("\n\n" + parts[1] if len(parts) > 1 else "")
    foot = ""
    if S("CTA_ON", bool) and S("CTA_DESC_ON", bool):
        try:
            link = ""
            try: link = f"https://www.youtube.com/channel/{PUB.yt_channel().get('id')}?sub_confirmation=1" if not FAKE else ""
            except Exception: link = ""
            foot = CTA.description_footer(ep or room.get("spine", {}).get("premise", ""), link)
        except Exception as e: log(f"description footer skipped: {scrub(e)}", "WARN")
    aff = ""
    try:
        from whatifs.hours import affiliate_block                  # v10 G7 (decision 7): one topic-matched link + disclosure, only when the owner added links
        aff = affiliate_block(room.get("spine", {}).get("premise", "") + " " + str(ep))
    except Exception as e: log(f"affiliate block skipped: {scrub(e)}", "WARN")
    nl = str(S("NEWSLETTER_URL") or "").strip()
    news = f"Case Files newsletter (the sources behind every verdict): {nl}" if nl.startswith("https://") else ""      # v10.1: owned audience
    from whatifs import maker as MAKER                      # v12 V1c: his line, as he typed it, after the credits and before the fixed last sentence
    return body + (("\n\n" + aff) if aff else "") + (("\n\n" + news) if news else "") + (("\n\n" + foot) if foot else "") + (("\n\n" + credits) if credits else "") \
        + (("\n\n" + MAKER.paragraph(maker)) if maker else "") + "\n\nThis video uses AI-assisted visuals and narration over an original script. Science is simplified for storytelling."

def _playlist(ptype):
    from whatifs.data import FAMILY_PLAYLIST
    if ptype in FAMILY_PLAYLIST: return FAMILY_PLAYLIST[ptype]
    return {"cosmic": "What If: Space", "body": "What If: Your Body", "collective": "What If: Everyone On Earth"}.get(ptype, "What If")

def _mark_premise(premise, ep):
    st = store()
    for r in st.rows("Premises"):
        if r["premise"].lower() == premise.lower():
            st.update("Premises", "premise_id", r["premise_id"], {"status": "USED", "episode_id": ep, "used_at": iso()}); return
    st.append("Premises", [{"premise_id": "N" + ep, "grid": "N", "premise": premise, "status": "USED", "episode_id": ep, "used_at": iso()}])
    st.append("Banned", [{"phrase": premise.lower()[:80], "reason": "already made"}])

def _ep_cost(ep):
    from whatifs.core import flush_costs
    flush_costs()      # CR-B7 1: core.cost holds up to 5 rows or 45 s in its buffer - the sum is read after they are on the Sheet
    t = 0.0
    for r in store().rows("Cost_Log"):
        if r.get("episode_id") == ep:
            try: t += float(r["inr"])
            except Exception: pass
    return t

def _archive(out, ep, master, srt_path):
    """DRIVE_ARCHIVE: copy the finished master + captions to your private Drive; keep only the newest DRIVE_ARCHIVE_KEEP masters."""
    if FAKE or not S("DRIVE_ARCHIVE", bool): return {}
    ids = {}
    for key, path in (("_master.mp4", master), ("_captions.srt", srt_path)):
        try: ids[key] = PUB.drive_upload(path, f"{ep}{key}", public=False)[0]
        except Exception as e: log(f"archive failed for {key}: {e}", "WARN")
    try:
        keep = S("DRIVE_ARCHIVE_KEEP", int); st = store()
        old = [e for e in st.rows("Episodes") if e.get("episode_id") != ep and "_master.mp4" in str(e.get("assets", ""))]
        for e in old[:max(0, len(old) - max(0, keep - 1))]:
            a = json.loads(e.get("assets") or "{}"); fid = a.pop("_master.mp4", None)
            if fid: PUB.drive_delete(fid); st.update("Episodes", "episode_id", e["episode_id"], {"assets": a})
    except Exception as e: log(f"archive clean-up skipped: {e}", "WARN")
    return ids

def _persist(out, ep):
    """Keep the runner-up thumbnail and the release info in YOUR PRIVATE Google Drive until release (never public before launch)."""
    if FAKE: return {}
    ids = {}
    for f in sorted(os.listdir(out)):
        if re.match(r"(thumb_b\.jpg|release\.json)$", f):
            try: ids[f] = PUB.drive_upload(os.path.join(out, f), f"{ep}_{f}", public=False)[0]
            except Exception as e: log(f"drive save failed for {f}: {e}", "WARN")
    return ids


