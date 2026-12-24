"""24 Dec 2026: the film's sound as three files (voices, music, effects) in its archive: whoever finishes a film by hand can turn one of them down, and the film's own sound is unchanged. Offline only."""
import os, zipfile
import numpy as np
import soundfile as sf
from whatifs import ladder as LAD, publish as PUB, shortab as AB, storyrun as STR, storyshort as ST, storysound as SS, voice as VO
from tests.test_story_run import spoken
from tests.test_story_pics import first

ID = "SH202612241600"; NAMES = {"sound_voice.flac", "sound_music.flac", "sound_effects.flac"}

def _mixed(tmp_path, soft=None):
    """The first story's own sound under a made voice, mixed as storyrun.film mixes it."""
    st = first(); ck = SS.plain_clock(st); total = ck[-1]["end"]; n = int(total * SS._SR); v = np.sin(np.arange(n) / 20) * 0.3; v[: SS._SR] = 0
    if soft: v[int(soft[0] * SS._SR):int(soft[1] * SS._SR)] *= 0.002
    VO._write_wav(str(tmp_path / "voice.wav"), v.astype(np.float32), SS._SR); t = SS.track(st, ck, total, "S", str(tmp_path / "bed.wav"), voice=str(tmp_path / "voice.wav"))
    return t, AB.mix(t["path"], str(tmp_path / "voice.wav"), str(tmp_path / "mix.wav"), under_db=SS.UNDER_DB)

def test_the_three_files_together_are_the_mix_and_none_of_them_is_empty(tmp_path):
    t, snd = _mixed(tmp_path); SS.tracks(t, snd, str(tmp_path)); x = {n: sf.read(str(tmp_path / n))[0] for n in NAMES}; mix = sf.read(snd)[0][:, 0]
    assert np.max(np.abs(sum(x.values()) - mix)) < 1e-3 and all(np.max(np.abs(a)) > 0.01 for a in x.values())

def test_the_music_file_holds_no_hit_and_the_effects_file_holds_them(tmp_path, monkeypatch):
    t, snd = _mixed(tmp_path); SS.tracks(t, snd, str(tmp_path)); a = sf.read(str(tmp_path / "sound_music.flac"))[0]
    monkeypatch.setattr(SS, "_rec", lambda name: None); t, snd = _mixed(tmp_path); SS.tracks(t, snd, str(tmp_path)); b, e = (sf.read(str(tmp_path / n))[0] for n in ("sound_music.flac", "sound_effects.flac"))
    assert np.corrcoef(a, b)[0, 1] > 0.999 and np.max(np.abs(e)) < 0.01      # without one recording the music is the same and no effect is left

def test_where_a_drowned_line_made_all_under_it_softer_music_and_effects_are_softer_too(tmp_path):
    t, snd = _mixed(tmp_path, (6.0, 8.0)); SS.tracks(t, snd, str(tmp_path)); was = {n: sf.read(str(tmp_path / n))[0] for n in NAMES}; g, said, twin = SS.softer(snd, [{"text": "a", "start": 6.0, "end": 8.0}]); assert said == ["a"]
    SS.laid(snd, g, twin); SS.tracks(t, snd, str(tmp_path), g); x = {n: sf.read(str(tmp_path / n))[0] for n in NAMES}; mix = sf.read(snd)[0][:, 0]; assert np.max(np.abs(sum(x.values()) - mix)) < 1e-3
    for n in ("sound_music.flac", "sound_effects.flac"): assert np.max(np.abs(x[n] - was[n] * g)) < 1e-3, n

def test_they_lie_in_the_archive_of_a_story_beside_its_clips(tmp_path):
    st = first(); v = spoken(st); pl = STR.plan(st, v); (tmp_path / "c0.mp4").write_bytes(b"clip")
    for n in NAMES: (tmp_path / n).write_bytes(b"x")
    LAD.keep(ID, str(tmp_path), ST.script(st), pl, v["timeline"]); assert NAMES <= set(zipfile.ZipFile(os.path.join(PUB._fake_drive(), ID + "_footage.zip")).namelist())

def test_a_film_is_never_lost_for_them(tmp_path, caplog):
    SS.tracks({"path": str(tmp_path / "none.wav"), "music": str(tmp_path / "none2.wav")}, str(tmp_path / "mix.wav"), str(tmp_path)); assert not NAMES & set(os.listdir(tmp_path))
