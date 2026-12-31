"""TOOLS JOIN PART B, the join's own mends (JOINB J1-J9): the cross-faults between the seven builders' lists, each red first on the joined head.
No keys, no network: fake mode, the offline stand-ins of the tests (tests/conftest.py)."""
import datetime as dt, json, os
import pytest
from whatifs import core, contract as CON, governor as G, motion as MOT, shorts2 as SH, specials as SP

DEC = dt.datetime(2026, 12, 1, 6, 0, tzinfo=dt.timezone.utc)
OWN_IDS = ("SH209912129101", "SH209912129102", "SH209912129103")      # the whole Shorts of this file: ids no other test file uses


def _led(ep): return {x["feature"]: (x["status"], str(x["evidence"])) for x in core.store().rows("Feature_Ledger") if x.get("episode_id") == ep}


def _row(ep): return next(x for x in core.store().rows("Specials") if x["id"] == ep)


def _every_yield(monkeypatch):
    """Every tool of the month's plan yields (governor.YIELD_STEPS: sound variety, the new voice on long videos and on Shorts, the Shorts' music,
    the clips' own sound) - as at his live Rs 5,800 in January."""
    monkeypatch.setattr(G, "tool_on", lambda item, now=None: False)


# ------------------------------------------------------------------ J1: a switched-off or yielding tool never holds every Short (W-a, D-a)
@pytest.mark.parametrize("clip_market", [False, True])
def test_j1_a_short_with_the_motion_ladder_off_and_every_yield_active_gets_its_file_gate_and_can_pass(clip_market, setting, monkeypatch):
    """CLIP_VALUE_ON FALSE (the tests' own cells), or the clip market on and MOTION_LADDER_ON FALSE: motion.on() is False. Before the join's mend the
    finished file's gate never ran then (shorts2.run asked MOT.on() around it) and EVERY Short was kept "HELD (not every gate ran)"."""
    from tests.test_v12_short import _quiet, _bench
    _quiet(monkeypatch); _bench("What if the Moon left tonight?", "What if gravity doubled for one hour?"); setting("SHORTS_REVIEW_FIRST_N", "0")
    if clip_market: setting("CLIP_VALUE_ON", "TRUE"); setting("SPLIT_ON", core.DEFAULTS["SPLIT_ON"][0]); setting("MONTH_CAP_OVERRIDES", "")
    setting("MOTION_LADDER_ON", "FALSE"); _every_yield(monkeypatch)
    fmt = "B" if clip_market else "A"; setting("SHORT_FORMAT_FORCE", fmt)                           # the formats he ships (A 50, B 50; S1-S3 at 0 since JOB 3)
    assert not MOT.on() and not G.tool_on("clip_sound") and not G.tool_on("voice_short")
    ep = OWN_IDS[int(clip_market)]
    r = SH.run(force=True, publish=True, now=DEC + dt.timedelta(days=int(clip_market)), episode_id=ep)
    row = _row(ep); led = _led(ep)
    assert r.get("ok") and row.get("made") and row.get("format") == fmt, (r, row)
    file_rows = [f for f, stg, _, _ in CON.FEATURES if stg == "short_file"]
    assert all(f in led for f in file_rows), sorted(set(file_rows) - set(led))                     # the gate of the finished file ran: every one of its rows
    assert led["short_moving"][0] == CON.NA and "motion ladder" in led["short_moving"][1], led["short_moving"]      # its own switch is off: not part of the run
    assert "not every gate" not in str(row["status"]) and row["status"] == "POSTED" and row.get("yt_id"), (row["status"], {k: v for k, v in led.items() if v[0] != CON.PASS})
    assert row.get("voice") == "gemini", row.get("voice")                                            # J4 (TV-b): the engine that spoke, on the Short's row (every yield: Google's voice)


def test_j1_a_file_stage_wholly_switched_off_by_him_holds_nothing_and_a_gate_that_could_not_run_is_named(setting):
    from tests.test_v12_owner import _gates8
    short, filed = _gates8()
    assert SH._not_checked((short, filed)) == ""
    off = [f for f, stg, _, _ in CON.FEATURES if stg == "short_file"]
    setting("CONTRACT_OFF", ",".join(off)); gf = CON.run("short_file", {"ep": "SH209912129111"}, "SH209912129111")
    assert gf["rows"] and all(x.get("part") is False for x in gf["rows"])
    assert SH._not_checked((short, gf)) == "", SH._not_checked((short, gf))                         # his own switches: the gate ran, nothing of it holds (was "not every gate ran")
    why = SH._not_checked((short, None))                                                             # a gate that truly did not run keeps the Short ...
    assert why and SP.kept_status(why) == "HELD (not every gate ran)", why                           # ... under the status every face reads
    words = SP.held_words(why)
    assert "finished file" in words and "could not run" in words, words                             # ... and his words name WHICH gate could not run
    assert "script" in SP.held_words(SH._not_checked((None, filed)))
    assert "could not run" in SP.held_words("(not every gate ran)")                                  # a status read back later keeps W's words


# ------------------------------------------------------------------ J2: nothing paid while the channel is paused (S-2)
def test_j2_the_seed_loads_free_while_paused_and_is_judged_at_the_first_tick_after_resume_before_the_first_pick(monkeypatch, setting):
    """The seed's rows may be added while the channel is PAUSED (free: rows only); its paid judging (the bench's two blind judges) waits for his
    Resume / Start and runs at the first tick after it - BEFORE that tick starts the first Short (its pick)."""
    from whatifs import seedbook as SEED, premise as PR, manage as MG, builds as BLD, publish as PUB
    from whatifs.data import BANNED
    setting("SEED_ON", "TRUE"); setting("TWO_SCREENS_ON", "TRUE"); core.store().append("Banned", [{"phrase": p, "reason": r} for p, r in BANNED])
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    order = []; real = PR.score
    monkeypatch.setattr(PR, "score", lambda cands, recent, episode=None, **kw: order.append(("judge", episode)) or real(cands, recent, episode, **kw))
    monkeypatch.setattr(SH, "due", lambda *a, **k: True)
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": order.append(("dispatch", inputs.get("kind"))) or True)
    setting("PAUSED", "TRUE")
    res = SEED.daily()                                                                               # the daily learning job (learn.yml is not held by the pause)
    waiting = [r for r in core.store().rows("Premise_Bench") if r.get("src") == "seed" and r.get("status") == SEED.WAIT]
    assert len(waiting) == 29 and res["judge"] == {"waiting": 29, "door": "paused"} and order == [], (res, order)      # loaded free; nothing asked of a judge
    MG.tick(); assert not [o for o in order if o[0] == "judge"], order                                # a paused tick pays nothing either
    setting("PAUSED", "FALSE"); MG.tick()                                                            # the first tick after his Resume
    kinds = [o[0] for o in order]
    assert "judge" in kinds and ("dispatch", "short") in order and kinds.index("judge") < order.index(("dispatch", "short")), order
    assert not [r for r in core.store().rows("Premise_Bench") if r.get("src") == "seed" and r.get("status") == SEED.WAIT]
    n = len([o for o in order if o[0] == "judge"]); MG.tick(); assert len([o for o in order if o[0] == "judge"]) == n      # judged once: the next tick asks nothing


def test_j2_the_bench_refill_pays_nothing_while_paused_and_runs_at_the_first_tick_after_resume_before_the_first_pick(monkeypatch, setting):
    """The desk's ruling (J2, the bench refill): NOTHING PAID WHILE PAUSED holds for it too - setup's first fill and the daily learn job's refill make
    no paid call while PAUSED; the refill runs at the first tick after his Resume / Start, before that tick's first pick, once."""
    from whatifs import premise as PR, manage as MG, builds as BLD, publish as PUB
    setting("TWO_SCREENS_ON", "TRUE"); setting("SEED_ON", "FALSE"); monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    order = []; real = PR._bench_make
    monkeypatch.setattr(PR, "_bench_make", lambda want, episode=None: order.append(("refill", want)) or real(want, episode))
    monkeypatch.setattr(SH, "due", lambda *a, **k: True)
    monkeypatch.setattr(BLD, "dispatch", lambda wf, inputs, ref="main": order.append(("dispatch", inputs.get("kind"))) or True)
    setting("PAUSED", "TRUE"); assert not PR.bench_rows()
    assert PR.refill_bench(force=True) == 0 and PR.refill_bench() == 0 and order == [], order          # setup's fill (force) and the learn job's refill: nothing paid
    MG.tick(); assert order == [], order                                                                # a paused tick pays nothing either
    setting("PAUSED", "FALSE"); MG.tick()                                                              # the first tick after his Resume
    assert order and order[0][0] == "refill" and ("dispatch", "short") in order and order.index(("dispatch", "short")) > 0, order
    assert len(PR.bench_rows()) >= core.S("PREMISE_BENCH_MIN", int), len(PR.bench_rows())
    n = len([o for o in order if o[0] == "refill"]); MG.tick(); assert len([o for o in order if o[0] == "refill"]) == n      # once: the next tick asks nothing


# ------------------------------------------------------------------ J4: the engine that spoke (TV-b, TV-c, TV-d)
def test_j4_the_engine_that_spoke_is_one_word_on_the_rows_and_the_ready_card_says_when_the_stand_by_spoke(monkeypatch, setting):
    from whatifs import voice as VO, episode as EP
    import inspect
    assert VO.record({"engine": "eleven"}) == "eleven" and VO.record({"engine": "gemini"}) == "gemini" and VO.record({}) == "" and VO.record(None) == ""
    assert VO.record({"engine": "gemini", "engine_note": "ElevenLabs voice failed, whole narration re-voiced with Google's voice: 502"}) == "gemini (stand-by)"
    assert "voice" in core.TABS["Specials"] and "voice" in core.TABS["Episodes"]
    assert '"voice": VO_.record(tl)' in inspect.getsource(EP._stage_plan)                           # the Episodes row records it with the plan's draw
    assert SP.voice_line("eleven") == "" and SP.voice_line("gemini") == "" and "stand-by voice spoke it" in SP.voice_line("gemini (stand-by)")
    seen = []
    monkeypatch.setattr(SP, "_await_review", lambda out, c, kind, ep, beats, checks="", seen_="", **k: seen.append(k.get("seen", seen_)) or {"status": "WAITING"})
    setting("SHORTS_REVIEW_FIRST_N", "5")
    SH._route({"id": "SH209912129121", "voice": "gemini (stand-by)", "file": "drive:F1"}, "T", ["a line"], None, None, 0, DEC, seen="The stranger got it.")
    assert seen and seen[-1].startswith("The stranger got it.") and "Google's stand-by voice spoke it" in seen[-1], seen
    SH._route({"id": "SH209912129122", "voice": "eleven", "file": "drive:F2"}, "T", ["a line"], None, None, 0, DEC, seen="")
    assert seen[-1] == "", seen


def test_j4_the_voices_check_never_passes_when_it_could_not_read_the_engine():
    ok = CON.p_voices({"timeline": {"voice_fallback": [], "engine": "eleven"}})
    assert ok[0] == CON.PASS and "eleven" in ok[1], ok
    sb = CON.p_voices({"timeline": {"voice_fallback": [], "engine": "gemini", "engine_note": "ElevenLabs voice not used: this month's ElevenLabs money is used up"}})
    assert sb[0] == CON.PASS and "gemini (stand-by)" in sb[1] and "money is used up" in sb[1], sb
    blind = CON.p_voices({"timeline": {"voice_fallback": []}})
    assert blind[0] == CON.FAIL and "no record of which voice engine spoke" in blind[1], blind      # was PASS: it never read the engine


# ------------------------------------------------------------------ J5: a resume never pays the narration or the ear again (TV-a)
class _Cut(BaseException):
    """The plan stage stopped after its narration (a failed package call, the runner's cut)."""


def test_j5_a_plan_stage_stopped_after_its_narration_resumes_from_the_voice_checkpoint_and_never_voices_or_writes_again(monkeypatch):
    import shutil
    from tools.rehearsal import ToneVoice
    import whatifs.voice as V
    from whatifs import publish as PUB, episode as EP, manage as MG, room as ROOM, checkpoint as CK
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    monkeypatch.setattr(V, "KokoroBackend", lambda blend: ToneVoice()); MG.setup(); core.set_setting("VOICE", "C")
    fz = dt.datetime(2026, 11, 4, 3, 17, 9, tzinfo=dt.timezone.utc); monkeypatch.setattr(EP, "now_utc", lambda: fz)
    slot = (fz + dt.timedelta(hours=10)).strftime("%Y-%m-%dT%H:%M:%SZ"); ep = "EP" + fz.strftime("%Y%m%d%H%M")
    n = {"voice": 0, "room": 0, "pkg": 0}
    real_narrate, real_room, real_pkg = EP.narrate, ROOM.run_room, ROOM.package
    def narrate(*a, **k): n["voice"] += 1; return real_narrate(*a, **k)
    def run_room(*a, **k): n["room"] += 1; return real_room(*a, **k)
    def package(*a, **k):
        n["pkg"] += 1
        if n["pkg"] == 1: raise _Cut("the job was cut after its narration")
        return real_pkg(*a, **k)
    monkeypatch.setattr(EP, "narrate", narrate); monkeypatch.setattr(ROOM, "run_room", run_room); monkeypatch.setattr(ROOM, "package", package)
    stop = {"at": None}
    def plan_check(S_, units):                                 # the test ends once the resumed plan is saved: the rest of the film is not its subject
        stop["at"] = CK._assets_of(next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep)); raise _Cut("stopped after the resumed plan")
    monkeypatch.setattr(EP, "plan_check", plan_check)
    try:
        with pytest.raises(_Cut): EP.produce(slot)
        a = CK._assets_of(next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep))
        assert "_ckpt_voice.zip" in a and "_ckpt_plan.zip" not in a and n == {"voice": 1, "room": 1, "pkg": 1}, (a, n)      # the narration is banked the moment it is final
        core.store().update("Episodes", "episode_id", ep, {"status": "FAILED", "notes": "timed out | attempts=1"})
        shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)                                                    # a new runner: nothing on its disk
        with pytest.raises(_Cut): EP.produce(slot)
    finally: shutil.rmtree(os.path.join(core.WORK, ep), ignore_errors=True)
    assert n == {"voice": 1, "room": 1, "pkg": 2}, n                                                                       # never voiced, never written again
    assert "_ckpt_plan.zip" in stop["at"] and "_ckpt_voice.zip" not in stop["at"], stop                                   # the plan's zip holds the voice's files: one checkpoint
    assert CK.ORDER[0] == "voice" and any(__import__("re").match(p, "voice_stage.json") for p in CK._PATTERNS["voice"])


def test_j5_the_ear_hears_one_take_once_even_across_runners(monkeypatch, tmp_path):
    from whatifs import episode as EP, stranger as STRG
    ep = "EP209912121730"; core.store().append("Episodes", [{"episode_id": ep, "status": "PRODUCING", "assets": {"_ckpt_voice.zip": "f1"}}])
    wav = tmp_path / "voice.wav"; wav.write_bytes(b"RIFF-a-take-of-the-film")
    asked = []
    monkeypatch.setattr(STRG, "hear_long", lambda *a, **k: asked.append(a) or {"status": "fail", "why": "the opening says nothing", "line": "the opening says nothing"})
    vo = type("VO", (), {"wav_path": str(wav)})()
    S_ = {"d": {"premise": "What if the Moon left?"}, "room": {"spine": {"premise": "What if the Moon left?"}}}
    first = EP._ear_reasons(S_, ep, vo, str(tmp_path), None)
    EP._EAR_HEARD.discard(ep)                                                                                              # a new runner: a new process
    again = EP._ear_reasons(dict(S_), ep, vo, str(tmp_path), None)
    assert len(asked) == 1 and first == again and first and first[0][2] is False, (asked, first, again)                  # the same verdict, paid once
    a = CK_assets(ep); assert a["_ckpt_voice.zip"] == "f1" and a["_ear"]["res"]["status"] == "fail", a
    wav.write_bytes(b"RIFF-a-new-take"); EP._EAR_HEARD.discard(ep)
    EP._ear_reasons(dict(S_), ep, vo, str(tmp_path), None); assert len(asked) == 2                                         # a new take is heard


def CK_assets(ep):
    from whatifs import checkpoint as CK
    return CK._assets_of(next(e for e in core.store().rows("Episodes") if e["episode_id"] == ep))


# ------------------------------------------------------------------ J9: format B's badge clear of the Shorts player's own buttons
@pytest.mark.parametrize("ratio,adv", [(0.47, 0.55), (0.62, 0.62), (0.72, 0.62)])
def test_j9_the_badge_box_stays_between_0044_and_082_of_the_width_centred_or_the_readable_floor_wins_with_one_row(tmp_path, monkeypatch, ratio, adv):
    """As W built it the box was about 83% of the width (0.08-0.91), its right end under the player's buttons. BADGE_SPAN is YouTube's own drawing of
    the vertical safe area (48 px left, 192 px right of 1080)."""
    from whatifs import shortab as AB
    from tests.test_join5_type import B_PLAN
    m = {"font": AB.FONT, "ratio": ratio, "top": 0.25, "adv": adv, "k": None, "measured": True}
    monkeypatch.setattr(AB, "measure", lambda h: m); monkeypatch.setattr(AB, "ANTON", str(tmp_path / "no_font_here.ttf"))
    W, H = 1080, 1920; pl = dict(B_PLAN); text = open(AB.ass({"units": []}, str(tmp_path / "b.ass"), pl, W, H), encoding="utf-8").read()
    st = [ln for ln in text.splitlines() if ln.startswith("Style: Badge,")][0].split(",")
    bs, bo, ml, mr = int(st[2]), int(st[16]), int(st[19]), int(st[20])
    assert AB.BADGE_SPAN == (0.044, 0.82) and ml == round(W * 0.044) + bo and W - mr == round(W * 0.82) - bo, (ml, mr, bo)      # centred on its space
    widest = max(AB._width(t, bs, W, H, m) for t in ("WRONG WAY", "RIGHT WAY"))
    held = ml - bo + (W - ml - mr - widest) / 2.0 >= W * 0.044 - 1 and ml - bo + (W - ml - mr + widest) / 2.0 + 2 * bo <= W * 0.82 + 1
    assert bs >= AB.least_size(H, m) and (held or bs == AB.least_size(H, m)), (bs, widest, ml, mr)
    assert bool(pl["type"].get("badge_wide")) == (not held), pl["type"]
    if not held:
        monkeypatch.setattr(AB, "_probe", lambda p: (W, H)); monkeypatch.setattr(AB, "_frame", lambda *a, **k: None); monkeypatch.setattr(AB, "text_height", lambda *a, **k: int(0.05 * H))
        r = AB.type_report("made.mp4", pl, [])
        assert not [x for x in r["problems"] if "badge" in x] and "readable floor" in r["badge_row"] and "0.82" in r["badge_row"], r      # a row, never a hold


# ------------------------------------------------------------------ J6: a re-made thumbnail is known to the estimate (JOIN5 + D9b)
def test_j6_a_remade_key_art_is_inside_the_estimates_ceiling_no_warn_and_a_runaway_still_is_an_overrun(monkeypatch):
    from whatifs import costguard as CG
    warns = []; monkeypatch.setattr(CG, "log", lambda msg, level="INFO", *a, **k: warns.append(msg) if level == "WARN" else None)
    L = CG.lines("long"); ka = next(l for l in L if l["key"] == "key_art")
    assert ka["n"] == G.premium_images() == 2 and ka["most"] == 4 and ka["inr"] == round(2 * ka["unit_inr"], 2), ka      # the estimate's money: the plain count
    core.cost("image_premium", "fal", 3, 0.0, "EPJ6A"); r = CG.reconcile("EPJ6A", L, "long")
    assert r["over"] == [] and r["lines"]["image_premium"] == 2 and not warns, (r, warns)                     # was: "image_premium: 3 paid, 2 estimated" (a WARN)
    core.cost("image_premium", "fal", 5, 0.0, "EPJ6B"); r = CG.reconcile("EPJ6B", L, "long")
    assert r["over"] == ["image_premium: 5 paid, 2 estimated"] and warns, (r, warns)                         # more than each key art made again once: an overrun


# ------------------------------------------------------------------ J3: ONE figure on his money cards (M-b)
def test_j3_the_yield_line_the_budget_card_and_the_alarm_offer_one_figure_even_with_the_library_full(setting, monkeypatch):
    """With the sound library full the month's need was Rs 6,370 and the yield and gap lines said "Set Rs 6,370", while the budget card (sent once,
    as the library stood when it went) said "Set Rs 6,375": two figures for one tap. Now every line offers governor.budget_figure.
    MOVED BY JOB 34 Z6 (E4: a dollar is Rs 117; this test also pinned that the month's need was under his most at Rs 99): the need is Rs 8,270 now,
    above his old most Rs 6,375 - and every line still offers the ONE figure, his most. The fit is his Rs 20,000 tap's (tests/test_s1z_fit.py)."""
    from tests.test_tools_partb_money import _shipped, _fill, _clock, _cap, DEC
    from whatifs import eleven as EL, notify as NT
    _shipped(setting, monkeypatch); _fill(); _clock(monkeypatch, DEC); _cap(setting, 5800)
    fig = G.budget_figure(DEC); assert fig == 6375 == G.cells_most_inr() and G.month_need_inr(now=DEC) == 8270, (fig, G.month_need_inr(now=DEC))
    aid = G.yield_tell(DEC); t = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert f"Tap Set Rs {fig:,}" in t["text"] and f'["Set Rs {fig:,}", "BUDGETSET {fig}"]' in t["buttons"], t
    need, offer = EL.month_need_inr(); assert offer == fig, (need, offer)
    cid = EL.budget_card(); card = next(r for r in core.store().rows("Owner_Actions") if r["id"] == cid)
    assert f'["Set Rs {fig:,}", "BUDGETSET {fig}"]' in card["buttons"], card["buttons"]


# ------------------------------------------------------------------ J7: a repair's room (TO-a, M-g) - a waiting repair is one card, one entry
def test_j7_failures_with_differing_tracebacks_while_a_repair_waits_send_one_card_and_keep_one_entry_the_newest(setting, monkeypatch):
    from whatifs import builds as BLD
    from tests.test_partb_to import _month_short_by_a_little
    started = []; monkeypatch.setattr(BLD, "_book", lambda inputs, est: started.append(inputs))      # a build started books its row
    _month_short_by_a_little(setting); monkeypatch.setattr(G, "build_room_inr", lambda repair=False, now=None: 100.0)      # TO-a measured: the room of a repair is the maintenance part, Rs 100 against its Rs 148.5
    tb = lambda n, f: (f"REPAIR. The workflow failed with this traceback (last 4000 chars):\nTraceback (most recent call last):\n  File \"/home/runner/work/repo/repo/whatifs/{f}.py\", "
                       f"line {n}, in tick\nKeyError: 'slot_{n}'\nFile most likely at fault: whatifs/{f}.py. ... sig{n:010d}")
    for n, f in ((101, "manage"), (2202, "manage"), (37, "episode")):                                  # the same failure with other numbers, then another failure
        assert not BLD.request_build(tb(n, f), "repair")
    cards = [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "build_wait"]
    w = BLD.waiting()
    assert len(cards) == 1 and len(w) == 1 and "whatifs/episode.py" in w[0]["inputs"]["spec"] and not started, (cards, w, started)      # was: three cards, three entries
    assert not BLD.request_build("Revert the merge commit abc1234 of pull request #9 with git revert and nothing else: its checks are red on main.", "repair")
    assert len(BLD.waiting()) == 2                                                                      # a repair asked by its own words keeps its own place


def _repair_door(setting, monkeypatch, when, cap):
    """Every cell as shipped (M's money list), the clock at `when`, the cells at `cap`: a spy on the build that starts (its real booking kept)."""
    from whatifs import builds as BLD
    from tests.test_tools_partb_money import _shipped, _fill, _clock, _cap
    _shipped(setting, monkeypatch); _fill(); setting("BUILDS_ON", "TRUE"); _clock(monkeypatch, when); _cap(setting, cap)
    started, real = [], BLD._book
    monkeypatch.setattr(BLD, "_book", lambda inputs, est: started.append(dict(inputs)) or real(inputs, est))
    return BLD, started


def _waits(): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == "build_wait"]


def test_j7_guard_a_at_6375_with_the_reserve_unspent_a_repair_starts_with_no_card(setting, monkeypatch):
    """The desk's choice (A), guard (a): M's rule kept - a repair may take the reserve's free part.
    MOVED BY JOB 34 Z6 (E4: a dollar is Rs 117): the limit that pays the plan with the reserve unspent is Rs 8,270 now (it was his Rs 6,375, which
    the test's name still says; at Rs 6,375 the whole reserve bridges the month and a repair has no free part to take), and a build's estimate is
    USD 1.5 = Rs 175.5 (it was 148.5). The limit is this test's own Sheet: no cell is raised by code."""
    from tests.test_tools_partb_money import DEC
    BLD, started = _repair_door(setting, monkeypatch, DEC, 8270)
    assert G.split()["reserve_bridge_inr"] == 0 and G.build_room_inr(repair=True) >= BLD.est_inr() == 175.5
    assert BLD.request_build("REPAIR. a traceback", "repair") and len(started) == 1 and not _waits(), (started, _waits())


def test_j7_guard_b_at_5800_in_january_a_repair_starts_from_the_free_part_and_the_bridge_stays(setting, monkeypatch):
    """Guard (b): Rs 61 of the reserve bridges January at Rs 5,800; the repair starts from the free part; afterwards the month still fits (all 12 Shorts)
    and the reserve still covers the bridge.
    MOVED BY JOB 34 Z6 (E4: a dollar is Rs 117): the same January is at Rs 8,200 now - Rs 62 of the reserve bridges it (at Rs 5,800, which the test's
    name still says, the whole reserve bridges and no part is free). The limit is this test's own Sheet: no cell is raised by code."""
    from tests.test_tools_partb_money import JAN
    BLD, started = _repair_door(setting, monkeypatch, JAN, 8200)
    # from January a Short's two small Flash looks are planned at the 2027 price (K37: costguard uses models._flash_cells)
    sp0 = G.split(); assert abs(sp0["reserve_bridge_inr"] - 69) <= 1 and sp0["fits"] and sp0["fit"] == 12, sp0      # measured at Rs 117 (it was Rs 61 + the 12 Shorts' first-line judge calls at Rs 99)
    assert G.build_room_inr() < BLD.est_inr() <= G.build_room_inr(repair=True), (G.build_room_inr(), G.build_room_inr(repair=True))
    assert BLD.request_build("REPAIR. a traceback", "repair") and len(started) == 1 and not _waits(), (started, _waits())
    sp1 = G.split()
    assert sp1["fits"] and sp1["fit"] == sp1["plan"] == 12 and sp1["reserve_bridge_inr"] >= 61 and sp1["reserve_inr"] >= sp1["reserve_bridge_inr"], sp1


def test_j7_guard_c_a_build_that_is_not_a_repair_never_takes_the_reserve(setting, monkeypatch):
    """Guard (c): the same January - an order of his (a tweak) waits with its card; the reserve is only a repair's.
    MOVED BY JOB 34 Z6 (E4: a dollar is Rs 117): the same January as guard (b), at Rs 8,200 (it was Rs 5,800)."""
    from tests.test_tools_partb_money import JAN
    BLD, started = _repair_door(setting, monkeypatch, JAN, 8200)
    assert G.build_room_inr() == 100.0 and G.split()["reserve_free_inr"] > BLD.est_inr()      # the maintenance part alone: the free money is under 0
    assert not BLD.request_build("Show a small countdown clock in the cold open", "tweak") and not started and len(_waits()) == 1


def test_j7_guard_d_when_the_reserves_free_part_is_under_the_repairs_need_the_card_goes_out_at_once(setting, monkeypatch):
    """Guard (d), TO's case (the videos need all the money): the repair does not start and his card goes out at once."""
    from whatifs import builds as BLD
    from tests.test_partb_to import _month_short_by_a_little
    started = []; real = BLD._book; monkeypatch.setattr(BLD, "_book", lambda inputs, est: started.append(inputs) or real(inputs, est))
    _month_short_by_a_little(setting)
    need = round(G.build_room_inr(repair=True) + 50.0, 2); monkeypatch.setattr(BLD, "est_inr", lambda *a, **k: need)      # THE ONE PR (13 Dec): the case held by
    assert G.build_room_inr(repair=True) < BLD.est_inr(), G.build_room_inr(repair=True)                                     # construction - the room grows as the month's long slots pass (red from 13 Dec 05 UTC)
    assert not BLD.request_build("REPAIR. a traceback", "repair") and not started and len(_waits()) == 1


# ------------------------------------------------------------------ J8: the small ones, one commit each
def test_j8_d_e_the_second_move_never_skips_silently(monkeypatch, setting):
    """D-e: a title swap judged unclear whose second move (the runner-up thumbnail) cannot be made says so in one plain line (it skipped silently)."""
    from tests.test_v86 import _live
    from whatifs import manage as MG, publish as PUB, packaging as PK
    setting("ANTI_MYTH_ON", "TRUE")                                                                  # one variable a move (V4b step 2): the second move exists
    at = (core.now_utc() - dt.timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%SZ")
    _live("EPDE", 70, pkg_check=json.dumps({"action": "swapped title", "views": 100, "pace": 5.0, "at": at, "var": "title"}))
    monkeypatch.setattr(PUB, "yt_views", lambda vid: 130); monkeypatch.setattr(MG, "_runner_up", lambda e: ("", None))
    monkeypatch.setattr(PK, "may_edit", lambda e, now=None: (True, ""))
    assert ("EPDE", "judged: unclear") in MG.pkg_rescue()
    core.flush_log(); said = [r["message"] for r in core.store().rows("Run_Log") if "second move" in str(r.get("message"))]
    assert len(said) == 1 and "no runner-up thumbnail was made" in said[0], said


def test_j8_s_3_the_length_question_proposes_no_build():
    """S-3: the research agenda's length question (rnd.gaps) no longer tells the research to "propose a longer clock format to the owner as a build"."""
    from whatifs import seedbook as SEED
    q = SEED.LENGTH_Q
    assert "propose" not in q and "as a build" not in q and "tell the owner" in q and "2:05-2:58" in q and len(q) <= 300, q


def test_j8_w_c_the_overrun_kids_and_breakout_cards_name_the_video_by_its_title_never_its_id(monkeypatch):
    """W-c: costguard's cost_overrun and kids_flag cards and breakout's card said 'Episode EP...', 'Video <YouTube id> (EP...)', 'your short SH...'."""
    from whatifs import costguard as CG, publish as PUB, breakout as BO
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); core.set_setting("TWO_SCREENS_ON", "TRUE")      # his two screens: every card is a row
    core.store().append("Episodes", [{"episode_id": "EPWC1", "status": "LIVE", "yt_id": "ytWC1", "title": "What if the Moon left tonight"}])
    core.store().append("Specials", [{"id": "SHWC1", "status": "POSTED", "yt_id": "ytWC2", "title": "Would You Keep the Moon?"}])
    monkeypatch.setitem(CG._LADDER, "EPWC1", 1); assert CG.ladder_mail("EPWC1")
    monkeypatch.setattr(PUB, "yt_status_full", lambda vid: {"madeForKids": True}); assert CG.kids_check("ytWC1", "EPWC1") is True
    BO._breakout_card("SHWC1", "ytWC2", 900.0, 100.0, "short")
    rows = {r["kind"]: str(r.get("text") or "") for r in core.store().rows("Owner_Actions") if r.get("kind") in ("cost_overrun", "kids_flag", "breakout")}
    assert set(rows) == {"cost_overrun", "kids_flag", "breakout"}, rows
    for k, t in rows.items():
        assert not any(i in t for i in ("EPWC1", "SHWC1", "Episode ", "Video yt")), (k, t)
    assert "'What if the Moon left tonight'" in rows["cost_overrun"] and "'What if the Moon left tonight' is now 'made for kids'" in rows["kids_flag"], rows
    assert "your short 'Would You Keep the Moon?' is at 9.0x" in rows["breakout"] and "https://youtu.be/ytWC2" in rows["breakout"], rows["breakout"]
    assert NT_title("NOPE") == "a video"


def NT_title(ref):
    from whatifs import notify as NT
    return NT.title_of(ref)


def test_j8_m_c_the_money_page_shows_the_label_the_all_in_line_and_the_reserve_line(monkeypatch, setting, tmp_path):
    """M-c: dash._money built m.label, m.all_in_line and m.reserve_line; the page showed none of them. The page stays under 150,000 bytes."""
    from whatifs import dash as DS
    from tests.test_dash_panel import _render, _rows
    setting("TWO_SCREENS_ON", "TRUE"); _rows(monkeypatch)
    snap = json.loads(json.dumps(DS.build_snapshot()))
    snap["money"].update(label="AI and services", parts_head="Your Rs 20,000 for December", parts=[{"id": "ai", "label": "AI and services", "spent": 120, "most": 15203, "note": "a planted note", "show": "Rs 120 of Rs 15,203"}, {"id": "github", "label": "GitHub's machines", "spent": None, "most": 4797, "note": ""}],
                         reserve_line="Month's reserve: Rs 120 of Rs 300 holds this month's plan until your budget tap")
    page = _render(snap, tmp_path, "joinb_mc")["money"]
    assert "of the month's money for AI and services" in page and "Your Rs 20,000 for December" in page and "15,203" in page and "a planted note" in page and "20,000</b>" in page and "Rs 120 of Rs 300 holds this month" in page, page[:900]
    assert len(open("mission_control/mission_control.html", encoding="utf-8").read().encode("utf-8")) < 150_000


def test_j8_the_budget_reached_alarm_says_its_reason_once(monkeypatch):
    """W's words rule (coordinator A): the money_stop alarm said "is used up" in its sentence and again in a "(why.)" paragraph of the governor's reason."""
    from whatifs import publish as PUB
    sent = []; monkeypatch.setattr(PUB, "email", lambda *a, **k: sent.append(" ".join(str(x) for x in a) + " " + " ".join(str(v) for v in k.values())) or True)
    core.set_setting("TWO_SCREENS_ON", "TRUE")                                                      # his two screens: the alarm is a row
    aid = G.cap_reached_tell("the month's money for AI and services is used up: Rs 6,370 of Rs 6,370 spent")
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert row["kind"] == "money_stop" and str(row["text"]).count("used up") == 1, row["text"]
    assert sent and all(x.count("used up") <= 1 for x in sent), sent


def test_j8_tv_g_the_voice_month_note_is_headed_for_the_voice_and_the_sound():
    """TV-g: the month's note of the voice also counts the sound (the new voice and sound tools share it): its phone head says both."""
    from whatifs import notify as NT
    assert NT.PHONE_HEADS["voice_month"] == "The voice and sound this month"


def test_j8_to_b_a_ticket_whose_pull_request_github_never_lets_the_tick_read_gets_an_end(monkeypatch):
    """TO-b: execute.py kept a build ticket in pr_open for ever when GitHub never let the tick read its pull request (a warning each pass): an
    unread pull request now ends like any change without evidence - on its verify_by day the ticket fails, said once."""
    from tests.test_v12_exec import build_ticket, trow, EXE, BLD
    hub, t, T, _ = build_ticket(monkeypatch); BLD.build_ready("43", "feature", "claude/feature-43", trow(t["id"])["request_id"])
    assert trow(t["id"])["state"] == "pr_open"
    def refused(n): raise RuntimeError(f"could not read pull request #{n}: GitHub said 403: Resource not accessible by integration")
    monkeypatch.setattr(BLD, "pr_state", refused)
    H = dt.timedelta(hours=1)
    EXE.engine_tick(now=T + H); assert trow(t["id"])["state"] == "pr_open"                              # not read yet: it waits, as before
    by = core.parse_iso(trow(t["id"])["verify_by"]); assert by
    EXE.engine_tick(now=by + H); row = trow(t["id"])
    assert row["state"] not in ("pr_open", "dispatched", "merged"), row                                   # was: pr_open for ever


def test_j8_w_b_the_audit_change_ready_sheets_and_voice_cards_say_what_each_button_does(monkeypatch, setting):
    """W-b: five cards outside W's files never said what their buttons do (W's rule: every button named in the card's own words) - the audit
    reminder's Done, the change-ready card's Reject, the two sheets cards' Approve / Remake and the voice card's Noted."""
    from whatifs import publish as PUB, notify as NT
    from tests import test_v12_owner as OW, test_partb_words as PW
    setting("TWO_SCREENS_ON", "TRUE"); setting("PHONE_SHAPE_ON", "TRUE")
    monkeypatch.setattr(PUB, "email", lambda subj, html, kind="essential": True)
    for site in [x for x in OW.ROAD if x[0] in (14, 20, 34, 35, 38)]: site[-1](monkeypatch, setting)
    rows = {}
    for r in core.store().rows("Owner_Actions"): rows.setdefault((r["kind"], r["text"][:12]), r)
    want = {"api_audit", "build_ready", "sheets_review", "voice_pick"}
    got = [r for r in rows.values() if r["kind"] in want]
    assert {r["kind"] for r in got} == want and len([r for r in got if r["kind"] == "sheets_review"]) == 2, sorted(rows)
    for r in got:
        assert not PW._named(r), (r["kind"], PW._named(r), NT.phone(r, ""))


def test_j8_tv_f_a_failed_sample_is_left_out_and_the_trial_and_blind_cards_offer_the_others(monkeypatch, setting):
    """TV-f: one sample of the voice trial (or of the blind card) that cannot be made no longer loses the whole card: it is left out, the others are
    offered numbered as shown, each button still carrying its own voice. The first sample (what his videos use now) stays required."""
    from whatifs import voice_trial as VL
    from tests.test_job4b_face import _made_short, _rows_of
    from whatifs import notify as NT
    from tests.test_tools_v_eleven import DUMMY
    for k, v in (("TWO_SCREENS_ON", "TRUE"), ("PHONE_SHAPE_ON", "TRUE"), ("VOICE_TRIAL_ON", "TRUE"), ("VOICE_TRIAL_AT", ""), ("SHORT_GUIDE_VOICE", ""), ("TTS_CACHE_ON", "FALSE")): setting(k, v)
    monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    real = VL._say
    def say(lines, fmt, voice, style, model, wd, name, engine="gemini"):
        if name in ("voice_trial_3", "voice_blind_2"): raise RuntimeError("the voice service said 500")
        return real(lines, fmt, voice, style, model, wd, name, engine=engine)
    monkeypatch.setattr(VL, "_say", say)
    _made_short("SH209912120942", yt="vidV2", status="POSTED"); out = VL.trial(short={"ok": True, "made": "2099-12-12T09:42:00Z"})
    rows = _rows_of("voice_trial"); assert len(rows) == 1, out
    btn = json.loads(rows[0]["buttons"]); uses = [x for x in rows[0]["text"].splitlines() if x.startswith("Use ")]
    assert [b[0] for b in btn] == [x.split(":")[0] for x in uses] and len(btn) == 2 and btn[0][1] == "VOICETRIAL KEEP" and rows[0]["text"].startswith("Your Shorts' voice, the same lines two ways"), (btn, rows[0]["text"])
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")      # the blind card: the stand-in of fal (tests/test_tools_v_eleven's fal)
    row = {"id": "SHBL2", "format": "A", "script": chr(10).join(("In ten seconds the Moon touches the sea.", "You feel the floor tilt under you.", "The tide never comes back."))}
    b = VL._blind(row); rows = _rows_of("voice_trial"); assert len(rows) == 2, b
    btn = json.loads(rows[-1]["buttons"]); assert [x[0] for x in btn] == ["Use 1", "Use 2"] and btn[0][1] == "VOICETRIAL ELEVEN v4" and btn[1][1].startswith("VOICETRIAL GOOGLE"), btn


def test_j8_w_b_the_budget_reached_alarm_says_what_keep_does(monkeypatch):
    """W's words rule, found by the cards proof of 0424ca0 (owner_cards_4: PART 2 row 17): the money_stop alarm's two buttons are Set and Keep;
    its words said what Set does and never Keep."""
    from whatifs import publish as PUB, notify as NT
    from tests import test_partb_words as PW
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True)
    core.set_setting("TWO_SCREENS_ON", "TRUE"); core.set_setting("PHONE_SHAPE_ON", "TRUE")
    aid = G.cap_reached_tell("the month's money for AI and services is used up")
    row = next(r for r in core.store().rows("Owner_Actions") if r["id"] == aid)
    assert [b[0] for b in json.loads(row["buttons"])][1:] and not PW._named(row), (PW._named(row), NT.phone(row, ""))


def _start_blocked(monkeypatch, why=None):
    """The produce slot with can_start_episode refusing for `why` (None: the real reason); the e-mails caught; both screens on."""
    from whatifs import manage as MG, publish as PUB
    sent = []; monkeypatch.setattr(PUB, "email", lambda *a, **k: sent.append(" ".join(str(x) for x in a)) or True)
    core.set_setting("TWO_SCREENS_ON", "TRUE")
    if why is not None: monkeypatch.setattr(MG.G, "can_start_episode", lambda: (False, why))
    assert MG._produce_slot([]) is None and MG._produce_slot([]) is None          # two ticks
    return sent, [r for r in core.store().rows("Owner_Actions") if r["kind"] == "money_stop"], [r for r in core.store().rows("Owner_Actions") if r["kind"] == "pipeline_stop"]


def test_j8_the_months_long_videos_all_made_sends_him_nothing(monkeypatch):
    """The desk's ruling on the practice run's road (rehearsal.log line 375, all three ways on 0424ca0): with the month's long videos all made,
    can_start_episode says so - and the slot sent 'Monthly budget reached: ... money ... is used up ... Tap Set' though money was left (W5's hook
    sent cap_reached_tell for any reason; 9a91ab1 took the true reason out of it). A card never gives him a reason that is not the true one:
    his count met sends nothing (it is logged; the dashboard's count shows it)."""
    monkeypatch.setattr(G, "long_videos_this_month", lambda now=None: G.max_long_videos())
    ok, why = G.can_start_episode(); assert not ok and "long videos a month" in why, why
    sent, money, other = _start_blocked(monkeypatch)
    assert money == [] and other == [] and sent == [] and not core.S("BUDGET_MAIL_MONTH"), (money, other, sent)


def test_j8_the_money_reason_still_sends_the_money_alarm_once(monkeypatch):
    """The money reason (can_start_episode's own words) still sends the money alarm, once a month, its reason said once (9a91ab1)."""
    monkeypatch.setattr(G, "long_videos_this_month", lambda now=None: 0); monkeypatch.setattr(G, "production_room_inr", lambda *a, **k: 0.0)
    ok, why = G.can_start_episode(); assert not ok and "left for production" in why, why
    sent, money, other = _start_blocked(monkeypatch)
    assert len(money) == 1 and other == [] and str(money[0]["text"]).count("used up") == 1 and "Set Rs" in money[0]["buttons"], (money, other)


def test_j8_any_other_reason_is_told_in_its_own_true_words(monkeypatch):
    """A reason that is neither the count nor money is told in its own words (as 8015d81 did), never in the money words or with a Set tap."""
    sent, money, other = _start_blocked(monkeypatch, "the planted reason: the month's ledger could not be read")
    assert money == [] and len(other) == 1, (money, other)
    t = str(other[0]["text"]) + str(other[0].get("title") or "")
    assert "the planted reason: the month's ledger could not be read" in t and "used up" not in t and "budget" not in t.lower() and "Set Rs" not in str(other[0]["buttons"]), other[0]
