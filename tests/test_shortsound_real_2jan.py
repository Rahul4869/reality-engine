"""AG5 and K85 on real small files: a Short with a hole of one second and a ringing end; YouTube's file and Meta's sound the same to the last moment. Nothing is bought."""
import subprocess

import numpy as np
import soundfile as sf

from whatifs import comiccheck as CC, scenecut as SC

R = 48000


def _run(*cmd): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *cmd], check=True, timeout=120)


def _sound(path, out): _run("-i", path, "-vn", "-ac", "1", "-ar", str(R), out); return sf.read(out, dtype="float64")[0]


def _tone(x, hz): return float(np.abs(np.fft.rfft(x * np.hanning(len(x))))[int(round(hz * len(x) / R))])


def test_a_short_with_a_hole_and_a_ringing_end_is_filled_and_goes_softly_out_in_both_files(tmp_path):
    at = lambda n: str(tmp_path / n); t = np.arange(int(8.0 * R)) / R; x = 0.2 * np.sin(2 * np.pi * 220 * t); x[3 * R:4 * R] = 0.0      # a hole of one second, a tone that rings to the last sample
    sf.write(at("in.wav"), x, R); _run("-f", "lavfi", "-i", "testsrc=s=270x480:r=25:d=8", "-i", at("in.wav"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", "8", at("film.mp4"))
    _run("-i", at("film.mp4"), "-an", "-vf", "scale=1080:1920", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", at("silent.mp4"))
    mix = SC.cut_sound(at("film.mp4"), [(0.0, 8.0, 8.0)], at("mix.wav"))
    said = [{"line": 0, "who": "hero", "text": "Wait here.", "start": 1.0, "end": 2.5, "words": [{"w": "Wait", "s": 1.0, "e": 1.6}, {"w": "here.", "s": 1.7, "e": 2.5}]},
            {"line": 1, "who": "hero", "text": "Now run.", "start": 5.0, "end": 6.0, "words": [{"w": "Now", "s": 5.0, "e": 5.4}, {"w": "run.", "s": 5.5, "e": 6.0}]}]      # the hole stands between two lines: after the last word end_bed lays the place anyway
    row = {"kind": "scene", "place": "forest", "set": ""}; script = {"rows": [row], "lines": [{"who": "hero", "say": "Wait here."}, {"who": "hero", "say": "Now run."}]}; voice = {"clock": {"words": [], "lines": []}, "units": said}; p = {"s": 0, "t0": 0.0, "t1": 8.0, "i": 0, "j": 1}
    assert SC.end_fade(mix, said, script, voice, p) is True and SC.end_bed(mix, said, script, voice, p, "S1", faded=True) == ""
    filled = CC.fill_holes(mix, script, voice["clock"], rows=[row], spans=[(0, 200)], units=said, seed="S1", fps=25, least_s=CC.SHORT_HOLE_S)
    assert len(filled) == 1 and abs(filled[0][0] - 3.0) < 0.2, filled
    ends = []
    for name, words in (("yt", "ONE TAP DOWN"), ("meta", "FOLLOW")):
        ass = SC.captions(said, at(f"{name}.ass"), small=[(6.0, 8.0, words, 540, 1300, 2)]); out = SC.join(at("silent.mp4"), mix, ass, at(f"{name}.mp4"), 8.0); y = _sound(out, at(f"{name}.wav")); ends.append(y)
        assert CC.holes(y, R, -17.0, least_s=CC.SHORT_HOLE_S) == [], name
        last = y[int(7.9 * R):int(8.0 * R)]; before = y[int(7.3 * R):int(7.4 * R)]
        assert _tone(last, 220) < 0.05 * _tone(before, 220) and float(np.sqrt(np.mean(last ** 2))) > 10 ** (-60 / 20), name      # the ringing is gone, the place still breathes
    n = min(map(len, ends)); assert np.allclose(ends[0][:n], ends[1][:n], atol=1e-3)      # the same sound in both
