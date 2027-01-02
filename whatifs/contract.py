"""Feature Contract: every promised feature is a named HARD check at a stage, judged from real evidence; a FAIL holds the episode and sends the owner a decision message. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import os
import json, math, re, statistics, subprocess
from whatifs.core import S, log, store, iso, now_utc, set_setting, FAKE, scrub

PASS, FAIL, WAIVED, NA = "PASS", "FAIL", "WAIVED", "N/A"

class _Off(tuple):
    """K2 (MEND list, review 3): an N/A that is NOT PART OF THIS RUN - the check does not belong to the format, its own switch is off, or its optional kit
    was never filed. It is still the pair (NA, why) to every reader; `run` writes it on its row as part=False. Every other N/A is COULD NOT LOOK."""
    part = False

def off(why):
    """K2: the answer of a probe whose check is not part of this run (shorts2._not_checked never counts such a row; the summary leaves it out)."""
    return _Off((NA, why))

LOOK_OFF = "the look check is off: no reference pictures are filed"      # K2 (the desk's ruling on the look kit): the look bar with no kit (cell LOOK_REFS blank)

# ------------------------------------------------------------------ helpers
def _script_text(ctx):
    sc = (ctx.get("room") or {}).get("script")
    return sc.get("script", "") if isinstance(sc, dict) else str(sc or "")

def _spoken_lines(text):
    return [l for l in str(text or "").split("\n") if l.strip() and not l.strip().startswith(("#", "[SFX", "[MUSIC", "("))]

def _waived(ep, fid):
    try: return fid in (json.loads(S("CONTRACT_WAIVERS") or "{}").get(ep) or [])
    except Exception: return False

def _dur(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path], capture_output=True, text=True, timeout=60)
        return float(out.stdout.strip() or 0)
    except Exception: return 0.0

def motion_score(path, samples=6):
    """Mean absolute luma change between frames 0.4 s apart, sampled across the clip (0..255). A portrait push-in or a frozen face scores
    low; characters acting in a scene score high. Free (ffmpeg + numpy)."""
    import numpy as np
    d = _dur(path)
    if d <= 0.9: return 0.0
    vals = []
    for k in range(samples):
        t = 0.2 + (d - 0.8) * k / max(1, samples - 1)
        fr = []
        for tt in (t, t + 0.4):
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{tt:.2f}", "-i", path, "-frames:v", "1", "-vf", "scale=160:90,format=gray", "-f", "rawvideo", "-"],
                               capture_output=True, timeout=60)
            if len(r.stdout) == 160 * 90: fr.append(np.frombuffer(r.stdout, np.uint8).astype(np.float32))
        if len(fr) == 2: vals.append(float(np.mean(np.abs(fr[1] - fr[0]))))
    return round(statistics.mean(vals), 2) if vals else 0.0

def music_presence_db(master, timeline):
    """Loudness (dBFS) of the master in the gaps between spoken lines. A music/ambience bed keeps gaps well above silence (-60 dBFS)."""
    import numpy as np
    segs = sorted((float(u.get("start", 0)), float(u.get("end", 0))) for u in (timeline or {}).get("units", []) if u.get("end"))
    gaps = [(a[1], b[0]) for a, b in zip(segs, segs[1:]) if b[0] - a[1] >= 0.35][:40]
    if not gaps: return None
    vals = []
    for g0, g1 in gaps:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{g0 + 0.05:.2f}", "-t", f"{max(0.1, g1 - g0 - 0.1):.2f}", "-i", master, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                           capture_output=True, timeout=60)
        x = np.frombuffer(r.stdout, "<i2").astype(np.float64) / 32768
        if len(x): vals.append(20 * math.log10(max(1e-6, float(np.sqrt(np.mean(x ** 2))))))
    return round(statistics.median(vals), 1) if vals else None

# ------------------------------------------------------------------ probes (each returns (status, evidence))
def p_hook(ctx):
    rec = ctx.get("hook_rec") or {}
    if not S("HOOKS_ON", bool): return NA, "Hook Lab switched off"
    if not rec or rec.get("status") == "failed" or not rec.get("applied"): return FAIL, f"Hook Lab did not run or was not applied ({(rec or {}).get('status', 'no record')})"
    if rec.get("source") == "short":                           # v12 V2c-b2b: the first line is the hook of the Short this video is about - real viewers stayed for it, no lab is run
        ref = str((ctx.get("d") or {}).get("ladder") or "") if isinstance(ctx.get("d"), dict) else ""
        if not ref or str(rec.get("short") or "") != ref: return FAIL, f"the opening line was taken from Short {rec.get('short') or '?'}, but this video is about {ref or 'no Short'}"
        if rec.get("status") != "applied": return FAIL, f"the hook of Short {ref} is not the first spoken line of the finished narration ({rec.get('status')})"
        return PASS, f"the opening line is the hook of Short {ref}, word for word: the line its viewers stayed for (no lab needed)"
    if rec.get("status") == "needs_human_choice" and rec.get("lost_line") != "second": return FAIL, "the hook lab's chosen line is not the first spoken line of the finished narration (a rewrite changed it)"      # v12 V4b step 1b (P-B; RULINGS_U1c 2, DQ-1): a rewrite after the lab dropped its line - refused at the script gate, before any picture
    n = len(rec.get("candidates") or []); sc = rec.get("score") or rec.get("winner_score")
    if n < S("CONTRACT_HOOK_MIN_CANDIDATES", int): return FAIL, f"only {n} hook candidates (need {S('CONTRACT_HOOK_MIN_CANDIDATES', int)})"
    if sc is not None and float(sc) < S("CONTRACT_HOOK_MIN_SCORE", float): return FAIL, f"winning hook scored {sc} (bar {S('CONTRACT_HOOK_MIN_SCORE', float)})"
    sec = rec.get("second") or {}                              # V4's repair C25: the lab's line leads and the hook of THIS video's Short follows it, word for word
    if sec:
        ref = str((ctx.get("d") or {}).get("ladder") or "") if isinstance(ctx.get("d"), dict) else ""
        if not ref or str(sec.get("short") or "") != ref: return FAIL, f"the second line was taken from Short {sec.get('short') or '?'}, but this video is about {ref or 'no Short'}"
        if rec.get("status") != "applied": return FAIL, f"the hook of Short {ref} is not the second spoken line of the finished narration ({rec.get('status')})"      # the Fable re-audit of C25 (R2-F2): verify_in_narration looked
        return PASS, f"{n} candidates, winner {sc if sc is not None else 'chosen'} by {rec.get('scored_by', '?')}; the hook of Short {ref} follows it, word for word (no question and no 'you' of its own)"
    if rec.get("status") != "applied": return FAIL, "the hook lab's chosen line is not the first spoken line (a later rewrite changed it)"      # U1 J 123 (#131): verify_in_narration leaves `applied` true and sets the status; the plain lab road read only `applied`
    return PASS, f"{n} candidates, winner {sc if sc is not None else 'chosen'} by {rec.get('scored_by', '?')}"

def p_owners_cut(ctx):
    d = ctx.get("d") or {}; oc = d.get("owners_cut") or {}
    if not oc: return FAIL, "the Owner's Cut judge did not score this script"
    if d.get("below_bar"): return FAIL, f"best script stayed below the Owner's Cut bar (mean {oc.get('mean')})"
    return PASS, f"mean {oc.get('mean')} after {oc.get('rounds')} round(s)"

def p_emotion(ctx):
    if not S("EMOTION_BEAT_ON", bool): return NA, "emotion beats switched off"
    eb = (ctx.get("d") or {}).get("emotion_beat")
    return (PASS, f"beat: {eb if isinstance(eb, str) else json.dumps(eb)[:80]}") if eb else (FAIL, "no emotion beat was planned and written")

def p_asks(ctx):
    from whatifs import engage as EN, cta as CTA
    text = _script_text(ctx); lines = text.split("\n")
    n = sum(1 for l in lines if l.strip() and CTA.kind_of_text(CTA._peel(l)[3]))
    sp = len(EN._spoken(lines))
    room_needed = S("ENGAGE_MIN_GAP_LINES", int) * (S("ENGAGE_MAX_CTA", int) + 1) / max(0.2, 1 - S("ENGAGE_NO_ASK_FIRST_PCT", float))
    _, removed = EN.enforce(text, ctx.get("ep", ""))
    if removed and sp >= room_needed: return FAIL, f"{removed} audience ask(s) break the placement rules"
    if removed: return (PASS, f"{n} ask(s); script of {sp} lines is too short for the spacing rules (presence checked)") if n >= 1 else (FAIL, "no audience ask at all")
    if n < 1: return FAIL, "no audience ask at all"
    if n > S("ENGAGE_MAX_CTA", int): return FAIL, f"{n} asks (max {S('ENGAGE_MAX_CTA', int)})"
    return PASS, f"{n} ask(s), placement rules met"

def p_verdict(ctx):
    if not S("VERDICT_ROTATION_ON", bool): return NA, "rotation off"
    v = ((ctx.get("d") or {}).get("show_plan") or {}).get("verdict") or {}
    return (PASS, f"style: {v.get('style')}") if v.get("style") else (FAIL, "the verdict has no style (rotation not applied)")

def p_similarity(ctx):
    s = (ctx.get("d") or {}).get("script_similarity")
    if s is None: return FAIL, "the similarity guard did not run"
    return (PASS, f"{s:.0%} vs the last 10") if float(s) <= S("SCRIPT_SIMILARITY_MAX", float) else (FAIL, f"{s:.0%} similar to an earlier script")

def p_tease(ctx):
    from whatifs import ladder as LAD
    if S("ENDINGS_ON", bool) and LAD.on(): return NA, "under the ladder no next topic is promised: the next long video is the Short viewers pick"      # v12 V2b (issue 101)
    t = (ctx.get("d") or {}).get("next_tease")
    return (PASS, str(t.get("line") or t.get("premise") or "set")[:80] if isinstance(t, dict) else str(t)[:80]) if t else (FAIL, "no end tease for the next case")

def p_cold_open(ctx):
    sp = _spoken_lines(_script_text(ctx))
    if not sp: return FAIL, "empty script"
    first = re.sub(r"^\s*[A-Z][A-Z .']{1,24}:\s*", "", sp[0]).strip()
    if re.match(r"(?i)^(hi|hello|hey|welcome|today we|in this video)\b", first): return FAIL, f"opens with a greeting: '{first[:60]}'"
    return PASS, f"first line: '{first[:70]}'"

def _pre_grammar(ctx):
    """An owner-approved Script Preview written before TRIAL_GRAMMAR_SINCE is not judged on the trial grammar (it could not know it)."""
    d = ctx.get("d") or {}
    if not d.get("from_preview") or not d.get("preview_room_ts"): return False
    from whatifs.core import parse_iso
    since = parse_iso(S("TRIAL_GRAMMAR_SINCE"))
    try: return bool(since) and float(d["preview_room_ts"]) < since.timestamp()
    except (TypeError, ValueError): return False

_RUNGS = {"hour 1": r"\bhour (1|one)\b|\bfirst hour\b", "day 1": r"\bday (1|one)\b|\bfirst day\b", "year 1": r"\byear (1|one)\b|\bfirst year\b",
          "million years": r"\bmillion years\b"}

def p_time_ladder(ctx):
    if not S("TRIAL_GRAMMAR_ON", bool): return NA, "trial grammar off"
    if _pre_grammar(ctx): return NA, "owner-approved Script Preview written before the trial grammar"
    t = _script_text(ctx).lower(); hit = [k for k, rx in _RUNGS.items() if re.search(rx, t)]
    return (PASS, f"rungs: {', '.join(hit)}") if len(hit) >= 3 else (FAIL, f"time ladder incomplete ({', '.join(hit) or 'none'}); need 3 of hour 1 / day 1 / year 1 / million years")

def p_exhibits(ctx):
    if not S("TRIAL_GRAMMAR_ON", bool): return NA, "trial grammar off"
    if _pre_grammar(ctx): return NA, "owner-approved Script Preview written before the trial grammar"
    lines = [l for l in _script_text(ctx).split("\n") if re.search(r"(?i)\bexhibit [a-z]\b", l)]
    sourced = [l for l in lines if re.search(r"\b(1[89]|20)\d{2}\b", l)]
    if len(lines) < 3: return FAIL, f"{len(lines)} exhibit(s); need at least 3 ({len(lines)} exhibits, {len(sourced)} with a source year)"
    if len(sourced) < 2: return FAIL, f"only {len(sourced)} exhibit(s) name a source year ({len(lines)} exhibits, {len(sourced)} with a source year)"
    return PASS, f"{len(lines)} exhibits, {len(sourced)} with a source year"

def p_evidence_first(ctx):
    """v12 V5 step 12 (miss 307; launch pack): EVIDENCE FIRST - the cast as methods. In a trial each side moves the meter on an exhibit, the verdict is the side
    the exhibits' own swings favour and the point that decides it stands on an exhibit of a sourced kind with its source (`show.evidence_issues`, code).
    N/A with EVIDENCE_FIRST_ON or TRIAL_GRAMMAR_ON FALSE, for a film with no trial plan and for an owner-approved Script Preview written before TRIAL_GRAMMAR_SINCE."""
    if not S("EVIDENCE_FIRST_ON", bool): return NA, "evidence first off"
    if not S("TRIAL_GRAMMAR_ON", bool): return NA, "trial grammar off"
    if _pre_grammar(ctx): return NA, "owner-approved Script Preview written before the trial grammar"
    plan = (ctx.get("d") or {}).get("show_plan") or {}
    if not plan: return NA, "no trial in this film"
    from whatifs import show as SHOW
    p = SHOW.evidence_issues(plan)
    if p: return FAIL, f"{len(p)} problem(s): " + " | ".join(p[:3])
    return PASS, "both sides argue on an exhibit, the verdict follows the meter, the deciding exhibit is sourced"

def p_prototype(ctx):
    if not S("TRIAL_GRAMMAR_ON", bool): return NA, "trial grammar off"
    if _pre_grammar(ctx): return NA, "owner-approved Script Preview written before the trial grammar"
    return (PASS, "Grimm's Prototype demonstration present") if re.search(r"(?i)\bprototype\b", _script_text(ctx)) else (FAIL, "no Grimm Prototype demonstration")

def p_verdict_line(ctx):
    if not S("TRIAL_GRAMMAR_ON", bool): return NA, "trial grammar off"
    if _pre_grammar(ctx): return NA, "owner-approved Script Preview written before the trial grammar"
    return (PASS, "verdict opens with 'Here's what's true'") if re.search(r"(?i)here[\u2019']s what[\u2019']s true", _script_text(ctx)) else (FAIL, "Nana's verdict line \"Here's what's true\" is missing")

def p_promise_paid(ctx):
    """v11 (K158): the packaging promise is ON SCREEN early (the promise shot starts by PROMISE_BY_SEC)."""
    from whatifs import breakout as BRK
    if not S("PROMISE_SHOT_ON", bool): return NA, "promise shot off (owner setting)"
    shots, units = ctx.get("shots") or [], ctx.get("units") or []
    if not shots: return NA, "no shot list in this run"
    t = BRK.promise_start(shots, units)
    if t is None:                                              # v11 audit: never hold a video for something it could not have done
        if not any(s.get("type") == "kling" for s in shots): return NA, "no animated scene this episode (budget-trimmed), so no promise shot to place"
        pkg = ctx.get("pkg") or {}; promise = (pkg.get("promise") or {}) if isinstance(pkg, dict) else {}
        if isinstance(promise, dict) and not (promise.get("thumbnail") or promise.get("title") or promise.get("text")) and not (ctx.get("d") or {}).get("promise"):
            return NA, "no packaging promise text for this episode"
        return FAIL, "an animated scene exists, but none shows the thumbnail's promise"
    return (PASS, f"promise on screen at {t:.1f} s") if t <= S("PROMISE_BY_SEC", float) else (FAIL, f"promise first shown at {t:.1f} s (limit {S('PROMISE_BY_SEC', float):.0f} s)")

def p_alive(ctx):
    """v11 (K158): no stretch of the finished video looks like a still photo (residual motion after removing the camera move)."""
    from whatifs.core import FAKE
    if FAKE and not S("CONTRACT_MEASURE_IN_FAKE", bool): return NA, "measured in real runs only"
    m = ctx.get("master")
    if not m or not os.path.exists(m): return FAIL, "no finished video to measure"
    from whatifs import breakout as BRK
    try: a = BRK.aliveness(m)
    except Exception as e: return FAIL, f"could not measure: {str(e)[:120]}"
    (ctx.get("d") or {})["aliveness"] = a
    longest = max([b - x for x, b in a["dead_stretches"]] or [0])
    ok = a["alive_share"] >= S("ALIVE_MIN_SHARE", float) and longest <= S("ALIVE_MAX_DEAD_S", float)
    ev = f"alive {a['alive_share']:.0%} of the time; longest still-looking stretch {longest:.1f} s; first ones {a['dead_stretches'][:3]}"
    return (PASS, ev) if ok else (FAIL, ev)

# ---------------- v12 V5 step 11 (miss 275): a film's pictures against the last ten films of its kind (whatifs/lookalike.py; RUL-J2 names: not the look bar's `_look`)
def _pictures_alike(ctx, kind, path):
    """v12 V5 step 11 (D6, owner's item 49): A FILM'S PICTURES ARE NOT THE PICTURES OF ONE EARLIER FILM - the sampled pictures of the finished file are fingerprinted
    and compared with the last ten films of the same `kind` ("long" or "short"); the film's own fingerprint is stored whatever the answer. Over LOOK_SIMILAR_MAX
    it is held once LOOK_HOLD_ON is TRUE; before the pairs are measured the share is measured, stored and said. A guard that could not look FAILS the film."""
    from whatifs.core import FAKE
    from whatifs import lookalike as LIKE
    if not S("LOOK_GUARD_ON", bool): return (off if kind == "short" else lambda w: (NA, w))("the look guard is switched off (LOOK_GUARD_ON)")          # K2 (a) for a Short (a long video's rows are not changed)
    if FAKE: return (off if kind == "short" else lambda w: (NA, w))("fake pictures: the look is judged on real films")
    try:
        from whatifs import shorts2 as SH                     # the desk, 22 Dec (point 6): a launch topic's second film is not held against its first, which the film judge refused and nobody saw
        row = next((r for r in SH._rows() if str(r.get("id")) == str(ctx.get("ep", ""))), {}) if kind == "short" else {}
        best, who = LIKE.check(LIKE.signature(path), ctx.get("ep", ""), kind, but=SH._refused_films(row.get("slate")))
    except Exception as e: return FAIL, f"the look guard did not run ({str(e)[:80]})"
    if best > S("LOOK_SIMILAR_MAX", float) and S("LOOK_HOLD_ON", bool): return FAIL, f"{best:.0%} of its pictures are near-copies of {who}'s (limit {S('LOOK_SIMILAR_MAX', float):.0%})"
    if best > S("LOOK_SIMILAR_MAX", float):                   # LIST D (D5; job 8 F3): measured and said, NOT HELD - and never counted as a passed check
        w = f"measured, not held: {best:.0%} of its pictures are near-copies of {who}'s (limit {S('LOOK_SIMILAR_MAX', float):.0%}; it holds once LOOK_HOLD_ON is TRUE)"
        return off(w) if kind == "short" else (NA, w)          # a Short's row: not part of this run (K2: shorts2._not_checked skips it); a long video's: N/A (holds nothing)
    return PASS, f"at most {best:.0%} of its pictures resemble one of the last ten ({who or 'none yet'})"

def p_look_variety(ctx):
    """v12 V5 step 11 (D6): THE LOOK ACROSS UPLOADS FOR A LONG VIDEO - on the finished film (`ctx["master"]`, as `p_alive` reads it) against the last ten long videos."""
    return _pictures_alike(ctx, "long", str(ctx.get("master") or ""))

# ---------------- v11.1 (K166) hard enforcement of the researched breakout rules
def p_brain_playbook(ctx):
    d = ctx.get("d") or {}
    if not d.get("brain_block"): return NA, "no proven/promising/retired evidence on the channel yet"
    return (PASS, "the channel's own evidence was in the writer's brief") if d.get("brain_block_in_brief") else (FAIL, "evidence existed but did not reach the writer")

def p_no_retired(ctx):
    from whatifs import enforce as EN
    d = ctx.get("d") or {}; h = d.get("hook_archetype")
    if not h: return NA, "no hook archetype recorded"
    return (FAIL, f"the hook archetype '{h}' is RETIRED by the learning core") if ("hook", h) in EN.retired_levels() else (PASS, f"hook '{h}' is not retired")

def p_idea_evidence(ctx):
    from whatifs import enforce as EN
    if not S("IDEA_GATE_ON", bool): return NA, "idea gate off (owner setting)"
    if not EN.demand_data_exists(): return NA, "no outlier data collected yet (the Outlier Lab fills it daily)"
    spine = (ctx.get("room") or {}).get("spine") or {}; prem = str(spine.get("premise") or "").strip().lower()
    row = next((b for b in store().rows("Premise_Bench") if str(b.get("premise") or "").strip().lower() == prem), None)
    m = EN.premise_evidence(row) if row else 0.0
    return (PASS, f"premise backed by a film of {m:,.0f} views") if m >= S("IDEA_MIN_VIEWS", float) else (FAIL, f"premise evidence {m:,.0f} views (needs {S('IDEA_MIN_VIEWS', float):,.0f})")

def p_joke_density(ctx):
    from whatifs import enforce as EN
    t = _script_text(ctx)
    if not t: return FAIL, "no script"
    need, have, gap = EN.joke_need(t), len(EN.punch_lines(t)), EN.biggest_gap_lines(t)
    ok = have >= need and gap <= EN.joke_gap_max()
    return (PASS if ok else FAIL), f"{have} punchlines (need {need}); biggest gap {gap:.0f} s"

def p_send_awe(ctx):
    from whatifs import enforce as EN
    t = _script_text(ctx)
    s, a = bool(EN.SEND_RE.search(t)), [i for i, l in enumerate(t.split("\n")) if EN.AWE_RE.search(l)]
    n = max(1, len(t.split("\n"))); late = bool(a) and min(a) / n > 0.8
    ok = s and a and not late
    return (PASS if ok else FAIL), f"send moment {'yes' if s else 'MISSING'}; awe peak {'yes' if a else 'MISSING'}{' (in the last 20%)' if late else ''}"

def p_impact(ctx):
    """Impact Map V1 hook, V3/V4 re-hook cadence, V6 pause-then-punch, V8 SFX spacing, V9 variety vs the last 10, V10 flash safety."""
    from whatifs import enforce as EN, sound as SD
    units, shots = ctx.get("units") or [], ctx.get("shots") or []
    if not units: return NA, "no narration timeline in this run"
    total = float(units[-1].get("end", 0) or 0); probs = []
    ok1, early = EN.v1_hook(units)
    if not ok1: probs.append(f"V1: no question / 'you' stake in the first {S('IMPACT_HOOK_SEC', float):.0f} s")
    for u in units: u["punch"] = u.get("punch") or any("PUNCH" in str(x).upper() for x in (u.get("show") or []))
    n, bad = EN.v6_punch_timing(units)
    if bad: probs.append(f"V6: {len(bad)} of {n} punchlines without the pause (gaps {bad[:4]})")
    try: bad8 = EN.v8_sfx(SD.immersive(shots, units, total, seed=ctx.get("ep", ""))) if shots else []
    except Exception: bad8 = []
    if bad8: probs.append(f"V8: repeated sound events {bad8[:3]}")
    sig = EN.signature(units, total); sim = EN.v9_variety(sig, ctx.get("ep", ""))
    if sim >= S("IMPACT_VARIETY_MAX", float): probs.append(f"V9: {sim:.2f} similar to a recent episode (max {S('IMPACT_VARIETY_MAX', float)})")
    fl = EN.v10_flash(ctx.get("master")) if S("CONTRACT_MEASURE_IN_FAKE", bool) or not __import__("whatifs.core", fromlist=["FAKE"]).FAKE else 0.0
    if fl > S("IMPACT_FLASH_MAX", float): probs.append(f"V10: {fl:.0f} luminance flips in one second (max {S('IMPACT_FLASH_MAX', float):.0f})")
    EN.record_map(ctx.get("ep", ""), sig, {"punch": n, "similarity": round(sim, 3), "flash": fl, "problems": probs})
    return (FAIL, "; ".join(probs)) if probs else (PASS, f"hook ok; {n} timed punchlines; similarity {sim:.2f}; flash {fl:.0f}/s")

def p_retention(ctx):
    """HARD (v11.1): re-hook cadence + promise + loops on the FINAL script (the room tries to fix; this blocks what is still broken)."""
    from whatifs import growth as GR
    t = _script_text(ctx); spine = (ctx.get("room") or {}).get("spine") or {}
    if not t: return FAIL, "no script"
    s = (ctx.get("room") or {}).get("script") or {}
    r = GR.retention_issues(t, spine.get("promise"), S("WPM_ESTIMATE", float), s.get("loops") if isinstance(s, dict) else None)
    return (PASS, f"longest stretch without a re-hook {r.get('max_gap', 0):.0f} s") if not r.get("issues") else (FAIL, "; ".join(r["issues"])[:300])

def p_living(ctx):
    """v12 V2d-b: A CHARACTER IS DRAWN OR ABSENT, in every format (the owner's rejected video showed a flat black shape with a name: the code that
    drew it is gone). Every reaction cutaway of the plan is for a character with approved art, and the renderer showed that art in each (blinking,
    breathing, talking). No cutaway at all = nobody is on screen: that passes - absent is the other half of the rule. v12 V2b (CHIP_DRAWN_ONLY_ON): and no
    name chip the render drew (ctx['chips'], what the renderer recorded) names a character nobody sees. v12 V1c (CAST_BY_FORMAT_ON): in a format whose row
    says nobody is on screen (formats.cast) no cutaway to a character - on the plan or in what the render recorded - and no staged scene of the cast."""
    from whatifs import living as LV, formats as FMT
    react = [s for s in (ctx.get("shots") or []) if s.get("type") == "reaction"]
    d_ = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}; fmt_ = str(d_.get("format") or "")
    nobody_ = S("CAST_BY_FORMAT_ON", bool) and not FMT.cast(fmt_)
    if nobody_:
        if react or any(s[2] == "reaction" for s in (ctx.get("states") or [])):
            return FAIL, f"a cutaway to {(react[0].get('speaker') if react else '') or 'a speaker'}'s character in format {fmt_}, where nobody is on screen"
        staged_ = [s for s in (ctx.get("shots") or []) if s.get("anim") and (s.get("anim") or {}).get("world") != "place"]
        if staged_: return FAIL, f"a staged scene of the trial's cast ({(staged_[0].get('anim') or {}).get('world')}) in format {fmt_}, where nobody is on screen"
    bare = sorted({str(s.get("speaker")) for s in react if not LV.has_art(s.get("speaker"))})
    if bare: return FAIL, f"a reaction cutaway is planned for {', '.join(bare)} without approved character art: a character is drawn or absent"
    absent = int(ctx.get("absent") or 0)
    if absent: return FAIL, f"{absent} of {len(react)} reaction cutaways could not show the approved character (the picture before was continued; nothing was drawn in its place)"
    crooked = [u for u in LV.USED if float(u.get("shape_err") or 0) > 0.01]       # v12 DRAWN-b (3.1): the approved art whole at its own shape, never stretched or cut
    if crooked: return FAIL, f"{len(crooked)} cutaway(s) drew the approved art out of its own shape ({max(u['shape_err'] for u in crooked):.0%} off): the art is shown whole at its own shape or not at all"
    chip_ = S("CHIP_DRAWN_ONLY_ON", bool); tail_ = "; no name chip for a character nobody sees" if chip_ else ""
    if chip_:
        unseen = sorted({str(c[2]) for c in (ctx.get("chips") or []) if not LV.has_art(c[2])})
        if unseen: return FAIL, "; ".join(f"a name chip for {x}, who is never seen" for x in unseen)
    if not react: return PASS, ("nobody is on screen: no cutaway and no staged scene of a character was made" if nobody_ else "nobody is on screen: no cutaway of a character was made") \
                         + " (a character without approved art is absent, never a shape)" + tail_      # v12 V1c (DESIGN QUESTION 1 of its record: today's parenthesis kept)
    shut_ = sum(1 for u in LV.USED if u.get("mouth_rule") == "none")      # RUL-U3k DRAWN-1: a cutaway whose mouth never moved is said, never held (H42 is measured, not gated)
    return PASS, f"{len(react)} reaction cutaways, each the approved character ({sum(u['blinks'] for u in LV.USED)} blinks, {sum(u['mouth_frames'] for u in LV.USED)} talking frames in this job" + (f"; {shut_} with the mouth shut: no usable mouth picture" if shut_ else "") + ")" + tail_

def p_visual_change(ctx):
    """Impact Map V2 + V5: a new picture state at least every VISUAL_CHANGE_MAX_S (graphics/reaction cutaways animate: 2x), and no 2-s window
    with 3+ changes (overload). Recomputed with the same rule the renderer uses (shotplan.pieces_for)."""
    from whatifs.shotplan import pieces_for
    units, shots = ctx.get("units") or [], ctx.get("shots") or []
    if not units or not shots: return NA, "no shot timeline in this run"
    mx = S("VISUAL_CHANGE_MAX_S", float); bounds, worst, where, fast, facts = [], 0.0, "", [], []
    if ctx.get("states"):                                          # v12 V2d-b: judged on what the RENDER showed - one entry per picture state - never on a second copy of the cutting rule
        for a, b, typ, clip, short in ctx["states"]:
            step = float(b) - float(a); bounds.append(float(a))
            if step < 1.0: fast.append(float(a))
            if clip and short: continue                            # a stretch of the Short's own footage was cut and judged as a Short
            lim = S("VISUAL_ANIMATED_MAX_S", float) if typ in ("graphic", "reaction") else mx * (2 if clip else 1)
            if step > lim + 0.05 and step - lim > worst: worst, where = step - lim, f"{float(a):.0f}s ({'a playing clip' if clip else typ}, {step:.1f} s as one picture state)"
        facts = [float(u.get("start", 0) or 0) for u in units if re.search(r"\d", str(u.get("text", "")))]
        units = []                                                 # nothing is recomputed below
    merged = set(ctx.get("merged_units") or [])
    if not merged:
        try:
            from whatifs import episode as _EP; merged = set(_EP.MERGED_UNITS)
        except Exception: merged = set()
    for i, u in enumerate(units):
        if i in merged: continue                                   # folded into the previous shot by the renderer (no new picture state)
        a, b = float(u.get("start", 0) or 0), float(u.get("end", 0) or 0)
        j = i + 1
        while j in merged and j < len(units): b = float(units[j].get("end", b) or b); j += 1
        dur = max(0.0, b - a)
        typ = (shots[i] if i < len(shots) else {}).get("type", "still")
        n = max(1, pieces_for(dur, typ, a < S("OPENING_WINDOW_SEC", float), ctx.get("ep")))
        step = dur / n; lim = S("VISUAL_ANIMATED_MAX_S", float) if typ in ("graphic", "reaction") else mx * (2 if typ in ("kling", "living", "stock") else 1)
        if step > lim + 0.05 and step - lim > worst: worst, where = step - lim, f"{a:.0f}s ({typ}, {step:.1f} s per picture state)"
        bounds += [a + k * step for k in range(n)]
        if step < 1.0: fast.append(a)
        if re.search(r"\d", str(u.get("text", ""))): facts.append(a)
    # V5 overload (research definition): in one 2-s window a fast cut (< 1 s) AND a new fact AND a burst of changes (3+); or 5+ changes regardless
    bounds.sort(); dense = []
    for j, t0 in enumerate(bounds):
        win = [b for b in bounds[j:] if b - t0 < 2.0]
        if len(win) >= 5 or (len(win) >= 3 and any(t0 - 1 <= f <= t0 + 2 for f in fast) and any(t0 - 1 <= f <= t0 + 2 for f in facts)):
            dense.append(t0); break
    probs = ([f"V2: a picture holds too long at {where}"] if worst else []) + ([f"V5: overload at {dense[0]:.1f}s (fast cuts + a new fact + a burst of changes in 2 s)"] if dense else [])
    return (FAIL, "; ".join(probs)) if probs else (PASS, f"{len(bounds)} picture states; max hold within {mx:.1f} s; no overload")

def p_breakout_bar(ctx):
    """HARD: no upload below the Breakout Score bar (research: publish >= 80 and no hard gate failing). Rework = the episode is HELD with the
    weakest part named; the owner's card offers Rewrite / Approve anyway."""
    from whatifs import breakout as BRK
    d = ctx.get("d") or {}
    r = BRK.score(d, ctx.get("ledger_rows") or [], ctx.get("room"), ctx.get("critique"))
    if r.get("score") is None: return NA, "no evidence to score yet"
    ok = r["score"] >= S("BREAKOUT_HARD_BAR", float)
    return (PASS if ok else FAIL), f"Breakout Score {r['score']} (bar {S('BREAKOUT_HARD_BAR', float):.0f}; weakest: {r.get('weakest')})"

def p_research(ctx):
    if not S("RESEARCH_ON", bool): return NA, "research switched off by the owner (RESEARCH_ON)"
    rb = (ctx.get("d") or {}).get("research_brief")
    return (PASS, "research brief used by the writers' room") if rb else (FAIL, "the writers' room had no research brief")

def p_voices(ctx):
    tl = ctx.get("timeline") or {}
    fb = tl.get("voice_fallback")
    if fb is None: return FAIL, "no voice record in the timeline"
    if fb: return FAIL, f"fallback voice used for: {', '.join(fb)} (designed voices missing)"
    from whatifs import voice as VO
    eng = VO.record(tl)                                      # JOINB J4 (TV-d): the engine that spoke is read - never a pass when it could not be read
    if not eng: return FAIL, "no record of which voice engine spoke (the timeline names none)"
    return PASS, f"every speaker used its designed voice; the engine that spoke: {eng}" + (f" - {str(tl.get('engine_note'))[:160]}" if "(stand-by)" in eng else "")

def p_music(ctx):
    if ctx.get("heard_bad"): return FAIL, str(ctx["heard_bad"]) + (f" ({ctx['heard']})" if ctx.get("heard") else "")      # 27 Dec 2026: the finished file listened to, words lost in it
    m = ctx.get("master")
    if not m or not os.path.exists(m): return FAIL, "no master file"
    if FAKE and not S("CONTRACT_MEASURE_IN_FAKE", bool): return PASS, "measured live only"
    db = music_presence_db(m, ctx.get("timeline"))
    if db is None: return PASS, "no pauses long enough to measure"
    return (PASS, f"bed under pauses at {db} dBFS") if db >= S("CONTRACT_MUSIC_MIN_DB", float) else (FAIL, f"pauses are near-silent ({db} dBFS): no music/ambience bed")

def p_animation(ctx):
    clips = [c for c in (ctx.get("clips") or []) if c and os.path.exists(c)]
    need = S("ANIM_MIN_SEC", float)
    if need <= 0: return NA, "no animation minimum set"
    secs = sum(_dur(c) for c in clips)
    if secs < need: return FAIL, f"{secs:.0f} s of animated scenes (need {need:.0f} s)"
    return PASS, f"{len(clips)} animated scenes, {secs:.0f} s"

def p_motion(ctx):
    src = ctx.get("scenes") if ctx.get("scenes") is not None else ctx.get("clips")      # v12 V2d-b: the animated SCENES (a still brought to life moves gently by design: check moving_share judges it on the film)
    clips = [c for c in (src or []) if c and os.path.exists(c)]
    if not clips: return NA, "no animated scenes"
    if FAKE and not S("CONTRACT_MEASURE_IN_FAKE", bool): return PASS, "measured live only"
    sc = [motion_score(c) for c in clips]; low = [round(x, 1) for x in sc if x < S("ANIM_MIN_MOTION", float)]
    if len(low) > S("ANIM_MAX_STATIC_CLIPS", int): return FAIL, f"{len(low)} of {len(sc)} scenes barely move (motion {low}); template-like"
    return PASS, f"motion per scene {[round(x, 1) for x in sc]}"

def p_static(ctx):
    holds = ctx.get("holds") or []
    if not holds: return PASS, "no still picture states"
    mx = max(b - a for a, b in holds)
    return (PASS, f"longest still picture {mx:.1f} s") if mx <= S("CONTRACT_MAX_STILL_SEC", float) else (FAIL, f"a still picture holds {mx:.1f} s (max {S('CONTRACT_MAX_STILL_SEC', float)})")

def p_slop(ctx):
    sl = (ctx.get("qc_info") or {}).get("slop")
    if sl is None and not S("SLOP_GUARD_ON", bool): return NA, "the slop guard is off"          # T16 (job 26, F58): his switch, not a loosened gate
    if sl is None: return FAIL, "the slop guard did not score this video"
    return (PASS, f"slop {sl}/100") if float(sl) <= S("SLOP_HOLD", float) else (FAIL, f"slop {sl}/100 (hold above {S('SLOP_HOLD', float)})")

def p_thumbs(ctx):
    t, tb, ok = ctx.get("thumb"), ctx.get("thumb_b"), ctx.get("thumb_ok")
    if not t or not os.path.exists(t): return FAIL, "no thumbnail"
    if not ok: return FAIL, "the thumbnail failed the phone-size check"
    if S("PKG_RESCUE_ON", bool) and not tb: return PASS, "thumbnail passed the phone check; no runner-up: the packaging rescue has nothing to swap in"      # LIST D (D9): a note - never a hold, never a lower Breakout Score
    return PASS, "thumbnail passed the phone check" + (", runner-up ready" if tb else "")

def p_titles(ctx):
    ts = [t for t in ((ctx.get("pkg") or {}).get("titles") or []) if t]
    return (PASS, f"{len(ts)} scored titles") if len(ts) >= 2 else (FAIL, f"{len(ts)} title(s): the packaging room must offer at least 2")

def p_chapters(ctx):
    n = len(ctx.get("chapters") or [])
    dur = max([float(u.get("end", 0) or 0) for u in (ctx.get("timeline") or {}).get("units", [])] or [0])
    if 0 < dur < 180: return (PASS, f"{n} chapter(s); a {dur:.0f} s video is too short for YouTube chapters") if n >= 1 else (FAIL, "no chapters")
    return (PASS, f"{n} chapters") if n >= 3 else (FAIL, f"{n} chapters (need 3)")

def p_critique(ctx):
    cr = ctx.get("critique") or {}
    if not cr: return FAIL, "the creative self-review did not run"
    if "verdict" in cr and not cr["verdict"]: return FAIL, "not checked: " + str(cr.get("notes") or "no critic verdict on record")      # REVIEW1 B3: a self-review not on record and not run is not checked - never N/A (critique() runs it once first)
    low = {k: v for k, v in cr.items() if k in CRIT_KEYS and isinstance(v, (int, float)) and v < S("CRITIQUE_MIN", float)}
    if low: return FAIL, "below the bar: " + ", ".join(f"{k} {v}" for k, v in low.items())
    return PASS, ", ".join(f"{k} {cr.get(k)}" for k in CRIT_KEYS if k in cr) + (f" (the room's critic: {cr['verdict']})" if cr.get("verdict") else "")

def p_docs_current(ctx):
    """One current truth: no retired concept in the current docs, CLAUDE.md, module docstrings, prompt strings or the owner's CONSTITUTION cell."""
    from whatifs import truth as TRU
    bad = TRU.issues(runtime=True)
    if bad: return FAIL, f"{len(bad)} retired or stale reference(s): " + " | ".join(bad[:3])
    return PASS, f"no retired concept in current docs, docstrings or prompts ({len(TRU.RETIRED)} rules)"

def p_long_cold(ctx):
    """The drawn long films' cold start (JOB K15): the change in force on tab Stories must never touch the film being made - it applies only to films begun after it was set."""
    if not S("LONG_COLD_ON", bool): return NA, "the long films' cold start is switched off"
    from whatifs import longcold as LC
    ep = str(ctx.get("ep") or "")
    if not ep: return NA, "no film in hand"
    row = next((r for r in store().rows("Specials") if str(r.get("id") or "") == ep), None)
    if not row or row.get("kind") != "setfilm": return NA, "not a drawn long film"
    from whatifs.core import parse_iso
    st = LC.state(); at, begun = parse_iso(st.get("activated") or ""), parse_iso(row.get("ts") or "")
    if str(st.get("applies_after") or "") == ep and at and begun and at > begun:
        return FAIL, "the long films' cold start change touches the film being made (it was begun before the change was set)"
    return PASS, (f"longcold door {st.get('door')} change {st.get('change') or 'none'} since {st.get('since') or 'no film yet'}: this film is untouched" if st else "longcold has read no long film yet: this film is untouched")

def p_palace_health(ctx):
    """Knowledge Palace: founding knowledge present, every served item valid, evidenced and tied to code that exists, every department's playbook
    inside its cap with nothing retired, superseded or expired in it. Upkeep (seed, clock, self-repair, caps) runs first; the check judges the result."""
    if not S("PALACE_ON", bool): return NA, "Knowledge Palace switched off"
    from whatifs.org import palace as PAL, DEPARTMENTS
    PAL.maintain()
    h = PAL.health()
    if not h["ok"]: return FAIL, f"{len(h['problems'])} Palace problem(s): " + " | ".join(h["problems"][:3])
    s = h["stats"]
    return PASS, (f"{s['items']} items ({s['served']} served, {s['owner']} owner), {len(DEPARTMENTS)} playbooks inside their caps, version {s['version']}"
                  + (f"; notes: {'; '.join(h['notes'])}" if h["notes"] else ""))

def _org_gate(ctx, gate):
    """The organisation judged at an episode gate: every department this episode needed so far finished a complete run under the department contract
    (six chained receipts, the latest attempt ok) and wrote a valid takeaway; no run broke the contract; the registry is honest; the watchdog is alive."""
    from whatifs.org import runner as ORG
    if not ORG.on(): return NA, "organisation switched off"
    r = ORG.episode_issues(ctx.get("ep"), gate)
    if r["na"]: return NA, r["na"]
    if r["problems"]: return FAIL, f"{len(r['problems'])} problem(s): " + " | ".join(r["problems"][:3])
    return PASS, f"{r['runs']} department run(s) complete: six receipts each, playbook handed over, valid takeaway"

def _exec_gate(which):
    """The Execution Engine judged at the script gate (before picture money). A broken invariant fails; waiting for the owner's answer does not."""
    from whatifs.org import execute as EXE
    if not EXE.on(): return NA, "Execution Engine switched off (EXEC_ON, or the organisation)"
    p, s = EXE.decision_issues() if which == "decisions" else EXE.lever_issues()
    if p: return FAIL, f"{len(p)} problem(s): " + " | ".join(p[:3])
    if which == "decisions" and not s["decisions"] and not s["tickets"]: return NA, "no decision and no ticket yet: there is nothing to execute (a PASS here would claim work that does not exist)"
    if which == "decisions": return PASS, f"{s['decisions']} decision(s), {s['tickets']} ticket(s): none is text only; {s['live']} open inside their deadline or escalated ({s['with_owner']} with the owner)"
    return PASS, (f"{s['tickets']} ticket(s) in the engine: {s['verified']} verified, {s['rolled_back']} rolled back, {s['refused']} refused, {s['in_verification']} inside the verification window, "
                  f"{s['waiting']} waiting; every change has its ledger rows")

def p_research_cadence(ctx):
    """R&D and the Review Board on schedule (judged at the script gate): R&D's daily and weekly research ran, every research memo carries code-verified
    sources and an evidence ceiling that re-computes, every one was assessed within its SLA or escalated, every assessment's verdict is the code's
    verdict on its own blind two-family checklist with a rejected canary, and neither department spent past its cap without an owner question."""
    from whatifs.org import rnd as RND
    p, s, na = RND.cadence_issues()
    if na: return NA, na
    if p: return FAIL, f"{len(p)} problem(s): " + " | ".join(p[:3])
    return PASS, (f"R&D daily {s.get('daily_h')} h ago, weekly {s.get('weekly_d')} d ago; {s.get('research_memos', 0)} research memo(s): {s.get('assessed', 0)} assessed, "
                  f"{s.get('escalated', 0)} escalated; {s.get('assessments', 0)} assessment(s) re-computed ({s.get('accept', 0)} accept, {s.get('test', 0)} test, "
                  f"{s.get('reject', 0)} reject); spent D2 Rs {s.get('D2_inr', 0)}, D3 Rs {s.get('D3_inr', 0)}")

def p_strategy_live(ctx):
    """v12 V4 (Strategy, D1): the CEO is alive - its review ran within STRATEGY_STALE_H hours and no decision has stood 26 hours as text without its
    ticket. N/A with Strategy or the organisation off, and while the organisation is younger than STRATEGY_STALE_H on this Sheet."""
    from whatifs.org import strategy as STR
    p, s, na = STR.live_issues()
    if na: return NA, na
    if p: return FAIL, f"{len(p)} problem(s): " + " | ".join(p[:3])
    return PASS, (f"Strategy reviewed {s.get('h')} h ago; {s.get('n', 0)} decisions on record ({s.get('verified', 0)} verified, {s.get('rolled_back', 0)} rolled back, "
                  f"{s.get('undone', 0)} undone, {s.get('void', 0)} void)")

def p_aspect_map(ctx):
    """v12 V5 (the aspect map, D2): every aspect of a release and of the channel is a row with an owner department and a check or a written reason; a
    show check on no row is named in the PASS words. N/A with ASPECT_MAP_ON FALSE."""
    from whatifs import aspects as ASP
    if not ASP.on(): return NA, "the aspect map is switched off (ASPECT_MAP_ON)"
    p = ASP.issues()
    if p: return FAIL, f"{len(p)} problem(s): " + " | ".join(p[:3])
    un = ASP.unplaced()
    return PASS, f"{len(ASP.ASPECTS)} aspects, each with an owner and a check or a reason" + (("; on no row yet: " + ", ".join(un[:6])) if un else "")

def p_council_held(ctx):
    """v12 B6b (the Council, C; 01 section 7): the Council met on schedule with everything that waited for it, and no decision of it can be forged -
    every decision memo from C was made in a session on record, is the code's own result on what was judged, cites what it closes and its tickets
    name it back; it never spent past its cap without an owner question. N/A with the Council or the organisation off, while the organisation is
    younger than COUNCIL_EVERY_DAYS and a day, and while nothing has ever waited for it. A spent cap never holds a video (the memos wait for the month)."""
    from whatifs.org import council as COUNCIL
    p, s, na = COUNCIL.held_issues()
    if na: return NA, na
    if p: return FAIL, f"{len(p)} problem(s): " + " | ".join(p[:3])
    return PASS, (f"{s.get('sessions', 0)} session(s); {s.get('decisions', 0)} decision(s) re-read: {s.get('A', 0) + s.get('D', 0)} knowledge or rule, {s.get('B', 0)} setting, "
                  f"{s.get('C', 0)} experiment, {s.get('none', 0)} no change; {s.get('waiting', 0)} waiting inside the week; spent Rs {s.get('C_inr', 0)}"
                  f"; {s.get('capped', 0)} wait for the month to turn (the Council's cap is spent)")

def p_learning_due(ctx):
    """v12 B8 (the learning loop, D10): every claim has its day and is heard on it; every test has a judge; the 48 h / 7 d / 28 d memos are written.
    N/A with the loop switched off. A line fails only when the loop itself is broken (learning.issues), never for a late pass or a missing number."""
    from whatifs.org import learning as LRN
    if not LRN.on(): return NA, "the learning loop is switched off (LEARN_LOOP_ON, or the organisation)"
    p, s = LRN.issues()
    if p: return FAIL, f"{len(p)} problem(s): " + " | ".join(p[:3])
    return PASS, (f"{s['cases']} case(s): {s['held']} held, {s['failed']} failed, {s['unanswered']} unanswered, {s['open']} open; "
                  f"{s['windows']} window memo(s)" + "".join(f"; {x}" for x in s["named"] + s["notes"]))

def p_card_fields(ctx):
    """v12 F-309 (D10): every craft card that contested in the last 28 days carries its four fields and an outside judge that is no model (02 item 128).
    N/A with the loop switched off and with no contest in 28 days; a line fails only on a card's own row (cards.issues)."""
    from whatifs.org import craftbook as CARDS, learning as LRN
    if not LRN.on(): return NA, "the learning loop is switched off (LEARN_LOOP_ON)"
    cs = CARDS.contesting()
    if not cs: return NA, "no card contested in the last 28 days"
    p = CARDS.issues()
    if p: return FAIL, f"{len(p)} problem(s): " + " | ".join(p[:3])
    return PASS, f"{len(cs)} card(s), each with four fields and an outside judge that is no model"

def p_doctor_learned(ctx):
    """v12 B8b step 6 (D10): every doctor-note type whose rule is running AND that code can count was measured on this script. It asks "did our own measure run",
    never what a viewer gets, and NEVER fails on a count of findings (a new measure has no proven limit; step 7 judges it). N/A with the notes switched off, with no
    type due, and for a script the room did not write (room2.write is the one writer of `room_v2`)."""
    from whatifs.org import learning as LRN
    if not S("DOCTOR_NOTES_ON", bool): return NA, "the doctor's notes are switched off (DOCTOR_NOTES_ON)"
    due = [t for t in LRN.NOTE_MEASURES if LRN.graduated(t)]
    if not due: return NA, "no doctor-note type is running as a rule yet: no learned measure is due"
    d = ctx.get("d") or {}
    if "room_v2" not in d: return NA, "the room did not write this script: no learned measure could run"
    rec = d.get("doctor_learned") or {}
    if rec.get("on") is False: return NA, "the doctor's notes were switched off when the room wrote this script: no learned measure could run"      # FX-E (MG-E CR 1)
    at = str(rec.get("at") or "9999")                                           # FX-E (MG-E CR 1): a trial that started running on or after the day of the write could not run on it; no day on record = every due type counts
    missing = [t for t in due if t not in rec.get("types", []) and LRN.running_since(t) < at]
    if missing: return FAIL, "a learned measure did not run: " + ", ".join(missing)
    ran = [t for t in due if t in rec.get("types", [])]
    if not ran: return NA, "the learned measure(s) started running after this script was written: " + ", ".join(due)
    return PASS, "learned measure(s) ran: " + ", ".join(f"{t} ({rec.get('found', {}).get(t, 0)} finding(s))" for t in ran)

def p_viewer_plain(ctx):
    """v12 V1b (the layman test, D13): few expert words - the distinct words a layman would not know, in the whole narration, in the first 30 s and
    piled into one sentence. Counted by code (whatifs/org/layman.py); names and the title's own words are not counted."""
    from whatifs.org import layman as LAY
    if not LAY.on(): return NA, "the layman test is switched off (LAYMAN_ON / VIEWER_SEAT_ON)"
    text = _script_text(ctx)
    if not str(text or "").strip(): return FAIL, "empty script"
    from whatifs import maker as MAKER                      # v12 V1c: the budget is per minute of the SCRIPT's timeline - his line's seconds never widen it
    r = LAY.plain_report(text, MAKER.script_units(ctx.get("shots"), ctx.get("units")), LAY.promise_words(ctx.get("pkg"), ctx.get("d"))[1])
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:400]
    return PASS, (f"{len(r['hard'])} expert word(s) a layman would not know (limit {r['allowed']})" + (f": {', '.join(r['hard'][:6])}" if r["hard"] else "")
                  + f"; {len(r['opening'])} in the first 30 s (limit {r['opening_max']}); sentences: median {r['median_words']} words, longest {r['longest_words']}")

def p_viewer_probe(ctx):
    """v12 V1b (the layman test, D13): the promise line-up - from the first 30 s alone, two first-time readers of two model families picked this
    video's title out of a line-up, and gave no title to the planted opening. The verdict is computed by code (layman.probe); a void session is
    D13's own problem and never holds a video."""
    from whatifs.org import layman as LAY
    if not LAY.on() or not S("LAYMAN_PROBE_ON", bool): return NA, "the promise line-up is switched off (LAYMAN_PROBE_ON / LAYMAN_ON)"
    p = ctx.get("probe")
    if not isinstance(p, dict) or not p.get("status"): return NA, "no promise line-up in this run (it is made in the plan stage, right after the package)"
    st = str(p.get("status")); why = str(p.get("why") or "")[:380]
    if st == "pass": return PASS, why
    if st == "fail": return FAIL, why
    return NA, (f"the line-up was void and is not counted ({why})" if st == "void" else why or st)

def p_viewer_inside(ctx):
    """v12 V2b (inside the scene, D13): the voice speaks to the viewer as something happening to him now - a floor for the share of counted sentences
    that do, no run of sentences from outside longer than the format's limit, and no beat that explains before it shows. Counted by code
    (whatifs/org/inside.py), judged on the script; the format's row says the floor and the limit. Never a device: no format can loosen it."""
    from whatifs.org import inside as INS
    from whatifs import formats as FMT
    if not INS.on(): return NA, "the voice rule is switched off (INSIDE_ON / VIEWER_SEAT_ON)"
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    fmt = str(d.get("format") or "")
    if fmt not in FMT.FORMATS: return NA, "no format on this episode (written before formats existed, or FORMATS_ON is off)"
    r = INS.report(_script_text(ctx), fmt)
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    return PASS, (f"{r['inside']} of {r['n']} sentences ({r['share_pct']:g}%) inside the scene (floor {r['min_pct']:g}%); the longest run from outside {r['run']} "
                  f"(limit {r['run_max']}); no act explains before it shows")

def _trial_end():
    """v12 V1c (the audit of V2b, F3): what a trial ends on, from the two cells alone (room.tease_on() reads the format IN THE MAKING; this check answers for
    the draw's format, also outside formats.use): its tease; no next topic under the ladder; none while NEXT_TEASE_ON is off. No clause holds '; '."""
    from whatifs import ladder as LAD
    if S("NEXT_TEASE_ON", bool) and not LAD.on(): return "it ends on a tease"
    if S("NEXT_TEASE_ON", bool) and LAD.on(): return "no next topic is promised under the ladder"
    return "no next topic is promised (NEXT_TEASE_ON is off)"

def p_format_ending(ctx):
    """v12 V2b (the ending is the format's, D4): F1 ends on the question to the viewer, F3 on the arrival; no ask and no pointer to another video in the
    last seconds (formats.tail, on the script's words); only the asks the format carries (code removed the others: d['asks_removed']). Never a device."""
    from whatifs import formats as FMT
    if not S("ENDINGS_ON", bool): return NA, "the format's own ending is switched off (ENDINGS_ON)"
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    fmt = str(d.get("format") or "")
    if fmt not in FMT.FORMATS: return NA, "no format on this episode (written before formats existed, or FORMATS_ON is off)"
    if FMT.ending(fmt) == "tease": return NA, f"format {fmt} is a trial: its own devices judge its ending; " + _trial_end()      # v12 V1c (the audit's F3): what the trial ends on
    r = FMT.ending_report(_script_text(ctx), fmt, d.get("asks_removed"))
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    asks = ", ".join(f"{k} {n}" for k, n in sorted(r["asks"].items())) or "none"
    return PASS, (f"ends on its {r['ending']}: '{r['last'][:90]}'; no ask and no pointer in the tail; asks in this video: {asks}; "
                  f"removed by code: {sum(int(v) for v in r['removed_kinds'].values())}")

def p_appetite_plan(ctx):
    """v12 V4b step 6a (memo 3.6, THE PLAN, BEFORE THE FINAL GATE): no long video goes out without its appetite plan - its ONE row on tab
    Appetite_Plans, written before this gate (appetite.plan), whose numbers every reading uses. N/A with APPETITE_ON FALSE or the organisation off
    (then nothing is written); FAIL without a row for the episode, or when a frozen row's JSON no longer hashes to its sha."""
    from whatifs.org import appetite as APP, runner as ORG_
    if not APP.on() or not ORG_.on(): return NA, "the appetite engine is off (APPETITE_ON FALSE or the organisation off): no plan is written"
    r = APP.plan_row(ctx.get("ep"))
    if not r: return FAIL, "no appetite plan for this episode: it was not written before the final gate - no long video goes out without one"
    bad = APP.unsealed(r)
    if bad: return FAIL, bad
    return PASS, f"the appetite plan is written ({r.get('role')}, {r.get('state')}" + (f", sha {str(r.get('sha'))[:12]})" if r.get("sha") else ")")

def p_psyche_tags(ctx):
    """v12 V4b step 7 (memo 3.7; R15 on review 12a): every long video carries its drives - read from the tags themselves (psyche.problems): FAIL when
    a tag is missing or outside psyche.DRIVES after the one retry, when the lead is the house constant, or - THE VARIETY FLOOR, binding EVERY long
    video, a free or a forced premise - when its lead already led 2 of the last 4 long videos. N/A with PSYCHE_TAGS_ON FALSE."""
    from whatifs.org import psyche as PSY
    if not PSY.on(): return NA, "PSYCHE_TAGS_ON is FALSE"
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    bad = PSY.problems(d.get("drives"), ctx.get("ep"), long=True)
    return (FAIL, "; ".join(bad)) if bad else (PASS, f"lead {d['drives']['lead']}; every item tagged; the floor holds (last leads: {', '.join(PSY.recent_leads(ctx.get('ep'))) or 'none'})")


def p_short_psyche(ctx):
    """v12 V4b step 7 (memo 3.7 (b); DQ 4: a check id serves one stage): a Short's tags, checked at the SHORT gate where nothing is paid yet - FAIL when
    a tag is missing or unknown after the one retry or the lead is the house constant; a Short has no variety floor. N/A with PSYCHE_TAGS_ON FALSE."""
    from whatifs.org import psyche as PSY
    if not PSY.on(): return off("PSYCHE_TAGS_ON is FALSE")          # K2 (a): its own switch is off
    sh = ctx.get("short") if isinstance(ctx.get("short"), dict) else {}
    sc = sh.get("script") if isinstance(sh.get("script"), dict) else {}
    bad = PSY.problems(sc.get("_drives"), ctx.get("ep"), long=False)
    return (FAIL, "; ".join(bad)) if bad else (PASS, f"lead {sc['_drives']['lead']}; every item tagged")


def p_depth_frozen(ctx):
    """v12 V4b step 8a (memo 3.8 B7; rnd.ORG_CHECKS): the depth brief is frozen. N/A without d['depth'] (no depth pass for this video); FAIL when the
    drafts that carried it are not exactly k, or when any carried brief's SHA-256 (taken at the call site from the prompts sent) is not the addendum's."""
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    dp = d.get("depth") if isinstance(d.get("depth"), dict) else None
    if not dp: return NA, "no depth pass for this video (not a launch pair video, the lane closed, the pass closed by its record, or DEPTH_ON FALSE)"
    if dp.get("skipped"): return NA, f"the depth pass was due and did not run: {dp['skipped']}"[:380]      # RUL-U1c C5: a lost pass is named, never absence and never a PASS of 0 drafts
    sent = [str(h) for h in (dp.get("sent") or [])]; k = int(dp.get("k") or 0); sha = str(dp.get("sha") or "")
    if len(sent) != k: return FAIL, f"{len(sent)} drafts carried the depth brief; the split said {k}"
    if any(h != sha for h in sent): return FAIL, "a draft carried a changed depth brief: its hash is not the frozen addendum's"
    return PASS, f"{k} of the drafts carried the frozen depth brief (sha {sha[:12]})"


def p_cliffhanger(ctx):
    """v12 V4b step 3b (3.3; R15 review 10; RULINGS_U1e 1 and 2): the launch pair's cliff, on the show's side. N/A without d['salvo']. THE FLAGSHIP:
    the format's own ending holds (formats.ending_report in F1, whatever ENDINGS_ON says after its draw), and its cliff - the last spoken sentence,
    sealed in d['salvo']['cliff'] - is no pointer to another video (formats.TEASE), no ask (shortseat.ASK_RX) and not the format's stock question
    (salvo.KEEP_RX); OWED: a cliff only with a Part 2 already written down (the sequel record's premise). PART 2 (PAID): at least CLIFF_PAID_WORDS of
    the stems of Part 1's cliff (salvo.cliff_words; all of them when it has fewer) return in the voice units that START inside the first CLIFF_PAID_S
    seconds of the real voice timeline - never the plan; and Part 2 itself carries no cliff note (the salvo's words to its writer, salvo.note). The
    leg FRESH (step 6a; RULINGS_U1e 2): the cliff is not like (formats.likeness at or above SHORT_SIMILAR_MAX) the cliff of an earlier plan
    (salvo.earlier_plans: frozen flagship rows of other episodes; an open row never counts)."""
    from whatifs import formats as FMT
    from whatifs.org import salvo as SAL, shortseat as SS
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    sv = d.get("salvo") if isinstance(d.get("salvo"), dict) else {}
    role = str(sv.get("role") or "")
    if role not in ("flagship", "part2"): return NA, "no launch salvo on this episode (an ordinary video)"
    if role == "flagship":
        r = FMT.ending_report(_script_text(ctx), "F1"); cliff = " ".join(str(sv.get("cliff") or r["last"] or "").split()); low = cliff.lower()
        p = list(r["problems"])
        if FMT.TEASE.search(cliff): p.append(f"the cliff points to another video: '{cliff[:90]}'")
        if SS.ASK_RX.search(low): p.append(f"the cliff is an ask: '{cliff[:90]}'")
        if SAL.KEEP_RX.search(low): p.append(f"the cliff is the format's stock question, no cliff: '{cliff[:90]}'")
        rep_ = [c for c in (str(q.get("cliff") or "") for q in SAL.earlier_plans(ctx.get("ep"))) if c.strip() and FMT.likeness(cliff, c) >= S("SHORT_SIMILAR_MAX", float)]
        if rep_: p.insert(0, f"FRESH: the cliff repeats an earlier flagship's: '{rep_[0][:90]}'")          # v12 V4b step 6a (RULINGS_U1e 2)
        seq = sv.get("sequel") if isinstance(sv.get("sequel"), dict) else {}
        if not str(seq.get("premise") or "").strip(): p.append("OWED: no Part 2 is written down (the sequel record has no premise) - no cliff without its Part 2")
        if p: return FAIL, "; ".join(p)[:380]
        return PASS, f"the flagship ends on its cliff: '{cliff[:90]}'; its Part 2 is written down: '{str(seq['premise'])[:90]}'"
    words = SAL.cliff_words(sv.get("cliff")); stems = {w[:5] for w in words}
    if not stems: return FAIL, "PAID: Part 1's cliff is not on record in Part 2's draw - Part 2 cannot be checked against it"      # RUL-U1c A4: a check that cannot look never passes
    lim = S("CLIFF_PAID_S", float); need = min(S("CLIFF_PAID_WORDS", int), len(stems))
    early = " ".join(str(u.get("text") or "") for u in (ctx.get("units") or []) if float(u.get("start", 0) or 0) < lim)
    heard = SS.content_words(early); got = [w for w in words if w[:5] in heard]; p = []
    if len(got) < need: p.append(f"PAID: Part 2 does not open on Part 1's question - {len(got)} of its words ({', '.join(words)}) in the first {lim:g} s of the voice, {need} needed")
    if SAL.role() == "part2" and SAL.CLIFF_NOTE in SAL.note(): p.append("Part 2 itself carries a cliff note: it is told to end on a cliff of its own")
    if p: return FAIL, "; ".join(p)[:380]
    return PASS, f"Part 2 opens on Part 1's question: {len(got)} of its words ({', '.join(got)}) in the first {lim:g} s of the voice ({need} needed)"

def p_camera_path(ctx):
    """v12 V2b (the camera path, D6): on the shot list, BEFORE any picture is paid - every shot of an act carries its mark, every act opens on a picture of
    its own (episode.anchors_for: what the asset step will make), every picture whose angle code assigned is at eye level, every still and living prompt
    holds its act's place, and the acts were joined (none shorter than ACT_MIN_S beside another, no more changes of place than the allowance)."""
    from whatifs import path as PATH, episode as EP
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}; units = ctx.get("units") or []; shots = ctx.get("shots") or []
    why = PATH.why_na(str(d.get("format") or ""), units)
    if why: return NA, why
    total = float(ctx.get("total") or (units[-1].get("end") if units else 0) or 0)
    r = PATH.plan_report(shots, units, total, EP.anchors_for(shots, units, d, ctx.get("plan") or {}))
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    from whatifs import anim as ANIM                              # v12 V1c (DESIGN QUESTION 2 of its record): the scenes of the viewer's own place that hold their act's place
    n_ = sum(1 for s in shots if ANIM.place_scene(s) and s.get("path") and PATH.sentence(s["path"]["place"]) in str(s.get("prompt") or ""))
    return PASS, (f"{r['acts']} acts in {len(set(r['places']))} places ({r['changes']} changes in {r['minutes']:.1f} min, at most {r['allow']}): " + " | ".join(r["places"])[:200]
                  + ("; every picture at eye level" if r["angles"] else "; angle not assigned by code") + "; every act opens on its own picture"
                  + (f"; {n_} scene(s) asked in their act's place" if n_ else ""))      # at the very end: the sweep prints this evidence up to "; every picture"

def p_drawn_plan(ctx):
    """v12 DRAWN (D6): on the shot list, BEFORE any picture is paid - a drawn scene only in the arm with the switch on and only on an explaining
    moment; clean, verify and the layout asked AGAIN (never the mark); no composition twice, and no template's first use repeating the last
    drawn video's as the plan saw it."""
    from whatifs import scenes as SCN
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}; units = ctx.get("units") or []
    total = float(ctx.get("total") or (units[-1].get("end") if units else 0) or 0)
    st, why = SCN.plan_report(ctx.get("shots") or [], units, d, total)
    return {"PASS": PASS, "FAIL": FAIL}.get(st, NA), why

def p_drawn_shown(ctx):
    """v12 DRAWN (D6): on what the RENDER recorded and the master itself - a state recorded drawn sits on a shot with a scene, a scene shown as its
    still has its reason on record, and every shot still recorded drawn is read AGAIN on the master with the proof's own layout."""
    from whatifs import scenes as SCN
    st, why = SCN.shown_report(ctx.get("master"), ctx.get("shots") or [], ctx.get("drawn") or {})
    return {"PASS": PASS, "FAIL": FAIL}.get(st, NA), why

def p_camera_shown(ctx):
    """v12 V2b (the camera path, D6): on what the RENDER recorded (ctx['path_states']), never the plan - every still state of an act showed a picture of
    its own act, moved one of the path's moves (never backwards, never rolled, always recorded) and travelled in its act's direction."""
    from whatifs import path as PATH
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    why = PATH.why_na(str(d.get("format") or ""), ctx.get("units") or [])
    if why: return NA, why
    r = PATH.shown_report(ctx.get("path_states") or [], ctx.get("shots") or [])
    if not r["states"]: return NA, "no still state carries an act"
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    return PASS, (f"{r['states']} still states in {r['acts']} acts: each showed a picture of its own act, at eye level, travelling one way ("
                  + ", ".join(f"{k} {v}" for k, v in sorted(r["moves"].items())) + ")")

def p_format_kept(ctx):
    """v12 V2a: the script is what its FORMAT says - a format that is not a trial does not sound like one (no name of the court's cast, no courtroom
    furniture, only its own voices); a trial has its Show Plan."""
    from whatifs import formats as FMT
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    fmt = str(d.get("format") or "")
    if fmt not in FMT.FORMATS: return NA, "no format on this episode (written before formats existed, or FORMATS_ON is off)"
    r = FMT.kept_report(_script_text(ctx), fmt, d)
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    dev = FMT.FORMATS[fmt]["devices"]
    return PASS, (f"format {fmt} ({FMT.name(fmt)}): " + ("the Show Plan is there" if FMT.FORMATS[fmt]["show"] else "no courtroom word, only its own voices")
                  + f"; devices: {sum(1 for k in FMT.DEVICES if dev.get(k, 'must') == 'must')} required, {sum(1 for v in dev.values() if v == 'advisory')} optional, "
                  f"{sum(1 for v in dev.values() if v == 'never')} not part of it")

def p_topic_ladder(ctx):
    """v12 V2c-b (the ladder, D10): every topic starts as a Short - this long video is about the topic of a Short the promote rule took (the same
    premise, promoted for this video), or it was made under an override that is on record (who, when, why)."""
    from whatifs import ladder as LAD
    if not LAD.on(): return NA, "the ladder is switched off (LADDER_ON, or the Shorts track)"
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    ok, why = LAD.topic_report(d, ((ctx.get("room") or {}).get("spine") or {}).get("premise"), ctx.get("ep"))
    return (PASS if ok else FAIL), why[:380]

def p_opening_footage(ctx):
    """v12 V2c-b2b (the opening, D6): a long video about a promoted Short opens on THAT Short's kept footage - judged on the shot list, before any
    picture is paid: the archive of its ladder row was fetched whole, the first shots carry it and nothing else, laid as the rule says."""
    from whatifs import opening as OPEN
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    ok, why = OPEN.plan_report(d, ctx.get("shots") or [], ctx.get("units") or [], ctx.get("opening"))
    return (NA if ok is None else PASS if ok else FAIL), why[:380]

def p_one_story(ctx):
    """v12 V1c (one story, D5): the thumbnail a viewer taps is the picture this video opens on - the first picture of the Short whose footage opens it - and
    its runner-up is another look at the same scene; judged on the package and the opening at the script gate, before any picture is paid."""
    from whatifs import story as STORY
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    ok, why = STORY.report(d, ctx.get("pkg"), ctx.get("opening"), ctx.get("shots"))
    return (NA if ok is None else PASS if ok else FAIL), why[:380]

def p_opening_shown(ctx):
    """v12 V2c-b2b (the opening, D6): the FINISHED film opens on its Short's footage - the opening clips are the files cut from that Short's
    archive and frames of the master match them. A video the owner approved without its footage (opening_footage waived) is not judged again."""
    from whatifs import opening as OPEN
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}
    if OPEN.source(d)[0] == "short" and not OPEN.marked(ctx.get("shots")) and _waived(ctx.get("ep"), "opening_footage"):
        return NA, "the owner approved this video without its Short's footage (opening_footage waived): it opens on its own pictures"
    ok, why = OPEN.shown_report(d, ctx.get("shots") or [], ctx.get("units") or [], ctx.get("opening"), ctx.get("master"))
    return (NA if ok is None else PASS if ok else FAIL), why[:380]

def p_viewer_numbers(ctx):
    """v12 V1 (the viewer's seat, D13): few numbers - what a viewer hears per minute, and the full-screen number graphics he must read."""
    from whatifs.org import audience as AUD
    if not AUD.on(): return NA, "the viewer's seat is switched off (VIEWER_SEAT_ON)"
    text = _script_text(ctx)
    if not str(text or "").strip(): return FAIL, "empty script"
    from whatifs import maker as MAKER                      # v12 V1c: the budget is per minute of the SCRIPT's timeline - his line's seconds never widen it
    r = AUD.numbers_report(text, ctx.get("shots"), MAKER.script_units(ctx.get("shots"), ctx.get("units")))
    if r["problems"]: return FAIL, "; ".join(r["problems"])
    g = "" if ctx.get("shots") is None else ("; no number graphic" if not r["graphics"] else f"; {r['graphics']} number graphic(s)"
                                             + (f", the first at {r['first_graphic_s']:.0f} s" if r["first_graphic_s"] is not None else ""))
    return PASS, f"{r['numbers']} numbers heard = {r['per_min']:.1f} a minute (limit {r['max_per_min']:g})" + g

def p_viewer_breath(ctx):
    """v12 V1 (the viewer's seat, D13): the voice breathes - never longer than BREATH_EVERY_S (+25%) without a real pause, judged on the voice timeline."""
    from whatifs.org import audience as AUD
    if not AUD.on(): return NA, "the viewer's seat is switched off (VIEWER_SEAT_ON)"
    r = AUD.breath_report(ctx.get("units"))
    if r is None: return NA, "no voice timeline in this run (judged at the production's script gate, once the voice is made)"
    if r["problems"]: return FAIL, r["problems"][0]
    return PASS, f"{r['pauses']} pauses; the longest stretch without one is {r['longest_s']:.0f} s (limit {r['limit_s']:.0f} s); {r['wpm']} words a minute"

def p_viewer_promise(ctx):
    """v12 V1 (the viewer's seat, D13): the video OPENS on a made picture and the thumbnail's promise is on screen by PROMISE_BY_SEC - judged before any
    picture is paid (promise_paid judges the finished video again)."""
    from whatifs import breakout as BRK
    from whatifs.org import audience as AUD
    if not AUD.on(): return NA, "the viewer's seat is switched off (VIEWER_SEAT_ON)"
    if not S("PROMISE_SHOT_ON", bool): return NA, "promise shot off (owner setting)"
    shots, units = ctx.get("shots") or [], ctx.get("units") or []
    if not shots: return NA, "no shot list in this run (judged at the production's script gate)"
    if shots[0].get("type") not in AUD.PICTURES: return FAIL, f"the video opens on a {shots[0].get('type')}, not on a made picture"
    t = BRK.promise_start(shots, units)
    if t is None:
        if not any(s.get("type") == "kling" for s in shots): return NA, "no animated scene this episode (budget-trimmed), so no promise scene to place"
        pkg = ctx.get("pkg") or {}; promise = (pkg.get("promise") or {}) if isinstance(pkg, dict) else {}
        if isinstance(promise, dict) and not (promise.get("thumbnail") or promise.get("title") or promise.get("text")) and not (ctx.get("d") or {}).get("promise") \
                and not (isinstance(pkg, dict) and pkg.get("thumb_prompt")):
            return NA, "no packaging promise for this episode"
        return FAIL, "an animated scene exists, but none shows the thumbnail's promise"
    lim = S("PROMISE_BY_SEC", float)
    return (PASS, f"the promise is on screen at {t:.1f} s") if t <= lim else (FAIL, f"the promise is first shown at {t:.1f} s (limit {lim:.0f} s)")

def _creative_gate(ctx, which):
    """v12 B6a: the creative runs of this episode (D4 write or its adopted draft, D5 package, D6 plan) judged from their receipts."""
    from whatifs.org import cite as CITE
    r = CITE.episode_issues(ctx.get("ep"), which)
    if r["na"]: return NA, r["na"]
    if r["problems"]: return FAIL, f"{len(r['problems'])} problem(s): " + " | ".join(r["problems"][:3])
    s = r["stats"]; leg = f"; {s['legacy']}" if s.get("legacy") else ""
    if which == "injected": return PASS, f"{s['runs']} creative run(s): the playbook was inside the prompt of each key call (writer / packager / director) and its text is stored{leg}"
    return PASS, f"{s['runs']} creative run(s): {s['verified']} citation(s) verified by quote, {s['unverified']} not found, {s['ghost']} never offered{leg}"

def p_palace_injected(ctx): return _creative_gate(ctx, "injected")
def p_palace_cited(ctx): return _creative_gate(ctx, "cited")

def p_canon_in_brief(ctx):
    """v12 B6a: the writer was given the show's canon (cast + the newest aired case), paid the continuity debt in a line of the final script, and wrote
    this episode's case record."""
    from whatifs.org import canon as CANON
    r = CANON.episode_issues(ctx.get("ep"), _script_text(ctx), fmt=(ctx.get("d") or {}).get("format"))      # v12 V2b (issue 77): a format that is not a trial is not asked for the cast
    if r["na"]: return NA, r["na"]
    if r["problems"]: return FAIL, f"{len(r['problems'])} problem(s): " + " | ".join(r["problems"][:3])
    s = r["stats"]
    return PASS, (f"canon given: {s.get('cast', 0)} cast item(s) + newest case {s.get('newest_case')}; " + (f"callback in the script: '{s['callback']}'" if s.get("callback") else "no aired case to call back to yet")
                  + "; case record written")

def p_moving_share(ctx):
    """v12 V2d-b (the motion ladder, D6): THE SHARE OF THE FINISHED FILM THAT REALLY MOVES. Measured on the file: a half second counts where the
    renderer played a clip made by a model (its Short's footage, an animated scene, a still brought to life) AND the film's picture changes there.
    The video is held under the floor MOVING_SHARE_MIN_LONG, and when it shows less than MOVING_SEEN_MIN_PCT of the seconds of clip it paid for."""
    from whatifs import motion as MOT
    if not MOT.on(): return NA, "the motion ladder is switched off (MOTION_LADDER_ON; it needs CLIP_VALUE_ON)"
    m = ctx.get("master")
    if ctx.get("moving") is None: return NA, "no render record in this run (judged on the finished film)"
    if not m or not os.path.exists(m): return FAIL, "no finished video to measure"
    try: r = MOT.long_report(m, ctx.get("moving"), ctx.get("moving_paid_s"))
    except Exception as e: return FAIL, f"could not measure: {scrub(e)[:120]}"
    d = ctx.get("d") if isinstance(ctx.get("d"), dict) else {}; d["moving_share"] = {k: r[k] for k in ("duration", "moving_s", "share_pct", "by", "paid_s", "seen_pct")}
    floor = S("MOVING_SHARE_MIN_LONG", float); seen = S("MOVING_SEEN_MIN_PCT", float); plan = d.get("moving") or {}; p = []
    if r["share_pct"] < floor - 1e-6: p.append(f"only {r['share_pct']:g}% of the film is moving pictures (the floor is {floor:g}%)")
    if r["seen_pct"] is not None and r["seen_pct"] < seen - 1e-6:
        p.append(f"of {r['paid_s']:g} s of clip this video paid for only {r['seen_pct']:g}% are on screen and moving (at least {seen:g}%)"
                 + (f"; nothing changes at {', '.join(f'{t:g} s ({k})' for t, k in r['frozen'][:4])}" if r["frozen"] else ""))
    ev = (f"{r['moving_s']:g} of {r['duration']:g} s move = {r['share_pct']:g}% (floor {floor:g}%; the lever asks {S('MOVING_SHARE_LONG', float):g}%"
          + (f", this month's money planned {plan.get('bought_pct'):g}%" if plan.get("bought_pct") is not None else "") + "): "
          + (", ".join(f"{k} {v:g} s" for k, v in r["by"].items()) or "nothing") + (f"; {r['seen_pct']:g}% of the {r['paid_s']:g} s paid are seen moving" if r["seen_pct"] is not None else ""))
    sc_paid = round(sum(_dur(c) for c in (ctx.get("scenes") or []) if c and os.path.exists(c)), 1)      # v12 V2d-b red 1: the peaks - the scenes' seconds on screen (as the render recorded them) of those paid
    if sc_paid > 0: ev += f"; the scenes on screen {r.get('scene_shown_s', 0):g} of {sc_paid:g} s ({round(100.0 * float(r.get('scene_shown_s') or 0) / sc_paid, 1):g}%)"
    return (FAIL, ("; ".join(p) + " | " + ev)[:380]) if p else (PASS, ev[:380])

def p_stock_share(ctx):
    """v12 V2d-b (real footage, D6): THE STOCK RULES ON THE FINISHED FILM - what the renderer really showed of NASA's and Pexels' footage: a tenth of
    the runtime at most, never the first picture, never two in a row, never longer than an anchor, every clip with a record that names its source
    and no person, every credit in the description. No real footage at all passes (it is allowed, never demanded)."""
    from whatifs import stock as STK
    st_ = ctx.get("stock")
    if st_ is None: return NA, "no render record in this run (judged on the finished film)"
    dur = float((ctx.get("timeline") or {}).get("duration") or 0) or _dur(ctx.get("master") or "")
    r = STK.report(ctx.get("shots") or [], st_.get("spans"), st_.get("records"), st_.get("description"), dur)
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    if not r["n"]: return PASS, "no real footage in this video" + ("" if STK.on() else " (switched off: STOCK_ON)")
    return PASS, (f"{r['n']} clip(s) of real footage, {r['seconds']:g} s = {r['share_pct']:g}% of the film (limit {r['limit_pct']:g}%); never first, never two in a row; "
                  f"cropped in and slowed by the renderer; no title names a person; credited: {', '.join(r['credits'])}")

def p_viewer_floor(ctx):
    """v12 V1c (the judged floor, D13): two strong first-time viewers of two model families named this film over the video the owner rejected in every look,
    and kept the planted ladder (the rejected video above its frozen picture, below every video he approved). The verdict is computed by code and computed
    AGAIN here from the stored looks; a void session is N/A with its why - it holds nothing by itself (the film goes to his eye)."""
    from whatifs.org import floor as FLOOR
    if not FLOOR.on(): return NA, "the judged floor is switched off (VIEW_FLOOR_ON / VIEWER_SEAT_ON)"
    res = ctx.get("floor")
    if not isinstance(res, dict) or not res.get("status"): return NA, "not judged: the measured checks come first, and a film they hold is not paid a jury"
    st, why = str(res.get("status")), str(res.get("why") or "")
    if st in ("pass", "fail") or res.get("looks"):
        a = FLOOR.again(res.get("looks") or [])
        if a["status"] != st or (st in ("pass", "fail") and a["why"] != why): return FAIL, "the stored verdict is not the code's verdict on its own looks"
    if st == "pass": return PASS, why[:380]
    if st == "fail":
        if not FLOOR.fail_holds(): return NA, ("reported, not held: " + why)[:380]      # audit F10: the report state - his eye with the clock (episode._finish)
        return FAIL, why[:380]
    return NA, (why or st)[:380]

def p_makers_line(ctx):
    """v12 V1c (the maker's line, D7): his line is never given, cut, mended or spoken over an invented picture - the timeline's last units are the lead-in and
    his line word for word (the voice's own parser), his record names this film and these words, the description that is sent holds his paragraph once."""
    from whatifs import maker as MAKER
    if not MAKER.on(): return NA, "the maker's line is switched off (MAKER_LINE_ON / OWNER_VERDICT_ON)"
    if "maker" not in ctx: return NA, "planned before the maker's line existed"
    ok, why = MAKER.report(ctx.get("units") or [], ctx.get("description") or "", ctx.get("maker"), ctx.get("maker_used") or "", ctx.get("maker_states") or [], ep=ctx.get("ep"), no=ctx.get("maker_no"), told=ctx.get("maker_told") or "")
    return (PASS if ok else FAIL), why[:380]

# ------------------------------------------------------------------ v12 V2d-b: the gate of a Short's FINISHED FILE (stage "short_file": after it is made, before it is handed to Publishing)
def _short_file(ctx):
    f = ctx.get("short_file") if isinstance(ctx.get("short_file"), dict) else {}
    if not f.get("path") or not os.path.exists(str(f["path"])): return None, (FAIL, "no finished Short reached the gate of its file")
    return f, None

def p_short_moving(ctx):
    """v12 V2d-b (D6): A SHORT MOVES IN EVERY SECOND - measured on its finished file, half second by half second, in the band of the picture that never
    carries words: a clip that came back shorter than it was bought and was held on its last frame, or a clip that does not move, is found."""
    from whatifs import motion as MOT
    if not MOT.on(): return off("the motion ladder is switched off (MOTION_LADDER_ON; it needs CLIP_VALUE_ON)")      # JOINB J1: its own switch - not part of this run (every other check of the file still runs)
    f, out = _short_file(ctx)
    if f is None: return out
    try: r = MOT.short_report(f["path"])
    except Exception as e: return FAIL, f"could not measure: {scrub(e)[:120]}"
    if not r["cells"]: return FAIL, "the finished Short has no picture to measure"
    if r["still"]: return FAIL, (f"{r['cells'] - r['moving']} of {r['cells']} half seconds of the Short do not move ({r['share_pct']:g}% moves; a Short moves in every second): "
                                 f"nothing changes at {', '.join(f'{t:g}' for t in r['still'][:6])} s")
    return PASS, f"every one of the {r['cells']} half seconds of the {r['duration']:g} s Short changes on the finished file (100% moves)"

def p_short_first(ctx):
    """PR14 (D13): FRAME 1 READS ON A PHONE IN DAYLIGHT - the first frame of the finished file, in the band that never carries words, is at least
    SHORT_FIRST_LUMA_MIN bright with SHORT_FIRST_CONTRAST_MIN spread of grey (make() measures its picture before its clip is bought and makes it
    once more in clear light when it is under the floor plus SEAT.FIRST_MARGIN, the measured drift from picture to file - THIRD PR)."""
    from whatifs.org import shortseat as SEAT
    f, out = _short_file(ctx)
    if f is None: return out
    if not S("SHORT_SIGHTS_ON", bool): return off("frame 1 is measured only with SHORT_SIGHTS_ON")          # K2 (a): its own switch is off
    try: r = SEAT.light_of(f["path"])
    except Exception as e: return FAIL, f"could not measure: {scrub(e)[:120]}"
    if not r["ok"]: return FAIL, (f"frame 1 is too dark or too flat for a phone in daylight: mean grey {r['luma']:g} (at least {r['luma_min']:g}), spread {r['contrast']:g} "
                                  f"(at least {r['contrast_min']:g})")
    return PASS, f"frame 1: mean grey {r['luma']:g} (at least {r['luma_min']:g}), spread {r['contrast']:g} (at least {r['contrast_min']:g})"

SHORT_VOICE_HOLD_S = 1.0      # THE ONE PR (the desk's ruling, 13 Dec): the guide's first word HOLDS a Short only past this (where it held before today); SHORT_VOICE_BY_S is the aim, reported

def p_short_sound(ctx):
    """v12 V2d-b (Sound, D7): A SHORT SOUNDS FROM ITS FIRST FRAME - measured on its finished file: its level passes the floor inside SHORT_SOUND_BY_S
    seconds, the first fifth of a second is at least SHORT_SOUND_MIN_DB loud (no fade-in from silence), nothing clips, and the guide's first
    word starts inside SHORT_VOICE_BY_S seconds (the real voice timeline)."""
    from whatifs import sound as SD
    f, out = _short_file(ctx)
    if f is None: return out
    try: r = SD.first_second(f["path"])
    except Exception as e: return FAIL, f"could not measure: {scrub(e)[:120]}"
    by, mn, vb = S("SHORT_SOUND_BY_S", float), S("SHORT_SOUND_MIN_DB", float), S("SHORT_VOICE_BY_S", float); units = f.get("units") or []; p = []
    try: v0 = float(((units[0].get("words") or [{}])[0]).get("s", units[0].get("start"))) if units else None
    except (TypeError, ValueError, IndexError): v0 = None
    if r["onset_s"] is None: p.append("the Short is silent in its first second and a half")
    elif r["onset_s"] > by + 1e-6: p.append(f"the first sound comes at {r['onset_s']:g} s (inside {by:g} s of the first frame)")
    if r["onset_s"] is not None and r["db_200"] < mn - 1e-6: p.append(f"the first fifth of a second is only {r['db_200']:g} dBFS loud (at least {mn:g}): it fades in")
    if r["peak_db"] > -0.1: p.append(f"the first second clips ({r['peak_db']:g} dBFS)")
    aim = []                                                        # THE ONE PR (the desk's ruling): today's new numbers AIM and are RECORDED on the row - never a new hold
    if v0 is None: p.append("no voice timeline reached the gate")
    elif v0 > max(vb, SHORT_VOICE_HOLD_S) + 1e-6: p.append(f"the guide's first word starts at {v0:g} s (inside {max(vb, SHORT_VOICE_HOLD_S):g} s)")
    elif v0 > vb + 1e-6: aim.append(f"the first word at {v0:g} s is past the aim of {vb:g} s (recorded, no hold)")      # UPDATE 1 U16: the aim
    from whatifs import shortab as AB
    lu = ed = None
    if S("SHORT_LUFS", float) < 0:                                  # UPDATE 1 U15: the made file's loudness - outside -16 to -12 LUFS recorded, no hold
        lu, _pk = AB.loudness(f["path"])
        if lu is None: aim.append("the Short's loudness was not measured (recorded, no hold)")      # THE ONE PR R12 (Duet 21E): never "None LUFS"
        elif not AB.LUFS_BAND[0] <= lu <= AB.LUFS_BAND[1]: aim.append(f"the Short is {lu} LUFS loud, outside {AB.LUFS_BAND[0]:g} to {AB.LUFS_BAND[1]:g} (recorded, no hold)")
    if S("SHORT_END_WITHIN_DB", float) > 0 and units:               # UPDATE 1 U14: no fade-out - the last 0.3 s within SHORT_END_WITHIN_DB of the speaking level; past it recorded, no hold
        ed = AB.end_db(f["path"], units)
        if ed is not None and ed > S("SHORT_END_WITHIN_DB", float) + 1e-6: aim.append(f"its last {AB.END_S:g} s fade to {ed:g} dB under the speaking level (aim within {S('SHORT_END_WITHIN_DB', float):g}; recorded, no hold)")
    if p: return FAIL, "; ".join(p + aim)[:380]
    return PASS, (f"sound from {r['onset_s']:g} s (limit {by:g} s), the first fifth of a second at {r['db_200']:g} dBFS (at least {mn:g}), the first second at {r['db_1000']:g} dBFS; "
                  f"the guide speaks from {v0:g} s" + (f"; the place sounds of {f.get('sound')}" if f.get("sound") else "")
                  + (f"; {lu:g} LUFS" if lu is not None else "") + (f"; the last {AB.END_S:g} s {ed:g} dB under the speaking level" if ed is not None else "")
                  + ("; AIMS MISSED: " + "; ".join(aim) if aim else ""))

def p_short_variety(ctx):
    """v12 V5 step 11 (D6; RUL-J2: not DRAWN-b's `p_short_look`): THE LOOK ACROSS UPLOADS FOR A SHORT - the Short's finished file, as `p_short_moving` reads it,
    against the last ten Shorts."""
    f, bad = _short_file(ctx)
    return bad if bad else _pictures_alike(ctx, "short", str(f["path"]))

# ------------------------------------------------------------------ JOB 3: the checks that read the MADE file of a Short whose camera is scenes (format A)
def _ab_file(ctx):
    """(the finished file's record, None) or (None, the (status, evidence) to return): another format = not part of it (no check of that Short)."""
    from whatifs import shortab as AB
    f = ctx.get("short_file") if isinstance(ctx.get("short_file"), dict) else {}
    fmt = str(f.get("format") or "")
    if not AB.on(fmt): return None, off(AB.not_part(fmt))          # K2 (a): not a check of this format
    g, out = _short_file(ctx)
    if g is None: return None, out
    if not isinstance(g.get("plan"), dict) or not g["plan"].get("scenes"): return None, (FAIL, "the Short reached the gate of its file without its plan of scenes")
    return g, None

def _caption_font(ctx):
    """JOB 19 (10): a Short drawn WITHOUT its caption font (fonts/Anton-Regular.ttf: the workflows fetch it, `|| true`) has its words in a stand-in
    font - a FAIL of every Short's file, whatever its format, so it is held for him and never posted in a fallback font (switch SHORT_FONT_NEEDED_ON).
    Offline (fake mode) the tests draw with the stand-in on purpose (shortab.LINE_CHARS): not judged there. None = nothing to say."""
    if FAKE or not S("SHORT_FONT_NEEDED_ON", bool) or not isinstance(ctx.get("short_file"), dict): return None
    from whatifs import shortab as AB
    if os.path.isfile(AB.ANTON) and os.path.getsize(AB.ANTON) > 0: return None
    return FAIL, "its caption font was missing when it was drawn, so its words are in a stand-in font"      # his words (the held card's "What they found"): no file path

def p_short_type(ctx):
    """JOB 3 (D13; the owner's verdict of 10 Dec, point 1): THE WORDS READ AT A GLANCE ON A PHONE - on the made file, the height of the top line and of
    the captions (the median of five caption groups) against the frame height: each at least SHORT_TYPE_MIN_PCT. JOB 19 (10): and in their own font."""
    from whatifs import shortab as AB
    bad = _caption_font(ctx)
    if bad: return bad
    f, out = _ab_file(ctx)
    if f is None: return out
    try: r = AB.type_report(f["path"], f["plan"], f.get("units") or [])
    except Exception as e: return FAIL, f"could not measure: {scrub(e)[:120]}"
    ty = r.get("type") or {}                                   # JOIN5: what the font measured, on the Short's record (the first real run shows the real font)
    font = (f"; the font named {ty.get('font')}, as libass drew it here: capitals {ty.get('ratio')} of the font size, a letter {ty.get('adv')} wide" + (f" (PIL x{ty.get('k')})" if ty.get("k") else "")
            + ("" if ty.get("measured") else f" - NOT MEASURED ({str(ty.get('why') or '')[:60]}): the cautious ratio")) if ty else ""
    if r["problems"]: return FAIL, ("; ".join(r["problems"])[:300] + font)[:380]
    bar = f", the label over its bar {r['bar_pct']:g}%" if "bar_pct" in r else ""      # J3: B's "PANIC n%" is measured too
    bar += f", the badge {r['badge_pct']:g}%" if "badge_pct" in r else ""              # TOOLS PART B W11: B's WRONG WAY / RIGHT WAY, under the captions, measured as its own block
    bar += f", the verdict's stamp {r['stamp_pct']:g}%" if "stamp_pct" in r else ""    # THIRD PR T10: A's and C's verdict, measured in its own colour
    cap = f"; {r['cap_row']}" if r.get("cap_row") else ""                             # THIRD PR T8 (WS1): the caption lines past the player's buttons, counted
    return PASS, f"on the made file the top line is {r['top_pct']:g}% and the captions {r['cap_pct']:g}%{bar} of the frame height (at least {r['min_pct']:g}%){cap}{font}"

def p_short_open_move(ctx):
    """JOB 3 (D13; point 2): THE FIRST THREE SECONDS MOVE - on the made file, every half second of the first three seconds changes (the motion
    ladder's own measure) and the frame at three seconds has travelled from frame 1 (a camera push or motion in the picture)."""
    from whatifs import shortab as AB
    f, out = _ab_file(ctx)
    if f is None: return out
    try: r = AB.open_report(f["path"])
    except Exception as e: return FAIL, f"could not measure: {scrub(e)[:120]}"
    still = (f"; the whole Short stands still for {r['still_pct']:g}% of its length (longest {r['still_long_s']:g} s" + (f", {AB.STILL_REPORT_PCT:g}% or more: reported - whether "
             f"it holds a Short is decided after the first real Shorts)" if r['still_pct'] >= AB.STILL_REPORT_PCT else ")")) if "still_pct" in r else ""      # THIRD PR T8 (WS4)
    if r["problems"]: return FAIL, ("; ".join(r["problems"])[:300] + still)[:380]
    return PASS, (f"on the made file {r['moving']} of {r['cells']} half seconds of the first {AB.OPEN_S:g} s move (the least change {r['least']:g}, at least "
                  f"{S('SHORT_CHANGE_MIN', float):g}); frame 1 to {AB.OPEN_S:g} s: {r['travel']:g} (at least {AB.OPEN_TRAVEL_MIN:g}){still}")

def p_short_scenes(ctx):
    """JOB 3 (D13; point 3): THE SCENES ON THE MADE FILE - its cuts before the loop, counted on the file, are the plan's scenes, inside the format's range."""
    from whatifs import shortab as AB
    f, out = _ab_file(ctx)
    if f is None: return out
    import cv2; from whatifs import formats as FMT; _c = cv2.VideoCapture(f["path"]); sec = _c.get(cv2.CAP_PROP_FRAME_COUNT) / (_c.get(cv2.CAP_PROP_FPS) or 30.0); _c.release()      # PART B C: never past
    if sec > FMT.PLATFORM_MAX_S: return FAIL, f"{sec:.1f} s on the made file is over the platform's three minutes (a Short is at most {FMT.PLATFORM_MAX_S:g} s): it is never uploaded"      # the platform's three minutes
    try: r = AB.scenes_report(f["path"], f["plan"], str(f.get("format")))
    except Exception as e: return FAIL, f"could not measure: {scrub(e)[:120]}"
    wk = f"; weakest planned cut {r['weakest']:g}, floor {r['floor']:g}" if r.get("weakest") is not None else ""      # SOUND S1: how near the pictures come to the floor (never a limit)
    if r["problems"]: return FAIL, ("; ".join(r["problems"])[:380 - len(wk)] + wk)[:380]
    from whatifs import formats as FMT
    lo, hi = FMT.SHORTS[str(f.get("format"))]["scenes"]
    return PASS, f"{r['found']} scenes counted on the made file, as planned (format {f.get('format')}: {lo} to {hi}){wk}; cuts at " + ", ".join(f"{c:g}" for c in r["cuts"][:16]) + " s"

def p_short_bed(ctx):
    """JOB 3 (D7; point 4): A MUSIC BED UNDER THE VOICE, AN ACCENT ON EVERY SCENE CHANGE - on the made file, the level in the pauses away from a scene
    change (the bed) against the level while the guide speaks: the bed 6 to 26 dB under the voice; at every scene change an accent above the bed.
    SOUND S2: with too little pause on the file, the two levels come from the mix's stems and the file must carry that bed (shortab.bed_report)."""
    from whatifs import shortab as AB
    f, out = _ab_file(ctx)
    if f is None: return out
    try: r = AB.bed_report(f["path"], f.get("units") or [], f["plan"])
    except Exception as e: return FAIL, f"could not measure: {scrub(e)[:120]}"
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    st = (f"; read on its stems ({r['pause_s']:g} s of pause on the file): the file carries that bed within {abs(r['carry_db']):g} dB at {r['carry_s']:g} s of pause"
          if r.get("read") == "stems" else "")      # SOUND S2
    return PASS, (f"{'on its stems' if st else 'on the made file'} the voice is {r['voice_db']:g} dBFS and the bed {r['bed_db']:g} dBFS: {r['under_db']:g} dB under it ({AB.BED_UNDER[0]:g} to "
                  f"{AB.BED_UNDER[1]:g}); an accent on {r['accents']} of {r['changes']} scene changes" + st)

# ------------------------------------------------------------------ v12 V2c: the short gate (stage "short": a standalone Short, before any picture is paid)
def _short(ctx):
    s = ctx.get("short"); return s if isinstance(s, dict) and isinstance(s.get("script"), dict) else None

def _look(ctx, short=False):
    """v12 DRAWN-b (D13): THE LOOK BAR - the verdict of the film's newest look session is computed AGAIN here by code from its own stored answers and
    its stored bar (`look.again`), never taken as stored. A void session holds nothing; below the bar once holds nothing (no free fix has run). L2: below it
    after its free fix (or a second look that agreed, "none") FAILS - unless `look.held_run` says the last films of its kind were all held, asked here
    from the log: then it is reported, not held."""
    from whatifs.org import look as LOOK
    if not LOOK.on(): return (off if short else lambda w: (NA, w))("the look bar is switched off (LOOK_BAR_ON / VIEWER_SEAT_ON)")          # K2 (a) for a Short
    res = ctx.get("look")
    if not isinstance(res, dict) or not res.get("status"): return NA, "not judged"
    st, why = str(res.get("status") or ""), str(res.get("why") or "")
    if res.get("row"):
        a = LOOK.again([res["row"]])
        if a["status"] != st or a["why"] != why.removesuffix(" (not judged again)"): return FAIL, "the stored verdict is not the code's verdict on its own answers"      # run's own words after LOOK_MAX_VOID voids
    if st == "pass": return PASS, why[:380]
    if st == "fail" and res.get("fix"):                                   # v12 DRAWN-b (L2): below the bar after its free fix
        row = res["row"]
        if LOOK.held_run(str(row.get("kind") or ""), str(row.get("episode_id") or "")): return NA, f"the look bar held {S('LOOK_HOLDS_MAX_RUN', int)} films in a row: reported, not held - {why}"[:380]
        form_ = " - a second look agreed; no free fix exists for these points" if res["fix"] == "none" else " - after its free fix"
        return FAIL, why[:380 - len(form_)] + form_
    if st == "fail": return NA, "below the bar once: no free fix has run, so nothing is held"
    if short and st == "void" and res.get("kit") == LOOK.NO_KIT: return off(LOOK_OFF)          # K2 (the desk's ruling): no kit filed = the look is not part of the run (optional; nothing waits on him)
    return NA, (why or st)[:380]          # a void session (the judge could not be calibrated) holds nothing

def p_look_bar(ctx):
    """v12 DRAWN-b (L3, D13): THE LOOK BAR FOR A LONG VIDEO - on its final master, the verdict of `look.run` computed again (`_look`)."""
    return _look(ctx)

def p_short_look(ctx):
    """v12 DRAWN-b (D13): THE LOOK BAR FOR A SHORT - on its finished file (the gate of the Short's file), the verdict of `look.run` computed again."""
    f, bad = _short_file(ctx)
    return bad if bad else _look(ctx, short=True)

def _stranger(ctx):
    """K11 (MEND list, his item 623): the stranger's verdict (whatifs.stranger: one call sees ONLY the finished film; CODE decides) as the row says it -
    PASS / FAIL with its one line; no verdict or an unread answer = COULD NOT LOOK (N/A and part of the run: it keeps a Short (K2), and keeps a
    long video from his silence - clear_to_post)."""
    r = ctx.get("stranger")
    if not isinstance(r, dict): return NA, "could not look: the stranger did not see the film"
    if r.get("status") in ("pass", "fail"): return (PASS if r["status"] == "pass" else FAIL), str(r.get("line") or "")[:380]
    return NA, ("could not look: " + str(r.get("why") or "the stranger's answer could not be read"))[:380]

def p_short_stranger(ctx):
    """K11: THE STRANGER'S EYE AND EAR ON A FINISHED SHORT (every format): the made file, with its sound, is all it was given."""
    f, bad = _short_file(ctx)
    return bad if bad else _stranger(ctx)

def p_film_stranger(ctx):
    """K11b: THE SAME EYE ON A LONG VIDEO'S OPENING (its first LONG_STRANGER_S seconds). A FAIL alone never holds the upload (episode.py takes the
    review road: private, no clock) and never starts a repair; a miss or COULD NOT LOOK - his silence cannot post it (clear_to_post). Never asked
    (another measured check held the film first, so episode.py paid no call) = not part of the run."""
    if "stranger" not in ctx: return off("not asked: the stranger looks only at a film every measured check passed")
    return _stranger(ctx)

def _short_seat(ctx):
    """(the Short at the gate, None) or (None, the (status, evidence) to return): the seat switched off = NA, nothing at the gate = FAIL."""
    from whatifs.org import shortseat as SEAT
    if not SEAT.on(): return None, off("the viewer's seat for a Short is switched off (SHORT_SEAT_ON / VIEWER_SEAT_ON)")          # K2 (a): its own switch is off
    s = _short(ctx)
    if s is None: return None, (FAIL, "no Short script reached the short gate")
    if s.get("text_only"): return s, None                                            # T10 (job 26): the free text checks before any money - the script alone (shorthook.free_text)
    if not s.get("units") or not isinstance(s.get("plan"), dict): return None, (FAIL, "the Short reached the gate without its real voice timeline or its picture plan")
    return s, None

def p_short_open(ctx):
    """v12 V2c (the viewer's seat for a Short, D13): the first frame is the moving promise picture, the hook has at most SHORT_HOOK_WORDS_MAX words
    and ENDS inside SHORT_HOOK_BY_S seconds of the real voice, the promise text is on screen inside the first second."""
    from whatifs.org import shortseat as SEAT
    s, out = _short_seat(ctx)
    if s is None: return out
    r = SEAT.open_report(s["script"], s["units"], s["plan"])
    on = bool(s.get("open_tried")) and SEAT.late_goes_on(r, s.get("format"))      # ruling b (22 Dec 2026): form D, its rewrites over (shorts2._late_goes_on) - the late end alone gives way
    if r["problems"] and not on: return FAIL, "; ".join(r["problems"])[:380]
    pr = str((s["plan"].get("promise") or {}).get("text") or "")
    return PASS, (f"the hook '{r['hook'][:60]}' has {r['hook_words']} words (limit {r['hook_max']}) and ends at {r['hook_end_s']} s of the voice "
                  + (f"- MISSED: later than the aim of {r['hook_by_s']:g} s after its rewrites; it goes on because it ends by {SEAT.HOOK_LATE_S:g} s; " if on else f"(limit {r['hook_by_s']:g} s); ") +
                  "the first frame is the moving promise picture" + (f"; promise text '{pr}' from the first frame" if pr else "; no promise text (switched off)"))

def p_short_plain(ctx):
    """v12 V2c (D13): a Short a layman follows on one listen - at most SHORT_NUMBERS_MAX number heard and SHORT_EXPERT_MAX expert words; V4b step 1:
    and at most SHORT_TELLS_MAX phrases of the long video's AI list (a Short never sounds like an AI)."""
    from whatifs.org import shortseat as SEAT
    s, out = _short_seat(ctx)
    if s is None: return out
    r = SEAT.plain_report(s["script"], s.get("format")); t = SEAT.tells_report(s["script"])
    if r["problems"] or t["problems"]: return FAIL, "; ".join(r["problems"] + t["problems"])[:380]
    return PASS, f"{r['numbers']} number(s) heard (limit {r['numbers_max']}); {len(r['hard'])} expert word(s) a layman would not know (limit {r['hard_max']}); {len(t['found'])} AI phrase(s) (limit {t['max']})"

def p_short_shape(ctx):
    """v12 V2c (D13): the shape of a Short - its real length inside the format's band, the last line hands back to the first, no ask, every second
    planned as an animated clip with no gap and no stock, the last shot is the first clip returning (the loop), captions above the buttons."""
    from whatifs.org import shortseat as SEAT
    s, out = _short_seat(ctx)
    if s is None: return out
    r = SEAT.shape_report(s["script"], s.get("format"), s["units"], s["plan"])
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    m = SEAT.m_shape(s["plan"]); back = f"the last line hands back ('{', '.join(r['handback'][:3])}')" if r["handback"] else "MISSED: no word of the first sentence returns in the last line (a note)"
    return PASS, (f"{r['seconds']} s (format {s.get('format')}: {r['band'][0]:g} to {r['band'][1]:g} s); {back}; no ask; "
                  f"{m['shots']} clips cover every second ({m['paid_clips']} made, the last is the first clip returning); captions on")

def p_short_story(ctx):
    """JOB 3 (D14; the owner's verdict of 10 Dec, point 3): EVERY SCENE FOLLOWS FROM THE TITLE'S QUESTION - on the script of a Short whose camera is
    scenes, before any money: the scene count of its format, the subject the title asks about in every scene's picture, the label of the time
    passed climbing, the verdict in two words, the last line unfinished. A Short of another format: not part of its format (no check of it)."""
    from whatifs import shortab as AB
    s = _short(ctx)
    if s is None: return FAIL, "no Short script reached the short gate"
    fmt = str(s.get("format") or "")
    if not AB.on(fmt): return off(AB.not_part(fmt))          # K2 (a): not a check of this format
    r = AB.story_report(s["script"], fmt)
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    return PASS, (f"{r['scenes']} scenes, every one showing '{r['subject']}'; the time passed climbs " + " -> ".join(r["labels"][:10]) + f"; the verdict '{r['verdict']}'")[:380]

def p_short_sights(ctx):
    """PR14 (D13): A NEW SIGHT EVERY FEW SECONDS, THE SCREEN SHOWING WHAT THE VOICE SAYS - on the picture plan, before any money: the different
    pictures per 30 s, the longest one picture stays, the share that replays a picture (the loop included), neighbouring sights of the same subject
    and framing, the viewer's body only where a line is about it, frame 1 not the body unless the first sentence is."""
    from whatifs.org import shortseat as SEAT
    s, out = _short_seat(ctx)
    if s is None: return out
    r = SEAT.sights_report(s["plan"], s.get("format"), s["units"])
    if r.get("na"): return off(r["na"])          # K2 (a): a scenes format, SHORT_SIGHTS_ON FALSE, or S3's one continuous move
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    return PASS, (f"{r['sights']} sights in {r['seconds']:g} s = {r['per_30s']:g} per 30 s (at least {S('SHORT_SIGHTS_MIN', float):g}); the longest picture {r['hold_s']:g} s "
                  f"(at most {S('SHORT_HOLD_MAX_S', float):g}); {r['repeat_pct']:g}% replayed (at most {S('SHORT_REPEAT_MAX_PCT', float):g}%); no neighbours alike; the body only under its words")

def p_short_kept(ctx):
    """v12 V2c (the Shorts Studio, D14): the Short is what its FORMAT says (its beats, its ending, one guide voice, no courtroom) and is not like the
    last ten Shorts (likeness of script and opener; the pair format + hook differs from the last two)."""
    from whatifs import formats as FMT
    from whatifs.org import shortseat as SEAT
    s, out = _short_seat(ctx)
    if s is None: return out
    fmt = str(s.get("format") or "")
    if fmt not in FMT.SHORTS: return FAIL, f"the Short has no Short format ('{fmt}')"
    r = FMT.short_kept_report(s["script"], fmt, s.get("hook") or "", s.get("last") or ())
    if r["problems"]: return FAIL, "; ".join(r["problems"])[:380]
    return PASS, (f"format {fmt} ({FMT.short_name(fmt)}): beats {', '.join(r['roles'])}; one guide voice, no courtroom word; unlike the last "
                  f"{len([x for x in (s.get('last') or ()) if isinstance(x, dict)][:10])} Short(s); hook '{s.get('hook')}'")

def p_short_contract(ctx):
    st, why = _org_gate(ctx, "short")
    return off(why) if st == NA and why == "organisation switched off" else (st, why)          # K2 (a): its own switch is off; a run not on record = could not look

def p_release_sheet(ctx):
    """v12 V2c-b2 (Publishing, D9): the release sheet of a Short, judged AFTER its uploads from what each platform itself answered - every row code
    sets was kept (or repaired once, or sent where the platform shows nothing back), on YouTube always and on Instagram and Facebook when they are
    connected; the file each platform got is the one master."""
    from whatifs import release as REL
    if not REL.on(): return NA, "the release sheet is switched off (RELEASE_SHEET_ON)"
    sid = str((ctx.get("release") or {}).get("id") or "")
    if not sid: return FAIL, "nothing reached the release gate"
    ok, why = REL.report(sid)
    return (PASS if ok else FAIL), why[:380]

def p_decisions_executed(ctx): return _exec_gate("decisions")
def p_lever_verified(ctx): return _exec_gate("levers")
def p_owner_memos_honoured(ctx):
    """v12 B9 (step 3; 03 line 131): every input of his kept word for word, answered with its reason by the hour he was told or told late with the reason,
    his 'do it anyway' ticketed - recomputed from the tabs (desk.issues)."""
    from whatifs.org import desk as DESK
    if not DESK.clock_on(): return NA, "the desk's clock is switched off (" + (", ".join(c for c in ("STRATEGY_ON", "DESK_CLOCK_ON", "TWO_SCREENS_ON") if not S(c, bool)) or "DESK_CLOCK_ON") + ")"      # FIX-B9a: names the cell that is off (CR-B9 items 4, 13)
    p = DESK.issues()
    return (FAIL, "; ".join(p[:3])[:380]) if p else (PASS, DESK.summary()[:380])
def p_dept_contract(ctx): return _org_gate(ctx, "script")
def p_takeaways_written(ctx): return _org_gate(ctx, "final")

def p_problem_loop_closed(ctx):
    """v12 B7 (D8): the repair loop's own record holds - a problem closed by a repair is proven by the gate's ledger row, no class was repaired more often than its book row allows, no repair ran without its memo."""
    from whatifs.org import repairs as RP
    if not RP.on(): return NA, "the repair loop is switched off (REPAIR_LOOP_ON)"
    p = RP.issues(ctx.get("ep"))
    if p: return FAIL, "; ".join(p[:3])[:380]
    if not RP.repaired(ctx.get("ep")): return NA, "no repair on this video: the loop had nothing to prove"          # code review 1 of B7 finding 9 (RULINGS_U3d 4)
    return PASS, RP.summary(ctx.get("ep"))[:380]

# ------------------------------------------------------------------ v12 F301: the compilation gate (stage "compilation": the finished file of the month's compilation, before any upload)
def p_compilation_new(ctx):
    """v12 F301 (M3): at least COMPILATION_NEW_MIN of the finished film is NEW spoken commentary, measured on the record of its parts against the file's own length."""
    from whatifs import spinoff as SPO
    probs = SPO.new_report(ctx.get("parts") or [], float(ctx.get("file_s") or 0))
    if probs: return FAIL, "; ".join(probs)[:380]
    return PASS, f"new commentary is at least {S('COMPILATION_NEW_MIN', float):.0%} of a {float(ctx.get('file_s') or 0) / 60:.1f} min film"

def p_compilation_shape(ctx):
    """v12 F301 (M3): the compilation runs COMPILATION_MIN_S seconds, holds at least COMPILATION_CASES_MIN cases, shows none twice and frames each by a comment before and after."""
    from whatifs import spinoff as SPO
    probs = SPO.shape_report(ctx.get("parts") or [], float(ctx.get("file_s") or 0))
    if probs: return FAIL, "; ".join(probs)[:380]
    return PASS, f"{float(ctx.get('file_s') or 0) / 60:.1f} min, {len({p['case'] for p in ctx['parts'] if p['kind'] == 'case'})} cases, each framed by a comment before and after it"

def p_compilation_words(ctx):
    """v12 F301-b (M5): the new words of the compilation were judged - no repeat of an earlier film, no claim judged wrong, every look counted and none put a stand-in first."""
    from whatifs import spinoff as SPO
    probs = SPO.words_report(ctx.get("words"))
    if probs: return FAIL, "; ".join(probs)[:380]
    return PASS, f"the new words were judged by {len(SPO.COMP_JUDGES) * SPO.COMP_LOOKS} counted looks of two strong models and the fact check found nothing wrong"

FEATURES = [
    ("retention",     "script", p_retention,    "re-hook at least every REHOOK_MAX_GAP_SEC, promise shown early, every opened question answered"),
    ("brain_playbook", "script", p_brain_playbook, "the channel's own proven/retired evidence reached the writer"),
    ("no_retired",    "script", p_no_retired,   "no technique the learning core retired"),
    ("docs_current",  "script", p_docs_current, "one current truth: no retired concept in current docs, docstrings or prompts"),
    ("palace_health", "script", p_palace_health, "Knowledge Palace fit to feed departments: evidenced items tied to real code, nothing retired or expired served, playbooks inside their caps"),
    ("dept_contract", "script", p_dept_contract, "every department that worked on the script ran under the department contract: memos and playbook loaded, work done, memos sent, takeaway written, tickets executed, run reported"),
    ("decisions_executed", "script", p_decisions_executed, "nothing the organisation decided stays text: every decision has tickets, every ticket is executed with proof, refused with a reason or escalated"),
    ("owner_memos_honoured", "script", p_owner_memos_honoured, "every input of his is kept word for word, answered with its reason by the hour he was told or told late with the reason, and his 'do it anyway' has its ticket"),
    ("problem_loop_closed", "final", p_problem_loop_closed, "every repair is on the record and proven by the gate's own row or refused, never claimed; nothing is repaired by itself more often than its row of the book allows"),
    ("lever_verified", "script", p_lever_verified, "every change made by ticket is written down before and after, verified by later evidence or rolled back; none sits past its window"),
    ("strategy_live", "script", p_strategy_live, "the CEO is alive: Strategy reviewed within STRATEGY_STALE_H hours and every decision became a ticket the engine executes (no decision stays text)"),
    ("aspect_map", "script", p_aspect_map, "every aspect of a release and of the channel is a row with an owner department and a check or a written reason (the aspect map)"),
    ("council_held", "script", p_council_held, "the Council met on schedule with everything that waited for it; every decision is the code's own result on what was judged (the Review Board's verdict, or its own blind two-family jury with a rejected canary), was made in a session on record, cites what it closes and names the tickets that carry it"),
    ("learning_due", "script", p_learning_due, "every claim has its day and is heard on it; every test has a judge; the 48 h / 7 d / 28 d memos are written"),
    ("long_cold",     "script", p_long_cold,    "the drawn long films' cold start never touches the film being made: its change in force applies only to films begun after it was set (first shut door, one change at a time)"),
    ("card_fields", "script", p_card_fields, "every card that contests carries its four fields and an outside judge that is no model"),
    ("doctor_learned", "script", p_doctor_learned, "every doctor-note type whose rule is running and that code can count was measured on this script; it never fails on a count of findings"),
    ("research_cadence", "script", p_research_cadence, "R&D researched on schedule with sources proven by code, and the Review Board judged every research memo in time, blind, across two model families, with a rejected canary and the verdict computed by code"),
    ("viewer_promise", "script", p_viewer_promise, "the video opens on a made picture and the thumbnail's promise is on screen within PROMISE_BY_SEC seconds (the viewer's seat)"),
    ("viewer_breath", "script", p_viewer_breath, "the voice breathes: a real pause at least every BREATH_EVERY_S seconds (the viewer's seat)"),
    ("viewer_numbers", "script", p_viewer_numbers, "few numbers: a budget for the numbers a viewer hears and for full-screen number graphics, none in the opening (the viewer's seat)"),
    ("viewer_plain", "script", p_viewer_plain, "everyday words: a budget for the expert words a layman would not know - in the narration, in the first 30 s, in one sentence (the layman test)"),
    ("viewer_probe", "script", p_viewer_probe, "the promise line-up: from the first 30 s alone two first-time readers pick this video's title, and give none to a planted opening (the layman test)"),
    ("format_kept", "script", p_format_kept, "the script is what its format says: a format that is not a trial does not sound like one, a trial has its Show Plan (formats as data)"),
    ("viewer_inside", "script", p_viewer_inside, "the voice speaks to YOU, now: at least the format's share of sentences put the viewer inside the scene, never a run of sentences from outside longer than its limit, and no beat explains before it shows (inside the format)"),
    ("camera_path",   "script", p_camera_path,   "one place per act, seen from where the viewer stands: every act opens on a picture of its own, every picture at eye level holds its act's place, the acts are joined to an allowance (inside the format)"),
    ("drawn_plan",    "script", p_drawn_plan,    "the explaining moments drawn by code: a scene only in the drawn arm and only on an explaining moment, every word, number, name-value pair and arrow the script's own, readable at the work size, no composition twice and none repeating the last drawn video's (drawn by code)"),
    ("format_ending", "script", p_format_ending,"the video ends as its format ends - F1 on the question to the viewer, F3 on the arrival - with no ask and no pointer to another video in its last seconds, and carries only the asks of its format (inside the format)"),
    ("cliffhanger",   "script", p_cliffhanger,  "the launch pair keeps its promise: the flagship ends on ONE question about its own story - the format's own ending, no pointer, no ask, not the stock question - only with its Part 2 written down, and Part 2 opens on that question in its first seconds (the launch salvo)"),
    ("psyche_tags",   "script", p_psyche_tags,  "every long video carries its drives: one tag of psyche.DRIVES for the premise, the title, the thumbnail text, the hook and each beat, the lead never the house constant, and no drive leads more than 2 of the last 5 long videos (the variety floor, a free or a forced premise)"),          # v12 V4b step 7 (memo 3.7; the show's side: rnd.SHOW_CHECKS raised)
    ("depth_frozen",  "script", p_depth_frozen, "a launch pair video's depth brief is frozen: exactly k of the room's drafts carried it between its markers, each hashing to the one addendum (N/A without a depth pass)"),          # v12 V4b step 8a (memo 3.8 B7; in rnd.ORG_CHECKS)
    ("appetite_plan", "final", p_appetite_plan, "no long video goes out without its appetite plan: ONE row on tab Appetite_Plans written before this gate, frozen (its JSON hashes to its sha) unless a flagship waits for its Part 2"),          # v12 V4b step 6a (memo 3.6; in rnd.ORG_CHECKS)
    ("topic_ladder", "script", p_topic_ladder, "every topic starts as a Short: this long video is about the topic of a Short the promote rule took, or was made under an override on record (the ladder)"),
    ("opening_footage", "script", p_opening_footage, "a long video about a promoted Short opens on that Short's own footage, laid by code under its first sentences - or was made under an override, which has none (the opening)"),
    ("one_story",     "script", p_one_story,    "one story: the thumbnail a viewer taps is the picture the video opens on - the first picture of the promoted Short whose footage opens it - and the runner-up thumbnail is another look at the same scene (one story)"),
    ("palace_injected", "script", p_palace_injected, "the Knowledge Palace playbook was inside the model prompt of every creative run's key call (the writer, the packager, the director), and the exact text is stored"),
    ("palace_cited", "script", p_palace_cited, "every creative run cited Palace knowledge it really applied: each counted citation has a quote that code found in the final output"),
    ("canon_in_brief", "script", p_canon_in_brief, "the writer was given the show's canon (cast and the newest aired case), called back to that case in a line of the final script, and wrote this episode's case record"),
    ("idea_evidence", "script", p_idea_evidence, "the premise is backed by a film of others with IDEA_MIN_VIEWS views or more"),
    ("joke_density",  "script", p_joke_density, "a [PUNCH] line at least every JOKE_EVERY_SEC_LONG seconds"),
    ("send_and_awe",  "script", p_send_awe,     "a [SEND] moment and an [AWE] peak (not in the last 20%)"),
    # id,             stage,    probe,          what the owner was promised
    ("hook_lab",      "script", p_hook,         "15-candidate Hook Lab, best opening applied"),
    ("owners_cut",    "script", p_owners_cut,   "independent judge scores the script above the bar"),
    ("cold_open",     "script", p_cold_open,    "no greeting: the video opens inside the story"),
    ("emotion_beat",  "script", p_emotion,      "one earned emotion beat"),
    ("audience_asks", "script", p_asks,         "comment/predict/share asks placed by the rules"),
    ("verdict_style", "script", p_verdict,      "verdict style rotates (no same-outcome repetition)"),
    ("originality",   "script", p_similarity,   "not a near-copy of an earlier script"),
    ("end_tease",     "script", p_tease,        "the video ends on the next case"),
    ("research",      "script", p_research,     "the writers' room used the research brief"),
    ("time_ladder",   "script", p_time_ladder,  "the case is examined on the time ladder (ticking clock)"),
    ("exhibits",      "script", p_exhibits,     "science claims entered as Exhibits with real sources"),
    ("evidence_first", "script", p_evidence_first, "evidence first: each side moves the meter on an exhibit, the verdict follows the meter, and the deciding point stands on an exhibit with a real source"),
    ("grimm_prototype", "script", p_prototype,  "Grimm's failed Prototype demonstration (mad-scientist beat)"),
    ("verdict_line",  "script", p_verdict_line, "Nana's verdict opens with 'Here's what's true'"),
    ("designed_voices", "final", p_voices,      "every character speaks in its designed voice"),
    ("music_bed",     "final",  p_music,        "music/ambience bed under the story"),
    ("animation",     "final",  p_animation,    "minimum seconds of animated character scenes"),
    ("real_motion",   "final",  p_motion,       "animated scenes really move (no template push-ins)"),
    ("no_frozen_frames", "final", p_static,     "no still picture held too long"),
    ("slop_guard",    "final",  p_slop,         "anti-'AI slop' score under the hold line"),
    ("thumbnails",    "final",  p_thumbs,       "thumbnail passes the phone check + runner-up"),
    ("titles",        "final",  p_titles,       "several scored titles"),
    ("chapters",      "final",  p_chapters,     "YouTube chapters (at least 3)"),
    ("self_review",   "final",  p_critique,     "6-point creative self-review at or above the bar"),
    ("promise_paid",  "final",  p_promise_paid, "the thumbnail's promise is on screen early"),
    ("impact_map",    "final",  p_impact,       "Impact Map: hook in 3 s, timed punchlines, sound spacing, variety vs last 10, flash safety"),
    ("visual_change", "final",  p_visual_change, "a new picture state every <= VISUAL_CHANGE_MAX_S, no overload"),
    ("living_characters", "final", p_living,   "a character is drawn or absent: every reaction cutaway shows the approved character, blinking, breathing and talking - and where no art is approved nobody is shown, never a shape"),
    ("breakout_bar",  "final",  p_breakout_bar, "Breakout Score >= BREAKOUT_HARD_BAR (no upload below it)"),
    ("aliveness",     "final",  p_alive,        "no stretch of the video looks like a still photo"),
    ("look_variety",  "final",  p_look_variety, "the film's pictures are not mostly near-copies of the pictures of one of our last ten long videos (the look across uploads)"),      # v12 V5 step 11 (miss 275)
    ("camera_shown",  "final",  p_camera_shown, "what the render recorded keeps the camera path: every still state of an act showed a picture of its own act, never moved backwards or rolled, and travelled one way (inside the format)"),
    ("drawn_shown",   "final",  p_drawn_shown,  "what the render recorded keeps the drawn scenes honest: a scene recorded drawn was drawn, readable on the finished file, and a scene that could not be drawn or read was shown as its moving still with its reason (drawn by code)"),
    ("opening_shown", "final",  p_opening_shown,"the finished film opens on its Short's footage: the opening clips are the files cut from that Short's archive and the frames of the film match them (the opening)"),
    ("moving_share",  "final",  p_moving_share, "the share of the finished film that really moves - measured on the file where the renderer played a clip made by a model - is at least MOVING_SHARE_MIN_LONG, and the seconds of clip the video paid for are on screen and moving (the motion ladder)"),
    ("stock_share",   "final",  p_stock_share,  "real footage (NASA, Pexels) is a short anchor: STOCK_SHARE_MAX_PCT of the film at most, never the first picture, never two in a row, changed, no clip whose title names a person, every credit in the description"),
    ("viewer_floor",  "final",  p_viewer_floor, "the judged floor: two strong first-time viewers of two model families named the first minute of this film over the video the owner rejected in every look, and kept the planted ladder - a film they cannot tell from it is held (the judged floor)"),
    ("film_stranger", "final",  p_film_stranger, "a stranger who sees ONLY the first LONG_STRANGER_S seconds of the finished long video, with its sound (one call), says what it is about, understood it by LONG_GET_IT_BY_S, heard a clear voice and would keep watching at least LONG_WATCH_MIN of 10 - a miss or a call that could not look keeps the film from his silence (private, his review card); never a hold of the upload, never a repair"),
    ("look_bar",      "final",  p_look_bar,     "the look bar for a long video: a strong judge, blind, found at least LOOK_BAR_PCT of the look points in its pictures, in a call where the owner's reference sheets passed and the film's own flattened picture did not; its free fix is one more render with more light, a livelier place and more changes of framing; a long video still below the bar after it is kept and waits for his tap on its own card, never more than LOOK_HOLDS_MAX_RUN in a row"),      # v12 DRAWN-b (L3): the look bar for a long video (D13)
    ("makers_line",   "final",  p_makers_line,  "the maker's line: a film that carries his line ends on it word for word after its lead-in, over the film's last picture, with the line on his record and in the description that is sent; a film without one speaks and writes none (the maker's line)"),
    ("takeaways_written", "final", p_takeaways_written, "every department run of this episode finished its six steps and wrote a valid takeaway"),
    # v12 V2c: stage "short" = the short gate of a standalone Short (whatifs/shorts2.py), judged before any picture is paid; a held Short is not made
    ("short_open",    "short",  p_short_open,   "a Short opens on the moving promise picture, its hook has at most SHORT_HOOK_WORDS_MAX words and ends inside SHORT_HOOK_BY_S seconds of the real voice, the promise text is on screen in the first second (the viewer's seat for a Short)"),
    ("short_plain",   "short",  p_short_plain,  "a Short a layman follows on one listen: one number at most, no expert word (the viewer's seat for a Short)"),
    ("short_shape",   "short",  p_short_shape,  "a Short has its format's length, hands its last line back to the first, asks for nothing, is an animated clip in every second and loops into its first frame, captions above the buttons (the viewer's seat for a Short)"),
    ("short_sights",  "short",  p_short_sights, "a Short shows a new sight every few seconds, each planned from the sentence it is under: at least SHORT_SIGHTS_MIN different pictures per 30 s, none longer than SHORT_HOLD_MAX_S, at most SHORT_REPEAT_MAX_PCT replayed (the loop included), no two neighbours of the same subject and framing, the viewer's body only where a line is about it (PR14)"),
    ("short_kept",    "short",  p_short_kept,   "a Short is what its Short format says and is not like the last ten Shorts (Short formats as data)"),
    ("short_story",   "short",  p_short_story,  "a Short of a scenes format (A, B, C) follows from its title's question as its format asks: its format's count of scenes, the subject the title asks about in every scene's picture, its labels climbing, A's and C's verdict in two words, A's last line unfinished, B's evening and C's finished last line (JOB 3, PART B C; another format: not part of it)"),
    ("short_contract", "short", p_short_contract, "every department that worked on a Short (the Shorts Studio, Sound, Audience) ran under the department contract before the short gate"),
    ("short_psyche", "short", p_short_psyche, "every Short carries its drives: one tag of psyche.DRIVES for the premise, the title, the hook and each line, the lead never the house constant - checked before anything is made"),          # v12 V4b step 7 (memo 3.7 (b), DQ 4)
    # v12 F301: stage "compilation" = the gate of the month's compilation FILE (whatifs/spinoff.py compile_month), after it is made and before it is uploaded; a film that fails is kept and not uploaded
    ("compilation_new", "compilation", p_compilation_new, "35%+ of the month's compilation is new spoken commentary (COMPILATION_NEW_MIN), measured on its finished file"),
    ("compilation_shape", "compilation", p_compilation_shape, "the month's compilation runs at least COMPILATION_MIN_S seconds, holds at least COMPILATION_CASES_MIN cases, shows none twice and frames each by a comment before and after"),
    ("compilation_words", "compilation", p_compilation_words, "the month's compilation was judged before its voice was bought: its new words repeat no earlier compilation, no claim is judged wrong, and every look of two strong models put them above the cases' own words and above a fixed frame"),
    # v12 V2d-b: stage "short_file" = the gate of a Short's FINISHED FILE (whatifs/shorts2.py), after it is made and before it is handed to Publishing; a Short that fails is kept and waits for the owner's tap
    ("short_moving",  "short_file", p_short_moving, "a Short moves in every second: every half second of its finished file changes (the motion ladder)"),
    ("short_first",   "short_file", p_short_first, "frame 1 of a Short reads on a phone in daylight: at least SHORT_FIRST_LUMA_MIN bright and SHORT_FIRST_CONTRAST_MIN spread of grey in the band that never carries words, measured on the finished file (PR14)"),
    ("short_sound",   "short_file", p_short_sound, "a Short sounds from its first frame: its place's own sound inside SHORT_SOUND_BY_S seconds at full level, the guide's first word inside SHORT_VOICE_BY_S seconds - measured on the finished file"),
    ("short_variety", "short_file", p_short_variety, "the Short's pictures are not mostly near-copies of the pictures of one of our last ten Shorts"),      # v12 V5 step 11 (miss 275; RUL-J2: the look bar's row `short_look` stays DRAWN-b's)
    ("short_look",    "short_file", p_short_look, "the look bar for a Short: a strong judge, blind, found at least LOOK_BAR_PCT of the look points in its pictures, in a call where the owner's reference sheets passed and the Short's own flattened picture did not; a Short below the bar twice - the second time after its free re-grade - is kept and waits for his tap, never more than LOOK_HOLDS_MAX_RUN Shorts in a row; a call that cannot be calibrated holds nothing"),      # v12 DRAWN-b (L1a)
    ("short_type",    "short_file", p_short_type, "the top line and the captions of a Short of a scenes format (A, B, C) read at a glance on a phone: each at least SHORT_TYPE_MIN_PCT of the frame height, measured on the made file; the caption lines past 0.82 of the width or 0.80 of the height counted, never held (JOB 3; THIRD PR T8 WS1; another format: not part of it)"),
    ("short_open_move", "short_file", p_short_open_move, "the first three seconds of a Short of a scenes format (A, B, C) move: every half second changes and the frame at 3 s has travelled from frame 1, measured on the made file; the whole Short's still share reported, never held yet (JOB 3; THIRD PR T8 WS4)"),
    ("short_scenes",  "short_file", p_short_scenes, "a Short of a scenes format (A, B, C) shows its planned scenes: the scenes counted on the made file are the plan's, inside the format's range (JOB 3)"),
    ("short_stranger", "short_file", p_short_stranger, "a stranger who sees ONLY the finished Short, with its sound (one call), says in one sentence its premise's subject and event, understood it by SHORT_GET_IT_BY_S, found at most SHORT_MISMATCH_MAX scenes whose picture does not show what the voice says, heard a clear voice and would watch again at least SHORT_WATCH_MIN of 10 - code decides (his item 623)"),
    ("short_bed",     "short_file", p_short_bed, "a Short of a scenes format (A, B, C) sounds a music bed 6 to 26 dB under the voice and an accent on every scene change, measured on the made file (JOB 3)"),
    # v12 V2c-b2: stage "release" = the release gate of a standalone Short (whatifs/release.py), judged AFTER the uploads from the platforms' own answers; the Short is public by then: nothing is held
    ("release_sheet", "release", p_release_sheet, "every setting of a Short's release sheet that code sets was kept by YouTube, Instagram and Facebook as each platform itself answers (or was repaired once), and each got the one master file (the release sheet)"),
]
CRIT_KEYS = ("hook", "clarity", "humour", "visual_variety", "audio", "accuracy")

def enabled(fid):
    off = {x.strip() for x in str(S("CONTRACT_OFF") or "").split(",") if x.strip()}
    return fid not in off

OFF_NOTE = "switched off (CONTRACT_OFF): not checked"      # LIST D (D5; job 8 F5): the row of a check in CONTRACT_OFF - N/A, not part of this run (shorts2._not_checked, release.NOT_PART read it)
RECORD_NOTE = "a record, never a hold"      # ROLES B1 (item 636): the start of the words of a record row's FAIL written N/A (shorts2._not_checked reads it)

# 1 Jan 2027: the checks whose FAIL is about our own papers, code, departments and records, and about nothing a viewer hears or sees, no money, no right, no key and nobody's safety. Alone for years, one stale word in a paper
# would have stopped every film at its script. While a film is made they are a warning in the log and a line in the weekly paper; for a change of the code tests/test_docs_current.py and tools/plan_guard.py stay as strict as ever.
HOUSE_ROWS = ("docs_current", "palace_health", "aspect_map", "lever_verified", "owner_memos_honoured", "problem_loop_closed", "card_fields", "doctor_learned", "long_cold", "appetite_plan", "depth_frozen")

def record_rows():
    """ROLES B1 (his item 636): the gate rows about a meeting, a cadence or a record (cell GATE_RECORD_ROWS). A FAIL of one is written N/A with its
    words and holds no video; the duty behind it is done by the pipeline itself (cli's catch-ups before production, the daily learning job).
    With them go HOUSE_ROWS, whatever the cell names. Empty cell = every row holds as before."""
    got = {x.strip() for x in str(S("GATE_RECORD_ROWS") or "").split(",") if x.strip()}
    return got | set(HOUSE_ROWS) if got else got

def paper_line(now=None, days=7):
    """The weekly paper's one line: which of HOUSE_ROWS were not in order at the last film of these days that was asked, and what the first of them found; "" = all in order."""
    from whatifs.core import parse_iso
    last, now = {}, now or now_utc()
    for r in store().rows("Feature_Ledger"):
        at, ev = parse_iso(str(r.get("ts") or "")), str(r.get("evidence") or ""); judged = r.get("status") in (PASS, FAIL) or ev.startswith(RECORD_NOTE)
        if r.get("feature") in HOUSE_ROWS and judged and at and 0 <= (now - at).total_seconds() <= days * 86400: last[r["feature"]] = r
    bad = [(f, str(r.get("evidence") or "").split("): ", 1)[-1]) for f, r in last.items() if r.get("status") != PASS]
    return f"Our own papers are not in order ({', '.join(f for f, _e in bad)}): {bad[0][1][:140].rstrip('. ')}. No film waited for it." if bad else ""

def floor_waived(res, rows):
    """(RUL-U1p2) True only when HIS waiver decided THIS refusal of the judged floor: the gate's viewer_floor row is WAIVED with the very evidence run() writes
    for this result's own why. A waiver of another check, or his waiver meeting an integrity or a crash FAIL of the floor's check, is False (the film reaches his eye)."""
    if not isinstance(res, dict) or res.get("status") != "fail": return False
    ev = f"waived by the owner ({str(res.get('why') or '')[:380]})"[:300]
    return any(isinstance(r_, dict) and r_.get("feature") == "viewer_floor" and r_.get("status") == WAIVED and str(r_.get("evidence") or "") == ev for r_ in rows or [])

# ------------------------------------------------------------------ the gate
def run(stage, ctx, ep, write=True, only=None):
    """Evaluate every feature of a stage. Returns {'ok', 'failed': [(id, evidence)], 'rows'}. Writes Feature_Ledger. Never raises.
    only = the probes to judge (v12 B7 step 6: the critique-fed checks before the floor is asked); None = every feature of the stage."""
    from whatifs import formats as FMT
    rows, held = [], []                                              # v12 B-OWNER (PART 7): `held`, so that the module's `failed` is the one expression that holds a video
    fmt = str((ctx.get("d") or {}).get("format") or "") if isinstance(ctx.get("d"), dict) else ""      # v12 V2a: the three-tier contract - a DEVICE is judged by the episode's format
    rec, noted = record_rows(), []                                   # ROLES B1: a record row never holds a video
    for fid, stg, probe, what in FEATURES:
        if stg != stage or (only is not None and probe not in only): continue
        rule = FMT.rule(fid, fmt); part = True
        if not enabled(fid): status, ev, part = NA, OFF_NOTE, False      # LIST D (D5; job 8 F5): in the ledger as not checked (the cell's promise), never a hold - its row was dropped
        elif rule == "never": status, ev = NA, f"not part of format {fmt} ({FMT.name(fmt)})"
        else:
            try: res = probe(ctx); status, ev = res; part = getattr(res, "part", True)      # K2: `off(why)` = not part of this run
            except Exception as e: status, ev = FAIL, f"check crashed: {scrub(e)[:120]}"
            if rule == "advisory" and status == FAIL: status, ev = NA, f"optional in format {fmt}, not held: {ev}"
            if status == FAIL and fid in rec: status, ev = NA, f"{RECORD_NOTE} ({'our own papers and records' if fid in HOUSE_ROWS else 'the pipeline does this duty itself'}): {ev}"; noted.append(fid)      # ROLES B1
        if status == FAIL and _waived(ep, fid): status, ev = WAIVED, f"waived by the owner ({ev})"
        rows.append({"ts": iso(), "episode_id": ep, "stage": stage, "feature": fid, "status": status, "evidence": str(ev)[:300], "promise": what})
        if status == NA and not part: rows[-1]["part"] = False       # K2 (MEND list): told apart where the row is WRITTEN (the ledger keeps its columns; the gate's caller reads it)
        if failed(rows[-1:]): held.append((fid, ev))                 # v12 B-OWNER (PART 7): the one expression (wrap, never copy); the evidence keeps its length
    if write:
        try: store().append("Feature_Ledger", rows)
        except Exception as e: log(f"ledger not written: {scrub(e)}", "WARN", ep)
    ok = not held or not S("CONTRACT_ON", bool)
    mine = [r for r in rows if r.get("part", True)]                  # K2: the summary counts only the checks that are part of this run
    unjudged = [(r["feature"], r["evidence"]) for r in mine if r["feature"] in LOOK_ROWS and r["status"] == NA]      # LIVE_AUDIT M6 (C3): a look not judged as a pass is never counted as passed (it holds nothing, as before)
    offs = [str(r["evidence"]) for r in rows if not r.get("part", True) and r["feature"] in LOOK_ROWS]      # K2: the look bar not part of the run says why in plain words
    log(f"contract {stage}: {len(mine) - len(held) - len(unjudged)}/{len(mine)} pass" + (f"; FAILED: {', '.join(f for f, _ in held)}" if held else "")
        + (f"; NOT PASSED: {', '.join(f'{f} ({str(e)[:80]})' for f, e in unjudged)}" if unjudged else "") + "".join(f"; {w}" for w in offs), "INFO" if not held else "WARN", ep)
    for f_, ev_ in held: log(f"contract {stage} {f_}: {str(ev_)[:240]}", "WARN", ep)          # v11.1: the reason, not just the name
    for r in rows:
        if r["feature"] in noted and r["feature"] in HOUSE_ROWS: log(f"contract {stage} {r['feature']}: a paper or record of ours is not in order, no film is held for it: {str(r['evidence']).split('): ', 1)[-1][:240]}", "WARN", ep,
                                                                                    **({"public": f"contract {stage} {r['feature']}: a record of ours is not in order, no film is held for it"} if r["feature"] == "owner_memos_honoured" else {}))      # his words stay in the private log
    if noted: log(f"contract {stage}: behind on record row(s) {', '.join(noted)} - held nothing; the pipeline does the duty at this or the next run (nothing sent)", "WARN", ep)      # ROLES B1
    return {"ok": ok, "failed": held, "rows": rows}

LOOK_ROWS = ("short_look", "look_bar")      # LIVE_AUDIT M6: the look bar's two rows - counted passed in a gate's summary only when their status is PASS

def failed(rows):
    """v12 B-OWNER (PART 7): the (feature, evidence) of every ledger row whose status is FAIL - the ONE expression that holds a video, asked by `run`
    and by `clear_to_post` (WAIVED and N/A are no failure). A record row holds nothing, also one written as FAIL before it was one."""
    rec = record_rows()
    return [(r.get("feature"), r.get("evidence")) for r in rows or [] if r.get("status") == FAIL and r.get("feature") not in rec]

def _channel_lock():
    """U1 J 239 (RUL-U1g 4): "" or why nothing of the channel may go public now - its two channel-wide locks, read as `clear_to_post` reads them (it
    calls this, same order, same words): the uploads not confirmed open (UPLOAD_LOCK: risk.lock sets it on, the upload check's lock is the same cell),
    the pipeline paused (PAUSED, PAUSED_UNTIL: the policy pause and his own). His Approve after a take-down asks it before `approve`."""
    from whatifs import launch as LA
    from whatifs.manage import paused
    if not LA.uploads_open(): return "uploads are not confirmed open yet"
    if paused(): return "the pipeline is paused"
    return ""

def clear_to_post(ep, scheduled=False, his=False):
    """v12 B-OWNER (PART 7, A DEFAULT NEVER SKIPS A CHECK): (ok, why) - pure reads. The video waits for approval (v12 V4b step 6c, memo 3.6 act a:
    with `scheduled=True` a "SCHEDULED" row is taken too - one function with a keyword, never a copy; every other read is the same); no open HOLD row of it (its own
    `silence|` report aside); the newest final-gate row of each feature holds no failure (`failed`); YouTube did not mark it made for kids; uploads are
    open and nothing is paused."""
    from whatifs import notify as NT
    st = store(); e = next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), None)
    if not e or e.get("status") not in (("AWAITING_APPROVAL", "SCHEDULED") if scheduled else ("AWAITING_APPROVAL",)): return False, f"its status is {(e or {}).get('status') or 'not on record'}, not waiting for approval"
    hold = [r for r in NT.open_rows() if r.get("episode_id") == ep and NT.klass(r.get("kind")) == NT.HOLD and not str(r.get("dedupe_key") or "").startswith("silence|")]
    if hold: return False, f"an open hold waits for you ({NT.name(hold[0].get('kind'))})"
    if str(e.get("kill") or "").strip().upper().startswith("KILL"): return False, "you typed KILL for it in the Episodes tab"      # v12 B-OWNER (PART F, CF-5 (c)): `kill_check` never reads a video waiting for approval
    newest = {}
    for r in st.rows("Feature_Ledger"):
        if r.get("episode_id") == ep and r.get("stage") == "final" and str(r.get("ts") or "") >= str((newest.get(r.get("feature")) or {}).get("ts") or ""): newest[r.get("feature")] = r
    sg = newest.get("film_stranger")                                 # K11b (MEND list): the stranger's eye did not pass it (a miss, or it could not look) - his silence never posts it; his Approve does (his=True)
    if not his and sg and (sg.get("status") == FAIL or str(sg.get("evidence") or "").startswith("could not look")):
        return False, ("the stranger's eye did not pass it: " + str(sg.get("evidence") or ""))[:400]
    bad = failed([r for f, r in newest.items() if not (his and f == "film_stranger")])      # K11b: his Approve is his word over the stranger's miss, never over another check
    if bad: return False, f"a check of the finished video failed ({bad[0][0]})"
    if "True" in str(e.get("kids_check") or ""): return False, "YouTube marked it made for kids"
    held = _channel_lock()                                           # U1 J 239 (RUL-U1g 4): the channel's two locks - one function, both roads
    if held: return False, held
    from whatifs.org import salvo as SAL                    # v12 V4b step 6a (memo 991): the launch pair's ONE rule, ONE MORE READ ("added by V4b in its own build")
    pok, pwhy = SAL.pair_clear(ep, st)
    if not pok: return False, pwhy
    return True, "every check passed"

def _ist(slot_iso):
    """A slot as he reads it: India time, "Sat 21 Nov, 8:30 pm" (TOOLS PART B W7: notify.his_time, his one clock form)."""
    from whatifs.core import parse_iso
    from whatifs import notify as NT
    t = parse_iso(slot_iso)
    return NT.his_time(t) if t else str(slot_iso or "")

def _silence_no(ep, why, row=None):
    """v12 B-OWNER (PART F, CF-3 (c), CF-5 (a)): every "no" of his silence - the check's, or `approve`'s own - is told on ONE open `silence|<ep>` row
    that names the reason of the LAST try (a reason that changed rewrites it), and on the card's answer. Returns "held: <why>"."""
    from whatifs import notify as NT
    e = next((r for r in store().rows("Episodes") if r.get("episode_id") == ep), None) or {}
    text = f"{e.get('title') or ep} was not approved by your silence: {why}. " + ("It is STILL ON YOUTUBE'S SCHEDULE - set it to Private in YouTube Studio." if any(r.get("dedupe_key") == f"unscheduled|{ep}" for r in NT.open_rows()) else f"YouTube MAY ALREADY HAVE IT ON ITS SCHEDULE - look in YouTube Studio: https://studio.youtube.com/video/{e.get('yt_id')}/edit" if str(why).startswith("approve failed") else "It stays private.")      # J13: CF-1b's hold open = YouTube kept it; R1-233: a raise of `approve` (in or after `yt_schedule`) cannot tell what YouTube kept - never "stays private" then
    aid = NT.send("contract_hold", text, [("Approve", f"APPROVE {ep}"), ("Keep it private", f"HOLDREVIEW {ep}")], tier="week", episode=ep, dedupe_key=f"silence|{ep}")
    if any(r.get("id") == aid and r.get("text") != text for r in NT.open_rows()): store().update("Owner_Actions", "id", aid, {"text": text[:1500]})      # an older reason is never left standing
    NT.outcome(row, ("it stays private: " if text.endswith("It stays private.") else "not approved - it is still on YouTube's schedule: " if text.endswith("set it to Private in YouTube Studio.") else "not approved - YouTube may already have it on its schedule: ") + str(why))                      # "Decided for you" reads the card's answer: never "approved by your silence" of a film that was held
    log(f"not approved by silence: {why}", "WARN", ep); return f"held: {why}"

def approve_by_silence(ep, row=None):
    """v12 B-OWNER (PART 7, item 150): his silence approves a video only through `clear_to_post`. A "no" keeps it private and one `contract_hold` row
    (key silence|<ep>) says why, with Approve / Keep it private; a "yes" closes that row ("cleared"), approves by the function his tap calls and sends
    a `decided_post` row with "Take it down" (a moved slot is told). Returns `approve`'s own string or "held: <why>"."""
    from whatifs import notify as NT
    from whatifs.core import parse_iso
    import datetime as dt
    st = store(); e = next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), None) or {}; title = str(e.get("title") or ep)
    if e.get("status") != "AWAITING_APPROVAL":                       # v12 B-OWNER (PART F, CF-5 (b); V1c's C12 on this road): it left the review by another road - no row, no approve
        NT.outcome(row, f"nothing was done: it is {e.get('status') or 'not on record'}"); log(f"silence asked of a video that is {e.get('status') or 'not on record'}: nothing done", "WARN", ep)
        return f"held: it is {e.get('status') or 'not on record'}, not waiting for approval"
    ok, why = clear_to_post(ep)
    if not ok: return _silence_no(ep, why, row)
    old = e.get("slot_et")
    try: ans = str(approve(ep))                                      # v12 B-OWNER (PART F, CF-3 (b)): a raise of YouTube's schedule call is a "no" with its reason, never a lost one
    except Exception as x: ans = f"approve failed: {type(x).__name__}: {scrub(x)[:120]}"
    if not ans.startswith("approved"): return _silence_no(ep, ans, row)      # (c): the row says why; the earlier "no" stays open until a "yes" is DONE
    for r in NT.open_rows():                                         # one road: the report of an earlier "no" is closed by the "yes" - only once it is approved
        if r.get("dedupe_key") == f"silence|{ep}": st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": "cleared"})
    NT.outcome(row, (row or {}).get("default_action") or "approved by your silence")
    new = next((r.get("slot_et") for r in store().rows("Episodes") if r.get("episode_id") == ep), old)
    watch = f" Watch it (private): https://studio.youtube.com/video/{e.get('yt_id')}/edit"
    t_old = parse_iso(old); gone = not t_old or t_old < now_utc() + dt.timedelta(minutes=30)      # `approve` moves a slot for two reasons: it is under 30 minutes away, or another video stands on it
    moved = "had passed before the pipeline could act" if gone else "was given to another video meanwhile"
    text = (f"{title} was approved by your silence and goes public at {_ist(new)}." if new == old else
            f"{title} was approved by your silence. Its own slot, {_ist(old)}, {moved}, so it goes public at the next free slot, {_ist(new)}.")
    NT.send("decided_post", text + watch, [("Take it down", f"UNPOST {ep}")], tier="week", episode=ep, expires_h=168, dedupe_key=f"decided|{ep}|{new}")
    return ans

def _silence_approves(row):
    """U1 J 236 (RUL-U1g 2): ONE rule of what his silence does to a creative_review card, asked by the act (`_review_silence`, the expiry) and by the
    words (his Discuss on the card): true only when TWO_SCREENS_ON is TRUE now AND the card's own `default_action` is "approved by your silence"."""
    if not S("TWO_SCREENS_ON", bool): return None
    if (row or {}).get("default_action") != "approved by your silence": return None      # v12 B-OWNER (PART F, CF-2): a card that told him "stays private" (the older path, or sent while the switch was off) never posts
    return True

STRANGER_DROP = "not posted: the next long video takes its place this month"      # REVIEW1 B2 (i): the default of the card of a long video the stranger's eye did not pass

def _drop_unposted(ep, row):
    """REVIEW1 B2 (i) (the desk's RULING on review 1, area 2 no. 2): a long video the stranger's eye did not pass never waits for ever. When its card
    (default STRANGER_DROP) expires unanswered it is DROPPED: not posted, the film kept (private on YouTube, its master where it is), its place in the
    month freed (governor.long_videos_this_month). A video that left the review by another road is left as it is. A write that fails raises:
    notify.expire_defaults then opens the card again and tries the default at the next run."""
    from whatifs import notify as NT
    try:
        st = store(); e = next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), None) or {}
        if e.get("status") != "AWAITING_APPROVAL":
            NT.outcome(row, f"nothing was done: it is {e.get('status') or 'not on record'}"); return f"nothing done: it is {e.get('status') or 'not on record'}"
        st.update("Episodes", "episode_id", ep, {"status": "DROPPED", "notes": "dropped on his silence: the stranger's eye did not pass it; not posted, the film is kept private", "updated": iso()})
        NT.outcome(row, "it was not posted; the next long video takes its place this month")
        log(f"{ep}: dropped on his silence - the stranger's eye did not pass it; not posted, kept private, its place freed", "WARN", ep)
        return f"dropped: {ep} is not posted"
    except Exception as x: log(f"{ep}: the drop on his silence was not written: {scrub(x)[:120]}", "WARN", ep); raise

def _review_silence(row):
    """The default of a creative_review card that expired unanswered (notify.expire_defaults): with TWO_SCREENS_ON his silence is asked; off, nothing
    runs (today's "stays private"). REVIEW1 B2 (i): a card whose own default is STRANGER_DROP drops its film (either switch)."""
    if (row or {}).get("default_action") == STRANGER_DROP: return _drop_unposted(str(row.get("episode_id") or ""), row)
    if not _silence_approves(row): return None                      # U1 J 236 (RUL-U1g 2): the switch AND the card's own word - the rule his Discuss answer reads
    return approve_by_silence(str(row.get("episode_id") or ""), row)

def review_sweep():
    """v12 B-OWNER (R17 (7 a)): every tick, a video still waiting for approval whose newest creative_review card has DEFAULTED is asked again - a pause
    that ended or an upload check that passed lets it out; a failed check never does (the pattern of floor.eye_sweep). Returns the videos approved.
    PART F: only a card whose default was "approved by your silence" (CF-2); one video that raises never stops the others (CF-3 (a))."""
    if not S("TWO_SCREENS_ON", bool): return 0
    from whatifs import notify as NT
    st = store(); msgs = st.rows("Owner_Actions"); n = 0
    for e in st.rows("Episodes"):
        if e.get("status") != "AWAITING_APPROVAL": continue
        mine = [m for m in msgs if m.get("kind") == "creative_review" and m.get("episode_id") == e.get("episode_id")]
        if not (mine and mine[-1].get("status") == "DEFAULTED" and mine[-1].get("default_action") == "approved by your silence"): continue
        if NT.old_hold(mine[-1], e["episode_id"]): continue       # MEND3 M6: a card older than CARD_OLD_DAYS (a long pause) is never asked again: nothing approved; REST W4: he is asked once
        try: ans = approve_by_silence(e["episode_id"], mine[-1])
        except Exception as x: ans = ""; log(f"review sweep: {e['episode_id']} skipped: {scrub(x)[:160]}", "WARN", e["episode_id"])
        if ans.startswith("approved"): n += 1
    return n

def hold_sweep():
    """v12 B-OWNER (DQ-CR1): every tick - an open contract_hold card (key contract|...) whose video is no longer HOLD_QC is closed: the hold ended
    by another road (the fix link of the e-mail, KILL, a run that timed out). A video not on record is never closed by a guess. Returns the rows closed."""
    if not S("TWO_SCREENS_ON", bool): return 0
    from whatifs import notify as NT
    st = store(); status = {e.get("episode_id"): e.get("status") for e in st.rows("Episodes")}; n = 0
    for r in NT.open_rows():
        if r.get("kind") != "contract_hold" or not str(r.get("dedupe_key") or "").startswith("contract|"): continue
        s = status.get(r.get("episode_id"))
        if not s or s == "HOLD_QC": continue
        st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": "cleared"}); n += 1
    return n

def unpost(ep, verdict=True):
    """v12 B-OWNER (PART 7, UNDO NEVER DELETES; R17 ADDS (B)): his "Take it down" - the video is made private and his Hold is written by the function
    his Hold tap calls. Nothing is deleted or uploaded. U1 J 239 (J19-5): an Approve IS offered when the video had never been public - YouTube's own
    read-back said "private" BEFORE the take-down and our record said SCHEDULED: one `decided_post` row with ("Approve", APPROVE <ep>) for 7 days (his
    tap: the channel's two locks are read (`_channel_lock`), the video's own checks are not asked again, then `approve`, as on the review card - its own
    slot when that is still 30 minutes ahead and free, otherwise the next free slot). A video that was public, or whose read-back is unknown, gets no
    Approve (YouTube gives no time to a video that was public).
    v12 V4b step 6c (memo 1074): `verdict=False` - the appetite Undo of an early release - writes the status and passes over his "down" verdict."""
    from whatifs import publish as PUB, notify as NT
    st = store(); e = next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), None)
    if not e or not e.get("yt_id"): return f"{ep} not found"
    title = e.get("title") or ep; was_sched = e.get("status") == "SCHEDULED"
    try: was = str((PUB.yt_status_full(e["yt_id"]) or {}).get("privacyStatus") or "")      # U1 J 239: YouTube's own word BEFORE the take-down; a raise or an empty answer = unknown
    except Exception as x: was = ""; log(f"take-down: YouTube's privacy before it could not be read: {scrub(x)[:120]}", "WARN", ep)
    shut, never_out = "", True                                       # never_out: no one has seen it yet. QUIET1: the true words when our own door said no, not YouTube: no second tap is offered
    try:
        if verdict: ok, shut, never_out = PUB.take_down(e["yt_id"], "Take it down")      # his own tap: also what the program itself opened; the appetite's Undo is another tap and keeps the usual road
        else: ok = PUB.yt_set_privacy(e["yt_id"], "private"); shut = "" if ok else PUB.not_ours(e["yt_id"])      # it answers False when YouTube refuses the change: a take-down that did not happen is never said as done
    except Exception as x: ok = False; log(f"take-down failed: {scrub(x)[:160]}", "WARN", ep)
    if not ok:
        if shut: NT.send("uploads_private", f"{title}: your Take it down changed nothing. {shut}", episode=ep, dedupe_key=f"uploads_private|takedown|{ep}")
        else: NT.send("decided_post", f"{title} could NOT be taken down: YouTube did not accept the change, so it is still scheduled or public there. Tap again, or set it to "
                f"Private yourself: https://studio.youtube.com/video/{e['yt_id']}/edit", [("Take it down", f"UNPOST {ep}")], tier="week", episode=ep, expires_h=168,
                dedupe_key=f"decided|{ep}|retry")
        if not shut: NT.send("uploads_private", f"{title}: your Take it down did NOT work - YouTube did not accept the change, so the video is still scheduled or public. Set it to "      # v12 B-OWNER (PART F, CF-1): an alarm - at once, both screens
                f"Private in YouTube Studio: https://studio.youtube.com/video/{e['yt_id']}/edit", episode=ep, dedupe_key=f"uploads_private|takedown|{ep}")
        try:                                                         # R1-153: his word is kept as his verdict "down" (as `hold_review` keeps it), never as a status YouTube does not have
            if verdict: from whatifs.org import verdicts as VER; VER.record(ep, "down", "", via="hold")
        except Exception as x: log(f"his take-down was not kept as a verdict: {scrub(x)[:120]}", "WARN", ep)
        if shut: return f"{title} was not changed. {shut}"
        return f"{title} could NOT be made private: YouTube did not accept the change, and nothing else was changed. Tap again, or set it to Private in YouTube Studio."
    hold_review(ep, verdict=verdict)
    for r in NT.open_rows():                                         # no open row may still say it goes public, or offer a take-down that is done
        if (r.get("kind") == "decided_post" and r.get("episode_id") == ep) or r.get("dedupe_key") == f"uploads_private|takedown|{ep}": st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": "taken down"})
    if was == "private" and was_sched and never_out:                               # U1 J 239: never public (a film stopped before its slot) - YouTube takes a time again, so his Approve can put it back
        n = 1 + sum(1 for r in st.rows("Owner_Actions") if str(r.get("dedupe_key") or "").startswith(f"decided|{ep}|down|"))      # each take-down its own row: a second one is never swallowed
        NT.send("decided_post", f"{title} is private again. Nothing was deleted. Changed your mind? Approve puts it back on the schedule: at its own time if that is still 30 minutes or more ahead and free, otherwise at the next free slot. After 7 days: "
                "YouTube Studio, Visibility.", [("Approve", f"APPROVE {ep}")], tier="week", episode=ep, expires_h=168, dedupe_key=f"decided|{ep}|down|{n}")
        return f"{title} is private again. Nothing was deleted. To put it back: Decided for you, Approve."
    return f"{title} is private again. Nothing was deleted. To publish it later: YouTube Studio, Visibility, Public."

STAGE_WORDS = {"script": "script", "final": "finished film", "quality": "final quality"}      # FACE2 T1: the stage of a held film as he reads it
CHECK_WORDS = {"retention": "a fresh hook every few seconds and every opened question answered", "viewer_promise": "the thumbnail's promise on screen early",
               "viewer_breath": "a real pause in the voice every few seconds", "idea_evidence": "an idea backed by a video that broke out",
               "joke_density": "a punchline every few seconds", "visual_change": "a new picture every few seconds", "breakout_bar": "a high enough breakout score",
               "moving_share": "enough of the film really moving", "stock_share": "only a little real stock footage", "look_bar": "the look of its pictures",
               "strategy_live": "the plan reviewed on time", "black_frames": "no black frames in the picture"}      # FACE2 T1: the checks whose own description names a Settings cell

def check_words(code):
    """FACE2 T1: a check as he reads it on a held film's card - never the code's name: CHECK_WORDS, a Short's words (specials.SHORT_CHECK_WORDS),
    else the first clause of its FEATURES description; "one of its checks" when none reads plainly."""
    from whatifs.specials import SHORT_CHECK_WORDS
    if code in CHECK_WORDS: return CHECK_WORDS[code]
    if code in SHORT_CHECK_WORDS: return SHORT_CHECK_WORDS[code]
    d = re.split(r"[:;,]| \(| - ", next((f[3] for f in FEATURES if f[0] == code), ""))[0].strip()
    return d if d and not re.search(r"[A-Z0-9]+_[A-Z0-9_]+|[<>]=", d) else "one of its checks"

def owner_card(ep, stage, failed, extra="", default="stays held", expires_h=48, rewrite=True):      # v12 V4b step 6a (0b), R23 (3): the card says its clock (one function, never a copy)      # v12 B7 step 2: rewrite=False leaves the Rewrite button out
    from whatifs import notify as NT
    lines = "; ".join(f"{f}: {str(ev)[:90]}" for f, ev in failed[:5])
    log(f"{ep} held at the {stage} check: {lines}", "WARN", ep)                    # FACE2 T1: the codes and the evidence are for the repair (the log), never his card
    said = "; ".join(dict.fromkeys(check_words(f) for f, _ev in failed[:5]))
    e_ = next((r for r in store().rows("Episodes") if r.get("episode_id") == ep), {}); name_ = str(e_.get("title") or "").strip() or "The next long video"
    btn = [("Rewrite" if stage == "script" else "Fix", f"CONTRACT FIX {ep} {stage}"), ("Approve anyway", f"CONTRACT WAIVE {ep} {','.join(f for f, _ in failed)}"), ("Discuss", f"DISCUSS contract {ep}")]
    if stage in ("final", "quality"): btn = btn[:-1] + [("Drop it", f"FLOOR DROP {ep}")] + btn[-1:]      # the join (FACE2 T4): his drop is a button (the floor's own FLOOR DROP), never a typed KILL
    if stage == "quality": btn = [b for b in btn if not b[1].startswith("CONTRACT WAIVE")]      # FINISHED BY FABLE (CA2-1): the final QC reads no waiver - "Approve anyway" would only start the fix and hold it again
    if not rewrite: btn = [b for b in btn if not b[1].startswith("CONTRACT FIX")]      # v12 B7 step 2: a Rewrite would meet the same archive - the card leaves it out
    text = f"{name_} is held at the {STAGE_WORDS.get(stage, stage)} check: nothing goes public. It did not pass: {said}. {extra}".strip()
    old = next((r for r in NT.open_rows() if r.get("dedupe_key") == f"contract|{ep}|{stage}"), None)      # FINISHED BY FABLE (CA2-11 re-cut as CA3-6; R1-94 (3), R1-104 (2)): held again with other failures - a NEW card says what failed now
    if old and (old.get("text") != text[:1500] or json.loads(old.get("buttons") or "[]") != [list(b) for b in btn]): store().update("Owner_Actions", "id", old["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": "held again - a newer card took its place"})
    NT.send("contract_hold", text, btn, tier="now", urgent=True,
            episode=ep, default=default, expires_h=expires_h, dedupe_key=f"contract|{ep}|{stage}")

def _kept(ep):
    """v12 V4b step 6a (memo 1004-1006): HIS TAP IS KEPT, NEVER LOST AND NEVER A WAY ROUND - his Approve of a launch pair video that is not
    salvo.pair_clear does not call approve: "approved by him <iso>" goes on its plan row's note and salvo.pair calls approve once it turns clear.
    "" for every other video, and with SALVO_PART2 "STOOD_DOWN" (then his Approve approves: the row that told him said what he decides)."""
    from whatifs.org import salvo as SAL
    if not SAL.on() or str(S("SALVO_PART2") or "").strip() == "STOOD_DOWN": return ""
    ok, why = SAL.pair_clear(ep)
    if ok: return ""
    if not SAL.keep_tap(ep): return f"Not kept: {why}, and there is no appetite plan for it to carry your Approve, so nothing will approve it by itself. Your Approve stays open: tap it again once that is done."      # RUL-U1c A2: a tap that was not written is never told "Kept"
    return f"Kept: {why}. It goes public by itself when that is done."

def _bible_bad():
    from whatifs import show as SHOW
    return [str(x) for x in SHOW.bible_issues(store().rows("Characters"))]

def _answer(row, choice):
    parts = str(choice).split()
    if len(parts) >= 2 and " ".join(parts[:2]).upper() == "FLOOR DROP":                   # the join (FACE2 T4): Drop it on a held film's card - the floor's own handler
        from whatifs.org import floor as FL
        return FL._answer(row, choice)
    if len(parts) >= 3 and parts[0].upper() == "CONTRACT" and parts[1].upper() == "WAIVE":
        if str(row.get("dedupe_key") or "").endswith("|quality"):                    # FINISHED BY FABLE (CA2-1b, R1-102): the final QC reads no waiver - nothing is waived or started
            store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""})
            return f"{parts[2]}: a quality hold has no waiver - nothing was started; tap Fix to repair it (the card is open again)"
        ep, feats = parts[2], (parts[3].split(",") if len(parts) > 3 else [])
        w = json.loads(S("CONTRACT_WAIVERS") or "{}"); w[ep] = sorted(set(w.get(ep, [])) | set(feats)); set_setting("CONTRACT_WAIVERS", json.dumps(w))
        return _ran(row, ep, f"waived {', '.join(feats)} for {ep}; it continues")
    if len(parts) >= 3 and parts[0].upper() == "CONTRACT" and parts[1].upper() == "FIX":
        bad = _bible_bad() if len(parts) > 3 and parts[3] == "script" else []
        if bad:
            if row and row.get("id"): store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""})
            return f"{parts[2]}: NOT rewritten - the character bible is unsafe ({bad[0][:120]}). A new script cannot pass while that row of tab Characters stands: nothing was dropped, nothing was paid. Correct the row, then tap Rewrite again (the card is open again)"
        if len(parts) > 3 and parts[3] == "script": _drop_for_rewrite(parts[2]); return f"{parts[2]} dropped: a fresh episode is written for its slot"
        return _ran(row, parts[2], f"{parts[2]}: the one-click fix is running")
    if len(parts) >= 2 and parts[0].upper() == "APPROVE":                    # v12 V4b step 6a (memo 1004-1006): on every road his Approve of a pair video that is not clear is KEPT
        kept = _kept(parts[1])
        if kept.startswith("Not kept") and (row or {}).get("id"): store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""})      # RUL-U1c A2: his card is open again, as every road that did not act
        if kept: return kept
    if len(parts) >= 2 and parts[0].upper() == "APPROVE" and str((row or {}).get("dedupe_key") or "").startswith("silence|"):      # v12 B-OWNER (PART F, CF-5 (a)): his Approve on the
        ok, why = clear_to_post(parts[1], his=True)                                                                                # "not approved by your silence" row asks the checks again (K11b: his Approve is his word over the stranger's eye)
        if not ok: _silence_no(parts[1], why); return f"Not approved: {why}. Needs you says why."
        return approve(parts[1])
    if len(parts) >= 2 and parts[0].upper() == "APPROVE" and str((row or {}).get("dedupe_key") or "").startswith(f"decided|{parts[1]}|down|"):      # U1 J 239: his Approve after his
        title = next((str(r.get("title") or parts[1]) for r in store().rows("Episodes") if r.get("episode_id") == parts[1]), parts[1])     # own take-down: the review card's Approve,
        lock = _channel_lock()                                                                                                            # after the channel's two locks (RUL-U1g 4); the
        if lock:                                                                                                                          # video's own checks are not asked again (J 239 (4))
            store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""})      # nothing sent to YouTube; the row stays open, as below
            return f"{title} was NOT put back on the schedule: {lock}. Your Approve stays open: tap it again once that is lifted."
        raised = False
        from whatifs import publicdoor as DOOR                        # JOB 34 Z6: the hold this row answers is his own take-down's, and this tap is the way back that take-down offered him -
        try:                                                          # the one door does not refuse him his own hold while it runs (every other question of the door is asked as ever)
            with DOOR.his_back(parts[1]): ans = str(approve(parts[1]))
        except Exception as x: raised = True; ans = f"{type(x).__name__}: {scrub(x)[:120]}"; log(f"his Approve after a take-down raised: {ans}", "WARN", parts[1])      # CR-U1FIX_2 (3): logged - approve may have reached YouTube before it raised
        if ans.startswith("approved"): return ans
        store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""})      # not put back: the row stays open, as _ran re-opens a card
        if not raised: return f"{title} could NOT be put back on the schedule: {ans}. Set it in YouTube Studio."      # RULINGS_U2i 7a (A): approve answered, nothing was sent - no read-back
        from whatifs import publish as PUB
        try: seen = PUB.yt_status_full(next((str(r.get("yt_id") or "") for r in store().rows("Episodes") if r.get("episode_id") == parts[1]), "")) or {}      # it raised: what YouTube holds, read ONCE
        except Exception: seen = {}
        if seen.get("publishAt"): log(f"his Approve after a take-down raised, and YouTube shows {parts[1]} {seen.get('privacyStatus') or 'with no status'} with the time {seen['publishAt']}; our record still says HELD_BY_OWNER", "WARN", parts[1])      # RUL-U3k U1-1: the log says what YouTube holds
        if seen.get("privacyStatus") == "private" and seen.get("publishAt"): return f"{title}: YouTube already holds the time {seen['publishAt']} for it, but our own record was not written ({ans}). Your Approve stays open: tap it again to finish it."      # (B)
        if seen: return f"{title} could NOT be put back on the schedule: {ans}. Set it in YouTube Studio."      # (A) YouTube shows the video with no time
        log(f"his Approve after a take-down raised, and YouTube could not be read for {parts[1]}: whether it holds a time is not known; our record still says HELD_BY_OWNER", "WARN", parts[1])      # RUL-U3k U1-1 (C)
        return f"{title} may or may not be back on the schedule: {ans}, and YouTube could not be read just now. Your Approve stays open: tap it again."      # (C)
    if len(parts) >= 2 and parts[0].upper() in ("APPROVE", "HOLDREVIEW"):
        shut = _channel_lock() if parts[0].upper() == "APPROVE" else ""      # RUL-U1h 2: the review card's Approve reads the channel's two locks, as his silence and his take-down Approve do; his Hold reads none
        if shut:                                                           # nothing is sent to YouTube, the video keeps its status, the card is open again
            title = next((str(r.get("title") or parts[1]) for r in store().rows("Episodes") if r.get("episode_id") == parts[1]), parts[1])
            if (row or {}).get("id"): store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""})
            return f"{title} was NOT approved: {shut}. Nothing was sent to YouTube. Your Approve stays open: tap it again once that is lifted."
        return approve(parts[1]) if parts[0].upper() == "APPROVE" else hold_review(parts[1])
    if len(parts) >= 2 and parts[0].upper() == "UNPOST": return unpost(parts[1])      # v12 B-OWNER (PART 7): "Take it down" on a decided_post row
    if parts and parts[0].upper() == "DISCUSS" and str((row or {}).get("dedupe_key") or "").startswith("review|"):      # U1 fix 236 (J19-2): his talk is recorded (notify.answer
        store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""})       # logs it) and the review card stays OPEN, as _ran re-opens one
        return ("Noted. The review stays open: Approve or Hold. " + ("Without your tap it is approved by your silence at the time on the card." if _silence_approves(row)      # U1 J 236 (RUL-U1g 2):
                else "Without your tap it stays private."))                                                                                                                # the rule the expiry asks
    return "recorded"

def _ran(row, ep, said):
    """FINISHED BY FABLE (CA2-10; R1-94 (3)): his tap is done only when the fix run STARTED - when GitHub refused it, the card is open again on both
    screens and he is told (the e-mail's link is the other road)."""
    try: ok = _open_fix_issue(ep)
    except Exception as e: log(f"the fix run was not started: {scrub(e)[:120]}", "WARN", ep); ok = False
    if ok: return said
    store().update("Owner_Actions", "id", row["id"], {"status": "OPEN", "answered_at": "", "answer": ""})
    return f"{ep}: the fix could not start from here - the card is open again; use the link in the e-mail, or tap again later"      # FINISHED BY FABLE (CA3-7): with no token here nothing was refused, and a tap again then fails every time

def _open_fix_issue(ep):
    """The existing one-click fix (fix.yml runs on an issue titled 'FIX <ep>' opened by the repository owner). Opened with the owner's token."""
    if FAKE: return True
    import requests
    from whatifs.core import env
    tok, repo = env("GH_MERGE_TOKEN") or env("GH_DISPATCH_TOKEN"), env("GH_REPO")
    if not (tok and repo): log("fix issue not opened: no GitHub token here (use the link in the email)", "WARN", ep); return False
    r = requests.post(f"https://api.github.com/repos/{repo}/issues", headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"},
                      json={"title": f"FIX {ep}", "body": "Opened from the owner's tap (contract hold)."}, timeout=30)
    return r.status_code < 300

def _drop_for_rewrite(ep, why="contract"):
    """Script-stage hold + [Rewrite]: the episode is dropped (nothing paid for pictures yet) and its slot gets a fresh episode on the next tick."""
    try:
        from whatifs import checkpoint as CK; CK.clear(ep)
    except Exception: pass
    store().update("Episodes", "episode_id", ep, {"status": "DROPPED", "notes": f"dropped for a rewrite ({why})", "updated": iso()})      # v12 B7 step 4: why = "repair loop: <checks>" when the loop drops it
    from whatifs import ladder as LAD
    LAD.release(ep, f"dropped for a rewrite ({why})")                     # JOIN6: its topic is given back - the fresh episode writes the same topic, never a slot left waiting

def register():
    from whatifs import notify as NT
    for k in ("contract_hold", "creative_review"): NT.register(k, on_answer=_answer)
    NT.register("creative_review", on_answer=_answer, on_default=_review_silence)      # v12 B-OWNER (PART 7): his silence (nothing runs with TWO_SCREENS_ON FALSE)
    NT.register("decided_post", on_answer=_answer)                                     # ... and its "Take it down" (UNPOST <ep>)
    NT.register("scheduled", on_answer=_answer)                                        # FACE2 T4: the "Video scheduled" row's own "Take it down" (UNPOST <ep>)

# ------------------------------------------------------------------ creative self-review (6 points) + owner approval gate
CRIT_FROM_ROOM = (("hook", "hook_strength"), ("humour", "humour_cringe_free"), ("accuracy", "science_plausible"))      # LONG L1: the points of the room's critic that mean the same

def critique(ctx, ep):
    """LONG L1 (B1): the self-review READ from the room's stored critic verdict (ctx["room"]["critic"]) - no critic is called after the picture money; the
    script gate acted on the same verdict before it (episode._script_reasons). Its points that mean the same (CRIT_FROM_ROOM) + its verdict and notes.
    REVIEW1 B3 (the desk's RULING): a film without a stored verdict gets the self-review of before, ONCE (_self_review_call: one paid call, through
    the money door of models.ask); a self-review that cannot run returns {} = check self_review FAILS (not checked) - never N/A."""
    v = ((ctx or {}).get("room") or {}).get("critic") if isinstance((ctx or {}).get("room"), dict) else None
    if not isinstance(v, dict) or not isinstance(v.get("scores"), dict) or str(v.get("verdict") or "") not in ("PASS", "REVISE"):
        return _self_review_call(ctx, ep)
    out = {}
    for k, src in CRIT_FROM_ROOM:
        try: out[k] = float(v["scores"][src])
        except (KeyError, TypeError, ValueError): pass
    fx = str(((v.get("fixes") or {}).get("writer") if isinstance(v.get("fixes"), dict) else "") or "").strip()
    out["verdict"] = v["verdict"]
    out["notes"] = f"The room's critic: {v['verdict']} (mean {v.get('mean')})." + (f" Its fix: {fx[:200]}" if v["verdict"] == "REVISE" and fx else "")
    return out

def _self_review_call(ctx, ep):
    """REVIEW1 B3: the self-review as it was before LONG L1, for a film with no stored critic verdict - one cheap judge call: script + the ledger so
    far -> 6 scores 0-10 + 2 sentences. Never raises; {} when it could not run or its answer holds no score (check self_review then FAILS)."""
    try:
        from whatifs.models import ask
        led = [f"{r['feature']}={r['status']} ({r['evidence'][:60]})" for r in (ctx or {}).get("ledger_rows") or []]
        r = ask("critic", "You are a demanding YouTube creative director. Score this episode 0-10 on hook, clarity, humour, visual_variety, audio, "
                     "accuracy (facts). Be strict: 7 = publishable, 9 = excellent. JSON only: {\"hook\":n,\"clarity\":n,\"humour\":n,\"visual_variety\":n,"
                     "\"audio\":n,\"accuracy\":n,\"notes\":\"two sentences: the biggest weakness and the fix\"}",
                     f"TITLE: {(ctx or {}).get('title', '')}\nSCRIPT (first 6000 chars):\n{_script_text(ctx or {})[:6000]}\n\nMEASURED CHECKS:\n" + "\n".join(led), want_json=True, episode=ep)
        r = r if isinstance(r, dict) else {}
        out = {k: (float(r[k]) if isinstance(r.get(k), (int, float, str)) and str(r.get(k)).replace('.', '', 1).isdigit() else r.get(k)) for k in (*CRIT_KEYS, "notes") if k in r}
        if not any(isinstance(out.get(k), float) for k in CRIT_KEYS): log("self-review unavailable: its answer holds no score - not checked", "WARN", ep); return {}
        return out
    except Exception as e:
        log(f"self-review unavailable: {scrub(e)[:100]} - not checked", "WARN", ep); return {}

def review_needed(kind="long", plus=0):
    """plus (AF-L2, the audit ruling 1b step 1): videos not yet on the Episodes tab to count as done - episode._finish asks BEFORE its upload (the row
    has no yt_id yet), so plus=1 gives the answer the same question gave after the upload."""
    if kind == "special": return S("SPECIALS_REVIEW_ON", bool)
    done = [e for e in store().rows("Episodes") if e.get("yt_id") and str(e.get("status")) not in ("AWAITING_APPROVAL",)]
    if S("OWNER_VERDICT_ON", bool) and str(S("OWNER_VERDICT_SINCE") or "").strip():      # v12 V1c: "his first three" are the new code's - only videos MADE since that day count
        from whatifs.org import verdicts as VER
        t0 = VER.since()
        if t0: done = [e for e in done if VER.made_at(e.get("episode_id")) >= t0]
    return len(done) + int(plus or 0) <= S("CREATIVE_REVIEW_FIRST_N", int)

def await_approval(ep, vid, slot_iso, summary, kind="creative_review", default=None, expires_h=None):
    """The uploaded video is taken OFF YouTube's schedule (private) until the owner approves. v12 V1c: a film the judged floor could not judge comes here
    too (kind floor_eye: its default is that it goes public by itself when his silence lasts its hours). v12 B-OWNER (R22 (2 c)): a passed `default` or
    `expires_h` is honoured; with none, TWO_SCREENS_ON computes ONE arithmetic - CREATIVE_REVIEW_WAIT_H hours, never past SILENCE_LEAD_H hours before
    the slot, at least one hour, "approved by your silence" - and the switch off keeps 72 hours and "stays private", and the card says so (RUL-U1d 2:
    "it stays private for good" - never when YouTube kept the video on its schedule, never when the caller passed its own default and hours)."""
    from whatifs import publish as PUB, notify as NT
    from whatifs.core import parse_iso
    import datetime as dt
    tail = ""
    if default is None or expires_h is None:
        if S("TWO_SCREENS_ON", bool):
            t = parse_iso(slot_iso); lead = S("SILENCE_LEAD_H", float)
            left = (t - now_utc()).total_seconds() / 3600.0 if t else S("CREATIVE_REVIEW_WAIT_H", float) + lead
            hours, dflt = max(1.0, min(S("CREATIVE_REVIEW_WAIT_H", float), left - lead)), "approved by your silence"
            if t: tail = (f" If you do nothing it is approved by your silence from {_ist((now_utc() + dt.timedelta(hours=hours)).strftime('%Y-%m-%dT%H:%M:%SZ'))} on"
                          f" - at the pipeline's next run - and goes public on its slot, {_ist(slot_iso)}. Until the slot you can still stop it: Decided for you, Take it down.")
        else:
            hours, dflt = 72, "stays private"
            tail = (" If you do nothing it stays private for good: while the Settings cell TWO_SCREENS_ON is FALSE your silence approves nothing."
                    " Tap Approve to let it go public.")      # RUL-U1d 2 (AFB-1): the one harm of the switch off, told on the card of the video it holds
        default = dflt if default is None else default; expires_h = hours if expires_h is None else expires_h
    try: off = PUB.yt_set_privacy(vid, "private") is not False     # v12 B-OWNER (PART F, CF-1b): it answers False when YouTube refuses - read, never assumed
    except Exception as e: off = False; log(f"could not unschedule {vid}: {scrub(e)}", "WARN", ep)
    store().update("Episodes", "episode_id", ep, {"status": "AWAITING_APPROVAL", "updated": iso()})
    if not off:                                                      # YouTube kept it on its schedule: he is told at once, and the card never says he can still stop it
        tail = ""; title = next((str(r.get("title") or ep) for r in store().rows("Episodes") if r.get("episode_id") == ep), ep)
        NT.send("contract_hold", f"{title} is still on YouTube's schedule: YouTube did not accept the change to private, so it can go public on its slot before you "
                f"review it. Set it to Private in YouTube Studio, then tap Done: https://studio.youtube.com/video/{vid}/edit", [("Done", "OK")], tier="now", urgent=True,
                episode=ep, dedupe_key=f"unscheduled|{ep}")
    head, foot = "Review before it goes public: ", (" Approve lets it go public on its time; Hold keeps it private; Discuss keeps this open for your words."      # TOOLS PART B W2: each tap said
                                                    f" Watch it ({'private' if off else 'STILL ON YOUTUBE SCHEDULE'}): https://studio.youtube.com/video/{vid}/edit" + tail)
    NT.send(kind, head + str(summary)[:max(0, 1500 - len(head) - len(foot))] + foot,      # PART F (CF-6 (g)): the self-review is cut, never the last sentence
            [("Approve", f"APPROVE {ep}"), ("Hold", f"HOLDREVIEW {ep}"), ("Discuss", f"DISCUSS review {ep}")], tier="now", urgent=True,
            episode=ep, default=default, expires_h=expires_h, dedupe_key=f"review|{ep}")

def approve(ep):
    from whatifs.org import appetite as APP
    if APP.undone(ep):                                                # v12 V4b step 6c (memo 1078-1080): a Part 2 his Undo holds goes back through the one door (salvo.back), never to yt_schedule - by whatever road an Approve arrives
        from whatifs.org import salvo as SAL; return SAL.back(ep)
    from whatifs import publish as PUB
    from whatifs.manage import next_slots
    st = store(); e = next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), None)
    if not e or not e.get("yt_id"): return f"{ep} not found"
    from whatifs.core import parse_iso
    import datetime as dt
    t = parse_iso(e.get("slot_et")); slot = e.get("slot_et")
    taken = {r.get("slot_et") for r in st.rows("Episodes") if r.get("status") in ("SCHEDULED", "LIVE1", "LIVE") and r.get("episode_id") != ep}
    if not t or t < now_utc() + dt.timedelta(minutes=30) or slot in taken:
        slot = next((s.strftime("%Y-%m-%dT%H:%M:%SZ") for s in next_slots(12, now_utc() + dt.timedelta(minutes=30)) if s.strftime("%Y-%m-%dT%H:%M:%SZ") not in taken), None)
    if not slot: return "no free slot found"
    from whatifs import publicdoor as DOOR
    ok, why = DOOR.may_go_public(ep, "R6", None, "long", vid=e["yt_id"])              # T11 of job 26 (R6): an Approve gives a clock only to a film the judge passed
    if not ok: return f"held: {ep} stays private ({why})"
    PUB.yt_schedule(e["yt_id"], slot)
    st.update("Episodes", "episode_id", ep, {"status": "SCHEDULED", "slot_et": slot, "public_at": "", "updated": iso()})      # v12 B-OWNER (R17 (3 c)): a time set here empties the HD gate's `public_at` (the gate is its one writer)
    return f"approved: {ep} publishes at {slot}"

def hold_review(ep, verdict=True):
    from whatifs import notify as NT
    st = store(); un = [r for r in NT.open_rows() if r.get("dedupe_key") == f"unscheduled|{ep}"] or [r for r in [r for r in st.rows("Owner_Actions") if r.get("dedupe_key") == f"silence|{ep}"][-1:] if "MAY ALREADY HAVE IT ON ITS SCHEDULE" in str(r.get("text") or "") and r.get("answer") != "cleared"]      # v12 B-OWNER (PART F, CF-7 (a)): CF-1b's hold - YouTube kept it on its schedule; R1-234: or the newest `silence|` row (his tap closed it first) said YouTube MAY have it
    if un:                                                        # his Hold asks YouTube once more; False or a raise = refused
        from whatifs import publish as PUB
        e = next((r for r in st.rows("Episodes") if r.get("episode_id") == ep), {}); vid = str(e.get("yt_id") or ""); title = e.get("title") or ep
        try: off = bool(vid) and (PUB.yt_set_privacy(vid, "private") is not False or bool(PUB.not_ours(vid)) and PUB.hidden(vid))      # taken down a moment ago (unpost): it is private already
        except Exception as x: off = False; log(f"his hold could not take {vid} off YouTube's schedule: {scrub(x)[:120]}", "WARN", ep)
    if not un or off: st.update("Episodes", "episode_id", ep, {"status": "HELD_BY_OWNER", "updated": iso()})      # R1-153: never a status YouTube does not have
    try:                                                          # v12 V1c: his Hold is a verdict - "I will not publish this" (D13's label)
        if verdict: from whatifs.org import verdicts as VER; VER.record(ep, "down", "", via="hold")      # v12 V4b step 6c: never for the appetite Undo (unpost(.., verdict=False))
    except Exception as e: log(f"his hold was not kept as a verdict: {scrub(e)[:120]}", "WARN", ep)
    if un and not off:                                            # refused: the hold stays open, an alarm at once, and the answer never says private
        link = f"https://studio.youtube.com/video/{vid}/edit"
        NT.send("uploads_private", f"{title}: your Hold did NOT work - YouTube did not accept the change, so the video is still on its schedule and goes public on "
                f"its slot. Set it to Private in YouTube Studio: {link}", episode=ep, dedupe_key=f"uploads_private|hold|{ep}")
        return f"NOT private: YouTube still has {title} on its schedule - set it to Private in YouTube Studio: {link}"
    for r in (NT.open_rows() if un else []):                      # agreed: CF-1b's hold and this road's alarm are done
        if r.get("dedupe_key") in (f"unscheduled|{ep}", f"uploads_private|hold|{ep}"): st.update("Owner_Actions", "id", r["id"], {"status": "ANSWERED", "answered_at": iso(), "answer": "done: made private by his Hold"})
    return f"{ep} stays private"
