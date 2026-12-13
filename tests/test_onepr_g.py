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
    assert core.DEFAULTS["SHORT_GAP_MAX_S"][0] == "0.25"
    def gaps(cap, sub):
        setting("SHORT_GAP_MAX_S", cap); wd = str(tmp_path / sub); os.makedirs(wd)
        u = SH.voice(film(), "SHQ2", wd)["timeline"]["units"]
        return [round(float(b["start"]) - float(a["end"]), 3) for a, b in zip(u, u[1:])]
    old, new = gaps("0", "a"), gaps("0.25", "b")
    assert len(old) == len(new) >= 2 and max(old) > 0.3 and max(new) <= 0.25 + 0.02, (old, new)       # the beat before the last line was 0.35 s and more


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
