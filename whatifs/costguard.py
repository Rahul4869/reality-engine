"""Cost controls that never touch pictures: the per-stage estimator, the spend monitor and the overrun ladder. See docs/CURRENT/SYSTEM.md."""
from __future__ import annotations
import json
from whatifs.core import S, cost_rows, fit_json, log, store, iso, now_utc, month_spend, set_setting
from whatifs import notify as NT

# ---------------------------------------------------------------- the cost model: ONE table of lines (v12 V2d)
TEXT = ("text:", "vision", "batch")          # what the writing lines stand for in the paid-call counter: every text call, vision check and batch submission

# v12 V4b step 9 (memo 3.9; D11): THREE LISTS BY `models.ROUTES` KEY - every key is in exactly one (a test fails on one in none or in two).
# OVERHEAD = the organisation's own thinking; PROTECTED = never refused, never batched (the policy watch, his cheap chat answer); PRODUCTION = every other key, written out.      # RUL-MU2r1 G6: the Council's four routes (two drafters, two jury) are overhead, capped by C's Rs 150, never UNCAPPED
OVERHEAD = ("strategy", "brief", "technique_intake", "rnd_research", "board_gemini", "board_claude", "owner_chat", "owner_chat_deep", "council_draft_gemini", "council_draft_claude", "council_gemini", "council_claude",
    "occasions_check", "owner_desk", "premortem", "auditor", "features", "drift_price", "drift_probe", "drift_judge_g", "drift_judge_c", "optimizer")      # RUL-U3A: v12 DRIFT S3/S4's four routes (the classes of rnd_research and the Board); each capped by its own cell - the judges by TEXT_CANARY_CAP_INR / TEXT_CANARY_MONTH_INR (canary_allowed), drift_probe by DRIFT_PROBE_CAP_INR, drift_price by the extras allowance (governor.extras_allowed; its rows also count in the canary month) - so none is UNCAPPED; FIX-GJ-ROUTE (RUL-GJ J12-7): the optimizer (B8 step 14b) is the organisation's weekly learning - episode None, a line of _org_lines (never a video's estimate) - capped like drift_price by the growth allowance (governor.extras_allowed before each round; GROWTH_ITEMS ends ",optimizer"), so OVERHEAD and never UNCAPPED
PROTECTED = ("policy_rescue", "owner_chat_cheap")
PRODUCTION = ("scout", "showrunner", "bible", "premise_bank", "bench", "premise_judge", "owners_cut", "sequel", "psyche", "psyche_g", "challenger", "challenger_base", "depth", "gold", "doctor",
    "writer", "rewrite", "memo", "objections", "director_read", "director", "scene", "length", "format", "retention", "humanize", "factfix",
    "packager", "immersion", "hooks", "repair", "json_repair", "localize", "special", "pilot", "jury", "jury_flash", "jury_claude", "punchup",
    "short_writer", "story_writer", "story_director", "flow_supervisor", "story_retell", "story_words", "story_reader", "story_draw", "story_view", "viewer_answer", "probe_gemini", "probe_claude", "floor_gemini", "floor_claude", "look_claude", "scene_judge", "scene_turn", "repair_read")      # v12 DRAWN-b (RUL-U1f): the look bar's judge is a per-film production call, capped by look.month_cap; v12 B8 step 16: the drawn scenes' judge, at most DRAWN_JUDGE_MAX looks a video
UNCAPPED = ("strategy", "brief", "technique_intake", "occasions_check", "premortem", "auditor")      # the overhead roles with no cap of their own: the door (models._ring_fence) refuses them at BUDGET_MAINT_RESERVE_INR
OVERHEAD_LABELS = ("card_replay",)      # FX-E2 (RVD_E LOW-2): the models.cost_as labels that are no ROUTES key and are the organisation's own money: a row "card_replay:<judge>" is the replay's, on the organisation's daily line (where _org_lines plans it)
BATCH_JOBS = ("learn", "research", "brief", "money", "trends")     # the jobs nobody waits for: an overhead call in one of them may go through the Batch API at half price (models.batch_due)

def _month_rows(now=None):
    from whatifs.core import store, now_utc
    ym = (now or now_utc()).strftime("%Y-%m")
    return [r for r in cost_rows() if str(r.get("ts") or "")[:7] == ym and str(r.get("basis") or "") != "summary"]

def _inr(r):
    try: return float(r.get("inr") or 0)
    except (TypeError, ValueError): return 0.0

def overhead_month(now=None):
    """ONE METER, EACH RUPEE ONCE: this month's Cost_Log rows (basis not summary) of an OVERHEAD role, plus B-OWNER's message rows (item whatsapp). Nothing of
    registry.spent is added: the capped departments' runs ARE those rows."""
    return round(sum(_inr(r) for r in _month_rows(now) if str(r.get("role") or "").split(":", 1)[0] in OVERHEAD + OVERHEAD_LABELS or str(r.get("item") or "") == "whatsapp"), 2)

def uncapped_month(now=None):
    """This month's Cost_Log rows of the roles in UNCAPPED, the overhead roles with no cap of their own (the door's meter)."""
    return round(sum(_inr(r) for r in _month_rows(now) if str(r.get("role") or "") in UNCAPPED), 2)

def envelope():
    """What production already keeps back, plus the chat's cap: the caps of the wired capped departments + CHAT_MONTHLY_CAP_INR + the maintenance reserve."""
    from whatifs import governor as G
    return round(G.org_caps_inr() + S("CHAT_MONTHLY_CAP_INR", float) + G.maint_inr(), 2)

def lines_daily(now=None):
    """BOTH LINES DAILY: "Videos Rs X; the organisation Rs A of Rs B." (A = overhead_month, B = envelope, X = the rest of the month's rows)."""
    rows = _month_rows(now); a = overhead_month(now); x = max(0.0, sum(_inr(r) for r in rows) - a)
    return f"Videos Rs {x:,.0f}; the organisation Rs {a:,.0f} of Rs {envelope():,.0f}."

def _line(key, what, n, unit_inr, stage, unit="", item=None, calls=None, most=None):
    """One line of the cost model. `most` (JOINB J6): the most of a COUNTED item a video may pay by design - a ceiling reconcile allows beyond `n`,
    the estimate's money staying `n` (the plain count)."""
    return dict({"key": key, "what": what, "n": n, "unit": unit, "unit_inr": round(float(unit_inr), 4), "inr": round(float(n) * float(unit_inr), 2), "stage": stage,
                 "item": item, "calls": dict(calls or {})}, **({"most": most} if most is not None else {}))

def total(L): return round(sum(l["inr"] for l in L), 2)

def owner_messages(now=None):
    """v12 B-OWNER (PART 8; item 151: overhead, never a video's money): this month's WhatsApp to him - Rs spent, the cap, templates, replies (service
    messages) and the free replies left; the Money tab's line. Every delivered message is a Cost_Log row of item "whatsapp", episode "owner". "Spent" is this
    month's MESSAGES at today's prices, not the rupees booked: December's rows stand at the made-up Rs 1.0 and would keep his "Needs you" list quiet to the 31st."""
    mk = (now or now_utc()).strftime("%Y-%m")
    rows = [r for r in cost_rows() if r.get("item") == "whatsapp" and str(r.get("ts", "")).startswith(mk)]
    tpl = sum(1 for r in rows if r.get("basis") == "template"); rep = len(rows) - tpl
    free = S("WA_SERVICE_FREE_PER_MONTH", int); spent = tpl * S("PRICE_WA_UTILITY_INR", float) + max(0, rep - free) * S("PRICE_WA_SERVICE_INR", float)
    return {"spent": round(spent, 2), "cap": S("WA_MONTHLY_CAP_INR", float), "templates": tpl, "replies": rep, "free_left": max(0, free - rep)}

def table_read_runs(arm_on=None):
    """Does the table read (the objections round and the Director's read) really RUN? Only in the older writers' room: under ROOM_MODE v2 the room
    switches it off for every episode, so its allowance is money for calls that are never made."""
    if str(S("ROOM_MODE") or "v1").strip().lower() == "v2": return False
    return str(S("TABLE_READ_MODE") or "").strip().lower() in ("on", "true", "yes", "1") if arm_on is None else bool(arm_on)

def voice_inr(seconds, short=False, google=False):
    """The voice of `seconds` of narration at the price of the day, the re-takes of TTS_RETAKES included (0 when the engine is not the paid one).
    K12 V4: short=True (a Short's guide) is priced on the Pro voice model while his tap has it on (SHORT_VOICE_PRO_ON).
    tools V1: while ElevenLabs on fal speaks (eleven.picked) the narration is priced by ITS characters; google=True = a voice only Google speaks.
    The tools join part B (h2): while the month's plan has the new voice yield (governor.tool_on voice_long / voice_short) Google's voice is priced."""
    from whatifs import eleven as EL, governor as G
    if not google and EL.picked() and G.tool_on("voice_short" if short else "voice_long"): return EL.voice_inr(float(seconds)) * (1 + max(0, S("TTS_RETAKES", int)))
    if str(S("TTS_ENGINE") or "").strip().lower() != "gemini": return 0.0
    from whatifs import tts_gemini as T
    pro = "pro-tts" if short and S("SHORT_VOICE_PRO_ON", bool) else None
    return T.est_inr(float(seconds), pro) * (1 + max(0, S("TTS_RETAKES", int)))

def _voice_item(short=False):
    """tools V4: the Cost_Log item that pays the voice line - eleven_tts (provider fal) while ElevenLabs speaks, else gemini_tts as before (the tools
    join part B, h2: gemini_tts while the month's plan has the new voice yield)."""
    from whatifs import eleven as EL, governor as G
    return "eleven_tts" if EL.picked() and G.tool_on("voice_short" if short else "voice_long") else "gemini_tts"

# THIRD PR T8 (WS9, C-b; the desk's ruling 4): A SHORT'S WRITING ESTIMATE FOLLOWS ITS MEASURED BILL, by itself. With fewer than WRITE_MEASURED_MIN
# Shorts of a format measured, the plan uses the written allowance (REPLAN_SHORT_INR x formats.short_scale: C Rs 94.5 of writing); from the
# WRITE_MEASURED_MIN-th on, the average of the last WRITE_MEASURED_LAST measured writings of that format times WRITE_MARGIN - so the whole-story slots
# are never held back (nor over-promised) by an unmeasured figure. The dashboard's whole-story line says which it is (dash._whole_line).
WRITE_MEASURED_MIN = 3
WRITE_MEASURED_LAST = 10
WRITE_MARGIN = 1.15
WRITE_ROLES = ("short_writer", "jury", "jury_flash", "jury_claude")      # the calls of the writing line: the scripts, the blind jury (room2.JURY), the fixes

def write_measured(fmt, scripts=None):
    """WS9: [Rs] the measured writing bill of each Short of format `fmt` that has one, oldest first - its Cost_Log rows of a measured basis whose
    role is a call of the writing line (WRITE_ROLES). `scripts`: only the Shorts that many scripts were written for (their row's own number, shorts2.write)."""
    from whatifs import shorts2 as SH
    def many(r):
        try: return int((json.loads(r.get("steps") or "{}") or {}).get("scripts") or 0)
        except (ValueError, AttributeError, TypeError): return 0
    ids = {str(r["id"]): str(r.get("ts") or "") for r in SH._rows() if str(r.get("format") or "") == str(fmt or "") and r.get("id") and (scripts is None or many(r) == scripts)}
    if not ids: return []
    tot = {}
    for r in cost_rows():
        e = str(r.get("episode_id") or "")
        if e not in ids or not str(r.get("basis") or "").startswith("measured") or str(r.get("role") or "").rsplit(":", 1)[-1] not in WRITE_ROLES: continue
        try: tot[e] = tot.get(e, 0.0) + float(r.get("inr") or 0)
        except (TypeError, ValueError): continue
    return [tot[e] for e in sorted(tot, key=lambda e: ids[e]) if tot[e] > 0]

HOOK_JUDGE_TOK = (600, 1100)      # THE ONE PR (the desk's ruling): one first-line judge call of a Short (shorthook.JUDGE_ROLE: Gemini Flash first) - its rubric, the lines and one
                                  # candidate in; the scores out WITH the model's thinking, billed as output (models: candidatesTokenCount + thoughtsTokenCount)
HOOK_REWRITE_TOK = (450, 60)      # one first-line rewrite (role hooks: Sonnet) - the lines in, one sentence out

FIRST_LOOK_TOK = (1600, 700)       # THE BEAT SHEET (22 Dec 2026): one look at a Short's first picture (beat.look) - the picture and the question in; three words out WITH the model's thinking. ESTIMATED, none is measured yet

def hook_call_inr(kind="judge"):
    """THE ONE PR: the TRUE price of one call of a Short's first-line score (kind judge: Gemini Flash's price cells, its thinking counted) or of its rewrite (kind rewrite: Sonnet's
    price row, models.prices), at its tokens in and out - from the model table, never a flat estimate."""
    if kind in ("judge", "look"):
        from whatifs import models as MDL
        pin, pout = MDL._flash_cells(); t = HOOK_JUDGE_TOK if kind == "judge" else FIRST_LOOK_TOK      # look: the beat sheet's look at the first picture, on Flash too
    else:
        from whatifs import models as MDL
        p = MDL.prices("sonnet"); pin, pout = float(p["in"]), float(p["out"]); t = HOOK_REWRITE_TOK
    return round((t[0] * pin + t[1] * pout) / 1e6 * (S("USD_INR", float) or 117.0), 4)

def script_inr(fmt):
    """Row 6 (23 Dec 2026): what ONE Short script costs: SHORT_SCRIPT_INR, the price of the one real bill (a form D Short), more for a format that writes more scenes than D
    and never less; with that cell 0 the older SHORT_VARIANT_EST_INR."""
    from whatifs import formats as FMT
    one = S("SHORT_SCRIPT_INR", float)
    return one * max(1.0, FMT.short_scale(fmt) / FMT.short_scale("D")) if one > 0 else S("SHORT_VARIANT_EST_INR", float) * FMT.short_scale(fmt)

def write_inr(fmt, scripts=None):
    """WS9: {inr, n, measured, est} - one Short's writing in format `fmt` with `scripts` scripts (None = SHORTS_VARIANTS): each script and the rest (the rewrite, the jury, the
    small checks) at the price of the one real bill, until WRITE_MEASURED_MIN Shorts of the format with as many scripts are measured; then the average of the last
    WRITE_MEASURED_LAST of them times WRITE_MARGIN. SHORT_SCRIPT_INR 0 = the written allowance and any measured Short of the format, as before."""
    from whatifs import formats as FMT
    real = S("SHORT_SCRIPT_INR", float) > 0; k = int(scripts or max(1, S("SHORTS_VARIANTS", int)))
    est = (k * script_inr(fmt) + S("SHORT_WRITE_REST_INR", float) * max(1.0, FMT.short_scale(fmt) / FMT.short_scale("D"))) if real else S("REPLAN_SHORT_INR", float) * FMT.short_scale(fmt)
    m = write_measured(fmt, k if real else None)
    if len(m) < WRITE_MEASURED_MIN: return {"inr": est, "n": len(m), "measured": False, "est": est}
    last = m[-WRITE_MEASURED_LAST:]
    return {"inr": sum(last) / len(last) * WRITE_MARGIN, "n": len(m), "measured": True, "est": est}

def more_scripts_inr(fmt, more):
    """Row 6: Rs for each of the `more` scripts that run only while the credit lasts - the whole writing with them less the writing without."""
    if S("SHORT_SCRIPT_INR", float) <= 0 or more < 1: return script_inr(fmt)
    n = max(1, S("SHORTS_VARIANTS", int))
    return max(0.0, write_inr(fmt, n + more)["inr"] - write_inr(fmt, n)["inr"]) / more

def _sound_line(fmt, sec):
    """tools V3; the tools join part B (h7): a Short's share of the month's SOUND LINE - the library's real need, governor.sound_line_usd (the 2nd and
    3rd pieces of a kind it still lacks for the formats planned this month, at most ELEVEN_SOUND_USD_MONTH, less what yields), spread over the month's
    Shorts of the formats whose library still lacks a piece (eleven.sound_inr above 0). The FIRST piece of a kind is no line: it is bought from the room MONTH_RESERVE_INR keeps free. A line only when
    above 0, else none (the base's lines, key for key)."""
    from whatifs import eleven as EL, formats as FMT, governor as G
    fmt = fmt or FMT.short_current()
    if not EL.sound_on() or fmt not in EL.MOOD: return []
    sh = FMT.plan_shares(); tot = sum(sh.values()) or 1; n = max(1, S("SHORTS_PER_MONTH", int))      # THIRD PR T2: the Shorts the PLAN makes (a C it does not carry is made as A or B)
    lack = {f for f in sh if f in EL.MOOD and EL.sound_inr(f, short_shots(f)[3]) > 0} or {f for f in sh if f in EL.MOOD}      # the formats whose library still lacks (THIRD PR T11: any bed its band reaches; all full: what this month bought is spread over every format)
    if fmt not in lack: return []                                 # this format's pieces all on file: it carries no share
    w = sum(v for f, v in sh.items() if f in lack) / tot
    try: n = max(1, G.push_shorts(n))                            # while the push runs, the month's line is spread over ITS count of Shorts
    except Exception: pass
    usd = G.sound_line_usd() / max(1e-9, n * w) if w > 0 else 0.0
    return [_line("sound", "the Short's share of the month's sound line: the library's variety pieces still to buy (music, rise, hit), bought once and kept", 1,
                  usd * S("USD_INR", float), "sound", "", "eleven_sound", None)] if usd > 0 else []

def _picture_lines(fmt, shots, pics, u):
    """The pictures of one Short as lines. STAGE 1 D5 (the desk, 18 Dec 2026): a form-D Short buys them from the sellers' kinds at their bounds -
    a picture that shows the figure from looks.FIGURE_KIND, one without him from the maker cell SHORT_PLAIN_KIND names (`shots` = its real plan:
    each shot says which it is; frame 1's one remake is counted with the figure's). Before the plan exists nobody knows which shots are without
    the figure: every picture is counted at the dearer of the two makers (the estimate may only err upward). Every other form: as before."""
    from whatifs import media as MD, shorts2 as SH
    if fmt != "D": return [_line("pictures", "the start picture of each beat", pics, MD.still_usd(*SH._still_size()) * u, "visuals", "", "image", {"image": pics})]
    from whatifs import looks as LK
    free = sum(1 for s in (shots or []) if s.get("src") == "picture" and s.get("figure") is False); fig = pics - free
    return [_line("pictures", "the picture of each scene that shows the figure, bought with his sheet" if shots is not None else "the picture of each scene, counted at the dearer maker until the plan says which show the figure",
                  fig, (LK.plan_usd() if shots is not None else max(LK.plan_usd(), LK.plan_usd(False))) * u, "visuals", "", "image", {"sell:" + LK.FIGURE_KIND: fig})] + (      # F5: the measured price
           [_line("pictures_plain", "the picture of each scene without the figure, from the maker the cell SHORT_PLAIN_KIND names", free, LK.plan_usd(False) * u, "visuals", "", "image",
                  {"sell:" + LK.plain_kind(): free})] if free else [])

def _voice_line(fmt, sec):
    """The guide's voice of one Short as a line. STAGE 1 D8: a form-D Short is priced with the engine and model its own cell SHORT_VOICE_D names
    (looks.voice_force); an unreadable cell breaks no estimate (the general pick's price stands; the Short itself is not started). Others: as before."""
    def line(): return _line("voice", "the guide's voice, by the second", 1, voice_inr(sec, short=True), "tts", "", _voice_item(short=True), {"voice_job": 1})
    if fmt != "D": return line()
    from whatifs import looks as LK
    try: force = LK.voice_force(fmt)
    except ValueError: return line()
    with force: return line()

def _hero_line(fmt, n_clips, hero_s, hero_inr):
    """The paid clips of one Short as a line. STAGE 1 D2: a form-D Short buys them in the kind the cell SHORT_CLIP_KIND names, each at the kind's
    bound and booked with the kind's own seconds (sellers.buy), so the line counts seconds as Cost_Log does. Every other form: as before."""
    if fmt != "D": return _line("hero_clips", "every second of the Short but the loop's: clips of the hero model", hero_s, hero_inr, "visuals", "s", "hero_clip", {"clip_kling": n_clips})
    from whatifs import looks as LK
    secs = LK.clip_s()
    return _line("hero_clips", f"{n_clips} clips of the kind the cell SHORT_CLIP_KIND names, each counted at the kind's bound", n_clips * secs, LK.clip_usd() / secs * S("USD_INR", float),
                 "visuals", "s", "hero_clip", {"sell:" + LK._clip_row(): n_clips})

def short_shots(fmt):
    """(paid hero clips, seconds each clip covers, pictures, seconds of the Short) for a Short of this format BEFORE it is written: the middle of the
    format's band; a beat longer than one clip can cover is split. With clips bought by the second EVERY beat is counted as paid: the loop (the
    first clip again, free) is no longer than that first clip, so part of the last beat is usually a paid clip too - the estimate may only err
    upward (the first whole Shorts showed it: a plan bought 23 seconds where 'the last beat is free' had said 21)."""
    import math
    from whatifs import formats as FMT, clips as CL
    lo, hi = FMT.short_len(fmt); sec = (lo + hi) / 2; beats = max(2, len(FMT.SHORTS[fmt]["beats"])); cut = FMT.SHORTS[fmt]["camera"] == "cut"
    from whatifs.org import shortseat as SEAT
    if FMT.SHORTS[fmt]["camera"] == "scenes":                             # JOB 3: SHORT_CLIP_S_MAX seconds of clips at the hero's shortest (as S1), a picture for every scene of the most scenes and one remake of frame 1
        if fmt == "D":                                                    # STAGE 1 D2: its clips are of the cell's kind - that kind's seconds, that many clips
            from whatifs import looks as LK
            from whatifs import governor as G                             # P1: + the pictures its opening's cuts add (governor.open_splits)
            n = LK.clip_count(); return n, LK.clip_s(), int(FMT.SHORTS[fmt]["scenes"][1]) + 1 + G.open_splits(n), sec
        return SEAT.clip_count(), float(CL.buy(0.1)[1]), int(FMT.SHORTS[fmt]["scenes"][1]) + 1, sec
    if SEAT.sights_on(fmt):                                               # PR14: SHORT_CLIP_S_MAX seconds of clips at the hero's shortest, a picture for every sight and one remake of frame 1
        return SEAT.clip_count(), float(CL.buy(0.1)[1]), int(math.ceil(hi / max(0.5, S("SHORT_SIGHT_S", float)) - 1e-6)) + 1, sec      # the pictures of the LONGEST Short of the format: it may only err upward
    if CL.hero(): per = sec / beats; nb = beats
    else: nb = beats - 1; per = max(0.0, sec - CL.OLD_CLIP_S) / nb      # the older way: 5-second clips, the loop is one of them and the last beat is free
    each = max(1, math.ceil(per / CL.longest() - 1e-6))
    from whatifs import governor as G                                     # THIRD PR T9 (M-d): the month's even cut reaches a Short of a clip every second too (shorts2.bridge_cut)
    less = max(0.0, S("SHORT_CLIP_S_MAX", float) - float(G.short_clip_s_max())); b = float(CL.buy(per / each)[1]) if CL.hero() else float(CL.OLD_CLIP_S)
    return max(1, nb * each - int(math.ceil(less / max(0.1, b) - 1e-6))), per / each, (nb if cut else 1), sec

def _psyche_line(kind):
    """v12 V4b (step 7, memo 3.0 and 3.7): the psyche tag calls of one video (route psyche) - ONE a long video or a Short; a long video gets a second
    (the early tag of 7b) only when a drive led 2 of the last 4 long videos. Shown only when above 0 (V4's boost pattern)."""
    from whatifs.org import psyche as PSY
    n = (1 + (1 if kind != "short" and PSY.avoided() else 0)) if PSY.on() else 0
    return [_line("psyche_tags", "the psyche tags: one drive for the premise, the title, the thumbnail, the hook and each beat (one call; a second only when a drive led 2 of the last 4)",
                  n, S("PSYCHE_EST_INR", float), "ai_writing", "", None, {"text:psyche": n})] if n > 0 else []

def _depth_line():
    """v12 V4b (step 8a, memo 3.0 and 3.8): the depth pass - ONE call for a launch flagship or a Part 2 while the pass is open (salvo.depth_open: the
    lane open, Claude allowed, the record not closing it). Shown only when above 0 (V4's boost pattern)."""
    from whatifs.org import salvo as SAL
    n = 1 if SAL.role() in ("flagship", "part2") and SAL.depth_open() else 0
    return [_line("depth_calls", "the depth pass: four questions answered for this episode and a brief for some of the drafts (one call)", n,
                  S("DEPTH_EST_INR", float), "ai_writing", "", None, {"text:depth": n})] if n > 0 else []

def _challenger_line(kind):
    """v12 V4b step 8b (memo 3.0, 3.8): challenger_calls (one per card that can act: hook and title on a long video, title only on a ladder video, short on a
    Short) x CHALLENGER_EST_INR, and on a Short short_first_line_jury (1 x SHORT_LINE_JURY_EST_INR: the second jury's calls on two sentences). Shown only
    while the card can act (models.challenger_share above 0)."""
    from whatifs import models as M
    cards = {"long": ("hook", "title"), "ladder": ("title",), "short": ("short",)}.get(kind, ())
    n = sum(1 for c in cards if M.challenger_share(c) > 0)
    L = [_line("challenger_calls", "the challenger's extra candidates: " + ", ".join(c for c in cards if M.challenger_share(c) > 0) + " (one call each)", n, S("CHALLENGER_EST_INR", float), "ai_writing", "", None, {"text:challenger": n})] if n else []
    if not M._lane_open():                                        # v12 V4b step 8b-M1: the base challenger, a line of the cost model (BASE money; the lane closed)
        nb = sum(max(0, min(100, S(f"CHALLENGER_BASE_{c.upper()}", int))) / 100.0 for c in cards if c in M.BASE_CARDS and S("CHALLENGER_ON", bool))
        if nb > 0: L.append(_line("challenger_base", "the base's challenger candidates: " + ", ".join(c for c in cards if S(f"CHALLENGER_BASE_{c.upper()}", int) > 0), round(nb, 4), S("CHALLENGER_BASE_EST_INR", float), "ai_writing", "", None, {"text:challenger_base": round(nb, 4)}))
    if kind == "short" and M.challenger_share("short") > 0:
        L.append(_line("short_first_line_jury", "the second jury on a Short's first line: two sentences, blind", 1, S("SHORT_LINE_JURY_EST_INR", float), "ai_writing"))
    return L

def _clip_sound_line(sec):
    """TOOLS S1: the clips' own sounds - every second of a moving clip bought from fal heard once by FAL_CLIP_SOUND_MODEL, in whole seconds (a
    ceiling: a clip whose sound comes back from the cache or fails pays nothing). [] while CLIP_SOUND_ON is off (the lines are today's, key for key)."""
    from whatifs import governor as G
    if not S("CLIP_SOUND_ON", bool) or float(sec or 0) <= 0 or not G.tool_on("clip_sound"): return []      # the tools join part B (h2): no line while it yields
    n = int(-(-float(sec) // 1))
    return [_line("clip_sound", "the clips' own sounds: each second of a moving clip heard once by the video-to-audio model", n,
                  S("PRICE_CLIP_SOUND_USD_S", float) * S("USD_INR", float), "visuals", "s", "clip_sound", None)]

def _credit_lines():
    """v12 V4c (step 2, memo 3.M): the credit's wide lanes as lines of the one cost model - one line a lane (the doctor, the gold pairs, the exam, the
    explore rounds), n = the month's count at the keys' present values. EVERY paid call of a wide lane is a line here: no video's estimate holds one."""
    from whatifs.org import finance as FIN
    what = {"doctor": "the doctor: a second reading of a script on his credit (one call a long video, by its share)",
            "gold": "the gold pairs: a seed pair of scripts judged by Claude (one call a pair)",
            "exam": "the exam: each live pair examined again on his credit (one call)",
            "explore": "the explore rounds: a premise bench round on his credit",
            "story": "the stories written ahead: a Short's story written, judged and rewritten once on his credit"}
    return [_line(k, what[k], n, S(v["est"], float), "ai_writing", "", None, {"text:" + k: n}) for k, v in FIN.LANES.items() for n in [FIN.wide_count(k)]]

def credit_line(now=None):
    """The launch pack's step 90: the month's figure of the credit's wide lanes - `total(lines("credit"))`, the one cost model the governor's estimates
    sum - with the day it was read. {date, inr (None when the lines could not be read: never 0 for an unknown), line, src}. The first-run report
    prints `line` (firstrun group 7) and the dashboard's balances show it (dash._balances)."""
    now = now or now_utc(); day = f"{now:%d %b %Y}"
    try: inr = total(lines("credit"))
    except Exception as e: log(f"the wide lanes' figure could not be read: {str(e)[:120]}", "WARN"); inr = None
    head = "The wide lanes are paid from your API credit, not the month's money: "
    line = head + (f"{day}, Rs {inr:,.0f} (the figure moves with the days left of the month)." if inr is not None else f"{day}, the figure could not be read.")
    try:
        from whatifs.org import finance as FIN
        why = FIN.wide_why(now)                                   # the lanes run only while open (finance.wide_why): a closed lane pays nothing today
        ahead = ", but the stories written ahead are." if why and FIN.ahead_in_pause(now) else "."
    except Exception as e: why, ahead = f"their state could not be read ({str(e)[:80]})", "."
    if why: line += f" Today they are closed ({why}): nothing is paid for them until they open{ahead}"
    return {"date": day, "inr": inr, "line": line, "src": "the cost model's credit lines (Settings: the wide lanes' cells)"}

def _org_lines():
    """v12 V4c step 7: the lines of the organisation's own questions - never part of a video's estimate or of month_fit."""
    out = []
    if S("CORE_SCREEN_ON", bool):
        from whatifs.org import palace as PAL
        out.append(_line("core_screen", "the Review Board's one question on a new knowledge item", PAL.screens_this_month(), S("CORE_SCREEN_EST_INR", float), "ai_writing", "", None, {"text:board_claude": 1}))
    if S("PREMORTEM_ON", bool):                                                  # V4c step 12: at most two a month, one without one of its three events
        from whatifs.org import risk as RK
        out.append(_line("premortem", "the monthly pre-mortem: why the channel failed, given facts only", RK.readings_this_month(), S("PREMORTEM_EST_INR", float), "ai_writing", "", None, {"text:premortem": 1}))
    from whatifs.org import audit as AUD
    if AUD.on():                                                   # V4c step 13: a void audit is paid, so the line counts every call the month may make
        out.append(_line("auditor", "the monthly independent audit: facts only, a model that is not the CEO's", S("AUDIT_TRIES_MONTH", int), S("AUDIT_EST_INR", float), "ai_writing", "", None, {"text:auditor": 1}))
    from whatifs.org import learning as LRN
    if S("OPTIMIZER_ON", bool) and not LRN._opt_waits(store()):                 # 23 Dec 2026 (help desk 4): nothing is set aside while it waits for its Shorts | B8 step 14b: OPT_CARDS_PER_RUN rounds x 4.3 weekly runs a month, each OPT_ROUND_EST_INR (one reflection, 12 short writes, 12 judge calls)
        out.append(_line("optimizer", "the optimizer: one reflective rewrite of a card text and its blind duel (a weekly run)", round(S("OPT_CARDS_PER_RUN", int) * 4.3, 2), S("OPT_ROUND_EST_INR", float), "ai_writing", "", None,
                         {"text:optimizer": 1, "text:short_writer": 2 * S("OPT_BRIEFS", int), "text:jury_claude": 2 * S("OPT_BRIEFS", int)}))      # RUL-GJ J12-2: what ONE round of the Short's real adapter buys (measured: tests/paid_calls.watch)
    if S("CARD_CALIB_ON", bool):                                                # FX-E (MG-E CR 3 / SF 6 / TG 2; DESIGN_F309 TO VERIFY (e) outcome 1): len(TEXT_OF) cards x CARD_CALIB_PAIRS pairs a case, a case every CARD_CALIB_DAYS days; ONE pair = the blind jury (room2.JURY), both orders
        from whatifs import room2 as R2
        from whatifs.org import craftbook as CB
        out.append(_line("card_replay", "the craft cards' replay: the blind jury ranks two of our own aired texts, both orders", round(len(CB.TEXT_OF) * S("CARD_CALIB_PAIRS", int) * 30 / max(1, S("CARD_CALIB_DAYS", int)), 2),
                         S("CARD_CALIB_EST_INR", float), "ai_writing", "", None, {"text:" + r: 2 for r, _ in R2.JURY}))
    if S("FEATURE_WATCH_ON", bool):                                             # V4c step 16: one call every FEATURES_EVERY_D days, inside R&D's cap (in place of one research question)
        out.append(_line("features", "the feature watch: one call classes what changed on the platform pages", max(1, round(30 / max(1, S("FEATURES_EVERY_D", int)))), S("FEATURES_EST_INR", float), "ai_writing", "", None, {"text:features": 1}))
    return out

def _compilation_lines(seconds, cases):
    """v12 F301 (M4) + F301-b (M7): a compilation's money is THREE lines of the one table - the third, `compilation_judge`, is the judges of the new words (one searched fact check, four blind looks), counted before any paid call. The first two: `compilation_text`: the commentary's ONE writer's call (the `punchup` route is Sonnet - priced from its list-price cells on a ceiling of
    tokens: 3 characters a token over every case's 9,000 characters of captions, 5,000 tokens out = the call's max_tokens). `compilation_voice`: the guide's new words by the second at the price of a long video's voice line
    (`voice_inr`). The voice is written by `tts_gemini.synth`, which the paid-call counter does not see: its `calls` is empty."""
    n = max(1, int(cases or 1)); t_in, t_out = (n * 9000 + 3000) / 3.0, 5000
    txt = (t_in * S("PRICE_SONNET_IN", float) + t_out * S("PRICE_SONNET_OUT", float)) / 1e6 * S("USD_INR", float)
    return [_line("compilation_text", "the month's commentary: one writer's call over every case's captions", 1, txt, "ai_writing", "", None, {"text:punchup": 1}),
            _line("compilation_voice", "the guide's new commentary, by the second", float(seconds or 0), voice_inr(1.0, google=True), "tts", "s", "gemini_tts", None),
            _line("compilation_judge", "the judges of the new words: one fact check, four blind looks", 1, S("COMPILATION_JUDGE_EST_INR", float), "ai_writing", "", None, {"text:research": 1, "text:jury": 2,
                  "text:jury_claude": 2})]

def _trial_lines():
    """UPDATE2 D3 (Duet 20D finding 3): the blind voice card's own line - at most ELEVEN_TRIAL_TRIES_MAX paid tries a month, each three takes of one
    Short's lines (voice_trial.try_inr), asked of governor.extras_allowed before it pays. Never a line of a video or of month_fit; its takes are
    written by eleven and tts_gemini, which the paid-call counter does not see: its `calls` is empty."""
    from whatifs import voice_trial as VT
    return [_line("voice_trial", "the blind voice card: one Short's lines said three ways (two ElevenLabs takes, one Google Pro), at most ELEVEN_TRIAL_TRIES_MAX paid tries a month, until it is sent once",
                  max(0, S("ELEVEN_TRIAL_TRIES_MAX", int)), VT.try_inr(), "tts", "", None, None)]

def _build_lines():
    """item 630 (TOOLS I2): ONE build of a change or a repair by Claude Code on the pipeline's own pay-per-use key, at BUILD_EST_USD (an estimate: the
    action reports no cost to the pipeline; one build's hard cap is BUILD_MAX_USD, handed to Claude Code). A maintenance job: never a line of a video
    or of month_fit; paid only from what governor.build_room_inr finds. Its Cost_Log item is build_claude; the paid-call counter does not see it
    (the calls are made on GitHub's machine): its `calls` is empty."""
    return [_line("build", "one build of a change or a repair by Claude Code (an estimate; one build's hard cap is BUILD_MAX_USD)", 1,
                  S("BUILD_EST_USD", float) * S("USD_INR", float), "build", "", "build_claude", None)]

def _read_lines():
    """K1 (30 Dec 2026): ONE reading of a repair by its second reader (repairread.read) at the most it can cost - all the letters it is given and all the room its answer
    has, asked twice (an answer code does not take is asked once more). Paid only behind the repairs' own money door (governor.build_room_inr(repair=True)); never a
    line of a video or of month_fit. Its Cost_Log item is gemini_pro (models._gemini writes it)."""
    from whatifs import repairread as RR, models as M
    usd = ((RR.MOST + RR.ERR_MOST + len(RR.SYSTEM) + len(RR.ASK)) / 4.0 * S("PRICE_GEM_PRO_IN", float) + (RR.ANSWER_TOKENS + M.THINK_ROOM) * S("PRICE_GEM_PRO_OUT", float)) / 1e6
    return [_line(RR.ROLE, "one reading of a repair by a model of another maker before it goes live by itself (asked at most twice)", 2, usd * S("USD_INR", float), "build", "", "gemini_pro", {"text:" + RR.ROLE: 2})]

def _outlier_lines():
    """REST M2 (Duet 21E R10): the Outlier Lab's month is a line of the one table - up to OUTLIER_LAB_DAILY watched hits a day for 30 days, each
    priced as outlier_lab.watch_inr; 0 while the lab cannot run (outlier_lab.month_watches). An extra the growth allowance pays (governor.extras_allowed
    kind 'outlier'): never a line of a video or of month_fit, so no production total reads it. Its Cost_Log role is the line's own name."""
    from whatifs import outlier_lab as OLB
    n = OLB.month_watches()
    return [_line(OLB.LINE, "the Outlier Lab: the first minute of a few small channels' hits a day, watched at low resolution (an extra: the growth allowance pays it)",
                  n, OLB.watch_inr(), "ai_writing", "", "gemini_flash", {"text:" + OLB.LINE: n})]

def lines(kind="long", kling=None, stills=None, living=None, table_read=None, fmt=None, shots=None, seconds=None, living_s=None, drawn=None, cases=None):
    """THE estimate: every paid second and call of one video as a line - {key, what, n, unit, unit_inr, inr, stage, item, calls}. `n` times the price
    cell is the line; `item` is the Cost_Log item that pays it (reconcile); `calls` is what the paid-call counter must see for it. Kinds: 'long' (a
    long video that opens on its own pictures: an override, or the ladder off), 'ladder' (a long video about a promoted Short: its opening is that
    Short's footage, already paid - one scene and one start picture fewer; its hook lab a ceiling, run only when the Short's hook has no question and no 'you'), 'short' (fmt = its Short format; shots = its real plan once
    it exists; seconds = its real length), 'observatory' (the Observatory's month: its watching), 'outlier' (the Outlier Lab's month, REST M2), 'hit_teach' (a hit film's study, 28 Dec 2026). Every gate reads this one table (governor, episode, shorts2). v12 V4c (P-E): drawn = True (this video
    is in the drawn arm), False (it is not) or None (no video is named: the share's expected value)."""
    if kind == "redrawn":                                                     # ruling 8 (26 Dec): a Short that is a long film's scene drawn again by our own stage
        from whatifs import governor as G
        return [_line("redrawn_short", "a Short that is a scene of a long film drawn again: what the last ones cost", 1, G.redrawn_inr(), "visuals")]
    if kind == "credit": return _credit_lines()                                  # v12 V4c (step 2): the wide lanes, BEFORE a long video's lines are built
    if kind == "org": return _org_lines()      # v12 V4c step 7: returned before the long video's lines are built
    if kind == "compilation": return _compilation_lines(seconds, cases)      # v12 F301 (M4): the month's compilation - two lines, returned before the long video's lines are built
    if kind == "voice_trial": return _trial_lines()      # UPDATE2 D3: the blind voice card - a one-off card, never a line of a video
    if kind == "outlier": return _outlier_lines()      # REST M2: the Outlier Lab's month - an extra, never a line of a video
    if kind == "hit_teach":                           # 28 Dec 2026: a hit film's study - one study per film, the hit film watched whole and low
        from whatifs import outlier_lab as OLB
        sec = OLB.look_s(seconds)
        return [_line(OLB.HIT_LINE, "a hit film's study: the hit film watched low, its beginning and its end (one study per film)", 1,
                      OLB.study_inr(sec), "ai_writing", "", "", {"text:" + OLB.HIT_LINE: 1})]
    if kind == "build": return _build_lines()      # item 630 (TOOLS I2): one build on the pay-per-use key - a maintenance job, never a line of a video
    if kind == "repair_read": return _read_lines()      # K1: one reading of a repair by its second reader - paid from the repairs' money, never a line of a video
    from whatifs import governor as G, clips as CL, media as MD
    u = S("USD_INR", float); hero_inr = CL.hero_usd_s() * u
    if kind == "observatory":                                                 # v12 V5 step 9: THE OBSERVATORY'S MONTH IS A LINE OF THE ONE TABLE - each hit, its sibling, one video a week twice
        n = round((S("OBS_PAIRS_PER_WEEK", int) * 2 + 1) * 30 / 7)
        return [_line("obs_watch", "the first minute of each hit and of its sibling, watched at low resolution (one video a week twice)", n,
                      S("OBS_WATCH_EST_INR", float), "ai_writing", "", "gemini_flash", {"text:obs_watch": n})]
    if kind == "short":
        from whatifs import shorts2 as SH, formats as FMT                 # PART B C: the writing of a format of more scenes costs more (formats.short_scale)
        if shots is not None:
            paid = [s for s in shots if s.get("src") not in ("loop", "same") and s.get("type") != "still"]; n_clips = len(paid); pics = sum(1 for s in paid if s.get("src") == "picture") or (1 if paid else 0)
            if any(s.get("sight") for s in shots): pics = sum(1 for s in shots if s.get("src") == "picture") + 1      # PR14: every sight is a made picture (a clip's start or a moving still) and frame 1 may be made once more
            hero_s = sum(int(s.get("buy") or CL.buy(float(s["end"]) - float(s["start"]))[1]) for s in paid)
            sec = float(seconds or (shots[-1]["end"] if shots else 0))
        else:
            n_clips, per, pics, sec = short_shots(fmt); hero_s = CL.paid_s(per, n_clips)
        n_var = max(1, S("SHORTS_VARIANTS", int))
        from whatifs.org import finance as FIN, look as LOOK              # v12 DRAWN-b: the look bar's session is in every Short's estimate
        from whatifs import stranger as STRG                              # K11 (MEND list): the stranger's one look at the finished Short
        boost = FIN.boost("THINK_BOOST_VARIANTS")                         # v12 V4: more scripts while the Claude credit's lane is open (closed: the base's lines, key for key)
        _short_L = [_hero_line(fmt or FMT.short_current(), n_clips, hero_s, hero_inr),
                *_picture_lines(fmt or FMT.short_current(), shots, pics, u),
                _line("writing", f"{n_var} scripts, the blind jury, one fix", 1, write_inr(fmt or FMT.short_current())["inr"], "ai_writing", "", None, {"text:short_writer": n_var + 1}),      # THIRD PR T8 (WS9, C-b): follows the measured bill
                _voice_line(fmt or FMT.short_current(), sec)] + _sound_line(fmt, sec) +                ([_line("boost_variants", f"{boost} more scripts while the Claude credit lasts", boost, more_scripts_inr(fmt or FMT.short_current(), boost), "ai_writing", "", None, {"text:short_writer": boost})] if boost > 0 else []) + ([_line("look", "the look bar: one strong judge answers eight questions about the film's pictures beside the owner's reference sheets", 1, S("LOOK_EST_INR", float), "ai_writing", "", None, {"watch:look_claude": 2})] if LOOK.on() else []) + _psyche_line("short") + [_line("stranger", "a stranger who sees only the finished film, with its sound: one call (his item 623)", 1, STRG.inr(sec), "ai_writing", "", None, {"video:gem_pro": 1}), _line("stranger_ear", "the same stranger hears only the voice take, before any picture is paid: one call", 1, STRG.inr(sec, picture=False), "ai_writing", "", None, {"video:gem_pro": 1})]
        from whatifs import hours as HR                                  # v12 F302: a Short's translation is a line of its own (one call; a second only after a failed first)
        from whatifs.release import PAID_MAX as _PAID_MAX                # R10: the line is a CEILING (upward only): the most a Short may pay, one call per try
        if S("SHORT_LOCALIZE_ON", bool) and HR.short_langs(): _short_L.append(_line("short_localize", "a Short's title and description in its first languages (one call; a second only after a failed first)", _PAID_MAX, S("SHORT_LOCALIZE_EST_INR", float), "ai_writing", "", None, {"text:localize": _PAID_MAX}))
        _short_L += _clip_sound_line(hero_s)                             # TOOLS S1: the sound of every second of its paid clips
        if S("SHORT_HOOK_SCORE_ON", bool):                               # UPDATE2 H2: the first line's score (and its rewrites under the bar, at their worst case) at TRUE prices
            tries = max(0, S("SHORT_HOOK_TRIES", int))                  # THE ONE PR (the desk's ruling): ships 0 - one judge call on Flash, about Rs 0.45
            _short_L.append(_line("short_hook_score", "the first line scored by the hook lab's judge before any spend" + (f"; under the bar scored again after each rewrite, at most {tries} (worst case)" if tries else ""),
                                  1 + tries, hook_call_inr("judge"), "ai_writing", "", None, {"text:flash": 1 + tries}))
            if tries: _short_L.append(_line("short_hook_rewrite", "the first line rewritten under the bar by the lab's writer (worst case)", tries, hook_call_inr("rewrite"), "ai_writing", "", None, {"text:hooks": tries}))
        if FMT.pace(fmt or FMT.short_current()):                         # JOB 30 E2 (stage 1 D12): a form made to the film judge's own table (formats.pace) is the form the judge is proven for - its looks at the finished Short before it may go public (filmjudge.film_verdict)
            from whatifs import filmjudge as FJ
            ones, n = FJ.LIVE_LOOKS + FJ.LIVE_THIRD, FJ.LIVE_LOOKS + FJ.LIVE_THIRD + FJ.LIVE_PAIRS      # JOB 36 item 3 (d), JOB 35's mend 4: THE PUBLISH GATE buys 13 looks at most - 3 at the finished Short (the proving run's MEASURED price) and 10 pair looks beside the tops (ESTIMATED: none is measured yet); ONE line, its key kept (finance's Google lines read it). JOB 53 item 1: JOB 45 (#38) moved the design looks (M4) to the stills, so film_verdict buys none - 13, not JOB 39's 16
            _short_L.append(_line("film_judge", f"the film judge's publish gate before the finished Short may go public: at most {FJ.LIVE_LOOKS + FJ.LIVE_THIRD} looks at it and {FJ.LIVE_PAIRS} pair looks beside the top Shorts", n, (ones * FJ._look_inr() + FJ.LIVE_PAIRS * FJ._pair_inr()) / n, "ai_writing", "", None, {"video:gem_pro": n}))
        from whatifs import beat as BEAT
        if BEAT.on(fmt or FMT.short_current()):                          # THE BEAT SHEET (22 Dec 2026): the looks at its first picture as a stranger sees it, before that picture's clip is bought
            _short_L.append(_line("short_first_look", f"the first picture looked at as a stranger sees it: at most {BEAT.FIRST_LOOKS} looks (one, when it is right as made)", BEAT.FIRST_LOOKS, hook_call_inr("look"), "ai_writing", "", None, {"vision": BEAT.FIRST_LOOKS}))
        from whatifs import topicgate as TPG
        if TPG.proven():                                                 # JOB 30 E9 (D-TG): once the topic gate is proven its calls are paid for every Short - before that it asks no model
            _short_L.append(_line("topic_gate", f"the topic gate reads the first line {TPG.RUNS} times before its voice is paid, and a second model checks its claim", 1, TPG.EST_INR, "ai_writing", "", None,
                                  {"text:" + TPG.JUDGE_ROLE: TPG.RUNS, "text:" + TPG.CLAIM_ROLE: 1}))
        from whatifs import topicroad as ROAD
        if ROAD.on() and ROAD.holds():                                   # list 2, row 4: the proven judge reads the topics kept for this Short (one judged before is never paid twice: at most this)
            _short_L.append(_line("topic_road", f"the topic judge reads {ROAD.ASKED} topics {TPG.RUNS} times each and one is made", ROAD.ASKED, TPG.EST_INR, "ai_writing", "", None, {"text:" + TPG.JUDGE_ROLE: ROAD.ASKED * TPG.RUNS}))
        from whatifs import storyshort as STY
        if STY.on():                                                     # THE STORY ROAD: every Short is a story now, and a story buys other things
            from whatifs import storyrun as STR; return STR.lines(_short_L, shots, seconds)
        return _short_L + _challenger_line("short")                      # v12 V4b step 8b: the challenger's first line and its second jury (shown only when above 0)
    ladder = kind == "ladder"; full = G.TIERS[0]
    k = S("KLING_CLIPS", int) if kling is None else int(kling)
    if ladder: k = max(0, k - 1)                                          # the scene at second 0 is the Short's footage: paid when the Short was made
    st_n = full[2] if stills is None else int(stills); lv = min(full[3], S("LIVING_STILLS", int)) if living is None else int(living)
    lr = CL.living()                                                    # v12 V2d-b: with the motion ladder a still is brought to life BY THE SECOND from a row of the clip market:
    if lr is not None:                                                  # `living_s` = the seconds this video buys (None = the floor every long video is counted with); each clip has its own picture
        ls = int(G.moving_floor(kind)["living_s"] if living_s is None else living_s); lc = ls // max(1, int(lr.get("min_s") or CL.SCENE_S)); st_n += lc
        live = _line("living_clips", "stills brought to life: seconds of a clip model of the market", ls, CL.usd_s(lr) * u, "visuals", "s", "living_clip", {"clip": lc})
    else: live = _line("living_clips", "living stills", lv, S("PRICE_LIVING_USD", float) * u, "visuals", "", "living_clip", {"clip": lv})
    if S("CAMERA_PATH_ON", bool):                                       # v12 V2b: one picture an act beyond the budget (an act's first picture is a guarantee), at most the allowance + 1
        from whatifs import path as PATH
        st_n += PATH.allowance(S("RUNTIME_MAX_SEC", float)) + 1
    L = [_line("hero_clips", "animated scenes of the hero model", CL.paid_s(CL.SCENE_S, k), hero_inr, "visuals", "s", "hero_clip", {"clip_kling": k}),
         _line("start_frames", "the reference-locked start picture of each animated scene", k, S("PRICE_GEM_IMAGE_USD", float) * u, "visuals", "", "image_ref", {"image_ref": k}),
         _line("stills", "pictures", st_n, MD.still_usd(S("STILL_W", int), S("STILL_H", int)) * u, "visuals", "", "image", {"image": st_n}),
         live,
         _line("key_art", "the thumbnail and its runner-up", G.premium_images(), S("PRICE_THUMB_USD", float) * u, "visuals", "", "image_premium", {"image_premium": G.premium_images()},
               most=2 * G.premium_images()),      # JOINB J6: a key art whose two free redraws still fail the phone check is made again ONCE (the thumbnail: D9b; its runner-up: JOIN5) - known to the estimate as its ceiling
         _line("voice", "the narration, by the second", 1, voice_inr(S("RUNTIME_MAX_SEC", float)), "tts", "", _voice_item(), {"voice_job": 1}),
         _line("writing", "the writers' room, the juries and every edit of the script", 1, max(0.0, S("LLM_EST_INR", float) - S("HOOK_LAB_EST_INR", float)), "ai_writing", "", None, {t: None for t in TEXT}),
         _line("thinking", "thinking tokens of the text models", 1, S("THINK_EST_INR", float), "thinking"),
         _line("room_extras", "the premise judges, the Immersion Director, the Owner's Cut", 1, S("ROOM_EXTRA_EST_INR", float), "ai_writing")]
    L.append(_line("hook_lab", "the hook lab, run only when the Short's hook has no question and no 'you' (V4's repair C25)" if ladder else "the hook lab: ten opening lines and their judge" + (f" (up to {max(1, S('HOOK_TRIES', int))} rounds under the bar)" if max(1, S("HOOK_TRIES", int)) > 1 else ""), max(1, S("HOOK_TRIES", int)), S("HOOK_LAB_EST_INR", float), "ai_writing", "", None, {"text:hooks": max(1, S("HOOK_TRIES", int))}))     # v12 V4b step 0b (R2-F3): on a ladder video the lab is a CEILING
    from whatifs.org import salvo as SAL
    seq = 1 if SAL.role() == "flagship" else 0                      # v12 V4b (step 3b): the launch flagship's sequel record - ONE call; the line is shown only when above 0 (V4's boost pattern)
    if seq: L.append(_line("salvo_sequel", "the launch flagship's sequel record: Part 2's premise, its answer and the line (one call)", seq, S("SEQUEL_EST_INR", float), "ai_writing", "", None, {"text:sequel": seq}))
    if S("SHORT_ANSWERS_ON", bool):
        from whatifs import community as COMA
        L.append(_line("answers", "answers to viewers in its first two days: one call a pass", COMA.ANSWER_H // COMA.ANSWER_GAP_H, COMA.answer_inr(), "ai_writing", "", None, {"text:viewer_answer": 1}))
    L += _psyche_line("long")                                       # v12 V4b (step 7): the psyche tags (shown only when above 0)
    L += _depth_line()                                              # v12 V4b (step 8a): the depth pass (shown only when above 0)
    L += _challenger_line(kind)                                     # v12 V4b (step 8b): the challenger's cards (shown only when above 0)
    if table_read_runs(table_read): L.append(_line("table_read", "the older room's objections round and the Director's read", 1, S("TABLE_READ_EXTRA_INR", float), "ai_writing"))
    if G.palace_prompt_inr(): L.append(_line("palace", "the Palace playbook inside the creative prompts", 1, G.palace_prompt_inr(), "ai_writing"))
    if S("LAYMAN_PROBE_ON", bool): L.append(_line("probe", "the promise line-up: two cheap readers", 1, S("PROBE_EST_INR", float), "ai_writing", "", None, {"text:probe_gemini": 1, "text:probe_claude": 1}))
    from whatifs.org import floor as FLOOR                                # v12 V1c: the judged floor's session (two looks of each judge) - its estimate, not a bill
    if FLOOR.on(): L.append(_line("floor", "the judged floor: two strong first-time viewers of two model families watch the opening beside the rejected video's", 1,
                                  S("VIEW_FLOOR_EST_INR", float), "ai_writing", "", None, {"watch:floor_gemini": 2, "watch:floor_claude": 2}))
    rr_ = CL.restyle(within_line=False)                                   # v12 DRAWN-b (3.5): the restyle arm - a line ONLY while it can fire (within_line=False: the line is computed FROM this table)
    if rr_ is not None: L.append(_line("restyle", "reaction cutaways restyled through the clip market's restyle row: an experiment arm", S("RESTYLE_EST_S", float),
                                       CL.usd_s(rr_) * u, "visuals", "s", "restyle_clip", None))
    if rr_ is not None: L.append(_line("restyle_identity", "the identity check of each restyled piece: one vision judgement a piece (a bound, not a bill)",      # v12 DRAWN-b (C8)
                                       int(S("RESTYLE_EST_S", float) // max(1, int(rr_.get("min_s") or 1))), S("RESTYLE_ID_EST_INR", float), "ai_writing", "", None, {"vision": None}))
    from whatifs import living as LV                                      # v12 DRAWN-b (C12): the blink and mouth pictures still to buy and their judge - lines ONLY where a picture can still be bought
    n = LV.variant_room()
    if n > 0:
        L.append(_line("living_variants", "the talking cast: blink and mouth pictures still to buy", n, S("PRICE_GEM_IMAGE_USD", float) * u, "visuals", "",
                       "image_ref", {"image_ref": n}))
        L.append(_line("living_identity", "the talking cast: the identity check of each blink or mouth picture", n, S("RESTYLE_ID_EST_INR", float),
                       "ai_writing", "", None, {"vision": None}))
    from whatifs import stranger as SH2                                   # K11b (MEND list): the stranger who sees only the first LONG_STRANGER_S seconds of the finished film - one call
    L.append(_line("stranger", "a stranger who sees only the opening of the finished film, with its sound: one call", 1, SH2.inr(S("LONG_STRANGER_S", float)), "ai_writing", "", None, {"video:gem_pro": 1}))      # Duet job 8 B3: its call is counted (tests/paid_calls.watch: video:<role>)
    L.append(_line("stranger_ear", "the same stranger hears the opening of the voice take before any picture is paid: one call", 1,      # the join (K14b): the hearing
                   SH2.inr(S("LONG_STRANGER_S", float), picture=False), "ai_writing", "", None, {"video:gem_pro": 1}))
    from whatifs.org import look as LOOK                                  # v12 DRAWN-b: the look bar's one session (one strong judge) - its estimate, not a bill
    if LOOK.on(): L.append(_line("look", "the look bar: one strong judge answers eight questions about the film's pictures beside the owner's reference sheets", 1, S("LOOK_EST_INR", float), "ai_writing", "", None, {"watch:look_claude": 2}))
    from whatifs import scenes as SCN                                     # v12 DRAWN | v12 V4c (P-E): the drawn scenes' one writer's call - in an arm video's own estimate; the share's expected value where no video is named
    if SCN.on() and S("DRAWN_SHARE_PCT", int) > 0:
        share = min(100, S("DRAWN_SHARE_PCT", int))
        n_drawn = 1 if (drawn is True or share >= 100 or not S("DRAWN_EST_BY_ARM_ON", bool)) else (0 if drawn is False else share / 100)
        if n_drawn > 0: L.append(_line("drawn_scenes", "the explaining scenes drawn by code: one writer's call for the video's diagrams", n_drawn,
                                       S("DRAWN_EST_INR", float), "ai_writing", "", None, {"text:scene": 1}))      # the same calls in every form: a ceiling, at most one call
        if n_drawn > 0 and S("DRAWN_JUDGE_ON", bool): L.append(_line("drawn_judge", "the blind judge of the drawn scenes: one look a judged moment", S("DRAWN_JUDGE_MAX", int) * n_drawn,
                                                         S("DRAWN_JUDGE_EST_INR", float), "ai_writing", "", None, {"watch:scene_judge": S("DRAWN_JUDGE_MAX", int)}))      # v12 B8 step 16 (R1 117): a video of the arm, every judged moment of the cap (a ceiling); no video named, the share's expected value as drawn_scenes (TYPED_GJ_J4: measured)
        if n_drawn > 0 and S("DRAWN_JUDGE_ON", bool) and S("DRAWN_FREE_ON", bool) and S("DRAWN_TURN_ON", bool): L.append(_line("drawn_turn", "the blind judge's second look at a free-written scene: another slot, a planted picture beside it", S("DRAWN_TURN_MAX", int) * n_drawn,
                                                         S("DRAWN_JUDGE_EST_INR", float), "ai_writing", "", None, {"watch:scene_turn": S("DRAWN_TURN_MAX", int)}))      # v12 F305 step 9: the same look of the same chain, so B8's price cell; counted as drawn_judge is (TYPED_GJ_J5)
    from whatifs.org import cite as CITE, registry as _REG                # v12 B7c (issue 52): the second ask for citations - at most one per judged run
    n_again = len(_REG.CREATIVE_RUNS) if CITE.again_on() else 0           # CR-B7c 6 (RULINGS_U3e 4): each judged run (D4 write, D5 package, D6 plan) may ask once - all are counted
    if n_again > 0: L.append(_line("cite_again", "one more ask for citations after a miss (at most one per judged run)", n_again, S("PRICE_CITE_AGAIN_INR", float), "ai_writing", "call", None, {t: None for t in TEXT}))
    L += _clip_sound_line(CL.paid_s(CL.SCENE_S, k) + (ls if lr is not None else lv * CL.OLD_CLIP_S))      # TOOLS S1: the sound of every second of its hero and living clips
    return L + [_line(k_, "a small community line", 1, v, k_) for k_, v in v91_lines().items() if v]

# ---------------------------------------------------------------- January counted whole (27 Dec 2026): ONE list of every paid step of a long film and of a Short
# Every line is read from the step's own price (comicwrite.STEP_INR and comicwrite.most, comicfilm's own
# voice/picture/look prices, storyrun's lines, the cells), never typed twice. The film stop (comicfilm.price_inr),
# the month's count (governor.long_price, unwatched.long_planned) and the owner's card (unwatched.paper_claude_inr)
# all read this list; tests/test_monthmoney_27dec.py scans the calls of the paid doors and fails on one with no line here.
_WSYS = {}

def _step_line(key, what, n, unit_inr, stage, door, most_n=None, most_unit=None, claude=False, role="", ahead=1.0, ahead_usual=None, ahead_most=None):
    usual = round(float(n) * float(unit_inr), 2)
    most_inr = round(float(n if most_n is None else most_n) * float(unit_inr if most_unit is None else most_unit), 2)
    return {"key": key, "what": what, "n": n, "unit": "", "unit_inr": round(float(unit_inr), 4), "inr": usual,
            "usual_inr": usual, "most_inr": most_inr, "ahead_usual_inr": round(usual * ahead, 2) if ahead_usual is None else round(float(ahead_usual), 2),
            "ahead_most_inr": round(most_inr * ahead, 2) if ahead_most is None else round(float(ahead_most), 2),
            "stage": stage, "item": None, "calls": {}, "door": door, "claude": bool(claude), "role": role}

def _law_system(CW):
    key = (getattr(CW, "__name__", ""), getattr(CW, "__file__", ""))
    if key not in _WSYS:
        try: _WSYS[key] = CW._prompt(CW.ROOM, CW.law())
        except Exception: _WSYS[key] = CW.ROOM
    return _WSYS[key]

def paid_steps(kind="long", most=False, now=None, two_plots=True, seconds=None, pictures=None, no8=False, again=0, voice_cheap=False, silent_s=0.0, ahead=False, half=None, kit=False):
    """Every paid step of one long film (kind "long") or of one Short (kind "short"), each with its usual and its
    highest price at today's prices, read from the steps' own prices. Each line: {key, what, n, unit_inr, inr (the
    one asked for), usual_inr, most_inr, ahead_usual_inr, ahead_most_inr, door}. The ahead figures are the same
    step written ahead: its Claude calls through Message Batches at half price (comicwrite._ahead_factor), the
    rest at full price; ahead=True asks for those figures in inr. A long film's painted places (skins) stand on
    their own line: up to SKINS_FILM_MAX new places, each looked at, one more try on a no. Its painted covers
    stand on theirs: one picture a cover usually, one second try in all at most. Its looks: the check and the
    door, mend rounds and redraws at most. kit = the film as our own 3D kit draws it (kit3d): its paper in the place of the painted pages and
    action pages. Only the month's sums ask that (kit3d.on()); a film's own gates keep the painted price, for a 3D film that fails is painted."""
    if kind == "short":
        out = []
        for l in lines("short", fmt="D"):
            d = dict(l); d["usual_inr"] = l["inr"]; d["most_inr"] = round(float(l.get("most", l["n"])) * float(l["unit_inr"]), 2)
            d["ahead_usual_inr"] = d["usual_inr"]; d["ahead_most_inr"] = d["most_inr"]
            d["inr"] = d["most_inr"] if most else d["usual_inr"]; d["door"] = _SHORT_DOOR.get(l["key"], "models.ask"); out.append(d)
        return out
    import importlib
    CF = importlib.import_module("whatifs.comicfilm"); CW = importlib.import_module("whatifs.comicwrite")      # by the module road (governor.road): a faked comicwrite in tests is the one read
    sec = float(seconds if seconds is not None else CF.ORDER_S[1])
    system = _law_system(CW); L = []
    steps = [k for k in CW.STEP_INR if k != "moments" and not (no8 and k in CW._left_out()) and not (k.startswith("retell_") and not S("RETELL_ON", bool))]
    if not S("ENDING_GUESS_ON", bool): steps = [k for k in steps if k != "guess"]      # the ending-guess step is paid only while its cell stands
    if not S("PROMISE_ON", bool): steps = [k for k in steps if k not in ("promise", "promise_pick")]      # 27 Dec 2026: the promise steps are paid only while their cell stands
    if not S("NO_DEAD_SECOND_ON", bool): steps = [k for k in steps if k != "thumb_check"]      # NO_DEAD_SECOND (27 Dec 2026): the thumb check is paid only while its cell stands; the bored mend stands in both
    told = bool(getattr(CW, "painted_told", bool)())
    if told: steps = [k for k in steps if k not in CW.TOLD_OUT]      # RULES 48: a painted, told film buys no rows of our stage; its words are final once told, so nothing after the telling rewrites them
    _af = getattr(CW, "_ahead_factor", None)
    def _factor(k, role=None):
        try: return float(_af(k)) if callable(_af) else 1.0
        except Exception: return 1.0
    def _role_factor(role):
        if not (S("STORY_HALF_PRICE_ON", bool) and S("BATCH_ON", bool)): return 1.0
        try:
            if CW.answers(role)[0] != "c": return 1.0
        except Exception: return 1.0
        return float(CW.batch_disc()) if hasattr(CW, "batch_disc") else 0.5
    for k in steps:
        n = CW.CALLS.get(k, 1); role = CW.ROLE[k][0]; unit = CW.inr(CW.usual(k)) / n
        if k in tuple(getattr(CW, "MASTER_STEPS", ())) and not (S("MASTERS_ON", bool) and S("PAINTED_ON", bool)) or kit and k in ("master_acting", "master_light"):      # those two are asked by the painted road alone (paintfilm.prepare)
            n = 0
        L.append(_step_line(f"writing_{k}", f"the writer's step {k}: {n} call(s)", n, unit, "ai_writing", "models.ask",
                            most_unit=CW.most(role, system, "", CW.sized(role, unit, system, "")), claude=CW.answers(role)[0] == "c", role=role, ahead=_factor(k, role)))
    from whatifs import realprice
    if told:      # the told road's own steps (telling.tell): one telling, told again once at most for its length and once for its gate; one listener; what he names told anew once, and a mend for safety at most
        for k, n, most_n in (("telling", 1, 3), ("telling_reader", 1, 1), ("telling_mend", 1, 2)) + ((("openings", 1, 1), ("openings_pick", 1, 1)) if S("OPENINGS_ON", bool) else ()):
            role = CW.ROLE[k][0]; unit = CW.inr(realprice.usual(k, CW.MORE_INR[k]))
            L.append(_step_line(f"writing_{k}", f"the told road's step {k}: {n} call, {most_n} at most" if k != "openings_pick" else f"the told road's step {k}: two hearings, in opposite orders", n, unit, "ai_writing", "models.ask", most_n=most_n,
                                claude=CW.answers(role)[0] == "c", role=role, ahead=_factor(k, role)))
    rep = CW.repair_inr(); laws_role = (CW.ROLE.get("laws") or ("story_writer",))[0]
    L.append(_step_line("writing_laws", "one mend of the paper by the film's laws, usually; repairs at most", 0 if told else 1, rep, "ai_writing", "models.ask", most_n=0 if told else CW.REPAIRS,
                        claude=CW.answers(laws_role)[0] == "c", role=laws_role, ahead=_factor("laws", laws_role)))
    if two_plots and not told:
        plots_usual = CW.more_inr(CW.OWN_TRIES)
        try: plots_ahead = CW.more_inr(CW.OWN_TRIES, ahead=True)
        except TypeError: plots_ahead = plots_usual
        L.append(_step_line("writing_plots", "two plots compete and one is chosen blind (the further spine and the choice between them)", 1, plots_usual, "ai_writing", "models.ask",
                            ahead_usual=plots_ahead, ahead_most=plots_ahead))
    from whatifs import stagewrite as STW
    rsys = None
    try: rsys = STW.rooms_system()
    except Exception: rsys = ""
    L.append(_step_line("writing_rooms", "the rooms of a stage film: the set of each place, with the two covers ordered in the same call", 1, float(STW.ROOMS_INR), "ai_writing", "models.ask",
                        most_unit=CW.most(STW.ROOMS_ROLE, rsys, "", CW.sized(STW.ROOMS_ROLE, float(STW.ROOMS_INR), rsys, "")) if rsys else float(STW.ROOMS_INR),
                        claude=CW.answers(STW.ROOMS_ROLE)[0] == "c", role=STW.ROOMS_ROLE, ahead=_role_factor(STW.ROOMS_ROLE)))
    if S("OWN_SCENES_ON", bool):      # its purse is the step's share (comicfilm._own_moments): at most that, however many moments stand
        L.append(_step_line("writing_moments", "its own scenes for its great moments: a writer's ask and a look at three stills a moment, up to six", 1,
                            CW.inr(CW.usual("moments")), "ai_writing", "models.ask+models.ask_vision",
                            most_unit=CW.inr(CW.usual("moments")), claude=CW.answers(CW.ROLE["moments"][0])[0] == "c", role=CW.ROLE["moments"][0]))
    L.append(_step_line("voices", "the voices, by the second", 1, CF.voice_inr(sec - float(silent_s or 0), voice_cheap), "tts", "storyvoice.speak",
                        most_unit=CF.voice_inr(sec - float(silent_s or 0), voice_cheap, most=True)))
    from whatifs import reelclose as RC, storymix as MX
    if MX.on(): L.append(_step_line("voice_reels", "the lines that close its planned reels, spoken after the film's last piece: four lines of 8 to 14 words, for every second film", 1, CF.voice_inr(RC.secs(), voice_cheap), "tts", "storyvoice.speak", most_unit=CF.voice_inr(RC.secs(most=True), voice_cheap, most=True)))
    from whatifs import calls as CALL, voiceear as EAR
    L.append(_step_line("voice_calls", "who calls in the story, in words and in a voice of his own: one call of two to four words in a usual film, three at most, none where nobody calls", 1, CF.voice_inr(CALL.secs(), voice_cheap), "tts", "storyvoice.speak", most_unit=CF.voice_inr(CALL.secs(most=True), voice_cheap, most=True)))
    if EAR.on(): L.append(_step_line("voice_ear", "one ear hears the whole voice beside its lines before a picture is paid; at most three passages are spoken once more and both takes compared", 1, min(EAR.most_inr(), EAR.hearing_inr(sec, int(sec * EAR.LETTERS_S))),
                                     "ai_writing", "models.ask_video", most_unit=EAR.most_inr()))      # 1 Jan 2027: it was bought and stood in no estimate
    pic = CF.picture_inr()
    from whatifs import storyrun as STR
    look = STR.look_inr()
    if S("PAINTED_ON", bool):      # painted sheets (paintbuy): PAINT_SHEETS_MAX wide sheets a film, bought once and kept; it replaces the pictures and the skins lines, which are not bought for a painted film
        import math as _math
        from whatifs import core as _core
        from whatifs import paintbuy as PB
        if "PAINT_SHEETS_MAX" in _core.DEFAULTS:
            try:
                from whatifs import paintplan as PP
                n_sheets = max(0, PP._max() if PP._CARRIED else int(S("PAINT_SHEETS_MAX", int)))      # while a film's sheets are asked: the ones its money carries
            except Exception:
                n_sheets = 0
        else:
            fields_n = (CF.pictures_most({}) if pictures is None else int(pictures)) + (max(0, S("SKINS_FILM_MAX", int)) if S("PLACE_SKINS_ON", bool) else 0)
            n_sheets = int(_math.ceil(fields_n / 4)) if fields_n > 0 else 0
        from whatifs import flowplan as FP, paintalive as PA
        unit = PB.sheet_inr() + look
        if FP.on():      # JOB 125 6a: a page is priced by its own kind (a page of six, the finer level of the first minute), never by the sheet's
            from whatifs import paintpage as PG
            unit = max([unit] + [PB.sheet_inr({"layout": PG.SIZES[n], **lv}) + look for n in {PG.per(), PG.want()} for lv in ({}, {"level": PG.level()})])
        if kit:
            from whatifs import kit3d as KT
            L.append(_step_line("kit_paper", "the 3D paper: the whole film written as scenes for our own kit, mended once by its checker and once a round by the viewer's words; the drawing itself is our own code on GitHub's machines", 1, KT.usual_inr(), "visuals", "models.ask", most_unit=KT.most_inr(), role=KT.ASK_ROLE))
        elif PA.own_only() and FP.on():      # one painting carries 5 to 6.5 seconds: the pages of its scenes, its people's page and ONE mending page a film; never a page again for one bad picture
            from whatifs import paintpage as PG
            n_own = FP.scenes_n(sec); pages = len(PG.sizes(n_own + FP.second_fields(n_own), PG.per())) + 2; usual = FP.pages_inr(n_own, 1.0, True)
            L.append(_step_line("painted_sheets", "painted pages: its people's page, the pages of its scenes and one mending page for the pictures that came out wrong; each looked at once; a page that is not usable whole is ordered once more, three a film at most", pages, usual / pages, "visuals", "sellers.buy+models.ask_vision", most_n=pages + 3, most_unit=unit))
            from whatifs import acting as AC
            if AC.on() and (k := AC.most(n_own, sec or CF.ORDER_S[1], FP.second_fields(n_own), 99)):      # 2 Jan 2027: read by code alone, no look
                act = PB.sheet_inr({"flow": "act"}); L.append(_step_line("action_pages", "action pages: eight drawings of one person in one moment, played over the painted place (ACT_PAGES_MOST); read by code; one that is not usable is painted once more in fewer words, then over a recorded guide page", k, act, "visuals", "sellers.buy", most_n=k + 4, most_unit=act))
        else: L.append(_step_line("painted_sheets", "painted sheets: one wide picture a sheet (PAINT_SHEETS_MAX sheets a film), cut, checked and measured once and one in five again usually, a bad sheet ordered once more with its fault named then given up, all twice at most; kept sheets are never bought again", round(n_sheets * 1.2, 4), PB.sheet_inr() + STR.look_usual(), "visuals", "sellers.buy+models.ask_vision", most_n=2 * n_sheets, most_unit=unit))
    else:
        L.append(_step_line("pictures", "the pictures the film buys, the wide seller at its bound", CF.pictures_most({}) if pictures is None else int(pictures), pic, "visuals", "sellers.buy"))
        if S("PLACE_SKINS_ON", bool):
            cap = max(0, S("SKINS_FILM_MAX", int))
            L.append(_step_line("skins", "painted places: a new skin a place and light, looked at once, one more try on a no; kept skins are never bought again", cap, pic + look, "visuals", "sellers.buy+models.ask_vision+models.ask", most_n=2 * cap, most_unit=pic + 2 * look))
    loud = S("LOUD_COVER_ON", bool)
    if loud:
        from whatifs import loudcover as LC
        usual, top = LC.IDEAS_INR + LC.FIRST * pic + STR.look_usual(), LC.IDEAS_INR + (5 + LC.RETRY_MOST) * pic + 5 * look      # five looks at most: the three together, then each later picture alone
        L.append(_step_line("loud_covers", "the loud covers: the ideas, three pictures and one look; a fourth, a fifth and two second tries only while two have not passed", 1, usual, "visuals", "sellers.buy+models.ask_vision+models.ask", most_unit=top))
    if S("COVER_PAINTED_ON", bool):      # while the loud covers stand, a painted one is bought only where they fail: in the most alone
        L.append(_step_line("painted_covers", "the painted covers: one painting over each drawn cover and one look beside the drawing; one second try in all at most", 0 if loud else CF.COVERS, pic + look, "visuals", "sellers.buy+models.ask_vision", most_n=CF.COVERS + 1))
    if S("FILM_MUSIC_MADE_ON", bool):      # the music made for this film (musicmade): three or four pieces usually, at most what its cell of the most pays
        from whatifs import musicmade as MM
        top = MM.most_pieces(); line = _step_line("film_music", "the music made for this film: three or four pieces, a bad one made once again, never over its cell of the most", min(MM.pieces_n(sec), top), MM.price_usd() * S("USD_INR", float), "sound", "sellers.buy", most_n=top)
        line["calls"] = {"sell:music_made": line["n"]}; L.append(line)
        L.append(_step_line("film_composer", "the composer's paper for that music: one short ask of our own reader, once more where it cannot be read", 1, 2.5, "sound", "models.ask", most_unit=MM.ASK_MOST_INR, role="composer"))
    if S("MORE_TITLES_ON", bool):      # K40: comicfilm._more_titles, a painted film's one small call when its covers stand
        from whatifs import comicidea as CI
        L.append(_step_line("more_titles", "two more titles for YouTube's own test: one small call of the title writer when a painted film's covers stand", 1, CI.MORE_TITLES_INR, "ai_writing", "models.ask",
                            most_unit=CI.MORE_TITLES_CEILING_INR, claude=CW.answers(CI.IDEA_ROLE)[0] == "c", role=CI.IDEA_ROLE))
    from whatifs import besidehit as BH, eyemend as EYE
    if BH.on() and EYE.on(): L.append(_step_line("beside_hit", "the film's opening and highest moment beside a real hit of its own kind, seen without names, before its one mend round", 1, BH.inr(), "ai_writing", "models._gemini"))
    if S("SHELF_ON", bool):      # besidehit.shelf, once a film when its covers stand; a new picture is one of the loud covers' second tries above
        L.append(_step_line("shelf", "the covers, and the quieter version of a crowded one, on one board among real ones; the cover that won under each of its titles; a new try after the covers once more", 2, STR.look_usual(), "visuals", "models.ask_vision", most_n=3, most_unit=look))
        from whatifs import scenecut as SCU
        if n := SCU.limit(): L.append(_step_line("shelf_shorts", "each Short cut from the film: its best pictures in their hooks on one board among real Shorts", n, STR.look_usual(), "visuals", "models.ask_vision", most_unit=look))
    check_us, check_most, door = CF.look_inr(sec), CF.look_inr(sec, most=True), CF.door_inr(sec)
    door_top = CF.door_inr(sec, own=True)      # the most lines hold the door's whole room
    checks_n, doors_n = 1 + CF.ROUNDS + int(again or 0), 1 + int(again or 0)
    looks = _step_line("looks", "the looks at the finished film: its check and the door's judge; mend rounds and redraws asked again at most", 2, (check_us + door) / 2, "ai_writing", "models.ask_vision+models.ask_video",
                       most_n=checks_n + doors_n, most_unit=(checks_n * check_most + doors_n * door_top) / max(1, checks_n + doors_n))
    looks.update(unit_inr=round((check_us + door) / 2, 4), usual_inr=round(check_us + door, 2), most_inr=round(checks_n * check_most + doors_n * door_top, 2),
                 ahead_usual_inr=round(check_us + door, 2), ahead_most_inr=round(checks_n * check_most + doors_n * door_top, 2),
                 check_inr=round(check_us, 4), door_inr=round(door, 4), check_most_inr=round(check_most, 4), check_most_n=checks_n, door_most_n=doors_n)
    L.append(looks)
    if S("SHORT_ANSWERS_ON", bool):
        from whatifs import community as COM
        L.append(_step_line("answers", "replies to comments in its first hours: one call a pass", COM.ANSWER_H // COM.ANSWER_GAP_H, COM.answer_inr(), "ai_writing", "models.ask"))
    if S("NAMES_IN_FILM_ON", bool):
        from whatifs import names as NM
        line = _step_line("names", "the comment judge that picks the best dare answer seven days on", 1, NM.judge_inr(), "ai_writing", "models.ask", role=NM.JUDGE_ROLE)
        line["calls"] = {"text:" + NM.JUDGE_ROLE: 1}; L.append(line)
    for x in L: x["inr"] = (x["ahead_most_inr"] if most else x["ahead_usual_inr"]) if ahead else (x["most_inr"] if most else x["usual_inr"])
    if half:
        from whatifs import paintbuy as PB, sellers as SL
        goes = {"painted_sheets": SL.goes_half(PB.kind_of(None)), "action_pages": SL.goes_half(PB.kind_of({"flow": "act"})), "skins": SL.goes_half(CF.SELLER), "loud_covers": SL.goes_half(CF.SELLER)}      # half ONLY for a painter whose order really goes at half price
        for x in L:
            if goes.get(x["key"]):
                for k in ("unit_inr", "usual_inr", "most_inr", "ahead_usual_inr", "ahead_most_inr"):
                    x[k] = round(float(x[k]) * 0.5, 4)
                x["inr"] = round(float(x["most_inr"] if most else x["usual_inr"]), 2)
    return L

_SHORT_DOOR = {"voice": "storyvoice.speak", "stranger": "models.ask_video", "film_judge": "models._gemini", "pictures": "sellers.buy",
               "hero_clips": "sellers.buy", "cover": "sellers.buy", "story_looks": "models.ask_vision", "four_frames": "models.ask_vision",
               "first_same": "models.ask", "first_clip": "models.ask_vision", "leave_look": "models.ask_video"}

def month_top(now=None):
    """The month's top in rupees: his Rs 20,000 tap's figure for AI and services with GitHub's machines at their public most (whatifs/allin.py)."""
    from whatifs import allin as AI
    return max(int(dict(AI.cells(True))["BUDGET_CEILING_INR"]), AI.part((now or now_utc()).strftime("%Y-%m")) - int(AI.GH_MOST[True]))

def _mline(key, what, n, usual_inr, most_inr=None):
    return {"key": key, "what": what, "n": n, "usual_inr": round(float(usual_inr), 2), "most_inr": round(float(usual_inr if most_inr is None else most_inr), 2)}

def short_steps(most=False):
    """A Short's lines as the month counts them: while the plan draws a Short again from a long film's scene, that one line at its own price."""
    from whatifs import governor as G
    if not G.short_redrawn(): return paid_steps("short", most=most)
    one = float(G.redrawn_inr())
    return [{"key": "short_redrawn", "what": "a Short that is a scene of a long film drawn again", "n": 1, "usual_inr": one,
             "most_inr": float(G._short_stop()) if most else max(one, float(G._short_stop()))}]

def month_lines(n_long=20, n_short=20, now=None):
    """A month counted whole, as lines: the long films at their usual price (their painted places counted once, below,
    bought once and kept), the Shorts, WhatsApp at its cap, the market looks, the organisation's own questions and
    checks, one repair, and the reserve kept free. Every figure read from its own step."""
    from whatifs import kit3d as KT, lessons as LS, nextpaper as NP, topickinds as TK
    kit = KT.on(); long_u, long_m = paid_steps("long", kit=kit), paid_steps("long", most=True, kit=kit)
    skins_u = next((x["usual_inr"] for x in long_u if x["key"] == "skins"), 0.0)
    skins_m = next((x["most_inr"] for x in long_m if x["key"] == "skins"), 0.0)
    long_usual = sum(x["usual_inr"] for x in long_u) - skins_u
    long_most = sum(x["most_inr"] for x in long_m) - skins_m
    if S("PAINTED_ON", bool):      # while painted films stand, the month counts paintplan's two asks and the painted sheets, not the stage's shots or moments (the list carries the sheets already)
        from whatifs import paintfilm as PF
        by_u = {x["key"]: x for x in long_u}; by_m = {x["key"]: x for x in long_m}
        asks_u = PF.paint_asks_inr() if not kit and "paint_sheets" not in by_u and "paint_shots" not in by_u else 0.0
        asks_m = PF.paint_asks_inr(most=True) if not kit and "paint_sheets" not in by_m and "paint_shots" not in by_m else 0.0
        long_usual += asks_u - float(by_u.get("writing_shots", {}).get("usual_inr") or 0) - float(by_u.get("writing_moments", {}).get("usual_inr") or 0)
        long_most += asks_m - float(by_m.get("writing_shots", {}).get("most_inr") or 0) - float(by_m.get("writing_moments", {}).get("most_inr") or 0)
    short_usual = sum(x["usual_inr"] for x in short_steps())
    short_most = sum(x["most_inr"] for x in short_steps(most=True))
    weeks = 30 / 7
    pair_week = S("OBS_WATCH_EST_INR", float) * (2 * LS.LONG_LOOK_S) / 60.0
    checks = total(lines("org"))
    rate = S("USD_INR", float) or 117.0
    build_u = total(lines("build")); read_u = total(lines("repair_read"))
    return [_mline("long_films", f"{n_long} long films at their usual price, painted places apart", n_long, n_long * long_usual, n_long * long_most),
            _mline("shorts", f"{n_short} Shorts at their usual price", n_short, n_short * short_usual, n_short * short_most),
            _mline("skins", "new painted places this month, bought once and kept for ever", 1, skins_u, skins_m),
            _mline("whatsapp", "WhatsApp to him, at the most a month can cost", 1, S("WA_MONTHLY_CAP_INR", float)),
            _mline("topic_kinds", "the kinds of topic, read once a month", 1, TK.MONTH_INR),
            *([_mline("told_lessons", "what our own viewers' figures teach the teller, asked once when a film's figures are new", 1, NP.MONTH_INR)] if NP.on() else []),
            _mline("market_pair", "one pair of the market watched a week", round(weeks, 2), weeks * pair_week, weeks * S("LESSON_PAIR_INR", float)),
            _mline("checks", "the organisation's own questions and checks", 1, checks),
            _mline("repairs", "one repair: a build and its second reading", 1, build_u + read_u, S("BUILD_MAX_USD", float) * rate + read_u),
            _mline("reserve", "kept free for what no estimate knows (not spent)", 1, max(0.0, S("MONTH_RESERVE_INR", float)))]

def month_plan(n_long=20, n_short=20, top=None, now=None):
    """The month against its top, with what gives way first when it does not pay: the Shorts, then the market look,
    then the second tries of the painted covers (their room is held in the plan). Never given way: the story, the
    voices, the count of long films before the Shorts, or a check of money. Returns the lines, the planned rupees
    (usual, with the covers' second tries held), the top, what was cut and what stands."""
    L = month_lines(n_long, n_short, now); by = {x["key"]: x for x in L}; top = month_top(now) if top is None else int(top)
    painted_u = next((x["usual_inr"] for x in paid_steps("long") if x["key"] == "painted_covers"), 0.0)
    painted_m = next((x["most_inr"] for x in paid_steps("long", most=True) if x["key"] == "painted_covers"), 0.0)
    retry = round(max(0, n_long) * max(0.0, painted_m - painted_u), 2)
    market = round(by["topic_kinds"]["usual_inr"] + by["market_pair"]["usual_inr"], 2)
    short_one = by["shorts"]["usual_inr"] / max(1, n_short)
    planned = round(sum(x["usual_inr"] for x in L) + retry, 2); shorts, cuts = int(n_short), []
    while planned > top and shorts > 0:
        planned = round(planned - short_one, 2); shorts -= 1
        if "shorts" not in cuts: cuts.append("shorts")
    if planned > top and market > 0: planned = round(planned - market, 2); market = 0.0; cuts.append("market")
    if planned > top and retry > 0: planned = round(planned - retry, 2); retry = 0.0; cuts.append("thumbnail_retries")
    return {"lines": L, "top_inr": top, "planned_inr": planned, "fits": planned <= top + 1e-9, "over_inr": round(max(0.0, planned - top), 2),
            "n_long": int(n_long), "n_short": shorts, "cuts": cuts, "market_inr": round(market, 2), "retry_inr": round(retry, 2),
            "short_usual_inr": round(short_one, 2), "long_usual_inr": round(by["long_films"]["usual_inr"] / max(1, n_long), 2)}

def month_counted(top=None, now=None):
    """The month the plan really runs, for the page: the count of long films is the planner's own (governor.long_kept) at its price of a painted, moving film (governor.long_price), their paid machine
    as it sums it (paintalive.month_inr), the Shorts from the films' scenes, and the month's other lines. Never over the top: the Shorts give way first, then a film. In the month as it is lived the films' Shorts can cost it a film or two (1 Jan 2027, decided)."""
    import datetime as _dt
    from whatifs import governor as G, kit3d as KT, paintalive as PA, scenecut as SC
    now = (now or now_utc()).replace(day=1, hour=12, minute=0, second=0, microsecond=0); top = month_top(now) if top is None else int(top)
    n = G.long_kept(now); price = G.long_price()
    other = [x for x in month_plan(1, 1, top=top, now=now)["lines"] if x["key"] not in ("long_films", "shorts")]; rest = sum(x["usual_inr"] for x in other)
    gone = G.line_free_inr(now)
    films = lambda k: k * price + PA.month_inr(k) + rest - G.stories_off_inr(k, now) - G.google_room_inr(now, k) - gone
    planned_n = n
    from whatifs import scenecut as _SC
    asks = G.furthers_inr(now)[0] + G.film_short_inr() if PA.own_only() and _SC.on() and G.shorts_plan(now) > 0 else 0.0; whole = lambda k: films(k) + k * asks      # 2 Jan 2027: with our own movement a film is counted only with its Shorts, as the planner counts it (film_lacks): a 17th film had left five Shorts for the month
    while n > 0 and whole(n) > top: n -= 1
    want = max(min(G.shorts_plan(now), n * max(1, SC.limit()) if SC.on() else G.shorts_plan(now)), G.free_shorts(n, now))
    shorts, own, moving = G.shorts_carried(now, n, top - films(n))
    cuts = (["shorts"] if shorts < want else []) + (["long films"] if n < planned_n else [])
    lines = [_mline("long_films", f"{n} long films at what {'a film of our own 3D kit' if KT.on() else 'a painted, moving film'} costs (Rs {price:,.0f} each)", n, n * price),
             *([_mline("stories_written", "less their stories that are written and wait, or that a free credit writes", G.stories_free(n, now), -off)] if (off := G.stories_off_inr(n, now)) else []),
             *([_mline("line_free", "less what a free credit or an earlier month has paid already of the films in the line", 1, -gone)] if gone else []),
             *([_mline("google_credit", "less what the Google credit proven this month still pays of Google's bills for them", 1, -google)] if (google := G.google_room_inr(now, n)) else []),
             _mline("machine", "their moving scenes past the machine's free dollars", n, PA.month_inr(n)),
             _mline("shorts", f"{shorts} Shorts, each staged anew from a scene of a film", shorts, own),
             _mline("shorts_machine", "their moving pictures on the machine", shorts, moving)] + other
    planned = round(sum(x["usual_inr"] for x in lines), 2)
    lacks = G.film_lacks(now, n + 3) if G.long_first() and PA.planned() else None; held = [(k, round(max((x := lacks(k))[0], whole(k) - top), 2), *x[1:]) for k in range(n + 1, n + 4)] if lacks else []      # what holds the next three films back: the plan's own sum or this page's, whichever lacks more
    return {"held": held, "lines": lines, "top_inr": top, "planned_inr": planned, "left_inr": round(top - planned, 2), "n_long": n, "n_short": shorts, "long_inr": round(price, 2), "short_inr": round(own / shorts, 2) if shorts else 0.0, "cuts": cuts}

def month_money_text(top=None, now=None):
    """The January table in docs/MONTH_MONEY.md, made by this code from the one list: one long film usual and at most,
    one Short, a month of 20 long films and 20 Shorts with all else, against the month's top, and what gives way first."""
    import datetime as _dt
    from whatifs import allin as AI
    plan = month_counted(top=top, now=now); top = plan["top_inr"]
    end = _dt.date.fromisoformat(AI.CREDIT_LANE_END); end_words = f"{end.day} {end:%B}"
    _out = []; A = _out.append
    A("# January counted whole - what a month costs")
    A("")
    A("Made by the code, with the cells of the start day (`whatifs/costguard.py`, `paid_steps` and `month_counted`, which asks the planner itself; written by `python tools/gen_docs.py`). "
      "Every figure is read from the step's own price at today's prices, never typed twice. Painted places are bought "
      "once and kept, so they stand once below, not in every film.")
    A("")
    A("## One long film")
    A("")
    A("Written ahead, a paper's Claude steps go through Message Batches at half price; due at once, every step is asked directly at full price. Both roads stand below.")
    A("")
    A("| step | count | usual, due at once (Rs) | usual, written ahead (Rs) | at most, due at once (Rs) | at most, written ahead (Rs) |")
    A("|---|---|---|---|---|---|")
    _long = paid_steps("long")
    for x in _long:
        A(f"| {x['what']} | {x['n']} | {x['usual_inr']:,.2f} | {x.get('ahead_usual_inr', x['usual_inr']):,.2f} | {x['most_inr']:,.2f} | {x.get('ahead_most_inr', x['most_inr']):,.2f} |")
    lu = sum(x["usual_inr"] for x in _long if x["key"] != "skins"); lm = sum(x["most_inr"] for x in paid_steps("long", most=True) if x["key"] != "skins")
    _skins_ahead_u = next((x.get("ahead_usual_inr", x["usual_inr"]) for x in _long if x["key"] == "skins"), 0.0)
    _skins_ahead_m = next((x.get("ahead_most_inr", x["most_inr"]) for x in _long if x["key"] == "skins"), 0.0)
    lau = sum(x.get("ahead_usual_inr", x["usual_inr"]) for x in _long) - _skins_ahead_u
    lam = sum(x.get("ahead_most_inr", x["most_inr"]) for x in _long) - _skins_ahead_m
    A(f"| one long film, painted places apart | | {lu:,.2f} | {lau:,.2f} | {lm:,.2f} | {lam:,.2f} |")
    A(f"| its stop (the most one film may cost) | | | | | {S('COMIC_FILM_MAX_INR', float):,.0f} |")
    A("")
    from whatifs import flowplan as FP, scenedirector as SD
    if S("PAINTED_ON", bool) and FP.on():
        A("## The directing of its scenes")
        A("")
        A("A film directed ahead of its turn orders Claude's answers at half price too; on the free credit, or when its turn is less than a day away, every one is asked directly at full price.")
        A("")
        A("| who | asks | usual, due at once (Rs) | usual, directed ahead (Rs) |")
        A("|---|---|---|---|")
        asks = SD.prices()
        for what, n, once, ahead in asks: A(f"| {what} | {n} | {once:,.2f} | {ahead:,.2f} |")
        A(f"| its whole directing | | {sum(x[2] for x in asks):,.2f} | {sum(x[3] for x in asks):,.2f} |")
        A(f"| a whole painted, moving film with its Short's room, written and directed so | | {FP.usual_inr():,.2f} | {FP.usual_inr(ahead=True):,.2f} |")
        A("")
    A("## One Short")
    A("")
    A("| step | count | usual (Rs) | at most (Rs) |")
    A("|---|---|---|---|")
    for x in short_steps():
        A(f"| {x['what']} | {x['n']} | {x['usual_inr']:,.2f} | {x['most_inr']:,.2f} |")
    A("")
    A(f"## A month: {plan['n_long']} long films and {plan['n_short']} Shorts, and all else")
    A("")
    A("| line | count | usual (Rs) |")
    A("|---|---|---|")
    for x in plan["lines"]:
        A(f"| {x['what']} | {x['n']} | {x['usual_inr']:,.2f} |")
    A(f"| the month's top | | {top:,.0f} |")
    A(f"| planned | | {plan['planned_inr']:,.2f} |")
    A(f"| left under the top | | {plan['left_inr']:,.2f} |")
    A("")
    A("## What gives way first when it gets tight")
    A("")
    A(f"At the top the plan stands with {plan['n_long']} long films and {plan['n_short']} Shorts"
      + (f"; what gave way: {', '.join(plan['cuts'])}." if plan["cuts"] else "; nothing had to give way."))
    A("The long films have the month's money and the machine's free dollars first. Then one Short for each long film, staged anew with its own upright paintings, and moved by what no long film needs of the machine or by our own movement; further Shorts only from what is left, and never a still one. Every film is to have its three Shorts, also where the month then holds one or two long films fewer; where nothing is left that could move a Short, it waits.")
    for k, inr, usd, stop in plan["held"]:
        A(f"Film {k} is held back by " + (" and ".join(([f"Rs {inr:,.0f} the month lacks"] if inr > 0.5 else []) + ([f"{usd:.1f} dollars of the machine, whose scenes would be bought elsewhere (they stand in those rupees)"] if usd > 0 else []) + ([] if stop else ["its own stop, which would not hold"])) or "the count of films a month or a week") + ".")
    A("")
    A("## The tenth of January")
    A("")
    A(f"The free Claude credit ends on {end_words}. In its last days the shelf of written papers is raised, so what "
      "would lapse is written in time; after that day the writing is paid with bought credit, what a film costs its "
      "owner rises and the count of films the month pays falls with it. He reads it once, in plain words, on the "
      "Claude card. Nothing stops: papers already written are filmed, and the shelf stands at its own number again.")
    A("")
    return "\n".join(_out)

def estimate_lines():
    """RETIRED 26 December 2026 with the older long video (the weekly mail compares the drawn films with their own price: film_report). {stage: INR} for one full long video (the weekly deviation report and the Script Preview read it). Stage names match Cost_Log item prefixes
    (see stage_of); the sums come from the one table of lines."""
    L = lines("long"); by = {}
    for l in L: by[l["stage"]] = by.get(l["stage"], 0.0) + l["inr"]
    return {"visuals": round(by.get("visuals", 0.0), 1), "ai_writing": round(by.get("ai_writing", 0.0), 1), "thinking": round(by.get("thinking", 0.0), 1),
            "tts": round(by.get("tts", 0.0), 1), "show_devices": 0.0, "community": round(S("COMMENT_AGENT_EST_INR", float) / max(1, S("VIDEOS_PER_MONTH_EST", int)), 1),
            **{k: round(by.get(k, 0.0), 1) for k in v91_lines()}}

COUNTED = ("hero_clip", "image_ref", "image_premium")          # lines whose count is exact: more paid than estimated is an overrun (stills and living clips are ceilings)

def reconcile(episode, L, kind=""):
    """After a video or a Short is made: what was really paid for pictures and clips (tab Cost_Log, by item: seconds of hero clip, start pictures,
    stills, living clips, key art) against the lines of its estimate. Writes ONE summary row (inr 0: the spend is in the measured rows) and returns
    {paid, lines, unlisted, over}: `unlisted` = a paid item no line covers; `over` = a counted line that was exceeded. Never raises."""
    try:
        from whatifs.core import flush_costs
        flush_costs(); paid = {}
        for r in cost_rows():
            if r.get("episode_id") != episode or stage_of(r.get("item"), r.get("provider")) != "visuals": continue      # pictures and clips only (a summary row is no paid item: its stage is 'other')
            try: paid[r["item"]] = paid.get(r["item"], 0.0) + float(r.get("units") or 0)
            except (TypeError, ValueError): pass
        want, most = {}, {}
        for l in L:
            if l.get("item") and l["stage"] == "visuals":
                want[l["item"]] = want.get(l["item"], 0.0) + float(l["n"]); most[l["item"]] = most.get(l["item"], 0.0) + float(l.get("most", l["n"]))      # JOINB J6: a line's ceiling by design
        unlisted = sorted(i for i in paid if i not in want and paid[i] > 0)
        from whatifs import clips as _CL
        counted = COUNTED + (("living_clip",) if _CL.living() is not None else ())          # v12 V2d-b: living seconds are a budget - more paid than planned is an overrun
        over = sorted(f"{i}: {paid[i]:g} paid, {want[i]:g} estimated" for i in paid if i in want and i in counted and paid[i] > max(want[i], most[i]) + 1e-6)
        out = {"paid": paid, "lines": want, "unlisted": unlisted, "over": over, "est_inr": total(L)}
        store().append("Cost_Log", [{"ts": iso(), "episode_id": episode, "item": "cost_lines_summary", "provider": "summary", "units": 0, "inr": 0, "basis": "summary",
                                     "est_inr": out["est_inr"], "role": f"{kind}: " + fit_json({"paid": paid, "lines": want, "unlisted": unlisted, "over": over}, max(0, 900 - len(kind) - 2), ("over", "unlisted"))}])
        if unlisted or over:
            log(f"cost lines of {episode}: " + "; ".join(([f"paid with no line in the estimate: {', '.join(unlisted)}"] if unlisted else []) + over), "WARN", episode)
        return out
    except Exception as e:
        log(f"cost lines not reconciled: {str(e)[:160]}", "WARN", episode); return None

def v91_lines():
    """v9.1 estimator lines per video (INR). Atmosphere, retention map, role ROI, grammar and hero-still reels are code-only (0). The small paid ones
    use their caps: comment mining one batch call a day (~Rs 0.2), AI drafts one batch call a day when on, the variety rewrite about Rs 6 when it fires
    (assumed in 1 of 4 episodes)."""
    from whatifs import v91 as V91
    vpm = max(1, S("VIDEOS_PER_MONTH_EST", int))
    return {"atmosphere": 0.0, "hero_reels": 0.0, "retention_map": 0.0, "role_roi": 0.0,
            "comment_mining": round(0.2 * 30 / vpm, 1) if V91.on("COMMENT_MINING_ON") else 0.0,
            "comment_ai_drafts": round(0.5 * 30 / vpm, 1) if V91.on("COMMENT_AI_DRAFTS_ON") else 0.0,
            "variety_rewrite": round(6.0 * 0.25, 1) if V91.on("VARIETY_REWRITE_ON") else 0.0}

def stage_of(item, provider=""):
    i = str(item or "")
    if i.startswith(("claude_", "gemini_pro", "gemini_flash")): return "ai_writing"
    if i in ("gemini_tts", "eleven_tts"): return "tts"                  # tools V1: ElevenLabs' voice is bought on fal, but it is a voice, never a picture
    if i.startswith(("eleven_sound", "gemini_music")): return "sound"   # tools V3: a Short's bed and moment sounds from ElevenLabs on fal; a film's own music from Google
    if i.startswith(("comment_", "community")): return "community"
    if i.startswith(("kling", "fal", "image", "still", "living", "premium", "thumb", "hero_clip")) or provider == "fal": return "visuals"      # STAGE 1 D4: a clip is a clip whoever sells it (sellers.buy books a Google clip too)
    return "other"

# ---------------------------------------------------------------- spend monitor
def spend_monitor():
    """One email per threshold per month. Returns the thresholds mailed now."""
    from whatifs import governor as G
    from whatifs.org import finance as FIN
    try: G.keeps_write()      # 26 Dec: this runs in the daily money step: what is kept for a film still owed follows what the last ones cost
    except Exception as e: log(f"the keeps were not written: {type(e).__name__}: {str(e)[:100]} - the stops stand in their place", "WARN")
    cap = G.cap_inr(); spent = month_spend() - FIN.cover() - G.credit_past_cover_inr() - FIN.wide_cover() - FIN.google_cover(); mk = now_utc().strftime("%Y-%m"); sent = str(S("SPEND_WARN_SENT") or "")      # v12 V4: his own money = governor.own_spend_inr() (its own month_spend: tests/test_v9_cost.py plants the spend here)
    out = []
    for p in sorted(int(x) for x in str(S("SPEND_WARN_PCTS") or "70,90").split(",") if x.strip().isdigit()):
        tag = f"{mk}:{p}"
        if cap > 0 and spent >= cap * p / 100 and tag not in sent:
            out.append(p); sent = (sent + "," + tag).strip(",")
    if out:
        set_setting("SPEND_WARN_SENT", ",".join(sent.split(",")[-12:]))
        try:
            from whatifs import allin as AI
            NT.mail("budget_pct", f"Budget: {max(out)}% of this month's cap used",
                      f"<p>Spent about Rs {spent:,.0f} of Rs {cap:,.0f} this month for AI and services. {AI.month_sum()} New videos still start only while the month can pay for a complete one "
                      "(pictures and clips are never cut to make room). Your dashboard's Money tab shows where the money went.</p>", dedupe_key=f"budget_pct|{max(out)}|{mk}")
        except Exception as e: log(f"spend warning not sent: {str(e)[:120]}", "WARN")
    return out

# ---------------------------------------------------------------- overrun ladder (AI side only)
def ai_measured(episode):
    from whatifs.core import flush_costs
    try: flush_costs()
    except Exception: pass
    m = 0.0
    for r in cost_rows():
        if r.get("episode_id") == episode and stage_of(r.get("item"), r.get("provider")) == "ai_writing":
            try: m += float(r.get("inr") or 0)
            except Exception: pass
    return m

_LADDER = {}
def ladder_level(episode):
    """0 = normal; 1 = drop optional reviews; 2 = also fewer rewrite rounds; 3 = also reuse cached assets only. Never touches visuals.
    The level only rises within an episode (a later cheaper step never re-enables a dropped review)."""
    if not episode or not S("OVERRUN_LADDER_ON", bool): return 0
    from whatifs.models import ai_estimate_inr
    est = max(1.0, ai_estimate_inr()); m = ai_measured(episode); f = S("OVERRUN_FACTOR", float)
    lvl = 0 if m <= est * f else 1 if m <= est * (f + 0.25) else 2 if m <= est * (f + 0.5) else 3
    prev = _LADDER.get(episode, 0); lvl = max(prev, lvl)
    if lvl > prev:
        _LADDER[episode] = lvl
        log(f"AI spend Rs {m:.0f} is above {f}x the AI estimate Rs {est:.0f} - degradation ladder step {lvl} (AI side only; pictures untouched)", "WARN", episode)
    return lvl

def ladder_mail(episode):
    """After the episode: one email when the ladder was used."""
    lvl = _LADDER.get(episode, 0)
    if not lvl: return False
    from whatifs import publish as PUB
    steps = ["optional reviews (table-read objections, the Director's script read) were dropped", "Owner's Cut rewrites were limited to 1",
             "only cached / already-made assets were reused"][:lvl]
    try:
        NT.mail("cost_overrun", "Video finished with AI-side savings (cost overrun)", dedupe_key=f"overrun|{episode}", html=f"<p>{NT.title_of(episode, start=True)}: the AI writing cost ran above {S('OVERRUN_FACTOR')}x its estimate, so: "
                  + "; ".join(steps) + ". Pictures, living stills and clips were NOT reduced. Your dashboard's Money tab shows the month's spending.</p>")
        return True
    except Exception as e:
        log(f"overrun email not sent: {str(e)[:120]}", "WARN", episode); return False

# ---------------------------------------------------------------- weekly deviation report
def deviation_report(days=7):
    """[(stage, measured per video, estimated per video, pct)] for stages off by more than DEVIATION_PCT, over videos with a summary row in the window."""
    import datetime as dt
    from whatifs.core import parse_iso
    rows = cost_rows(); since = now_utc() - dt.timedelta(days=days)
    eps = {r["episode_id"] for r in rows if r.get("item") == "ai_per_video_summary" and (parse_iso(str(r.get("ts"))) or since) >= since}
    if not eps: return []
    per = {}
    for r in rows:
        if r.get("episode_id") in eps and r.get("basis") != "summary":
            try: per[stage_of(r.get("item"), r.get("provider"))] = per.get(stage_of(r.get("item"), r.get("provider")), 0.0) + float(r.get("inr") or 0)
            except Exception: pass
    est = estimate_lines(); out = []
    for st_, e in est.items():
        if e <= 0: continue
        m = per.get(st_, 0.0) / len(eps); pct = (m - e) / e * 100
        if abs(pct) > S("DEVIATION_PCT", float): out.append((st_, round(m, 1), e, round(pct)))
    return out

def film_report(days=7):
    """(rupees a film cost, the price kept for one) of the long drawn films whose row was written in the last days, or None: today's kind is set beside today's price (comicfilm.plan_inr), never an old long video's estimate."""
    import datetime as dt
    from whatifs import comicfilm as CF
    from whatifs.core import parse_iso
    since = now_utc() - dt.timedelta(days=days)
    ids = [str(r.get("id")) for r in store().rows("Specials") if r.get("kind") == CF.KIND and r.get("format") == CF.FORMAT and not str(r.get("slate") or "").startswith("hand:") and (parse_iso(str(r.get("ts"))) or since) >= since]
    return (round(sum(CF._spent(i) for i in ids) / len(ids)), round(CF.plan_inr(pictures=CF.pictures_most({}))["all"])) if ids else None      # a film of our own stage buys no picture

def weekly_deviation_mail():
    wk = now_utc().strftime("%G-W%V")
    if S("DEVIATION_MAIL_WEEK") == wk: return False
    if S("STORY_ON", bool):      # 26 December 2026: the older long videos are made no more, so their estimate (estimate_lines) is compared with nothing
        got = film_report(); set_setting("DEVIATION_MAIL_WEEK", wk)
        if not got or not got[1] or abs(got[0] - got[1]) / got[1] * 100 <= S("DEVIATION_PCT", float): return False
        li, what, each = got, "a long film cost", "a film"
    else:
        dev = deviation_report(); set_setting("DEVIATION_MAIL_WEEK", wk)
        if not dev: return False
        li, what, each = (sum(m for _s, m, _e, _p in dev), sum(e for _s, _m, e, _p in dev)), "the parts of a video that moved cost", "a video"      # TOOLS PART B W4: one plain line - over or under the plan, by how much, what was done
    NT.mail("cost_check", "Weekly cost check", f"<p>Last week {what} {'more' if li[0] > li[1] else 'less'} than planned: about Rs {li[0]:,.0f} {each} against Rs {li[1]:,.0f}. The plan's numbers are not changed and the month's budget ceiling holds either way. Nothing to do.</p>")
    return True

def preview_cost_flags(draft_id):
    """Script Preview: the writing this preview really cost vs its estimate (flag above +10 %), plus the full projected line list."""
    from whatifs.models import ai_estimate_inr
    m = ai_measured(draft_id); e = ai_estimate_inr()
    return {"lines": estimate_lines(), "ai_measured": round(m, 1), "ai_estimate": round(e, 1), "flag": m > e * 1.10}

# ---------------------------------------------------------------- kids-risk guard
def kids_check(vid, episode=None):
    """YouTube's computed made-for-kids value for an uploaded video (status.madeForKids; selfDeclaredMadeForKids is what we sent). TRUE = email at once.
    Returns True / False / None (unknown). Never changes the setting on YouTube."""
    if not S("KIDS_GUARD_ON", bool) or not vid: return None
    try:
        from whatifs import publish as PUB
        st_ = PUB.yt_status_full(vid) or {}
    except Exception as e:
        log(f"made-for-kids check unavailable: {str(e)[:120]}", "WARN", episode); return None
    mfk = st_.get("madeForKids")
    if mfk is True:
        try:
            NT.mail("kids_flag", "URGENT: YouTube marked a video as made for kids", dedupe_key=f"kids|{vid}", html=
                      f"<p>{NT.title_of(episode or vid, start=True)} is now 'made for kids' on YouTube (comments, notifications and personalised ads are off). "
                      "We uploaded it as NOT made for kids. Check it in YouTube Studio; if you disagree, change the audience setting there.</p>")
        except Exception as e: log(f"kids alert not sent: {str(e)[:120]}", "WARN", episode)
    return mfk

def kids_shorts(now=None):
    """The same question for every Short in its first 7 days (24 Dec 2026): YouTube's own marking can come days after the upload; one alert a film."""
    from whatifs.core import now_utc, parse_iso
    now = now or now_utc()
    for r in store().rows("Specials"):
        t = parse_iso(r.get("ts"))
        if r.get("kind") == "short" and r.get("yt_id") and t and (now - t).days < 7: kids_check(r["yt_id"], r["id"])
