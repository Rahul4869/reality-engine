"""The TV join (builder TV, 12 Dec 2026): the new voice and sound tools on a bad day - a slow or failing voice service, a resumed job, a fall-back
voice. A test whose comment names 8015d81 was red there (the comment says how) and is green after the mend it names; TV1 d, TV1 g, TV5, TV3 b
and the money door's refusal guard what was verified true on 8015d81 (green there too). Offline only (WI_FAKE): FAL_KEY is a dummy, nothing is bought.
TV1 b the money door once a narration; TV1 c a two-speaker film's requests counted and bounded; Duet job 11 T-2 a slow service (the queue cut, one
wait, the month's stop untouched), T-4 / the desk's ruling (C) a month line that counts the stand-by's videos, T-5 the month closed after its note;
REVIEW1 line 27 a take that drops a line; line 28 the fall-back voice; Duet job 10 S-1 a billed clip sound never bought again; TOOLS-S list a."""
import json, os, re, types
import numpy as np
import pytest
from whatifs import core, formats as FMT, eleven as EL, voice as VO, tts_gemini as TG, notify as NT, governor as G, media as MD, clipsound as CS
from whatifs import shortab as AB
from tests.test_tools_v_eleven import script, voice_of, tts, rows, LONG, long_blends, SOUNDS, DUMMY
from tests.test_tools_clip_sound import _clip, _live_fal, _rows as _clip_rows, _on


@pytest.fixture
def fal(monkeypatch, setting):
    """FAL_KEY present (a dummy), the voice cache off, every request answered by the stand-in of fal: [(model id, arguments)]."""
    monkeypatch.setenv("FAL_KEY", DUMMY); setting("TTS_CACHE_ON", "FALSE"); seen = []; real = EL._fake
    setting("BUDGET_FLOOR_INR", "20000"); setting("BUDGET_CEILING_INR", "20000")      # JOINB (TV x M): the month's money pays every new tool, as tests/test_tools_v_eleven.py's fal (below its need a tool yields: M's governor.tool_on) - set at the join
    monkeypatch.setattr(EL, "_fake", lambda mid, args: seen.append((mid, dict(args))) or real(mid, args))
    return seen


@pytest.fixture(autouse=True)
def own_cache(monkeypatch, tmp_path):
    d = str(tmp_path / "_clip_sound"); os.makedirs(d, exist_ok=True); monkeypatch.setattr(CS, "_cache_dir", lambda: d)


def _tl(r): return json.load(open(r.timeline_path, encoding="utf-8"))


def film(ep, tmp_path):
    """A long video's narration - the only film Google's stand-by still speaks (item 874: a Short is spoken by its own voice or not at all)."""
    d, sb = long_blends(); return {"timeline": _tl(VO.narrate(LONG, d, str(tmp_path / ep), seed=ep, speaker_blends=sb))}


def _owner(kind): return [r for r in core.store().rows("Owner_Actions") if r.get("kind") == kind]


# ------------------------------------------------------------------ TV1 b: the money door once a narration (one read of the month's money)
def test_tv1b_the_money_door_is_asked_once_a_narration_not_once_a_request(tmp_path, fal, setting, monkeypatch):
    setting("ELEVEN_CHUNK_CHARS", "500"); d, sb = long_blends(); n = {"month": 0, "fal": 0}
    real_m, real_f = EL.month_usd, G.fal_allowed
    monkeypatch.setattr(EL, "month_usd", lambda prefix="eleven_": n.__setitem__("month", n["month"] + 1) or real_m(prefix))
    monkeypatch.setattr(G, "fal_allowed", lambda: n.__setitem__("fal", n["fal"] + 1) or real_f())
    tl = _tl(VO.narrate(LONG, d, str(tmp_path / "v"), seed="EPTV1B", speaker_blends=sb))
    assert tl["engine"] == "eleven" and len(tts(fal)) >= 5, len(tts(fal))
    assert n == {"month": 1, "fal": 1}, n                                                    # 8015d81: one read a request (measured: month 8, fal 7)


# ------------------------------------------------------------------ TV1 c: a two-speaker film - its requests counted (each speaker's run) and bounded
def test_tv1c_a_two_speaker_films_requests_are_counted_and_bounded(tmp_path, fal, setting, monkeypatch):
    d, sb = long_blends()
    units = VO._director_units(VO.parse_script(LONG), sb); runs = 1 + sum(1 for a, b in zip(units, units[1:]) if a.speaker != b.speaker)
    tl = _tl(VO.narrate(LONG, d, str(tmp_path / "v"), seed="EPTV1C", speaker_blends=sb))
    st = tl["tts_stats"]; print("TV1c LONG:", len(units), "lines,", runs, "speaker runs ->", st["requests"], "requests, bound", st.get("request_cap"))
    assert st["requests"] == runs == st["chunks"] and st["request_cap"] == st["chunks"] + len(tl["units"]) + core.S("ELEVEN_MAX_RETRIES", int)
    sent = []
    def busy(mid, args): sent.append(mid); raise RuntimeError("fal result 500: busy (fake)")
    monkeypatch.setattr(EL, "_fake", busy); setting("ELEVEN_CHUNK_CHARS", "500")
    tl = _tl(VO.narrate(LONG, d, str(tmp_path / "v2"), seed="EPTV1C2", speaker_blends=sb))
    assert tl["engine"] == "gemini" and len(sent) == core.S("ELEVEN_MAX_RETRIES", int), len(sent)      # 8015d81: no bound on record (KeyError request_cap)


# ------------------------------------------------------------------ Duet job 11 T-2: a SLOW voice service - one wait a video, nothing more sent, the stop untouched
def test_t2_a_slow_service_costs_one_wait_a_video_and_never_the_months_stop(tmp_path, fal, setting, monkeypatch):
    setting("ELEVEN_CHUNK_CHARS", "500"); d, sb = long_blends(); sent = []
    def slow(mid, args): sent.append(mid); raise MD.FalUnsettled("fal timeout: the job stays in fal's queue and is billed when it finishes (fake)")
    monkeypatch.setattr(EL, "_fake", slow)
    tl = _tl(VO.narrate(LONG, d, str(tmp_path / "v"), seed="EPTV2", speaker_blends=sb))
    assert tl["engine"] == "gemini" and len(sent) == 1, sent                                 # 8015d81: every queued request sent and waited for (measured: 6)
    un = [r for r in rows("eleven_tts") if r.get("basis") == "unsettled"]
    assert len(un) == 1 and EL.month_usd() == 0.0                                            # booked, marked unsettled - and not out of the month's stop
    with FMT.short_using("A"):                                                               # the same job's Short: its bed asks a slow service nothing
        p, kind = AB.music_bed(31.0, [4.0, 9.5, 15.0], "SHTV2", str(tmp_path / "b.wav"), sounds=SOUNDS)
    assert len(sent) == 1 and not rows("eleven_sound"), (sent, rows("eleven_sound"))       # the code-made bed: no sound request sent, none booked


# ------------------------------------------------------------------ Duet job 11 T-5: after the stop's note the month is closed, as the note says
def test_t5_after_the_months_note_google_speaks_the_long_videos_until_the_1st_and_never_a_short(tmp_path, fal, setting):
    voice_of(script("A"), "SHTV5X", tmp_path / "x"); short_usd = len(tts(fal)[0][1]["text"]) / 1000 * 0.08
    core.flush_costs(); core.store().replace("Cost_Log", []); fal.clear()
    d, sb = long_blends(); long_usd = sum(len(EL.say(u)) + 1 for u in VO._director_units(VO.parse_script(LONG), sb)) / 1000 * 0.08
    assert long_usd > 1.2 * short_usd, (long_usd, short_usd)
    setting("ELEVEN_MONTH_USD", f"{(short_usd + long_usd) / 2:.5f}")                       # the long video does not fit; a Short would
    assert _tl(VO.narrate(LONG, d, str(tmp_path / "long"), seed="EPTV5", speaker_blends=sb))["engine"] == "gemini" and len(_owner("voice_month")) == 1
    d, sb = long_blends(); tl = _tl(VO.narrate("\n".join(LONG.splitlines()[:2]), d, str(tmp_path / "small"), seed="EPTV5B", speaker_blends=sb))      # this one would fit
    assert tl["engine"] == "gemini" and not tts(fal) and "until the 1st" in tl["engine_note"], tl["engine_note"]      # 8015d81: ElevenLabs spoke it
    assert voice_of(script("A"), "SHTV5B", tmp_path)["timeline"]["engine"] == "eleven"        # MOVED by item 874: the Shorts keep their own voice
    assert len(_owner("voice_month")) == 1


# ------------------------------------------------------------------ T-4 and the desk's ruling (C): the month's ONE line counts the stand-by's videos
def _down(monkeypatch, state):
    real = EL._fake
    monkeypatch.setattr(EL, "_fake", lambda mid, args: (_ for _ in ()).throw(RuntimeError("fal result 503: unavailable (fake)")) if state["down"] and "/tts/" in mid else real(mid, args))


def test_t4_three_videos_on_the_stand_by_are_told_in_one_plain_line_and_only_one(tmp_path, fal, monkeypatch):
    state = {"down": True}; _down(monkeypatch, state)
    for k in range(2): assert film(f"EPTV4{k}", tmp_path)["timeline"]["engine"] == "gemini"
    assert not _owner("voice_month")                                                         # one or two: not yet a month that never worked
    film("EPTV42", tmp_path)
    line, = _owner("voice_month")                                                            # 8015d81: nothing ever reached him
    assert "last 3 videos" in line["text"] and "Google's stand-by voice" in line["text"] and NT.klass("voice_month") == NT.INFORM
    assert not re.search(r"\b(SH|EP)\d|fal|ElevenLabs|key|Cost_Log", line["text"]), line["text"]      # plain words: no id, no service, no cell
    state["down"] = False; assert film("EPTV43", tmp_path)["timeline"]["engine"] == "eleven"
    film("EPTV44", tmp_path); state["down"] = True
    for k in range(5, 8): film(f"EPTV4{k}", tmp_path)
    assert len(_owner("voice_month")) == 1                                                   # ONE line a month


def test_c_the_new_voice_back_after_the_stand_by_is_told_with_how_many_videos_it_voiced(tmp_path, fal, monkeypatch):
    state = {"down": True}; _down(monkeypatch, state)
    film("EPTVC0", tmp_path); assert not _owner("voice_month")
    state["down"] = False; assert film("EPTVC1", tmp_path)["timeline"]["engine"] == "eleven"
    line, = _owner("voice_month")
    assert line["text"].startswith("The new voice is back.") and "spoke 1 of your video " in line["text"], line["text"]
    film("EPTVC2", tmp_path); assert len(_owner("voice_month")) == 1


def test_c_a_refusal_of_the_money_door_is_not_a_failure_of_the_voice(tmp_path, fal, setting):
    setting("ELEVEN_MONTH_USD", "0.001")
    for k in range(3): film(f"EPTVR{k}", tmp_path)
    assert [r["dedupe_key"].split("|")[0] for r in _owner("voice_month")] == ["voice_month"]      # the stop's own note, never "could not be reached"


# ------------------------------------------------------------------ REVIEW1 line 27: a take that drops a line is voiced again line by line
def test_tv4_a_take_that_drops_a_line_is_voiced_again_line_by_line_never_cut_loosely(tmp_path, fal, monkeypatch):
    real = EL._fake; dropped = []
    def drops(mid, args):
        parts = re.split(r"(?<=[.!?])\s+", str(args.get("text") or ""))
        if "/tts/" in mid and len(parts) >= 4 and not dropped:                               # the take: its second line is not said
            dropped.append(parts[1]); args = dict(args, text=" ".join(parts[:1] + parts[2:]))
        return real(mid, args)
    monkeypatch.setattr(EL, "_fake", drops)
    tl = voice_of(script("A"), "SHTV4D", tmp_path)["timeline"]; units = tl["units"]; req = tts(fal)
    assert dropped and tl["engine"] == "eleven" and tl["tts_stats"]["line_by_line"] == 1, (dropped, tl["tts_stats"])
    assert len(req) == 1 + len(units) and tl["align"].get("eleven") == len(units), (len(req), len(units), tl["align"])      # 8015d81: 1 request, cut anyway
    for u in units: assert [w["w"] for w in u["words"]] == TG._clean(u["text"]).split(), u           # every line carries its OWN words
    assert EL.map_units([("x", 0, 1), ("y", 1, 2), ("z", 2, 3)], [["The", "Moon"], ["falls"]]) is None      # as many words, other words: not taken word for word
    assert EL.map_units([("The", 0, .2), ("Moon", .3, .6), ("then", 1.0, 1.3), ("silence", 1.4, 2.0)], [["The", "Moon"], ["falls", "far", "away"], ["then", "silence"]]) is None
    sr = TG.SR; tone = lambda s: (0.25 * np.sin(2 * np.pi * 140 * np.arange(int(s * sr)) / sr)).astype(np.float32); gap = np.zeros(int(0.09 * sr), np.float32)
    a = np.concatenate([tone(0.6), gap, tone(2.4), gap, tone(0.7)])                          # K12 V3's take: a line twice as long as its words say
    assert TG.split_turns(a, [10, 10, 10], loose=True) and TG.split_turns(a, [10, 10, 10], loose=True, worded=True) is None      # a reply without timings: held to its words


# ------------------------------------------------------------------ REVIEW1 line 28: no Short on Kokoro; the Pro model falls back on ANY failure
def test_tv4_a_shorts_take_is_never_kokoro_and_the_pro_model_falls_back_on_any_failure(tmp_path, monkeypatch, setting):
    from tools.rehearsal import ToneVoice
    monkeypatch.setattr(VO, "KokoroBackend", lambda blend: ToneVoice())                      # the Kokoro stand-in (test_v810)
    setting("TTS_CACHE_ON", "FALSE"); real = TG._fake_reply
    monkeypatch.setattr(TG, "_fake_reply", lambda body: (_ for _ in ()).throw(RuntimeError("Gemini TTS 500: internal (fake)")))
    with pytest.raises(Exception):
        voice_of(script("A"), "SHTVK", tmp_path)                                             # 8015d81: the Short was made on Kokoro
    b = VO.Blend("director", {"am_puck": 1.0}, gvoice="Charon", gstyle="warm")
    assert _tl(VO.narrate("[DIRECTOR] The ocean is gone.", b, str(tmp_path / "ep"), seed="EPTVK", speaker_blends={"DIRECTOR": b}))["engine"] == "kokoro"      # a long video: as before
    def pro_down(body):
        if "pro" in str(body.get("model") or ""): raise RuntimeError("Gemini TTS 500: internal (fake)")
        return real(body)
    monkeypatch.setattr(TG, "_fake_reply", pro_down); setting("SHORT_VOICE_PRO_ON", "TRUE")
    tl = voice_of(script("A"), "SHTVP", tmp_path)["timeline"]
    assert tl["engine"] == "gemini" and str(tl["tts_stats"].get("model")).startswith("fallback:"), tl["tts_stats"]      # 8015d81: only a 'not found' of the Pro model fell back


def test_tv4_b_the_engine_that_spoke_travels_with_the_narration(tmp_path, fal):
    d, sb = long_blends(); r = VO.narrate(LONG, d, str(tmp_path / "v"), seed="EPTVB", speaker_blends=sb)
    assert r.engine == "eleven" == _tl(r)["engine"]


# ------------------------------------------------------------------ Duet job 10 S-1: a clip sound billed but not kept is never bought again
def test_s1_a_billed_clip_sound_without_a_sound_is_never_bought_again(monkeypatch, setting, tmp_path):
    _on(setting); clip = _clip(str(tmp_path / "c.mp4"), 2.0, seed="harbour"); sent = _live_fal(monkeypatch, clip)
    def late(model, args, timeout=900): sent.append(1); raise MD.FalUnsettled("fal timeout: the job stays in fal's queue")
    monkeypatch.setattr(MD, "fal_run", late)
    assert CS.sound_of(clip, "rain", "EPTS1") is None and len(sent) == 1
    again = _live_fal(monkeypatch, clip)
    assert CS.sound_of(clip, "rain", "EPTS1") is None and again == [] and len(_clip_rows()) == 1      # 8015d81: asked and booked again at render
    other = _clip(str(tmp_path / "d.mp4"), 2.0, seed="forest"); s2 = _live_fal(monkeypatch, other, "none")
    assert CS.sound_of(other, "wind", "EPTS1") is None and CS.sound_of(other, "wind", "EPTS1") is None and len(s2) == 1      # a reply with no sound track, too


# ------------------------------------------------------------------ TOOLS-S list a / T-4: a whole video with none of its clip sounds is told, once a month
def test_a_video_with_none_of_its_clip_sounds_is_told_once_a_month(monkeypatch, setting, tmp_path):
    from whatifs import render as RN
    _on(setting); fps = RN.fps(); c1 = _clip(str(tmp_path / "clip001.mp4"), 4.0, seed="harbour"); sent = _live_fal(monkeypatch, c1)
    monkeypatch.setattr(MD, "fal_run", lambda model, args, timeout=900: (_ for _ in ()).throw(RuntimeError("fal result 500: down (fake)")))
    shots = [{"type": "still"}, {"type": "kling", "prompt": "a harbour at dawn"}]; units = [{"text": "a"}, {"text": "b"}]
    job = types.SimpleNamespace(files={"clips": {1: c1}}, shots=shots, units=units, segmeta=[{"i": 1, "k": 0, "f0": 0, "nf": int(4 * fps), "clip": True}], ep="EPTS2")
    assert CS.long_pieces(job) is None
    line, = [r for r in _owner("voice_month") if r["dedupe_key"].startswith("clip_sound_missed|")]      # 8015d81: a log line only
    assert "none of its clips' own sounds" in line["text"] and NT.klass("voice_month") == NT.INFORM and not re.search(r"fal|EPTS|mmaudio", line["text"])
    assert CS.long_pieces(job) is None and len(_owner("voice_month")) == 1 and not _owner("audio_drop")      # once a month


# ------------------------------------------------------------------ TV1 a, d, g: the generated paper, the library's tab, the sound's month stop
def test_tv1a_the_generated_paper_names_the_voice_the_pick_makes():
    from tools import gen_docs as GEN
    t = GEN.render(); assert "voice: the pick `eleven`" in t and "is the long videos' whole stand-by; a Short waits for its own voice" in t and "voice engine `gemini`" not in t      # 8015d81: "voice engine `gemini`"


def test_tv1d_the_sound_library_tab_is_made_by_itself_with_every_column_a_bought_piece_writes(tmp_path):
    cols = core.TABS["Sound_Library"]; src = open(EL.__file__, encoding="utf-8").read()
    written = re.search(r'safe_append\("Sound_Library", \[\{(.*?)\}\]\)', src, re.S).group(1)
    assert set(re.findall(r'"(\w+)":', written)) == set(cols), (cols, written)              # every field a bought piece writes has its column
    st = core.LocalStore(str(tmp_path / "old.json")); st.d.pop("Sound_Library", None); st.save()
    core._store = core.LocalStore(str(tmp_path / "old.json")); assert core.safe_rows("Sound_Library") == [] and core.safe_append("Sound_Library", [{"kind": "music"}])
    assert core.store().rows("Sound_Library")[0]["kind"] == "music"                         # an older Sheet without the tab: made on the first piece


def test_tv1g_a_month_of_shorts_never_buys_more_than_the_sound_stop_at_fals_music_price(tmp_path, fal, setting):
    setting("ELEVEN_SOUND_VARIANTS", "50")                                                   # the library never full: every Short would buy
    for k in range(12):
        with FMT.short_using("AB"[k % 2]): EL.bed_pieces(31.0 + 30 * (k % 3), SOUNDS, f"SHTVG{k}")
    paid = rows("eleven_sound"); usd = sum(float(r["inr"]) for r in paid) / core.S("USD_INR", float)
    music = [r for r in paid if r["item"] == "eleven_sound_music"]
    assert music and usd <= core.S("ELEVEN_SOUND_USD_MONTH", float) + 1e-6 == 1.5 + 1e-6, usd
    assert all(abs(float(r["inr"]) / core.S("USD_INR", float) - 0.6 * float(r["units"]) / 60) < 0.01 for r in music), music      # USD 0.6 a started minute


# ------------------------------------------------------------------ TV5 (REVIEW1 line 88): the calls after a Short, run at their own call site in cli.py
def test_tv5_after_a_short_the_title_pick_the_voice_trial_and_the_budget_card_run_at_clis_call_site(monkeypatch, capsys):
    import sys
    from whatifs import cli, shorts2 as SH2, packaging as PK, voice_trial as VL
    calls, out = [], {"ok": True, "made": "SHTV5", "path": "x.mp4"}
    monkeypatch.setattr(SH2, "run", lambda force=False, skip_wait=False: dict(out))
    monkeypatch.setattr(PK, "short_title_ready", lambda: calls.append("title"))
    monkeypatch.setattr(VL, "trial", lambda short=None: calls.append(("trial", (short or {}).get("made"))))
    monkeypatch.setattr(EL, "budget_card", lambda: calls.append("budget"))
    monkeypatch.setattr(sys, "argv", ["cli", "special", "--kind", "short"]); monkeypatch.setattr(cli, "FAKE", False)
    cli.main(); assert calls == ["title", ("trial", "SHTV5"), "budget"], calls              # a Short made: each call once, in this order
    assert json.loads(capsys.readouterr().out.strip().splitlines()[-1])["made"] == "SHTV5"
    calls.clear(); out.update(ok=False, made="")
    cli.main(); assert calls == ["title"], calls                                             # no Short made: no trial, no budget card
    def boom(short=None): raise RuntimeError("the trial broke (fake)")
    calls.clear(); out.update(ok=True, made="SHTV5B"); monkeypatch.setattr(VL, "trial", boom)
    cli.main(); assert calls == ["title", "budget"], calls                                   # a failed trial only warns: the budget card still runs
    core.flush_log(); assert any("the voice trial was not made" in str(r.get("msg") or r.get("message") or r) for r in core.store().rows("Run_Log"))
    calls.clear(); monkeypatch.setattr(cli, "FAKE", True); cli.main(); assert calls == []    # the rehearsal's Shorts ask him nothing


# ------------------------------------------------------------------ TV3 b (TOOLS-S list b): the clip sound ON together with the new voice and its bed, A and B
@pytest.mark.parametrize("fmt", ["A", "B"])
def test_tv3b_a_made_short_with_all_three_new_tools_on_passes_every_check_of_its_file(fmt, tmp_path, fal, setting):
    from whatifs import contract as CON
    from tests.test_tools_v_eleven import made
    setting("CLIP_SOUND_ON", "TRUE")                                                         # conftest switches it off for the older tests
    ep = "SHTV3" + fmt; sc, v, pl, m, wd = made(fmt, ep, tmp_path, setting); u = v["timeline"]["units"]
    assert v["timeline"]["engine"] == "eleven" and len(tts(fal)) == 1 and m["sound"] == "music"      # the new voice, one take; the bed
    assert {m_ for m_, _ in fal if "/tts/" not in m_} == {EL.MUSIC, EL.SFX}                 # the bed and its moments bought from the library
    core.flush_costs(); clip_rows = [r for r in core.store().rows("Cost_Log") if r.get("item") == "clip_sound"]
    assert clip_rows and (pl.get("sounds") or {}).get("clips"), pl.get("sounds")            # its clips' own sounds, laid in the plan
    fctx = {"ep": ep, "short_file": {"path": m["path"], "units": u, "sound": m["sound"], "format": fmt, "plan": pl}}
    rows_ = {r["feature"]: (r["status"], r["evidence"]) for r in CON.run("short_file", fctx, ep, write=False)["rows"]}
    for f in ("short_type", "short_open_move", "short_scenes", "short_bed", "short_moving", "short_first", "short_sound"): assert rows_[f][0] == CON.PASS, (f, rows_[f])
    br = AB.bed_report(m["path"], u, pl); assert br["problems"] == [] and br["accents"] == br["changes"], br
