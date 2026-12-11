"""K12 (Fable desk e60af892, 11 Dec 2026; the owner's item 624: "magnificent matching voices") - the voice of a Short: every line directed by code
from what its script carries (V1), the direction kept through the levelling (V2), the format's own prebuilt voice spoken as one take (V3), Google's
Pro voice model only on his tap and falling back by itself (V4). The voice trial's card (V5) is proven in tests/test_job4b_face.py. All on the fake
voice (WI_FAKE): nothing is paid, no sample of a real voice is made."""
import json, os
import numpy as np
import pytest
from whatifs import core, formats as FMT, shorts2 as SH, fakes as FK, tts_gemini as TG, shortvoice as SV, voice as VO, costguard as CG


def script(fmt="A", premise="What if the Moon left tonight?"):
    return json.loads(FK.fake_reply("short_script", f"PREMISE: {premise}\nSHORT FORMAT: {fmt}\n"))


@pytest.fixture
def bodies(monkeypatch, setting):
    """Every request body the fake voice answers (the turns, their styles, the voice and the model), the audio cache off."""
    setting("TTS_CACHE_ON", "FALSE"); seen = []; real = TG._fake_reply
    monkeypatch.setattr(TG, "_fake_reply", lambda body: seen.append(json.loads(json.dumps(body))) or real(body))
    return seen


def turns(body): return [(c["text"], (c.get("annotations") or [{}])[0].get("style", "")) for c in body["input"][0]["content"]]


def voice_of(sc, ep, tmp_path):
    wd = str(tmp_path / ep); os.makedirs(wd, exist_ok=True); return SH.voice(sc, ep, wd)


# ------------------------------------------------------------------ V1: every line directed, by code, in the same one request
def test_v1_every_line_of_a_format_a_short_is_directed_from_its_clock_in_one_request(tmp_path, bodies):
    sc = script("A"); lines = [l for l in FMT.short_lines(sc) if l]
    with FMT.short_using("A"): v = voice_of(sc, "SHK1A", tmp_path)
    assert len(bodies) == 1, len(bodies)                                                     # no new paid call: the direction rides in the one take
    ts = turns(bodies[0]); styles = [s for _t, s in ts]; units = v["timeline"]["units"]
    assert len(ts) == len(units) and all(styles) and len(set(styles)) >= 4, styles           # every line carries how it is said, and it changes
    assert styles[0].startswith("sudden and gripping") and "quick" in styles[0], styles[0]  # the hook hits
    assert "left hanging" in styles[-1] and ("whisper" in styles[-1] or "softly" in styles[-1]) and ts[-1][0].startswith("<breath>"), ts[-1]      # the last line hangs
    mid = [s.split(",")[0] for s in styles[1:-1]]
    first = {k: next((i for i, s in enumerate(mid) if s.startswith(k)), None) for k in ("calm and curious", "alarm rising", "awed")}
    assert None not in first.values() and first["calm and curious"] < first["alarm rising"] < first["awed"], (first, mid)      # calm -> alarm -> awe as the clock climbs
    assert all(s.endswith("(an urgent, close storyteller)") for s in styles), styles[0]     # the format's base style after every direction
    assert [u["text"] for u in units] == [u.text for u in VO.parse_script(FMT.short_text(sc))]      # captions keep the words as written
    assert all(u.get("direction") for u in units) and units[0]["pause_after"] >= SV.PAUSE_AFTER_HOOK and units[-1]["pause_before"] >= SV.PAUSE_BEFORE_LAST
    assert units[0]["pause_before"] == 0.0 and units[0]["start"] < 0.5                       # nothing is put before the hook (its 3-second limit)


def test_v1_format_b_tightens_with_its_bar_and_warns_on_the_wrong_way(tmp_path, bodies):
    sc = script("B"); roles = [b.get("role") for b in sc["beats"] if str(b.get("line") or "").strip()]
    with FMT.short_using("B"): voice_of(sc, "SHK1B", tmp_path)
    styles = [s for _t, s in turns(bodies[0])]; assert len(styles) == len(roles), (len(styles), roles)
    feel = [s.split(",")[0] for s in styles]
    hours = [f for f, r in zip(feel, roles) if r == "hour"]
    assert hours[0] == "calm and steady" and hours[-1] == "tense" and "tighter and firmer" in hours, hours      # the bar's level drives the tension
    assert feel[roles.index("wrong")] == "a warning edge" and feel[roles.index("right")] == "relieved", feel
    assert all(s.endswith("(a calm guide whose voice tightens)") for s in styles), styles[0]


def test_v1_punctuation_the_stress_word_and_an_old_script_without_anything_new():
    d = SV.plan(["A wall of water stands in your kitchen.", "Can you hear it?", "It breaks now!", "And then the whole sea...", "Gone."], "")
    assert "a real question" in d[1]["feel"] and d[2]["loud"] == min(2, 1 + 1) and "trailing off" in d[3]["feel"], d
    d = SV.plan(["The Moon is on your table.", "Every glass in the house shakes.", "Your table sinks..."], "A", subject="the Moon", verdict="table sinks")
    assert d[0]["stress"] == "Moon" and d[2]["stress"] == "table", d
    u = VO.Unit(text="The Moon is on your table.", direction="x", stress="Moon")
    assert TG.spoken_text(u) == "The MOON is on your table." and TG.style_for(u, "calm guide") == "x (calm guide)"      # capitals in the request only
    old = VO.Unit(text="Plain line.", tag="calm"); assert TG.style_for(old, "warm") == "calm, unhurried (warm)" and TG.spoken_text(old) == "Plain line."      # a long video's line: as before
    us = VO.parse_script("[DIRECTOR] One. Two.\n[DIRECTOR] Three.")
    assert SV.apply(us, SV.plan(["One.", "Two."], "A"), [1, 1]) is us and not any(x.direction for x in us)      # a count that does not match: nothing directed, nothing wrong
    sc = {"beats": [{"line": "A ring falls past your face."}, {"line": "The air starts to whistle."}, {"line": "Where does it stop?"}]}      # no role, label, subject or verdict
    us = SV.hook(sc)(VO.parse_script(FMT.short_text(sc))); assert all(x.direction for x in us) and "a real question" in us[-1].direction
    assert SV.clock_s("0.3 seconds") == 0.3 and SV.clock_s("5 minutes") == 300 and SV.clock_s("6 days") == 6 * 86400 and SV.clock_s("none") is None


# ------------------------------------------------------------------ V2: the direction survives the levelling
def _rms_db(a):
    return 20 * np.log10(max(1e-9, float(np.sqrt(np.mean(np.asarray(a, np.float64) ** 2)))))


def _two_lines(tmp_path, take):
    import soundfile as sf
    def hk(units):
        units[0].direction, units[0].loud = "almost a whisper", -2
        units[1].direction, units[1].loud = "loud, projecting", 2
        return units
    b = VO.Blend("guide", {"af_heart": 1.0}, gvoice="Pulcherrima", gstyle="")
    vo = VO.narrate("[DIRECTOR] The water is up to your knees now and still rising.\n[DIRECTOR] Run for the stairs before the door gives way.",
                    b, str(tmp_path / ("take" if take else "line")), seed="K12V2", speaker_blends={"DIRECTOR": b}, unit_hook=hk, take=take)
    tl = json.load(open(vo.timeline_path)); a, sr = sf.read(vo.wav_path)
    us = tl["units"]; seg = lambda u: a[int((u["start"] + 0.05) * sr): int((u["end"] - 0.05) * sr)]
    return tl, _rms_db(seg(us[1])) - _rms_db(seg(us[0]))


def test_v2_a_directed_whisper_and_shout_keep_their_difference_in_the_made_file_while_the_take_meets_the_level_rule(tmp_path, bodies, setting):
    setting("VOICE_LEVEL_ON", "TRUE")
    tl, diff = _two_lines(tmp_path, take=True)
    assert diff >= 3.0, diff                                                                  # the shout stays louder than the whisper in the made file
    lv = tl["level"]; want = core.S("VOICE_TARGET_RMS_DB", float) - core.S("VOICE_HEADROOM_DB", float)
    assert lv["mode"] == "take" and abs(lv["rms_db"] - want) <= 1.0 and lv["peak_db"] <= core.S("VOICE_PEAK_DBFS", float) + 0.01, lv      # the level rule, on the take
    tl0, diff0 = _two_lines(tmp_path, take=False)                                            # today's way: every line to one loudness - the difference is gone
    assert abs(diff0) < 1.5 and "level" not in tl0, diff0


# ------------------------------------------------------------------ V3: the format's own voice, one take; his pick wins; long videos keep theirs
def test_v3_the_guide_is_the_formats_prebuilt_voice_in_one_take_his_pick_wins_and_an_empty_cell_is_the_old_voice(tmp_path, bodies, setting):
    sc = script("A")
    with FMT.short_using("A"): v = voice_of(sc, "SHK3A", tmp_path)
    sp = bodies[-1]["generation_config"]["speech_config"]
    assert sp == [{"voice": "Pulcherrima"}] and len(bodies) == 1 and v["timeline"]["tts_stats"]["line_by_line"] == 0, (sp, v["timeline"]["tts_stats"])
    with FMT.short_using("B"): voice_of(script("B"), "SHK3B", tmp_path)
    assert bodies[-1]["generation_config"]["speech_config"] == [{"voice": "Schedar"}]
    setting("SHORT_GUIDE_VOICE", "Sadachbia|lively and quick")
    with FMT.short_using("A"): voice_of(sc, "SHK3C", tmp_path)
    assert bodies[-1]["generation_config"]["speech_config"] == [{"voice": "Sadachbia"}] and turns(bodies[-1])[0][1].endswith("(lively and quick)")      # his pick wins
    setting("SHORT_GUIDE_VOICE", ""); setting("SHORT_VOICE_A", "")
    with FMT.short_using("A"): voice_of(sc, "SHK3D", tmp_path)
    assert bodies[-1]["generation_config"]["speech_config"] == [{"voice": "Gacrux"}]       # an empty cell: the guide's own voice, as before (the rehearsal's)


def test_v3_a_take_with_short_pauses_is_split_loosely_before_any_line_is_voiced_alone():
    sr = TG.SR; tone = lambda s: (0.25 * np.sin(2 * np.pi * 140 * np.arange(int(s * sr)) / sr)).astype(np.float32)
    gap = np.zeros(int(0.09 * sr), np.float32)
    a = np.concatenate([tone(0.6), gap, tone(2.4), gap, tone(0.7)])                          # short pauses, a line much longer than its words say
    assert TG.split_turns(a, [10, 10, 10]) is None                                           # the strict split refuses: today that line goes line by line
    segs = TG.split_turns(a, [10, 10, 10], loose=True); assert segs and len(segs) == 3, segs
    assert abs(segs[0][1] - 0.645) < 0.08 and abs(segs[1][1] - 3.135) < 0.08, segs


def test_v3_long_videos_are_not_directed_not_levelled_whole_and_never_on_the_pro_model(tmp_path, bodies, setting):
    setting("SHORT_VOICE_PRO_ON", "TRUE")
    b = VO.Blend("director", {"af_heart": 1.0}, gvoice="Charon", gstyle="warm"); s = VO.Blend("skeptic", {"am_puck": 1.0}, gvoice="Puck", gstyle="")
    vo = VO.narrate("[DIRECTOR] [calm] The ocean is gone.\n[SKEPTIC] Wait, all of it?", b, str(tmp_path / "ep"), seed="EP209912110900",
                    speaker_blends={"DIRECTOR": b, "SKEPTIC": s})
    tl = json.load(open(vo.timeline_path))
    assert bodies[-1]["model"] == "fake-tts" and "level" not in tl and not any("direction" in u for u in tl["units"])
    assert turns(bodies[-1])[0][1] == "calm, unhurried (warm)"                               # the cast's own style, as before


# ------------------------------------------------------------------ V4: the Pro voice model is his tap, and falls back by itself
def test_v4_the_pro_voice_model_only_on_his_tap_priced_on_its_cells_and_today_s_model_when_withdrawn(tmp_path, bodies, setting, monkeypatch):
    sc = script("A")
    with FMT.short_using("A"): voice_of(sc, "SHK4A", tmp_path)
    assert bodies[-1]["model"] == "fake-tts" and TG.pro_model() is None                      # default: today's model
    assert CG.voice_inr(45, short=True) == pytest.approx(CG.voice_inr(45))
    setting("SHORT_VOICE_PRO_ON", "TRUE"); TG._PRO.clear()
    with FMT.short_using("A"): v = voice_of(sc, "SHK4B", tmp_path)
    assert bodies[-1]["model"] == "fake-tts-pro" and v["timeline"]["tts_stats"]["model"] == "fake-tts-pro"
    assert TG.price_out("fake-tts-pro") == core.S("PRICE_GEM_TTS_PRO_OUT", float) and TG.price_in(TG.find_pro()) == core.S("PRICE_GEM_TTS_PRO_IN", float)      # the join: the Pro id from the model list (plan_guard: no model name typed in code)
    assert CG.voice_inr(45, short=True) == pytest.approx(TG.est_inr(45, "pro-tts") * (1 + core.S("TTS_RETAKES", int))) and CG.voice_inr(45, short=True) > CG.voice_inr(45)      # the Short's estimate follows his tap
    assert CG.voice_inr(45) == pytest.approx(TG.est_inr(45) * (1 + core.S("TTS_RETAKES", int)))      # a long video's voice never does
    monkeypatch.setitem(TG._PRO, "id", "fake-tts-pro-withdrawn"); n = len(bodies)
    with FMT.short_using("A"): v = voice_of(sc, "SHK4C", tmp_path)                            # Google withdrew the preview: 'not found'
    assert [b["model"] for b in bodies[n:]] == ["fake-tts-pro-withdrawn", "fake-tts"] and v["timeline"]["tts_stats"]["model"] == "fallback:fake-tts"
    assert v["timeline"]["engine"] == "gemini" and v["seconds"] > 0                         # the Short is still voiced, by today's model, by itself
    monkeypatch.setitem(TG._PRO, "id", None); assert TG.pro_model() is None                  # not in the list any more: today's model
    TG._PRO.clear()
