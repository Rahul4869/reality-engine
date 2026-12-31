"""24 Dec 2026, THE END OF A CLIP IS NEVER LOST (help desk 4 watched SHOES' eight real clips): a bought clip is always about five seconds and spreads its deed over all of them; the film played only its first seconds, so the eyes
never dropped and the ears never went red. Real ffmpeg on made-up clips: no key, no network, no money."""
import os, subprocess
import numpy as np
import pytest
from whatifs import sellers as SL, storypics as SP, storyrun as STR, storyshort as ST
from tests.test_story_pics import eye, first, road      # noqa: F401 - fixture

def _clip(path, *parts):
    """A clip of (seconds, does something move in it?)."""
    src = [f"testsrc2=size=108x192:rate=24:duration={s}" if moves else f"color=c=gray:size=108x192:rate=24:duration={s}" for s, moves in parts]; ins = [x for s in src for x in ("-f", "lavfi", "-i", s)]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", "".join(f"[{i}:v]" for i in range(len(src))) + f"concat=n={len(src)}:v=1:a=0", "-pix_fmt", "yuv420p", str(path)], check=True, timeout=120); return str(path)

def _moving(path):
    """Seconds of the clip in which its picture changes, and how long it is."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "fps=12,scale=54:96", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=120).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 96, 54).astype(float); return float((np.abs(np.diff(a, axis=0)).mean((1, 2)) > 0.5).sum()) / 12, STR._long(str(path))

@pytest.mark.parametrize("shot", [1.2, 3.0])
def test_what_moves_only_in_the_last_third_of_a_clip_is_seen_in_a_short_shot_and_in_a_long_one(tmp_path, shot):
    src = _clip(tmp_path / "a.mp4", (3.5, False), (1.7, True)); moves, long = _moving(SP._fit(src, str(tmp_path / "b.mp4"), shot)); assert long == pytest.approx(shot + 0.1, abs=0.1) and moves > 0.7 * 1.7 / 2 and os.path.exists(src)

def test_a_deed_that_is_done_early_is_seen_too_when_the_shot_is_too_short_for_the_whole_clip(tmp_path):
    src = _clip(tmp_path / "a.mp4", (0.4, False), (1.6, True), (3.2, False)); moves, _long = _moving(SP._fit(src, str(tmp_path / "b.mp4"), 1.2)); assert moves > 0.6

def test_it_is_never_more_than_twice_as_fast_and_the_last_seconds_win_when_it_moves_all_the_time(tmp_path, monkeypatch):
    src = _clip(tmp_path / "a.mp4", (5.2, True)); ran = []; real = subprocess.run; monkeypatch.setattr(subprocess, "run", lambda cmd, *a, **k: ran.append([str(x) for x in cmd]) or real(cmd, *a, **k)); SP._fit(src, str(tmp_path / "b.mp4"), 1.2)
    cut = next(c for c in ran if any("setpts" in x for x in c)); assert "setpts=PTS/2.0000" in " ".join(cut) and float(cut[cut.index("-ss") + 1]) == pytest.approx(5.2 - 2.6, abs=0.15)

@pytest.mark.parametrize("long, shot", [(3.0, 3.0), (3.2, 3.0), (2.0, 3.0)])
def test_a_clip_as_long_as_its_shot_or_shorter_is_untouched(tmp_path, long, shot):
    src = _clip(tmp_path / "a.mp4", (long, True)); out = SP._fit(src, str(tmp_path / "b.mp4"), shot); assert open(src, "rb").read() == open(out, "rb").read()

def test_a_clip_ffmpeg_cannot_read_goes_in_as_it_is(tmp_path):
    p = tmp_path / "a.mp4"; p.write_bytes(b"no clip"); assert open(SP._fit(str(p), str(tmp_path / "b.mp4"), 2.0), "rb").read() == b"no clip"

def test_every_clip_of_a_film_is_fitted_to_its_shot_and_the_one_that_was_paid_stays_whole(road, monkeypatch):
    st = first(); real, fits = SP._fit, []; monkeypatch.setattr(SP, "_fit", lambda src, out, secs, *a: fits.append((os.path.basename(out), secs, src)) or real(src, out, secs, *a)); _by, go = road(st); r = go(); n = {f"c{k - 1}.mp4" for k in ST.filmed(st)}
    assert n <= {f for f, _s, _p in fits} and all(os.path.exists(p) for _f, _s, p in fits) and all(os.path.exists(p) for p in r["clips"])

def test_a_shot_that_runs_backwards_ends_on_its_own_picture_and_shows_the_whole_deed(tmp_path):
    src = _clip(tmp_path / "a.mp4", (0.6, False), (3.0, False), (1.6, True)); back, = SP._back([src], 3.0, "SHB"); moves, long = _moving(back); assert long == pytest.approx(5.2, abs=0.15) and moves > 1.0
    assert STR._long(SP._fit(back, str(tmp_path / "b.mp4"), 3.0)) == pytest.approx(3.1, abs=0.1)

def test_the_seller_is_told_by_which_second_the_deed_is_done_only_where_the_film_cannot_show_the_whole_clip(tmp_path, monkeypatch, setting):
    setting("STORY_ON", "TRUE"); told = {}
    def buy(kind, text, ep, path, **k): told[os.path.basename(path).split("_")[1]] = text; open(path, "wb").write(b"c"); return path
    monkeypatch.setattr(SL, "buy", buy); monkeypatch.setattr(SP.StandIn, "_may", lambda self, kind, key: str(tmp_path / f"{key}.mp4")); by = SP.StandIn("SHT", str(tmp_path)); by.clips([(1, "He looks down.", 1.4), (2, "She turns.", 4.2)], {1: "p", 2: "p"})
    assert "The whole action is done by second 2.4" in told["1"] and told["2"] == "She turns."

# ------------------------------------------------------------------ one clip, several shots (update 2: a film is made of seven clips)
def _shots(monkeypatch, *xs): monkeypatch.setattr(ST, "shots", lambda st: [dict({"seconds": s}, **x) for s, x in xs]); return [s for s, _x in xs]

def test_a_clip_keeps_enough_for_every_shot_that_stands_on_it(monkeypatch):
    secs = _shots(monkeypatch, (1.5, {}), (2.0, {"same": 1, "take": "on"}), (2.5, {}), (4.0, {"same": 3, "take": "again"}), (1.0, {"same": 3, "take": "held"}), (3.0, {"effect": "slow"}))
    assert [SP._needs({}, k, secs) for k in (1, 3, 6)] == [3.5, 4.0, 1.5]

def test_a_clip_that_is_shown_slowly_is_not_played_faster_first(tmp_path):
    src = _clip(tmp_path / "a.mp4", (3.5, False), (1.7, True)); moves, long = _moving(SP._fit(src, str(tmp_path / "b.mp4"), 1.5, 1.0)); assert long == pytest.approx(1.6, abs=0.1) and moves > 1.2
