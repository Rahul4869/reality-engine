"""THE ONE PR (13 Dec 2026), the 6-month study's items ruled into today for the Shorts: G5 a winner's follow-up keeps its title frame with a new
subject each time (B's Day n unchanged)."""
import datetime as dt

import pytest

from tests.test_v12_ladder import NOW, _quiet, _short
from whatifs import core
from whatifs import ladder as LAD
from whatifs import shortab as AB
from whatifs import shorts2 as SH


def _brief(monkeypatch, topic, fmt):
    import whatifs.models as M
    seen = []
    def ask_many(calls, **k):
        seen.extend(c["prompt"] for c in calls); raise RuntimeError("stopped after the brief (the test)")
    monkeypatch.setattr(M, "ask_many", ask_many)
    with pytest.raises(Exception): SH.write(topic, fmt, "shock", "BRKG5", [])
    assert seen; return seen[0]


# ------------------------------------------------------------------ G5: the winner's title frame, a new subject each time
def test_g5_a_winners_follow_up_keeps_its_title_frame_with_a_new_subject_never_one_already_used(monkeypatch, setting):
    _quiet(monkeypatch)
    _short("SHW", "What if your bath boiled?", 1, now=NOW, script="Your bath is boiling.\nThe tiles crack.")
    core.store().update("Specials", "id", "SHW", {"title": "Your bath is BOILING"})
    core.store().append("Specials", [{"ts": core.iso(NOW), "id": "BRK1", "kind": "short", "premise": "What if your bath boiled?", "title": "Your pillow is BOILING", "made": core.iso(NOW)}])
    LAD.order_followup("SHW", "yt_SHW", 9000, 1000, 24, NOW)
    t = SH.pick_topic(LAD.open_orders()[0], NOW + dt.timedelta(hours=1))
    assert t["origin"] == "breakout" and t["frame"] == "Your bath is BOILING" and t["used"] == ["Your bath is BOILING", "Your pillow is BOILING"], t
    p = _brief(monkeypatch, t, "A")
    assert "titled 'Your bath is BOILING'. Keep its TITLE FRAME" in p and "NEW SUBJECT" in p and "SUBJECTS ALREADY USED IN THIS FRAME (titles): Your bath is BOILING | Your pillow is BOILING" in p, p[:900]
    assert "THE WINNER SAID: Your bath is boiling. / The tiles crack." in p and "the same premise from a new side" not in p
    if AB.on("B"):                                                                                      # format B's Day n stays as it was: one premise, numbered days
        pb = _brief(monkeypatch, t, "B"); assert "the same premise from a new side" in pb and "SERIES DAY:" in pb and "Keep its TITLE FRAME" not in pb


# ------------------------------------------------------------------ the Shorts' defect reject: in the stranger's one look, as qc holds a long video
def test_a_short_with_a_deformed_face_or_hand_or_garbled_text_in_its_first_scene_or_two_scenes_fails_the_strangers_look():
    from whatifs import stranger as STRG
    f = STRG.system(True, False); assert '"defects"' in f and "deformed or melted face or hand" in f and '"defects"' not in STRG.system(False, False)
    P, T = "What if the Moon fell into the sea?", "The Moon Falls"
    a = STRG.fake_answer(P, T); assert STRG.verdict(a, P, T)[0] == "pass"
    for d, bad in (([3], False), ([1], True), ([2, 5], True), (["2", "5"], True)):
        st, why, _ = STRG.verdict(dict(a, defects=d), P, T); assert (st == "fail") == bad and ("deformed face or hand" in why) == bad, (d, st, why)
    b = dict(a); b.pop("defects"); assert STRG.verdict(b, P, T)[0] == "pass"                           # an answer without the field: none seen


# ------------------------------------------------------------------ q2: a Short's lines follow each other with at most SHORT_GAP_MAX_S of silence
def test_q2_a_shorts_lines_follow_each_other_with_at_most_a_quarter_second_of_silence(tmp_path, setting):
    import os
    from tests.test_pr14_short_pictures import film
    assert core.DEFAULTS["SHORT_GAP_MAX_S"][0] == "0.25"       # SOUND S2 (13 Dec 2026): the tight gaps ship again - short_bed reads the bed on the mix's stems
    def gaps(cap, sub):
        setting("SHORT_GAP_MAX_S", cap); wd = str(tmp_path / sub); os.makedirs(wd)
        u = SH.voice(film(), "SHQ2", wd)["timeline"]["units"]
        return [round(float(b["start"]) - float(a["end"]), 3) for a, b in zip(u, u[1:])]
    old, new = gaps("0", "a"), gaps("0.25", "b")
    assert len(old) == len(new) >= 2 and max(old) > 0.3 and max(new) <= 0.25 + 0.02, (old, new)       # the beat before the last line was 0.35 s and more


def test_q2_the_gap_cap_never_takes_a_short_under_its_formats_floor(tmp_path, setting):
    """The rehearsal's whole-story Short (C): 131 s with its own gaps, 122 s with them held to 0.25 s - under C's 125 s. It is spoken again with its own
    gaps (its speech from the voice cache); a Short the cap keeps inside its band keeps the cap."""
    import json, os
    from whatifs import fakes as FK, formats as FMT
    setting("SHORT_GAP_MAX_S", "0.25")
    sc = json.loads(FK._fake_short("SHORT FORMAT: C\nPREMISE: What if rain fell upward for an hour?")); sc["format"] = "C"
    wd = str(tmp_path / "c"); os.makedirs(wd); v = SH.voice(sc, "SHQ2C", wd); u = v["timeline"]["units"]
    assert v["seconds"] >= FMT.short_len("C")[0] and max(float(b["start"]) - float(a["end"]) for a, b in zip(u, u[1:])) > 0.3, v["seconds"]


# ------------------------------------------------------------------ E3: the spoken word in the accent - only the colour moves
def test_e3_the_word_being_spoken_takes_the_accent_and_the_caption_events_words_sizes_and_measure_stay(tmp_path, setting):
    import re
    import subprocess
    import numpy as np
    from tests.test_third_t10 import _unit
    assert core.DEFAULTS["SHORT_CAPTION_LIT_ON"][0] == "TRUE"
    words = [_unit("Your bath is boiling now.", 0.0)]
    def made(on, name):
        setting("SHORT_CAPTION_LIT_ON", on); pl = {"captions": {"words": 2}, "seconds": 3, "loop_at": 3}
        a = AB.ass({"units": words}, str(tmp_path / f"{name}.ass"), pl, 1080, 1920); out = str(tmp_path / f"{name}.mp4")
        caps = [ln.split(",,", 1)[1].split(",,", 1)[1] for ln in open(a, encoding="utf-8").read().splitlines() if ",Cap," in ln and ln.startswith("Dialogue:")]
        times = [ln.split(",")[1:3] for ln in open(a, encoding="utf-8").read().splitlines() if ",Cap," in ln and ln.startswith("Dialogue:")]
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x4a5a6a:s=1080x1920:d=3:r=10", "-vf", f"ass={AB._q(a)}:fontsdir={AB._q(AB.fonts_dir())}",
                        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv444p", out], check=True, timeout=300)
        return caps, times, pl, out
    old, t_old, p_old, f_old = made("FALSE", "off"); new, t_new, p_new, f_new = made("TRUE", "on")
    strip = lambda cs: [re.sub(r"\{\\1c[^}]*\}", "", c) for c in cs]
    assert strip(new) == old and t_new == t_old and p_new["type"]["sizes"] == p_old["type"]["sizes"] and any(len(re.sub(r"[{][^}]*[}]", "", c).split()) > 1 for c in old), (new, old)      # same events, words, sizes, timing
    acc = np.array([int(AB.lit_colour()[x:x + 2], 16) for x in (6, 4, 2)])                              # (r, g, b) of &HBBGGRR&
    def amber(path, t):
        fr = AB._frame(path, t, 1080, 1920)[int(1920 * 0.55):].astype(int)                                 # the captions' half
        return max(int((np.abs(fr - c).max(axis=2) < 40).sum()) for c in (acc, acc[::-1]))           # in either channel order
    assert amber(f_new, 0.5) > 30 and amber(f_old, 0.5) == 0, (amber(f_new, 0.5), amber(f_old, 0.5))      # BATH is being spoken at 0.5 s: lit
    tr_old = AB.type_report(f_old, p_old, words); tr_new = AB.type_report(f_new, p_new, words)
    assert abs(tr_new["cap_pct"] - tr_old["cap_pct"]) <= 0.3 and not [x for x in tr_new["problems"] if "captions" in x], (tr_old, tr_new)      # the caption check stays whole


# ------------------------------------------------------------------ S1: the channel's name mark on a scenes Short; S1b: the cover's mark reads the same name
def test_s1_the_name_mark_shows_at_its_moments_above_the_labels_and_nothing_else_moves(tmp_path, setting):
    import copy
    import subprocess
    import numpy as np
    from tests.test_third_t10 import C_PLAN, _unit
    assert (core.DEFAULTS["SHORT_NAME_MARK_ON"][0], core.DEFAULTS["SHORT_NAME_MARK_OPACITY"][0]) == ("TRUE", "0.5")
    setting("SHORT_TITLE_KEPT_ON", "FALSE")      # the kept title line shares that place, and in the film's own font (there since 27 Dec 2026) it leaves the mark no room (type: mark_none): here the mark alone is held
    setting("CHANNEL_NAME", "Moon Court Tales");      # a made-up name of the same length (the package scan keeps his channel's own name out of the tests)
    words = [_unit("Your garden is growing now.", 0.0), _unit("It cracks your path.", 4.0), _unit("You run.", 10.0)]
    def made(on, name):
        setting("SHORT_NAME_MARK_ON", on); pl = copy.deepcopy(C_PLAN)
        a = AB.ass({"units": words}, str(tmp_path / f"{name}.ass"), pl, 1080, 1920); out = str(tmp_path / f"{name}.mkv")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x4a5a6a:s=1080x1920:d=12:r=2", "-vf", f"ass={AB._q(a)}:fontsdir={AB._q(AB.fonts_dir())}",
                        "-c:v", "ffv1", out], check=True, timeout=300)
        return open(a, encoding="utf-8").read().splitlines(), pl, out
    l_off, p_off, f_off = made("FALSE", "off"); l_on, p_on, f_on = made("TRUE", "on")
    mark = [ln for ln in l_on if ln.startswith("Dialogue:") and ",Mark," in ln]
    assert [ln for ln in l_on if ",Mark," not in ln and not ln.startswith("Style: Mark,")] == l_off and len(l_on) == len(l_off) + len(mark) + 1      # same events, timings, styles
    assert [ln.split(",")[1:3] for ln in mark] == [["0:00:03.00", "0:00:07.00"], ["0:00:09.00", "0:00:12.00"]] and all("MOON COURT TALES" in ln and r"\alpha&H80&" in ln for ln in mark), mark
    assert {k: v for k, v in p_on["type"].items() if not k.startswith("mark_")} == p_off["type"] and AB.mark_spans(5.0) == [(3.0, 5.0)] and AB.mark_spans(3.2) == []
    y0, y1 = (int(1920 * v) for v in p_on["type"]["mark_band"]); assert 0.02 * 1920 <= y0 < y1 <= 0.08 * 1920, (y0, y1)      # the top line's place, above every label (whose capitals start lower in the film's own font)
    for t in (0.0, 1.0, 2.0, 5.0, 8.0, 10.5):                                                                         # whole frames (2 a second, lossless)
        a8 = AB._frame(f_off, t, 1080, 1920); a_, b_ = a8.astype(int), AB._frame(f_on, t, 1080, 1920).astype(int)
        assert not np.abs(np.delete(b_ - a_, np.s_[y0:y1], axis=0)).any(), t                                        # outside its band nothing moves, ever
        lit = int((b_[y0:y1].mean(axis=2) - a_[y0:y1].mean(axis=2) > 30).sum())
        assert (lit > 200) == (t in (5.0, 10.5)), (t, lit)                                                           # its moments only (the opening words had its place to 3 s)
        if t in (5.0, 10.5): assert AB.text_height(a8, y0, y1) == 0, t                                               # and no other words there while it shows
    r_off, r_on = AB.type_report(f_off, p_off, words), AB.type_report(f_on, p_on, words)
    assert all(r_on.get(k) == r_off.get(k) for k in ("top_pct", "cap_pct", "stamp_pct", "badge_pct")) and r_on["problems"] == r_off["problems"], (r_off, r_on)      # the type checks read the same


def test_s1b_the_covers_brand_mark_is_the_channels_own_name(setting, monkeypatch):
    from PIL import Image, ImageDraw
    from whatifs import art as ART
    said = []; real = ImageDraw.ImageDraw.text
    monkeypatch.setattr(ImageDraw.ImageDraw, "text", lambda self, xy, text, *a, **k: said.append(text) or real(self, xy, text, *a, **k))
    setting("CHANNEL_NAME", "Other Show"); ART._brand(Image.new("RGB", (1080, 1920))); ART._brand(Image.new("RGB", (1920, 1080)))
    assert said == ["OTHER SHOW", "OTHER SHOW"] and "REALITY ENGINE" not in open(ART.__file__, encoding="utf-8").read(), said


# ------------------------------------------------------------------ V1: the month's ElevenLabs stop USD 10; a Sheet still at the old 6 moves once
def test_v1_the_months_elevenlabs_stop_is_usd_10_and_a_sheet_still_at_6_moves_once(setting):
    from whatifs import eleven as EL, manage as M
    assert core.DEFAULTS["ELEVEN_MONTH_USD"][0] == "10" and ("ELEVEN_MONTH_USD", ("6", "6.0")) in M.UPDATE1_FLIPS and core.DEFAULTS["ELEVEN_SOUND_USD_MONTH"][0] == "1.5"
    setting("UPDATE1_DONE", ""); setting("ELEVEN_MONTH_USD", "6"); M.update1_move(core.store()); assert core.S("ELEVEN_MONTH_USD") == "10"
    setting("UPDATE1_DONE", ""); setting("ELEVEN_MONTH_USD", "8"); M.update1_move(core.store()); assert core.S("ELEVEN_MONTH_USD") == "8"       # a value he typed stays
    setting("ELEVEN_MONTH_USD", "10"); assert EL.door(0.5, "voice", spent=9.4)[0] and not EL.door(0.7, "voice", spent=9.4)[0]           # the stop reads 10


# ------------------------------------------------------------------ F1L: a Short's first picture carries its own light words, last, after the style lock
def test_f1l_a_shorts_first_picture_carries_its_light_words_last_and_nothing_else_changes(setting, monkeypatch):
    import inspect
    from whatifs import media as MD
    words = core.DEFAULTS["SHORT_FIRST_LIGHT"][0]; assert words.startswith("clear bright light on the subject") and SH._f1l() == {"tail": words}
    sent = []
    monkeypatch.setattr(MD, "FAKE", False); monkeypatch.setattr(MD, "fal_allowed", lambda: True); monkeypatch.setattr(MD, "cost", lambda *a, **k: None)
    monkeypatch.setattr(MD, "fal_run", lambda m, args, **k: (sent.append(args["prompt"]), {"images": [{"url": "u"}]})[1]); monkeypatch.setattr(MD, "_paid_dl", lambda url, path: None)
    setting("MODEL_STEWARD_ON", "FALSE")
    MD.still("a red barn in a wide field", "f0.png", "SHF1L", seed="SHF1L|0", w=720, h=1280, **SH._f1l())
    MD.still("a red barn in a wide field", "f0.png", "SHF1L", seed="SHF1L|0", w=720, h=1280)
    lock = str(core.S("STYLE_LOCK")).strip()
    assert sent[0] == sent[1].rstrip(". ") + ". " + words and lock in sent[1] and sent[0].index(lock) < sent[0].index(words), sent      # last, after the lock; without it: as before
    setting("SHORT_FIRST_LIGHT", ""); assert SH._f1l() == {}                                                                     # empty: nothing is passed, the call as before
    src = inspect.getsource(SH.make)
    assert src.count("_f1l()") == 2 and '**({} if s["i"] else _f1l())' in src and 'seed=f"{ep}|0|light", w=sw, h=sh, **_f1l())' in src      # the first picture and its one remake only


# ------------------------------------------------------------------ the desk's ruling (13 Dec): a hook call never costs a video its tools
def test_hook_calls_never_make_a_tool_yield_four_long_and_twelve_shorts_fit_the_shipped_cap(monkeypatch, tmp_path):
    import datetime as dt
    from whatifs import manage as M, governor as G, eleven as EL, costguard as CG
    from whatifs.org import palace as PAL
    when = dt.datetime(2026, 12, 1, 6, 0, tzinfo=dt.timezone.utc)                                        # the 1st: the whole month ahead (Duet 21B's reading)
    seed_was = dict(PAL._SEED)                                                                             # the Palace seed cache, given back as found: read on the 1 Dec clock its problems would outlive this test
    monkeypatch.setattr(core, "_to_clock", lambda: when, raising=False); was = core.now_utc.__code__
    core.now_utc.__code__ = (lambda: _to_clock()).__code__                                                 # noqa: F821 - resolved in core's globals (as test_partb_to's clock)
    try:
        core._store = core.LocalStore(str(tmp_path / "shipped.json")); core._store.ensure_tabs(); core._settings_cache = None
        from whatifs import publicdoor as PD
        monkeypatch.setattr(PD, "JUDGED_KINDS", ("short", "long"), raising=False)                              # P1 (governor.long_kept): a month in which long videos may start
        M.setup(); monkeypatch.setattr(EL, "picked", lambda *a, **k: True); G._YMEMO.clear()            # a new Sheet as shipped (H2 and LH on), the new voice picked
        y, f = G.yields(when), G.month_fit(4, 12, now=when); L = {ln["key"]: ln for ln in CG.lines("long")}
        # MOVED BY JOB 34 Z6 (E4: a dollar is Rs 117; this test pinned that the plan fits the shipped cap at Rs 99): no tool yields at the shipped cap, as
        # before; the plan does not fit there now, and the fit is his Rs 20,000 tap's - after it 4 long videos and 12 Shorts fit. No limit is raised by code.
        assert core.S("SHORT_HOOK_SCORE_ON") == "TRUE" and y["off"] == frozenset() and not f["fits"] and core.S("USD_INR", float) == 117.0, (y, f)      # no tool yields
        import json
        from whatifs import allin as AI, notify as NT
        AI.card(when); row = next(r for r in core.store().rows("Owner_Actions") if r.get("kind") == "budget_all" and r.get("status") in ("OPEN", "QUEUED"))
        out = NT.answer(row["id"], json.loads(row["buttons"])[0][1], who="dash"); assert not out.startswith(NT.UNDONE), out          # his tap, made as a tap is made
        G._YMEMO.clear(); y, f = G.yields(when), G.month_fit(4, 12, now=when)
        assert y["off"] == frozenset() and f["fits"] and f["free_inr"] >= 0, (y, f)                           # no tool yields, the plan fits
        assert L["hook_lab"]["n"] == 1 and L["voice"]["inr"] > 100 and L["voice"]["item"] == "eleven_tts", (L["hook_lab"], L["voice"])      # one round; the long voice is ElevenLabs'
        S = {ln["key"]: ln for ln in CG.lines("short", fmt="A")}; assert S["short_hook_score"]["n"] == 1 and "short_hook_rewrite" not in S, S["short_hook_score"]
    finally: core.now_utc.__code__ = was; G._YMEMO.clear(); PAL._SEED.clear(); PAL._SEED.update(seed_was)


def test_shipped_a_shorts_first_line_is_scored_once_and_never_rewritten(setting, monkeypatch):
    from whatifs import shorthook as SHH
    from tests.test_update2_h2 import _sc
    assert core.DEFAULTS["SHORT_HOOK_TRIES"][0] == "0" and core.DEFAULTS["HOOK_TRIES"][0] == "1"          # the desk's ruling: rewrites and rounds wait on his word
    setting("SHORT_HOOK_SCORE_ON", "TRUE"); setting("SHORT_HOOK_TRIES", core.DEFAULTS["SHORT_HOOK_TRIES"][0])
    monkeypatch.setattr(SHH, "score", lambda sc, ep: 3.0)                                                   # far under the bar
    monkeypatch.setattr(SHH, "rewrite", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no paid rewrite while SHORT_HOOK_TRIES is 0")))
    rec = {}; out = SHH.before_spend(_sc(), "A", "SHF0", [], rec)
    assert rec == {"hook_score": 3.0, "hook_tries": 0} and out == _sc(), rec                                # scored once, recorded, the Short goes on as written


def test_r1_a_failed_hand_over_made_more_than_card_old_days_ago_is_never_handed_again(monkeypatch, setting):
    import datetime as dt
    from tests.test_v12_owner import _short8, _sp_row, _cards8
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912121001")
    assert core.DEFAULTS["CARD_OLD_DAYS"][0] == "14"
    old = core.iso(core.now_utc() - dt.timedelta(days=30)); young = core.iso(core.now_utc() - dt.timedelta(days=2))
    core.store().update("Specials", "id", sid, {"status": SH.HANDOVER_FAILED, "checks": "pass", "made": old, "ts": old, "file": "drive:fO1", "script": "You wake up at noon."})
    for _ in range(3): SP.ready_sweep()                                                                         # three ticks after his Resume
    row = _sp_row(sid)
    assert row["status"] == SH.HANDOVER_OLD and not _cards8(sid) and posted == [], (row["status"], _cards8(sid), posted)   # no card whose silence posts it, no Publishing
    assert row["made"] == old and row["file"] == "drive:fO1" and row["checks"] == "pass", row                             # kept as it is: nothing deleted
    sid2 = "SH209912121002"
    core.store().append("Specials", [{"ts": young, "id": sid2, "kind": "short", "title": "t2", "status": SH.HANDOVER_FAILED, "checks": "pass", "made": young, "file": "drive:fY1", "script": "You wake up at noon."}])
    SP.ready_sweep(); row = _sp_row(sid2)
    assert row["status"] == "AWAITING_APPROVAL" and len([x for x in _cards8(sid2) if x["kind"] == "special_ready"]) == 1, (row["status"], _cards8(sid2))   # handed again, as before


def test_r3_a_views_read_that_did_not_return_an_id_writes_nothing_and_is_read_at_the_next_tick(monkeypatch, setting):
    import datetime as dt
    from whatifs import breakout as BRK, publish as PUB, notify as NT
    monkeypatch.setattr(PUB, "email", lambda *a, **k: True); monkeypatch.setattr(NT, "in_quiet_hours", lambda now=None: False)
    now = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.timezone.utc); pub = (now - dt.timedelta(hours=49)).strftime("%Y-%m-%dT%H:%M:%SZ")
    st = core.store(); st.append("Episodes", [{"episode_id": "E9", "yt_id": "cold9", "slot_et": pub, "status": "LIVE"}])
    monkeypatch.setattr(BRK, "_views", lambda ids: {})                                          # YouTube refused the read (quota, 403)
    BRK.monitor(now)
    assert not [r for r in st.rows("Monitor48") if r.get("yt_id") == "cold9" and str(r.get("v48") or "") != ""], st.rows("Monitor48")      # never a 0
    monkeypatch.setattr(BRK, "_views", lambda ids: {i: 420 for i in ids}); BRK.monitor(now)     # the next tick reads it
    assert [int(float(r["v48"])) for r in st.rows("Monitor48") if r.get("yt_id") == "cold9"] == [420], st.rows("Monitor48")


def test_r12_an_unmeasured_loudness_is_said_plainly_never_none_lufs(tmp_path, setting, monkeypatch):
    from tests.test_update_sound import winners, made_a
    from whatifs import contract as CON, shortab as AB
    winners(setting); sc, v, pl, m, wd = made_a(tmp_path, setting, ep="SHR12")
    ctx = {"ep": "SHR12", "short": {"script": sc, "format": "A"}, "short_file": {"path": m["path"], "units": v["timeline"]["units"], "plan": pl}}
    monkeypatch.setattr(AB, "loudness", lambda path: (None, None))                                   # the loudness could not be read
    r = CON.p_short_sound(ctx); assert r[0] == CON.PASS and "loudness was not measured (recorded, no hold)" in r[1] and "None" not in r[1], r


def test_r11_a_refused_own_comment_is_tried_three_times_at_most_and_each_comment_is_saved_at_once(monkeypatch, setting):
    import datetime as dt, json
    from tests.test_update_comment import plant, NOW
    from whatifs import ladder as LAD, publish as PUB
    plant(monkeypatch, setting, {"id": "S8", "premise": "What if snow were hot", "yt_id": "Y8", "posted": core.iso(NOW - dt.timedelta(hours=2))},
          {"id": "S9", "premise": "What if ice sank", "yt_id": "Y9", "posted": core.iso(NOW - dt.timedelta(hours=3))})
    tries = []
    monkeypatch.setattr(PUB, "yt_comment", lambda vid, text: tries.append(vid) and None)
    for h in range(5): LAD.own_comment(NOW + dt.timedelta(minutes=30 * h))                           # five ticks, YouTube refuses every insert
    assert tries.count("Y8") == 3 and tries.count("Y9") == 3 and LAD.own_done() == set(), tries          # three tries a Short, then none
    calls = []
    def once(vid, text):
        calls.append(vid)
        if len(calls) > 1: raise RuntimeError("the job was cut")
        return "C" + vid
    assert len(json.loads(core.S("OWN_COMMENT_STATE"))) == 2; core.set_setting("OWN_COMMENT_STATE", "[]")                     # a new month of tries
    monkeypatch.setattr(PUB, "yt_comment", once)
    try: LAD.own_comment(NOW)
    except RuntimeError: pass
    first = {"Y8": "S8", "Y9": "S9"}[calls[0]]
    assert len(calls) == 2 and LAD.own_done() == {first}, (calls, core.S("OWN_COMMENT_STATE"))          # saved before the next row raised: never posted twice


def test_r1_the_age_of_a_failed_hand_over_is_read_with_fractional_seconds_too(monkeypatch, setting):
    import datetime as dt
    from tests.test_v12_owner import _short8, _sp_row, _cards8
    setting("SHORT_EYE_ON", "TRUE"); SH, SP, sid, posted = _short8(monkeypatch, setting, sid="SH209912121004")
    old = (core.now_utc() - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%S.%fZ")                     # a time with fractions (Duet 21E R12)
    core.store().update("Specials", "id", sid, {"status": SH.HANDOVER_FAILED, "checks": "pass", "made": old, "ts": old, "file": "drive:fO4", "script": "You wake up at noon."})
    SP.ready_sweep(); assert _sp_row(sid)["status"] == SH.HANDOVER_OLD and not _cards8(sid) and posted == [], (_sp_row(sid)["status"], _cards8(sid))
