"""Red-green audit tests for sound and voice faults found in THE ONE COUNT (ASCII, LF)."""
import json
import os
import subprocess
import numpy as np
import pytest
import soundfile as sf

from whatifs import (
    clipsound as CS,
    comicfilm as CF,
    core,
    eleven as EL,
    score as SC,
    stagesound as SO,
    storysound as SS,
    storyvoice as SVO,
    tts_gemini as TG,
    voice as V,
    voice_trial as VT,
    voiceheard as VH,
)


def _tone(dur_s, sr=48000, freq=600.0, amp=0.25):
    t = np.arange(int(round(dur_s * sr))) / sr
    return amp * np.sin(2 * np.pi * freq * t)


# ------------------------------------------------------------------ 1. voiceheard: internal pause inside a line
def test_voiceheard_ignores_internal_pause_inside_line():
    sr = 16000
    v = np.zeros(5 * sr)
    t1 = _tone(1.3, sr, 600.0, 0.2)
    v[int(0.5 * sr):int(0.5 * sr) + len(t1)] = t1
    # 0.55 s silent pause inside the same line (> WIN_S = 0.4 s)
    t2 = _tone(1.45, sr, 600.0, 0.2)
    v[int(2.35 * sr):int(2.35 * sr) + len(t2)] = t2
    other = _tone(5.0, sr, 1000.0, 0.2 * 10 ** (-10 / 20))
    spans = [{"a": 0.5, "b": 3.8, "text": "Wait. Why did that happen?", "line": 0}]
    before = VH.measure(v, other, sr, spans)
    assert before["db"] > 0.0, f"internal pause falsely treated as drowned line: {before}"
    ducked, after = VH.duck(v, other, sr, spans)
    assert after["db"] >= 14.0, after
    # Bed must NOT be slammed down to -60 dB under the spoken part
    ratio_db = 20 * np.log10(
        np.sqrt(np.mean(ducked[int(0.8 * sr):int(1.5 * sr)] ** 2))
        / np.sqrt(np.mean(other[int(0.8 * sr):int(1.5 * sr)] ** 2))
    )
    assert ratio_db > -15.0, f"bed slammed too hard ({ratio_db:.1f} dB) because of internal pause"


# ------------------------------------------------------------------ 2. eleven.speak: reject empty / tiny / silent audio
def test_eleven_speak_rejects_tiny_silent_pcm_without_caching(tmp_path, monkeypatch, setting):
    setting("TTS_CACHE_ON", "TRUE")
    p = tmp_path / "tiny_silent.pcm"
    p.write_bytes((np.zeros(int(0.05 * EL.SR), "<i2")).tobytes())
    monkeypatch.setattr(EL, "_call", lambda mid, args, usd=0.0: {"audio": {"url": str(p)}, "timestamps": None})
    with pytest.raises(EL.ElevenFailed):
        EL.speak("This is a full sentence that should not be silent.", "Darian", EL.model_id("v4"), 1, episode="RED_SILENT")
    # Must NOT have cached the broken audio
    cache_dir = TG._cache_dir()
    assert not [f for f in os.listdir(cache_dir) if f.endswith(".npz")]


# ------------------------------------------------------------------ 3. eleven.speak: 401/403 and non-voice 422 never trigger voice switch
def test_eleven_speak_401_with_voice_word_never_switches_or_waits(monkeypatch, setting):
    setting("SHORT_VOICE_D", "voice_el_v4|Darian")
    setting("SHORT_VOICE_OUT", "")
    calls = []

    def bad_auth(mid, args, usd=0.0):
        calls.append(args.get("voice"))
        raise RuntimeError("fal submit 401: invalid key for voice endpoint")

    monkeypatch.setattr(EL, "_call", bad_auth)
    with pytest.raises(EL.ElevenFailed):
        EL.speak("Hello world.", "Darian", EL.model_id("v4"), 1, episode="RED_401", only=False)
    assert len(calls) == 1, f"401 should fail fast without trying a second voice: {calls}"

    calls.clear()
    with pytest.raises(EL.ElevenFailed):
        EL.speak("Hello world.", "Darian", EL.model_id("v4"), 1, episode="RED_401S|short", only=True)
    assert len(calls) == 1 and not core.S("SHORT_VOICE_OUT"), f"401 poisoned SHORT_VOICE_OUT: {core.S('SHORT_VOICE_OUT')!r}"


def test_eleven_speak_422_about_text_never_poisons_short_voice_out(monkeypatch, setting):
    setting("SHORT_VOICE_D", "voice_el_v4|Darian")
    setting("SHORT_VOICE_OUT", "")

    def bad_text(mid, args, usd=0.0):
        raise RuntimeError('fal result 422: {"detail":[{"type":"string_too_long","loc":["body","text"],"msg":"too long"}]}')

    monkeypatch.setattr(EL, "_call", bad_text)
    with pytest.raises(EL.ElevenFailed):
        EL.speak("Hello world.", "Darian", EL.model_id("v4"), 1, episode="RED_422T|short", only=True)
    assert not core.S("SHORT_VOICE_OUT"), f"non-voice 422 poisoned SHORT_VOICE_OUT: {core.S('SHORT_VOICE_OUT')!r}"


# ------------------------------------------------------------------ 4. figure stand-in crash & narrator voice collision
def test_figure_stand_in_never_crashes_and_never_matches_narrator(setting):
    setting("SHORT_VOICE_D", "voice_el_v4|Caleb")
    alt = EL.stand_in(["Eddie"], short="figure")
    assert alt in EL.LASTING and alt not in ("Eddie", "Caleb"), alt

    # storyvoice.voices must never give a figure the narrator's voice even when narrator is Caleb
    saved_cast = dict(SS.CAST)
    SS.CAST["TMP_CALEB"] = "Caleb"
    try:
        st = {"figures": [{"id": "fig1", "voice": "TMP_CALEB"}], "beats": []}
        vs = SVO.voices(st)
        assert vs["fig1"] != vs["NARRATOR"], vs
    finally:
        SS.CAST.clear()
        SS.CAST.update(saved_cast)

    # comicfilm.cast_voices respects EL.figure_voice swaps when avoiding narrator voice
    setting("SHORT_VOICE_D", "voice_el_v4|Darian")
    setting("SHORT_VOICE_OUT", json.dumps({"Sawyer": "Darian"}))
    cv = CF.cast_voices(["bigguy"], [{"name": "bigguy", "voice": "BIGMAN"}], {})
    assert EL.figure_voice(SS.CAST[cv["bigguy"]]) != "Darian", cv


# ------------------------------------------------------------------ 5. tts_gemini: 401/403 skips Pro fallback & unreadable_audio bounded to 2 tries
def test_gemini_pro_fallback_skipped_on_401(monkeypatch, setting):
    calls = []

    def bad_key(body):
        calls.append(body.get("model"))
        raise RuntimeError("Gemini TTS 401: invalid API key")

    monkeypatch.setattr(TG, "_fake_reply", bad_key)
    be = TG.GeminiBackend({"DIRECTOR": ("Gacrux", "")}, episode="RED_G401", model="fake-tts-pro")
    with pytest.raises(TG.TTSFailed):
        be.prime([V.Unit("Hello.", speaker="DIRECTOR")])
    assert len(calls) == 1, f"401 wasted a fallback call: {calls}"


def test_gemini_unreadable_audio_bounded_to_two_tries(monkeypatch, setting):
    setting("TTS_MAX_RETRIES", "4")
    monkeypatch.setattr(
        TG,
        "_fake_reply",
        lambda body: {
            "steps": [{"type": "model_output", "content": [{"type": "audio", "data": "!!!BAD!!!"}]}],
            "usage": {"total_output_tokens": 100, "total_input_tokens": 20},
        },
    )
    with pytest.raises(TG.TTSFailed):
        TG.synth([("A", "Hello world.", "")], {"A": "Gacrux"}, episode="RED_UNREAD")
    core.flush_costs()
    rows = [r for r in core.store().rows("Cost_Log") if r.get("episode_id") == "RED_UNREAD"]
    assert len(rows) <= 2, f"unreadable audio billed {len(rows)} times instead of <= 2"


# ------------------------------------------------------------------ 6. comicfilm.sound filters music entries out of hits
def test_comicfilm_sound_does_not_pass_music_entries_as_hits(tmp_path, monkeypatch):
    seen_hits = []
    sr = 48000
    wd = str(tmp_path)
    sf.write(os.path.join(wd, "voice.wav"), np.zeros(sr * 2, np.float32), sr)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=64x36:r=30",
         "-t", "2", "-c:v", "libx264", "-preset", "ultrafast", os.path.join(wd, "silent.mp4")],
        check=True,
    )
    monkeypatch.setattr(
        CF,
        "bed",
        lambda script, clock, total, fid, path, rate: (
            sf.write(path, np.zeros(int(total * rate), np.float32), rate)
            or [[0.0, "music: MYSTERY warm_guitar"], [1.0, "slap"]]
        ),
    )
    ab_mod = __import__("whatifs.shortab", fromlist=["mix"])
    orig_mix = ab_mod.mix
    orig_duck = VH.duck_file
    monkeypatch.setattr(ab_mod, "mix", lambda *a, **k: (seen_hits.append(("mix", k.get("hits"))) or orig_mix(*a, **k)))
    monkeypatch.setattr(VH, "duck_file", lambda *a, **k: (seen_hits.append(("duck", k.get("hits"))) or orig_duck(*a, **k)))
    units = [{"line": 0, "who": "", "start": 0.2, "end": 1.8, "text": "hello", "words": [{"w": "hello", "s": 0.2, "e": 1.8}]}]
    CF.sound({"id": "RED_HITS"}, {"rows": [], "plan": {"palette": "warm"}}, {"seconds": 2.0, "clock": CF.clock_of(units), "units": units}, wd, reader=lambda _p: None)
    assert seen_hits and all(h == [1.0] for _where, h in seen_hits), seen_hits


# ------------------------------------------------------------------ 7. voice_trial._blind tags format D as A
def test_voice_trial_blind_format_d_maps_take_two_to_voice_a(tmp_path, monkeypatch, setting):
    from whatifs import notify as NT, publish as PUB
    setting("ELEVEN_VOICE_A", "Sawyer")
    setting("ELEVEN_VOICE_B", "Caleb")
    monkeypatch.setattr(EL, "turbo_ok", lambda: False)
    monkeypatch.setattr(VT, "_say", lambda *a, **k: (str(tmp_path / "t.wav"), 100.0, "elevenlabs/tts/eleven-v4"))
    monkeypatch.setattr(VT, "todays_voice", lambda fmt="": ("Gacrux", "clear"))
    monkeypatch.setattr(PUB, "drive_upload", lambda *a, **k: ("fid", "url"))
    monkeypatch.setattr(NT, "send", lambda *a, **k: "card1")
    monkeypatch.setattr(subprocess, "run", lambda cmd, *a, **k: open(cmd[-1], "wb").close())
    sf.write(str(tmp_path / "t.wav"), np.zeros(1000, np.float32), 24000)
    out = VT._blind({"format": "D", "script": "Line one.\nLine two."})
    assert out["ways"][1].endswith(" A"), f"format D take 2 tagged wrong cell: {out['ways'][1]!r}"


# ------------------------------------------------------------------ 8. stagesound.bed apart=True does not truncate build with to > 0
def test_stagesound_bed_apart_keeps_build_tail_past_moment(tmp_path, monkeypatch):
    monkeypatch.setattr(SS, "_rec", lambda name: _tone(3.0, SS._SR, 300.0, 0.5) if name == "test_build" else None)
    monkeypatch.setattr(SC, "on", lambda *a, **k: False)
    script = {
        "rows": [{"line": 0, "kind": "scene", "place": "kitchen", "light": "day", "who": [], "sound": ""}],
        "lines": [{"say": "one two three", "who": "", "tone": ""}],
        "moments": [{"line": 0, "word": "", "at": -1.0, "out_from": 0.0, "out_to": 0.0, "hit_sound": "", "build": [{"from": -1.0, "to": 0.5, "sound": "test_build"}]}],
    }
    clock = {"words": [{"w": "one", "t0": 1.0, "t1": 1.5}, {"w": "two", "t0": 1.5, "t1": 2.0}, {"w": "three", "t0": 2.0, "t1": 3.0}], "lines": [{"first": 0, "last": 2, "who": ""}]}
    SO.bed(script, clock, 4.0, "RED_BUILD", str(tmp_path / "b.wav"), SS._SR, lambda n: np.zeros(n), apart=True)
    builds = [b for b in SO.LAST["blows"] if b.get("build")]
    assert builds and len(builds[0]["x"]) >= int(1.4 * SS._SR), f"build truncated: {len(builds[0]['x']) / SS._SR if builds else 0:.2f}s"


# ------------------------------------------------------------------ 9. music/list.json: morning_mood not tagged EPIC
def test_morning_mood_is_not_tagged_epic():
    mp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "data", "story", "music", "list.json")
    pieces = {x["name"]: x["moods"] for x in json.load(open(mp, encoding="utf-8"))["pieces"]}
    assert "EPIC" not in pieces["morning_mood"], pieces["morning_mood"]
    assert "EPIC" in pieces["vltava"], pieces["vltava"]
    assert len([n for n, ms in pieces.items() if "TENDER" in ms]) >= 2, pieces


# ------------------------------------------------------------------ 10. clipsound.duck & render.score handle single loud transient
def test_clipsound_duck_still_ducks_normal_speech_after_loud_transient(setting):
    setting("CLIP_SOUND_DUCK_DB", "10")
    sr = 48000
    v = np.zeros(6 * sr)
    # One 150 ms shout peak at 1.0 s (amplitude 1.0)
    s_hi = _tone(0.15, sr, 800.0, 1.0)
    v[sr:sr + len(s_hi)] = s_hi
    # Normal steady speech from 2.5 to 5.0 s (amplitude 0.03)
    s_lo = _tone(2.5, sr, 600.0, 0.03)
    i0 = int(round(2.5 * sr))
    v[i0:i0 + len(s_lo)] = s_lo
    g = CS.duck(v, len(v), sr)
    # During normal speech (3.0 to 4.5 s), ducking must be at least 6 dB (gain <= 0.5)
    assert float(np.mean(g[int(3.0 * sr):int(4.5 * sr)])) <= 0.5, float(np.mean(g[int(3.0 * sr):int(4.5 * sr)]))


# ------------------------------------------------------------------ 11. shorts2.make passes knocks to AB.mix cuts (while keeping CLIP_SOUND_ON=FALSE kwargs contract)
def test_shorts2_make_passes_knocks_to_mix_cuts():
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "whatifs", "shorts2.py"), encoding="utf-8").read()
    line = next(l for l in src.splitlines() if "AB.mix(bed," in l)
    assert "INS.knocks(pl)" in line, line
    assert "if cs_ else {}" in line, line
